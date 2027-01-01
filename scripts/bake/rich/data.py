"""Where things are, in metres from the middle of the place (x east, y north): map features and the height of the ground.
Which place is asked for by PLACE=<album id>. Its settings are places/<id>.json, and it starts from base/<id>.json, the place as format 2 baked it."""
import json, math, os, shutil
import numpy as np, pyarrow.parquet as pq, shapely
from shapely import transform

PLACE = os.environ.get("PLACE") or exit("say which place: PLACE=<album id> python3 ..."); HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "..", "..", "site"); ROOM = os.environ.get("RICH_WORK", "/tmp/rich"); WORK = f"{ROOM}/{PLACE}"; os.makedirs(WORK, exist_ok=True)
read = lambda *p: json.load(open(os.path.join(*p))) if os.path.exists(os.path.join(*p)) else {}
CFG = read(HERE, "places", PLACE + ".json"); BASE = os.path.join(HERE, "base", PLACE + ".json")
if not os.path.exists(BASE):                                            # the first time: keep the present place, everything starts from it
    now = os.path.join(SITE, "loc", PLACE, "place.json"); assert not read(now).get("rich"), "the present place is already rich"; shutil.copyfile(now, BASE)
P = read(BASE); S = SITE + P["files"]; HALF = P["size_m"] / 2


def center():
    """The middle of the place. It is written down for public places only. For the others where.py finds it and leaves it in WORK, outside of git."""
    c = CFG.get("center") or read(HERE, "..", "stories.json").get(PLACE, {}).get("center") or read(WORK, "center.json") or exit(f"the middle of {PLACE} is not known: PLACE={PLACE} python3 where.py <lat> <lng of the town>"); return c


def scale(lat): r = math.radians(lat); return CFG.get("mx") or 111320 * math.cos(r), 111132.92 - 559.82 * math.cos(2 * r) + CFG.get("my4", 0) * math.cos(4 * r)      # as in ../geo.py, so that map and aerial photo lie on each other


def frame():
    """West, south, east and north of the map data. Places around the same middle share it."""
    if "map" in CFG: return CFG["map"]
    (lat, lng), (mx, my) = center(), scale(center()[0]); h = HALF * 1.06; return [round(v, 4) for v in (lng - h / mx, lat - h / my, lng + h / mx, lat + h / my)]


def maps(kind): return os.path.join(ROOM, "map", "_".join(map(str, frame())), f"ov_{kind}.parquet")


def load(kind):
    """Everything Overture Maps has of one kind (building, segment, infrastructure, land_use, land, water): dicts with the shape in `g`."""
    (lat, lng), (mx, my) = center(), scale(center()[0]); out = pq.read_table(maps(kind)).to_pylist()
    for a in out: a["g"] = transform(shapely.from_wkb(a["geometry"]), lambda c: np.column_stack([(c[:, 0] - lng) * mx, (c[:, 1] - lat) * my]))
    return out


name = lambda a: ((a.get("names") or {}).get("primary") or "")
b = open(S + "place.bin", "rb").read(); gw, gh = P["grid"]; xs = np.frombuffer(b, "<f4", gw); ys = np.frombuffer(b, "<f4", gh, gw * 4); o = (gw + gh) * 4; n = gw * gh
lo = np.frombuffer(b, "u1", n, o).astype(int); hi = np.frombuffer(b, "u1", n, o + n).astype(int); z = lo | hi << 8; d = ((z >> 1) ^ -(z & 1)).reshape(gh, gw); d[:, 0] = np.cumsum(d[:, 0]); H = np.cumsum(d, 1) / 8 + 100
X_, Y_ = np.meshgrid(xs, ys)
for x0, y0, x1, y1, how, h in CFG.get("ground", []):                    # where the survey is wrong, such as a drained pool: "at" that height, or at least ("min") or at most ("max") that high
    q = (X_ > x0) & (X_ < x1) & (Y_ > y0) & (Y_ < y1); H[q] = h if how == "at" else np.maximum(H[q], h) if how == "min" else np.minimum(H[q], h)
if CFG.get("shore"):                                                   # [x1, y1, x2, y2]: where the survey and the drawn water disagree, the bank is brought to the water's edge
    from PIL import Image
    x0, y0, x1, y1 = CFG["shore"]; M_ = np.asarray(Image.open(S + "water.png").convert("L"), float); inside = lambda x, y: (M_[np.clip(((.5 - y / P["size_m"]) * M_.shape[0]).astype(int), 0, M_.shape[0] - 1), np.clip(((x / P["size_m"] + .5) * M_.shape[1]).astype(int), 0, M_.shape[1] - 1)] - 128) / 2.2      # metres into the water
    q = (X_ > x0) & (X_ < x1) & (Y_ > y0) & (Y_ < y1); s_ = inside(X_, Y_); H = np.where(q & (s_ < 0), np.maximum(H, P["base_m"] + .15 - np.maximum(s_, -60) * .045), np.where(q & (s_ > 2), np.minimum(H, P["base_m"] - .10 - s_ * .06), H))
for x0, y0, x1, y1, rise, top in CFG.get("bank", []):                   # a box where the survey is too coarse for the bank: from the edge of the water on the map the ground climbs `rise` metres per metre up to `top` above the water, and falls as fast below it
    river = shapely.union_all([a["g"].buffer(0) for a in load("water") if a["g"].area > 4000 and a["g"].intersects(shapely.box(x0, y0, x1, y1))]).intersection(shapely.box(x0 - 400, y0 - 400, x1 + 400, y1 + 400)); near_ = [(j, i) for j in np.flatnonzero((ys > y0) & (ys < y1)) for i in np.flatnonzero((xs > x0) & (xs < x1))]
    for j, i in near_:
        p = shapely.Point(xs[i], ys[j]); s_ = river.distance(p) or -river.boundary.distance(p)      # metres away from the water, on land
        if s_ > 0: H[j, i] = max(H[j, i], P["base_m"] + min(s_ * rise, top))
        elif s_ > -30: H[j, i] = P["base_m"] + s_ * rise
H = np.round(H * 8) / 8


def heights():
    """The start of place.bin again, with the corrected ground."""
    v = np.round((H - 100) * 8).astype(int); d = np.diff(v, axis=1, prepend=0); d[:, 0] = np.diff(v[:, 0], prepend=0); d = d.ravel(); zz = np.where(d < 0, -2 * d - 1, 2 * d); return b[:o] + (zz & 255).astype("u1").tobytes() + (zz >> 8).astype("u1").tobytes()


def dem(x, y):
    """Height of the ground as it is drawn: two triangles to a cell, parted from its south east to its north west corner."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, gw - 2); j = np.clip(np.searchsorted(ys, y, "right") - 1, 0, gh - 2); u = (x - xs[i]) / (xs[i + 1] - xs[i]); v = (y - ys[j]) / (ys[j + 1] - ys[j]); h = lambda dj, di: H[j + dj, i + di]
    return np.where(u + v <= 1, h(0, 0) + (h(0, 1) - h(0, 0)) * u + (h(1, 0) - h(0, 0)) * v, h(1, 1) + (h(1, 0) - h(1, 1)) * (1 - u) + (h(0, 1) - h(1, 1)) * (1 - v))


def blocks():
    """The plain buildings of the place: their raw records and outlines."""
    B = open(S + "buildings.bin", "rb").read() if P.get("buildings") else b""; o = 0; out = []
    while o < len(B): l = 16 + B[o] * 4; out.append((B[o:o + l], np.frombuffer(B[o + 16:o + l], "<i2").reshape(-1, 2) / 4)); o += l
    return out
