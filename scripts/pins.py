"""Places for the 3D scenes: reads and fills in content/locations.json.

python3 scripts/pins.py missing                      which shoots still need a pin or a facing direction
python3 scripts/pins.py link "<Google Maps link>"    just show the coordinates in a link
python3 scripts/pins.py add <shoot or spot> "<link>" [--facing "looking east" [--estimated]] [--height 1.7] [--name ...] [--photos id,id]
python3 scripts/pins.py drone                        read position, height and heading from the DJI originals
python3 scripts/pins.py sun                          recompute every sun direction and color
python3 scripts/pins.py check                        fail if a 3D shoot has no place, or the file contradicts itself

How locations.json is laid out
  places.<id>
    name, lat, lng     the middle of the block of ground to model
    center_from        "map", or "guess" when even the general area still has to be confirmed
    radius_m           how far the block reaches from the middle
    timezone           the place's own time zone
    area_only          true for wildlife, homes, schools and private people: a wide area, never an exact spot
    wide               the same rule for the 3D bake: a block seen from above with no marker. Set exactly when area_only is
    label              wide places only: the words the site may show. name, lat and lng can say more than the public may
                       see, so never publish those for a wide place. Wildlife shows no town unless Nathan agrees
    trail              optional [[lat, lng, height_m], ...]: the show line at an air show, or a rocket's path.
                       Only where Nathan or a landmark makes it clear
    ask_first          true for the places built first, so their pins are asked for first
    albums.<shoot>     the shoots that use this place, each with
      clock            how to read that camera's capture times (see utc_of)
      sun              the light for the overview, taken from the cover photo
    spots[]            where the camera was
      id, album, name
      photos           the photo ids taken here, or "*" for every photo of the shoot not listed in another spot
      pin              "exact" (Nathan's pin or drone GPS), "estimate" (read off a landmark), "needed",
                       or "none" (nothing to pin: wildlife, or a photo from an airplane)
      lat, lng
      height_m         camera height; height_from says whether that is above the "ground" or the drone's "takeoff" point
      heading          the way the camera faced, in degrees clockwise from true north
      heading_from     "drone", "nathan", "estimate" or null
      pitch            drone only: camera tilt in degrees, -90 is straight down
      sun              azimuth and elevation in degrees, dir = unit vector [east, north, up] pointing at the sun,
                       color and strength (0 to 1) for the light, phase, and the photo whose capture time was used
"""
import argparse, json, math, os, re, subprocess, sys
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, unquote_plus, urlparse
from zoneinfo import ZoneInfo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOCATIONS = os.path.join(ROOT, "content", "locations.json")
PORTFOLIO = os.path.join(ROOT, "site", "portfolio.js")
ORIGINALS = os.path.expanduser("~/Pictures/Lightroom Saved Photos")
GENRES_3D = {"aviation", "landscape", "travel", "night", "wildlife"}   # "night" is the city shoots
# Homes, schools and private people: only ever a wide area named for the town, never an exact spot.
PRIVATE = {"bella-jones-senior-pics", "logan-jones-2010-dodge-ram-1500", "senior-photos", "rcshs-homecoming-2024",
           "rcshs-homecoming-football-game-2024", "jessica-jones-senior-prom"}
NO_PLACE = "kentucky-kernel-"   # Nathan asked to leave the Kentucky Kernel stories out of the 3D and off the map
EYE_LEVEL = 1.7


# ---------- Google Maps links ----------

SHORT_HOSTS = {"maps.app.goo.gl", "goo.gl", "g.co"}
NUM = r"([-+]?\d{1,3}(?:\.\d+)?)"
PAIR = re.compile(rf"^\s*(?:loc:)?{NUM}\s*,\s*{NUM}\s*$")
DMS = re.compile(r"""(\d+)°(\d+)['′](\d+(?:\.\d+)?)["″]([NS])[\s,]*(\d+)°(\d+)['′](\d+(?:\.\d+)?)["″]([EW])""")


def is_google(host):
    return bool(re.fullmatch(r"(?:[\w-]+\.)*google\.(?:com?\.)?[a-z]{2,3}", host or ""))


def expand(url):
    """Follow a short share link to the full Google Maps address. Uses curl, which has the Mac's own certificates."""
    r = subprocess.run(["curl", "-sL", "-o", os.devnull, "--max-time", "20", "--max-redirs", "8", "--proto", "=https",
                        "--proto-redir", "=https", "-w", "%{http_code} %{url_effective}", "--", url], capture_output=True, text=True)
    code, _, full = r.stdout.partition(" ")
    if r.returncode or code == "404":
        raise ValueError(f"could not open the short link {url} ({'not found' if code == '404' else 'no connection'})")
    return full


def parse_link(text):
    """-> dict(lat, lng, heading or None, exact, how). exact is False when the link only gives a rough position."""
    text = text.strip()
    if m := PAIR.match(text):
        return found(m[1], m[2], "coordinates")
    if not re.match(r"https?://", text): text = "https://" + text
    url = urlparse(text)
    if url.hostname in SHORT_HOSTS:
        text = expand(text.replace("http://", "https://", 1)); url = urlparse(text)
    if (url.hostname or "").startswith("consent."):
        text = parse_qs(url.query).get("continue", [""])[0]; url = urlparse(text)
    if not is_google(url.hostname):
        raise ValueError(f"not a Google Maps link: {text[:120]}")
    path, query = unquote_plus(url.path), parse_qs(url.query)
    full = path + "?" + unquote_plus(url.query)
    # Street View carries the position and the way it faces
    if m := re.search(rf"@{NUM},{NUM},3a,(?:[\d.]+y,)?(?:([\d.]+)h)?", path):
        return found(m[1], m[2], "Street View", heading=float(m[3]) if m[3] else None)
    # the marker itself; the last one is the chosen place, earlier ones are other results
    if m := re.findall(rf"!3d{NUM}!4d{NUM}", full):
        return found(*m[-1], "marker")
    for key in ("q", "query", "ll", "center", "destination"):
        for value in query.get(key, []):
            if m := PAIR.match(value): return found(m[1], m[2], "marker")
    if m := DMS.search(full):
        lat, lng = (int(m[k]) + int(m[k + 1]) / 60 + float(m[k + 2]) / 3600 for k in (1, 5))
        return found(-lat if m[4] == "S" else lat, -lng if m[8] == "W" else lng, "marker")
    if m := re.search(rf"/(?:search|place|dir/[^/]*)/{NUM},\s*{NUM}(?:[/?]|$)", path):
        return found(m[1], m[2], "marker")
    if m := re.search(rf"@{NUM},{NUM}", path):
        return found(m[1], m[2], "middle of the map view, not a pin", exact=False)
    # Google leaves the coordinates out of some links to a named place or address
    name = next(iter(query.get("q", [])), None) or (m[1] if (m := re.search(r"/place/([^/]+)", path)) else None)
    raise ValueError("this link has no coordinates in it" + (f', only the name "{name}"' if name else "")
                     + ". Look the name up by hand, or drop a pin on the exact spot (press and hold the map) and share that")


def found(lat, lng, how, heading=None, exact=True):
    lat, lng = float(lat), float(lng)
    if abs(lat) > 90 or abs(lng) > 180: raise ValueError(f"{lat}, {lng} is not a real position")
    return dict(lat=round(lat, 7), lng=round(lng, 7), heading=heading, exact=exact, how=how)


def meters(a, b, c, d):
    p, q = math.radians(a), math.radians(c)
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(d - b) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))


# ---------- facing ----------

POINTS = {n: i * 22.5 for i, n in enumerate("n nne ne ene e ese se sse s ssw sw wsw w wnw nw nnw".split())}


def parse_facing(text):
    """Degrees from "looking east over the lake", "north-west", "SSE" or "135"."""
    t = text.strip().lower().rstrip("°")
    if re.fullmatch(r"\d+(\.\d+)?", t): return float(t) % 360
    if t in POINTS: return POINTS[t]
    word = r"(?:north|south|east|west)(?:ern)?"
    hits = {re.sub(r"[^nsew]", "", re.sub(r"(north|south|east|west)(ern)?", lambda m: m[1][0], h))
            for h in re.findall(rf"\b{word}(?:[\s-]*{word})*\b", t)}
    if len(hits) != 1 or (h := hits.pop()) not in POINTS:
        raise ValueError(f'could not read one direction from "{text}". Use a compass word or degrees, such as "south east" or 135')
    return POINTS[h]


# ---------- sun ----------

def utc_of(taken, clock, tz):
    """Capture time as written by the camera -> real time.
    clock.utc_offset: hours the camera's clock ran from UTC, or "local" when it matched the place.
    clock.add_hours: set when the clock itself was wrong, such as 12 for AM and PM swapped."""
    t = datetime.strptime(taken, "%Y-%m-%d %H:%M:%S") + timedelta(hours=clock.get("add_hours", 0))
    off = clock["utc_offset"]
    return t.replace(tzinfo=ZoneInfo(tz) if off == "local" else timezone(timedelta(hours=off))).astimezone(timezone.utc)


def sun_position(when, lat, lng):
    """Azimuth and elevation in degrees (NOAA solar equations, with refraction)."""
    r, d = math.radians, math.degrees
    t = (when.timestamp() / 86400 + 2440587.5 - 2451545) / 36525
    L = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    M = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    C = (math.sin(r(M)) * (1.914602 - t * (0.004817 + 0.000014 * t)) + math.sin(r(2 * M)) * (0.019993 - 0.000101 * t)
         + math.sin(r(3 * M)) * 0.000289)
    om = r(125.04 - 1934.136 * t)
    lam = r(L + C - 0.00569 - 0.00478 * math.sin(om))
    eps = r(23.439291 - 0.0130042 * t + 0.00256 * math.cos(om))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    y = math.tan(eps / 2) ** 2
    eot = 4 * d(y * math.sin(2 * r(L)) - 2 * e * math.sin(r(M)) + 4 * e * y * math.sin(r(M)) * math.cos(2 * r(L))
                - 0.5 * y * y * math.sin(4 * r(L)) - 1.25 * e * e * math.sin(2 * r(M)))
    minutes = when.hour * 60 + when.minute + when.second / 60 + eot + 4 * lng
    ha = r(minutes / 4 - 180)
    p = r(lat)
    el = d(math.asin(math.sin(p) * math.sin(dec) + math.cos(p) * math.cos(dec) * math.cos(ha)))
    az = d(math.atan2(math.sin(ha), math.cos(ha) * math.sin(p) - math.tan(dec) * math.cos(p))) + 180
    if el > -1: el += 1.02 / math.tan(r(el + 10.3 / (el + 5.11))) / 60
    return az % 360, el


# elevation, light color, strength. Below the horizon this is sky glow and then moonlit blue, not direct sun.
LIGHT = [(-14, 0x33466F, .05), (-8, 0x6F7FB5, .1), (-4, 0xC98AA0, .18), (0, 0xF97F4A, .35), (3, 0xFF9D57, .55),
         (8, 0xFFC27D, .7), (16, 0xFFE2B8, .85), (30, 0xFFF1DC, .95), (45, 0xFFF7EC, 1)]


def light(el):
    if el <= LIGHT[0][0] or el >= LIGHT[-1][0]:
        _, c, s = LIGHT[0 if el <= LIGHT[0][0] else -1]
        return f"#{c:06x}", s
    for (e0, c0, s0), (e1, c1, s1) in zip(LIGHT, LIGHT[1:]):
        if el <= e1:
            f = (el - e0) / (e1 - e0)
            rgb = (round((c0 >> k & 255) + f * ((c1 >> k & 255) - (c0 >> k & 255))) for k in (16, 8, 0))
            return "#%02x%02x%02x" % tuple(rgb), round(s0 + f * (s1 - s0), 2)


def sun_for(photo, clock, place, lat=None, lng=None):
    lat, lng = (place["lat"], place["lng"]) if lat is None else (lat, lng)
    az, el = sun_position(utc_of(photo["exif"]["taken"], clock, place["timezone"]), lat, lng)
    a, e = math.radians(az), math.radians(el)
    color, strength = light(el)
    phase = "day" if el > 10 else "golden" if el > -0.8 else "dusk" if el > -12 else "night"
    return dict(azimuth=round(az, 1), elevation=round(el, 1),
                dir=[round(math.sin(a) * math.cos(e), 4), round(math.cos(a) * math.cos(e), 4), round(math.sin(e), 4)],
                color=color, strength=strength, phase=phase, photo=photo["id"])


# ---------- the data ----------

def load():
    raw = open(PORTFOLIO, encoding="utf-8").read()
    pf = json.loads(raw[raw.index("{"):].rstrip().rstrip(";"))
    return json.load(open(LOCATIONS, encoding="utf-8")), pf


def save(loc):
    out = json.dumps(loc, indent=1, ensure_ascii=False)
    out = re.sub(r"\[\s+([-\d.]+),\s+([-\d.]+),\s+([-\d.]+)\s+\]", r"[\1, \2, \3]", out)   # keep dir on one line
    tmp = LOCATIONS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: f.write(out + "\n")
    os.replace(tmp, LOCATIONS)


def spots_of(loc):
    return [(pid, p, s) for pid, p in loc["places"].items() for s in p["spots"]]


def photos_at(spot, place, pf):
    """The spot's photos, oldest first."""
    if spot["photos"] != "*":
        ids = set(spot["photos"])
    else:
        taken = {i for s in place["spots"] if s["album"] == spot["album"] and s["photos"] != "*" for i in s["photos"]}
        ids = {p["id"] for p in pf["photos"] if p["album"] == spot["album"]} - taken
    return sorted((p for p in pf["photos"] if p["id"] in ids), key=lambda p: p["exif"]["taken"])


def fill_sun(loc, pf):
    for place in loc["places"].values():
        for alb, a in place["albums"].items():
            shots = sorted((p for p in pf["photos"] if p["album"] == alb), key=lambda p: p["exif"]["taken"])
            cover = (pf["stories"].get(alb) or {}).get("cover")
            a["sun"] = sun_for(next((p for p in shots if p["id"] == cover), shots[len(shots) // 2]), a["clock"], place)
        for s in place["spots"]:
            shots = photos_at(s, place, pf)
            cover = (pf["stories"].get(s["album"]) or {}).get("cover")
            pick = next((p for p in shots if p["id"] == cover), shots[len(shots) // 2])
            s["sun"] = sun_for(pick, place["albums"][s["album"]]["clock"], place, s["lat"], s["lng"])


# ---------- drone files ----------

def original(name, files):
    """The original for a photo, also when it was exported under a slightly different name (matched by date, time and shot number)."""
    if name in files: return name
    key = re.search(r"(\d{8}_?\d{6}_\d{4})_", name)
    return next((f for f in files if key and key[1] in f), None)


def drone_data(path):
    """Position, height above takeoff, heading and tilt from a DJI photo. AbsoluteAltitude is not used: on some flights it is
    below the lake's surface."""
    with open(path, "rb") as f: head = f.read(600_000).decode("latin-1")
    d = dict(re.findall(r'drone-dji:(\w+)="([^"]*)"', head))
    if "GpsLatitude" not in d: return None
    lat, lng = float(d["GpsLatitude"]), float(d.get("GpsLongitude") or d["GpsLongtitude"])   # DJI's own misspelling on some models
    if not (lat or lng): return None
    return dict(pin="exact", lat=round(lat, 7), lng=round(lng, 7), height_m=float(d["RelativeAltitude"]), height_from="takeoff",
                heading=round(float(d["GimbalYawDegree"]) % 360, 1), heading_from="drone", pitch=float(d["GimbalPitchDegree"]))


def cmd_drone(args, loc, pf):
    files = sorted(os.listdir(args.folder))
    by_id = {p["id"]: p for p in pf["photos"]}
    album_place = {alb: p for p in loc["places"].values() for alb in p["albums"]}
    done = lost = 0
    for ph in pf["photos"]:
        if not re.search(r"dji", ph["file"], re.I) or ph["album"] not in album_place: continue
        name = original(ph["file"], files)
        data = drone_data(os.path.join(args.folder, name)) if name else None
        if not data:
            print("no position found for", ph["id"]); lost += 1; continue
        place = album_place[ph["album"]]
        spot = next((s for s in place["spots"] if s["photos"] == [ph["id"]]), None)
        if not spot:
            spot = dict(id=ph["id"] if len(ph["id"]) < 40 else ph["album"] + "-" + re.search(r"_(\d{4})_", ph["file"])[1],
                        album=ph["album"], name=ph["caption"], photos=[ph["id"]])
            place["spots"].append(spot)
        spot.update(data); done += 1
    order = {alb: i for i, alb in enumerate(a for p in loc["places"].values() for a in p["albums"])}
    for p in loc["places"].values():
        if any(s.get("heading_from") == "drone" for s in p["spots"]):
            p["spots"].sort(key=lambda s: (order[s["album"]], by_id[s["photos"][0]]["exif"]["taken"] if s["photos"] != "*" else ""))
    fill_sun(loc, pf); save(loc)
    print(f"{done} drone photos placed, {lost} without a position")
    return bool(lost)


# ---------- commands ----------

def cmd_link(args, loc, pf):
    p = parse_link(args.link)
    print(f"{p['lat']}, {p['lng']}  ({p['how']})" + (f"  facing {p['heading']}" if p["heading"] is not None else ""))


def cmd_add(args, loc, pf):
    places, spots = loc["places"], spots_of(loc)
    hit = next(((pl, s) for _, pl, s in spots if s["id"] == args.target), None)
    if hit: place, spot = hit if not args.photos else (hit[0], None)   # --photos splits those photos off into a new spot
    else:
        pid = args.target if args.target in places else next((k for k, p in places.items() if args.target in p["albums"]), None)
        if not pid: raise ValueError(f"no shoot, spot or place called {args.target}. Run: pins.py missing")
        place, spot = places[pid], None
    pin = parse_link(args.link)
    if place["area_only"]:   # never keep an exact wildlife position: one decimal is about 10 km
        if place["center_from"] != "guess" and meters(place["lat"], place["lng"], pin["lat"], pin["lng"]) > 50_000 and not args.force:
            raise ValueError("that is more than 50 km from this area. Add --force if it is right")
        place.update(lat=round(pin["lat"], 1), lng=round(pin["lng"], 1), center_from="map")
        fill_sun(loc, pf); save(loc)
        print(f"{place['name']}: general area set to {place['lat']}, {place['lng']}. The exact pin was not saved")
        return
    away = meters(place["lat"], place["lng"], pin["lat"], pin["lng"])
    if away > max(3 * place["radius_m"], 15_000) and not args.force:
        raise ValueError(f"that pin is {away / 1000:.0f} km from {place['name']} - check the shoot, or add --force")
    if not spot:
        albums = [hit[1]["album"]] if hit else [args.target] if args.target in place["albums"] else list(place["albums"])
        if args.photos:      # a new spot, taking these photos from whichever spot had them
            ids = [i.strip() for i in args.photos.split(",")]
            known = {p["id"]: p["album"] for p in pf["photos"]}
            if bad := [i for i in ids if known.get(i) not in albums]: raise ValueError(f"not photos of this shoot: {', '.join(bad)}")
            if len({known[i] for i in ids}) > 1: raise ValueError("those photos are from two shoots. Add one spot for each")
            for s in place["spots"]:
                if s["photos"] != "*": s["photos"] = [i for i in s["photos"] if i not in ids]
            place["spots"] = [s for s in place["spots"] if s["photos"]]
            n, used = 1, {s["id"] for _, _, s in spots}
            while f"{known[ids[0]]}-spot-{n}" in used: n += 1
            spot = dict(id=f"{known[ids[0]]}-spot-{n}", album=known[ids[0]], name=args.name or f"Spot {n}", photos=ids,
                        pin="needed", lat=None, lng=None, height_m=EYE_LEVEL, height_from="ground", heading=None, heading_from=None)
            place["spots"].append(spot)
        else:
            open_ = [s for s in place["spots"] if s["album"] in albums and s["pin"] == "needed"]
            if len(open_) != 1:
                names = "\n  ".join(f"{s['id']}  ({s['name']})" for s in place["spots"] if s["album"] in albums and s["pin"] != "none")
                raise ValueError(f"say which spot this pin is for:\n  {names}")
            spot = open_[0]
    heading = parse_facing(args.facing) if args.facing else pin["heading"]
    spot.update(pin="exact" if pin["exact"] else "estimate", lat=pin["lat"], lng=pin["lng"])
    if heading is not None: spot.update(heading=heading, heading_from="estimate" if args.estimated else "nathan")
    if args.height is not None: spot.update(height_m=args.height, height_from="ground")
    if args.name: spot["name"] = args.name
    fill_sun(loc, pf); save(loc)
    print(f"{spot['id']}: {pin['lat']}, {pin['lng']} ({pin['how']}), facing {spot['heading'] if spot['heading'] is not None else 'still needed'}")


def cmd_sun(args, loc, pf):
    fill_sun(loc, pf); save(loc); print("sun recomputed for", len(spots_of(loc)), "spots")


def cmd_missing(args, loc, pf):
    total = 0
    for first in (True, False):
        lines = []
        for place in loc["places"].values():
            if place["ask_first"] != first: continue
            if place["area_only"] and place["center_from"] == "guess":
                lines += [f"{pf['albums'][a]['title']} ({a})\n    the general area only, not the exact spot" for a in place["albums"]]
            for alb in place["albums"]:
                need = [(s, "pin and facing" if s["heading"] is None else "pin") if s["pin"] == "needed" else (s, "facing")
                        for s in place["spots"] if s["album"] == alb and s["pin"] != "none" and (s["pin"] == "needed" or s["heading"] is None)]
                if need:
                    lines.append("\n".join([f"{pf['albums'][alb]['title']} ({alb})"] + [f"    {what}: {s['name']}  [{s['id']}]" for s, what in need]))
        if lines: print("NEEDED NOW" if first else "NEEDED LATER", *lines, "", sep="\n")
        total += len(lines)
    used = {a for p in loc["places"].values() for a in p["albums"]}
    none = [f"{v['title']} ({a}): {'the town only' if a in PRIVATE else 'pin and facing'}" for a, v in pf["albums"].items() if a not in used and not a.startswith(NO_PLACE)]
    if none: print("NO PLACE YET", *none, "", sep="\n")
    total += len(none)
    print(f"{total} shoots still missing pins" if total else "Every shoot has its pins")


def problems(loc, pf):
    out, seen, ids = [], {}, set()
    photo = {p["id"]: p for p in pf["photos"]}
    used = [a for p in loc["places"].values() for a in p["albums"]]
    out += [f"{a}: 3D shoot with no place" for a, v in pf["albums"].items() if v["genre"] in GENRES_3D and a not in used]
    out += [f"{a}: no such shoot" for a in used if a not in pf["albums"]]
    out += [f"{a}: Kentucky Kernel stories get no place" for a in used if a.startswith(NO_PLACE)]
    out += [f"{a}: private, so it may only have a wide area" for p in loc["places"].values() if not p["area_only"] for a in p["albums"] if a in PRIVATE]
    out += [f"{a}: in two places" for a in {a for a in used if used.count(a) > 1}]
    for pid, place, s in spots_of(loc):
        if s["id"] in ids: out.append(f"{s['id']}: spot id used twice")
        ids.add(s["id"])
        if s["album"] not in place["albums"]: out.append(f"{s['id']}: shoot {s['album']} is not in {pid}")
        for i in [] if s["photos"] == "*" else s["photos"]:
            if photo.get(i, {}).get("album") != s["album"]: out.append(f"{s['id']}: {i} is not a photo of {s['album']}")
            if i in seen: out.append(f"{i}: in both {seen[i]} and {s['id']}")
            seen[i] = s["id"]
        if not photos_at(s, place, pf): out.append(f"{s['id']}: no photos")
        if (s["lat"] is not None) != (s["pin"] in ("exact", "estimate")): out.append(f"{s['id']}: pin says {s['pin']} but lat is {s['lat']}")
        if (s["heading"] is None) != (s["heading_from"] is None): out.append(f"{s['id']}: heading and heading_from disagree")
        if place["area_only"] and (s["lat"] is not None or s["pin"] != "none"): out.append(f"{s['id']}: wildlife and private shoots must not have an exact spot")
    for pid, p in loc["places"].items():
        # Wildlife stays within about 10 km. A town or public place Nathan named may be given to about 1 km.
        digits = 1 if any(pf["albums"].get(a, {}).get("genre") == "wildlife" for a in p["albums"]) else 2
        if p["area_only"] and (round(p["lat"], digits), round(p["lng"], digits)) != (p["lat"], p["lng"]): out.append(f"{pid}: the area is too exact")
        if p.get("wide", False) is not p["area_only"]: out.append(f"{pid}: wide and area_only disagree")
        if p["area_only"] and not p.get("label"): out.append(f"{pid}: a wide area needs a label, the words the site may show")
        if re.search(r"\b(school|high|street|road)\b", p.get("label", ""), re.I): out.append(f"{pid}: the label is too exact")
        trail = p.get("trail")
        if trail is not None:
            if p["area_only"]: out.append(f"{pid}: a wide area must not have a trail")
            if not (isinstance(trail, list) and len(trail) > 1 and all(isinstance(t, list) and len(t) == 3 and all(type(n) in (int, float) for n in t) for t in trail)):
                out.append(f"{pid}: trail must be two or more [lat, lng, height_m] points")
            elif any(meters(p["lat"], p["lng"], t[0], t[1]) > 50_000 for t in trail): out.append(f"{pid}: trail is more than 50 km away")
        for a in p["albums"]:
            covered = {x["id"] for s in p["spots"] if s["album"] == a for x in photos_at(s, p, pf)}
            story = pf["stories"].get(a) or {}
            out += [f"{a}: story photo {i} has no spot" for i in [story.get("cover"), *story.get("photos", [])] if i and i not in covered]
    if not out:
        fresh = json.loads(json.dumps(loc)); fill_sun(fresh, pf)
        if fresh != loc: out.append("sun values are out of date. Run: pins.py sun")
    return out


def cmd_check(args, loc, pf):
    bad = problems(loc, pf)
    print(*bad, sep="\n") if bad else print(f"ok: {len(loc['places'])} places, {sum(len(p['albums']) for p in loc['places'].values())} shoots, {len(spots_of(loc))} spots")
    return bool(bad)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("missing", cmd_missing), ("sun", cmd_sun), ("check", cmd_check)): sub.add_parser(name).set_defaults(fn=fn)
    p = sub.add_parser("link"); p.add_argument("link"); p.set_defaults(fn=cmd_link)
    p = sub.add_parser("drone"); p.add_argument("--folder", default=ORIGINALS); p.set_defaults(fn=cmd_drone)
    p = sub.add_parser("add"); p.set_defaults(fn=cmd_add)
    p.add_argument("target", help="a shoot, spot or place id"); p.add_argument("link")
    p.add_argument("--facing"); p.add_argument("--estimated", action="store_true", help="the facing was worked out from the photos, not given by Nathan")
    p.add_argument("--height", type=float, help="meters above the ground"); p.add_argument("--name")
    p.add_argument("--photos", help="photo ids, to split them into a new spot"); p.add_argument("--force", action="store_true")
    args = ap.parse_args()
    try:
        return args.fn(args, *((None, None) if args.cmd == "link" else load()))
    except ValueError as e:
        print("Error:", e, file=sys.stderr); return 1


if __name__ == "__main__":
    sys.exit(main())
