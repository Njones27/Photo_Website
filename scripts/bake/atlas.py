"""Bakes what the home page's map is drawn from into site/loc/atlas/.

    python3 scripts/bake/atlas.py            # needs numpy, Pillow and SciPy; about 200 MB of downloads, deleted at the end (--keep leaves them)

The map is a topographic vector drawing: flat tints, contour lines, coasts, rivers and borders. The lines are not in these files. shared/scene/atlas.js draws them, so that
they stay equally thin at every height of the camera. Here are only the numbers it needs, in three layers, each finer and smaller than the one before:

    <layer>-height.webp   metres above the sea (below it, the depth), 16 bits over red and green: (red * 256 + green) / 65535 * 20000 - 12000
    <layer>-lines.webp    km to the nearest coast (red, 128 on it, more on land), border (green) and river (blue), cut off at `reach` km

The map is centered on the Cave Run block, so that block sits in it at its true size and place, and everything else lies where you would see it from high above Kentucky.
"""
import json, math, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../.."); CACHE = os.path.join(HERE, "cache/atlas"); OUT = os.path.join(ROOT, "site/loc/atlas")
R = 6371.0  # km
LAT0, LNG0 = json.load(open(os.path.join(HERE, "stories.json")))["cr24"]["center"]
# box: west, south, east, north in km from the center. high, lines: pixels a km of the two pictures. zoom: of the elevation tiles. soft: km the ground is smoothed over, which keeps the contour lines calm
LAYERS = [dict(name="wide", box=(-4400, -3300, 2900, 3300), high=.25, lines=.8, zoom=7, soft=7.5, reach=10, rivers=6, step=16),
          dict(name="east", box=(-620, -620, 620, 620), high=.9, lines=2, zoom=8, soft=2, reach=5, rivers=7, step=8),
          dict(name="near", box=(-90, -90, 90, 90), high=5, lines=6, zoom=10, soft=.4, reach=2, rivers=9, step=4)]
TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/%s.geojson"
CREDIT = [dict(text="Elevation: Terrain Tiles, from USGS 3DEP and SRTM, NOAA ETOPO1 and others", url="https://github.com/tilezen/joerd/blob/master/docs/attribution.md", license="Free to use with credit"),
          dict(text="Coasts, rivers and borders: Natural Earth", url="https://www.naturalearthdata.com/", license="Public domain")]


def curl(url, name):
    out = os.path.join(CACHE, name)
    if not os.path.exists(out):
        subprocess.run(["curl", "-fsSL", "--retry", "4", "--retry-all-errors", "--max-time", "600", "-o", out + ".part", url], check=True); os.replace(out + ".part", out)
    return out


def to_map(lat, lng):
    """Degrees to km east and north on a Lambert azimuthal equal-area map around the center."""
    p, l, p0 = np.radians(lat), np.radians(np.asarray(lng) - LNG0), math.radians(LAT0)
    k = np.sqrt(2 / (1 + math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l)))
    return R * k * np.cos(p) * np.sin(l), R * k * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l))


def from_map(x, y):
    rho = np.maximum(np.hypot(x, y), 1e-9); c = 2 * np.arcsin(rho / 2 / R); p0 = math.radians(LAT0)
    return (np.degrees(np.arcsin(np.cos(c) * math.sin(p0) + y * np.sin(c) * math.cos(p0) / rho)),
            LNG0 + np.degrees(np.arctan2(x * np.sin(c), rho * math.cos(p0) * np.cos(c) - y * math.sin(p0) * np.sin(c))))


def pixels(box, px):
    """East and north of the middle of every pixel."""
    x0, y0, x1, y1 = box; w, h = round((x1 - x0) * px), round((y1 - y0) * px)
    return np.meshgrid(x0 + (np.arange(w) + .5) / px, y1 - (np.arange(h) + .5) / px)


def ground(X, Y, zoom):
    """Metres above the sea."""
    lat, lng = from_map(X, Y); n = 2 ** zoom; u = (lng + 180) / 360 * n; v = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    i0, i1, j0, j1 = int(u.min()), int(u.max()), int(v.min()), int(v.max()); a = np.zeros(((j1 - j0 + 1) * 256, (i1 - i0 + 1) * 256), "f4")
    def one(ij):
        t = np.asarray(Image.open(curl(TILES % (zoom, *ij), "%d_%d_%d.png" % (zoom, *ij))).convert("RGB")).astype("f4"); return ij, t[..., 0] * 256 + t[..., 1] + t[..., 2] / 256 - 32768
    with ThreadPoolExecutor(16) as ex:
        for (i, j), t in ex.map(one, [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]): a[(j - j0) * 256:(j - j0 + 1) * 256, (i - i0) * 256:(i - i0 + 1) * 256] = t
    return map_coordinates(a, [(v - j0) * 256 - .5, (u - i0) * 256 - .5], order=1, mode="nearest").astype("f4")


def shapes(name):
    for f in json.load(open(curl(NE % name, name + ".json")))["features"]:
        g = f["geometry"]
        if g: yield {k.lower(): v for k, v in f["properties"].items()}, {"Polygon": lambda c: [c], "MultiPolygon": lambda c: c, "LineString": lambda c: [[c]], "MultiLineString": lambda c: [[l] for l in c]}[g["type"]](g["coordinates"])


def draw(im, box, px, name, keep=lambda p: True, line=False, fill=255):
    d = ImageDraw.Draw(im); x0, _, _, y1 = box
    for props, parts in shapes(name):
        if not keep(props): continue
        for rings in parts:
            for n, ring in enumerate(rings):
                c = np.array([p[:2] for p in ring if -178 < p[0] < -20 and p[1] > -20]) # the far side of the Earth has no place on this map
                if len(c) < (2 if line else 3): continue
                x, y = to_map(c[:, 1], c[:, 0]); pts = list(zip((x - x0) * px, (y1 - y) * px)); d.line(pts, fill=fill, width=1) if line else d.polygon(pts, fill=fill if n == 0 else 255 - fill)
    return im


def land(box, px, lakes=None):
    X, _ = pixels(box, px); im = draw(Image.new("L", (X.shape[1] * 2, X.shape[0] * 2)), box, px * 2, "ne_10m_land")
    if lakes is not None: draw(im, box, px * 2, "ne_10m_lakes", lambda p: p["scalerank"] <= lakes, fill=0)
    return np.asarray(im.resize((X.shape[1], X.shape[0]), Image.BOX)) > 127


def save(a, name):
    f = os.path.join(OUT, name); Image.fromarray(a).save(f, lossless=True, quality=100, method=6, exact=True) if f.endswith("webp") else Image.fromarray(a).save(f, optimize=True); print(name, a.shape[1], a.shape[0], os.path.getsize(f) // 1000, "kB", flush=True)


def bake(only=None):
    os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True); meta = dict(version=2, center=[LAT0, LNG0], layers=[], credit=CREDIT)
    for L in LAYERS:
        n, box, px = L["name"], L["box"], L["lines"]; meta["layers"].append(dict(height=n + "-height.webp", lines=n + "-lines.webp", box=box, reach=L["reach"], **(dict(small="wide-lines-small.webp") if n == "wide" else {})))
        if n == "wide": meta["height"] = dict(file="height.png", w=487, h=440)
        if only and n not in only: continue
        # heights, worked out finer than they are kept. Land and sea are smoothed apart, so that a deep sea does not pull the coast down
        fine = max(L["high"], min(2 / L["soft"], L["high"] * 4)); X, Y = pixels(box, fine); z = ground(X, Y, L["zoom"]); dry = land(box, fine); s = L["soft"] * fine
        up, down = gaussian_filter(np.where(dry, np.maximum(z, 2), 0), s), gaussian_filter(np.where(dry, 0, np.minimum(z, 0)), s)
        X, Y = pixels(box, L["high"]); at = [(box[3] - Y) * fine - .5, (X - box[0]) * fine - .5]; v = np.round((map_coordinates(up + down, at, order=1, mode="nearest") + 12000) / 20000 * 65535 / L["step"]).clip(0, 65535 // L["step"]).astype("u2") * L["step"] # in steps of 1 to 5 m, which halves the file
        save(np.dstack([v >> 8, v & 255, v * 0]).astype("u1"), n + "-height.webp")
        if n == "wide": # the ground's shape, for the map's surface and for the lights that stand on it: the square root of metres, so that low hills keep their steps
            W, H = meta["height"]["w"], meta["height"]["h"]; hz = np.asarray(Image.fromarray(np.where(dry, gaussian_filter(np.where(dry, np.maximum(z, 2), 0), 5 * fine), 0)).resize((W, H), Image.BOX)); save(np.clip(np.sqrt(hz) * 4, 0, 255).astype("u1"), "height.png")
        # distances
        dry = land(box, px, 5 if n == "wide" else 9); r = L["reach"]; k = 1 if n == "wide" else 3; new = lambda: Image.new("L", (dry.shape[1] * k, dry.shape[0] * k)) # drawn k times as fine, so that slanted lines have no steps
        away = lambda im: np.minimum(distance_transform_edt(np.asarray(im) == 0)[k // 2::k, k // 2::k] / k / px / r, 1) * 255
        coast = np.where(dry, distance_transform_edt(dry) - .5, .5 - distance_transform_edt(~dry)) / px / r
        borders = draw(draw(new(), box, px * k, "ne_10m_admin_1_states_provinces_lines", lambda p: p["adm0_a3"] in ("USA", "CAN"), line=True), box, px * k, "ne_10m_admin_0_boundary_lines_land", line=True)
        rivers = draw(new(), box, px * k, "ne_10m_rivers_lake_centerlines", lambda p: p["scalerank"] <= L["rivers"], line=True)
        save(np.dstack([np.clip(128 + coast * 127, 1, 255), away(borders), away(rivers)]).round().astype("u1"), n + "-lines.webp")
        if n == "wide": im = Image.open(os.path.join(OUT, "wide-lines.webp")).convert("RGB"); save(np.asarray(im.resize((im.width // 2, im.height // 2), Image.BOX)), "wide-lines-small.webp") # for phones, which have less memory
    old = os.path.join(OUT, "atlas.json") # the still maps' cameras, which home.mjs writes, stay
    if os.path.exists(old) and "still" in (was := json.load(open(old))): meta["still"] = was["still"]
    json.dump(meta, open(os.path.join(OUT, "atlas.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    bake([a for a in sys.argv[1:] if a[0] != "-"]) # names of layers bake only those
    if "--keep" not in sys.argv: shutil.rmtree(CACHE)
