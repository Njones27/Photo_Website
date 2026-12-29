"""Bakes the relief map on the home page into site/loc/atlas/.

    python3 scripts/bake/atlas.py            # with the Python from README.md; about 150 MB of downloads, deleted at the end (--keep leaves them)

The map is centered on the Cave Run block, so that block sits in it at its true size and place, and everything else lies
where you would see it from high above Kentucky. Three pictures, each finer and smaller than the one before, cover the way out; the widest has a finer copy for computers.
"""
import json, math, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../.."); CACHE = os.path.join(HERE, "cache/atlas"); OUT = os.path.join(ROOT, "site/loc/atlas")
R = 6371.0  # km
LAT0, LNG0 = json.load(open(os.path.join(HERE, "stories.json")))["cr24"]["center"]
# west, south, east, north in km from the center; pixels a km; what the heights come from
LAYERS = [dict(name="wide", box=(-3900, -2500, 2000, 2200), px=.40, src="60s", z=.014, soft=.9),
          dict(name="wide-hd", box=(-3900, -2500, 2000, 2200), px=.80, src="60s", z=.018, soft=1.0),  # the same, for computers
          dict(name="east", box=(-620, -620, 620, 620), px=1.45, src="15s", z=.026, soft=.9),
          dict(name="near", box=(-90, -90, 90, 90), px=5.6, src="3dep", z=.030, soft=1.6)]
ERDDAP = "https://oceanwatch.pifsc.noaa.gov/erddap/griddap/ETOPO_2022_v1_%s.nc?z%%5B(%s):1:(%s)%%5D%%5B(%s):1:(%s)%%5D"
DEP = "/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/%s/USGS_1_%s.tif"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/%s.geojson"
CREDIT = [dict(text="Relief near Cave Run: U.S. Geological Survey, 3D Elevation Program", url="https://www.usgs.gov/3d-elevation-program", license="Public domain"),
          dict(text="Relief: NOAA National Centers for Environmental Information, ETOPO 2022", url="https://www.ncei.noaa.gov/products/etopo-global-relief-model", license="Public domain"),
          dict(text="Coasts and state lines: Natural Earth", url="https://www.naturalearthdata.com/", license="Public domain")]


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


def etopo(res, s, n, w, e):
    """Heights in metres, north row first, and the grid's edges. The file is NetCDF 3."""
    from scipy.io import netcdf_file
    with netcdf_file(curl(ERDDAP % (res, s, n, w % 360, e % 360), f"etopo_{res}.nc"), mmap=False) as f:
        lat, lng, z = f.variables["latitude"][:].copy(), f.variables["longitude"][:].copy() - 360, np.array(f.variables["z"][:], "f4")
    return lat, lng, z


def dep(lat_s, lat_n, lng_w, lng_e, step=1 / 1800):
    """3DEP heights on a plain grid of degrees, read from the small copies inside the one-degree files."""
    import rasterio
    from rasterio.enums import Resampling
    f = os.path.join(CACHE, "dep.npy"); la, lo = np.arange(math.floor(lat_s), math.ceil(lat_n), step) + step / 2, np.arange(math.floor(lng_w), math.ceil(lng_e), step) + step / 2
    if not os.path.exists(f):
        n = round(1 / step); A = np.zeros((len(la), len(lo)), "f4")
        def job(ij):
            top, left = math.floor(lat_s) + ij[1] + 1, math.floor(lng_w) + ij[0]
            with rasterio.open(DEP % ((f"n{top:02d}w{-left:03d}",) * 2)) as d:
                return *ij, d.read(1, window=rasterio.windows.from_bounds(left, top - 1, left + 1, top, d.transform), out_shape=(n, n), resampling=Resampling.average)
        with ThreadPoolExecutor(6) as ex:
            for i, j, a in ex.map(job, [(i, j) for i in range(len(lo) // n) for j in range(len(la) // n)]): A[j * n:(j + 1) * n, i * n:(i + 1) * n] = np.where((a > -100) & (a < 6000), a, 0)[::-1]
        np.save(f, A)
    return la, lo, np.load(f)


def shapes(name):
    for f in json.load(open(curl(NE % name, name + ".json")))["features"]:
        g = f["geometry"]
        if g: yield f["properties"], {"Polygon": lambda c: c, "MultiPolygon": lambda c: [r for p in c for r in p], "LineString": lambda c: [c], "MultiLineString": lambda c: c}[g["type"]](g["coordinates"])


def draw(layer, w, h, names, line=None, keep=lambda p: True):
    """Shapes on the layer's map, drawn at twice the size and shrunk. Rings inside rings cut holes."""
    x0, _, _, y1 = layer["box"]; k = layer["px"] * 2; im = Image.new("L", (w * 2, h * 2)); d = ImageDraw.Draw(im); a = np.zeros((h * 2, w * 2), bool)
    for name in names:
        for props, rings in shapes(name):
            if not keep(props): continue
            for r in rings:
                c = np.array([p[:2] for p in r]); x, y = to_map(c[:, 1], c[:, 0]); pts = list(zip((x - x0) * k, (y1 - y) * k))
                far = np.hypot(c[:, 1] - LAT0, (c[:, 0] - LNG0 + 180) % 360 - 180)
                if far.min() > 75 and len(c) < 40000 or len(pts) < 2: continue
                if line: d.line(pts, fill=255, width=line, joint="curve")
                else: # only the part of the picture the ring touches; specks smaller than a pixel are left out
                    l, t, r1, b1 = max(0, math.floor(min(p[0] for p in pts))), max(0, math.floor(min(p[1] for p in pts))), min(w * 2, math.ceil(max(p[0] for p in pts)) + 1), min(h * 2, math.ceil(max(p[1] for p in pts)) + 1)
                    if r1 - l < 3 or b1 - t < 3: continue
                    one = Image.new("1", (r1 - l, b1 - t)); ImageDraw.Draw(one).polygon([(x - l, y - t) for x, y in pts], fill=1); a[t:b1, l:r1] ^= np.array(one)
    return np.asarray((im if line else Image.fromarray((a * 255).astype("u1"))).resize((w, h), Image.LANCZOS), "f4") / 255


def bake(only=None):
    os.makedirs(CACHE, exist_ok=True); os.makedirs(OUT, exist_ok=True); meta = dict(version=1, center=[LAT0, LNG0], layers=[], credit=CREDIT)
    for L in LAYERS:
        if L["name"] == "wide-hd": meta["layers"][-1]["hd"] = "wide-hd.webp"
        else: meta["layers"].append(dict(file=L["name"] + ".webp", box=L["box"]))
        if L["name"] == "wide": meta["height"] = dict(file="height.png", w=295, h=235)
        if only and L["name"] not in only: continue
        x0, y0, x1, y1 = L["box"]; w, h = round((x1 - x0) * L["px"]), round((y1 - y0) * L["px"]); X, Y = np.meshgrid(x0 + (np.arange(w) + .5) / L["px"], y1 - (np.arange(h) + .5) / L["px"]); lat, lng = from_map(X, Y)
        pad = .1; la, lo, z = (dep if L["src"] == "3dep" else lambda *b: etopo(L["src"], *b))(max(lat.min() - pad, 5), min(lat.max() + pad, 72), max(lng.min() - pad, -175), min(lng.max() + pad, -35))
        z = map_coordinates(z, [(lat - la[0]) / (la[1] - la[0]), (lng - lo[0]) / (lo[1] - lo[0])], order=1, mode="nearest")
        thick = 4 if L["name"] == "wide-hd" else 2; scale = "10m"; land = draw(L, w, h, [f"ne_{scale}_land"]); lakes = draw(L, w, h, [f"ne_{scale}_lakes"], keep=lambda p: p.get("scalerank", 9) <= (3 if L["name"].startswith("wide") else 9))
        wet = 1 - np.clip(land - lakes, 0, 1); lines = draw(L, w, h, [f"ne_{scale}_admin_1_states_provinces_lines"], line=thick, keep=lambda p: p.get("adm0_a3", p.get("ADM0_A3")) == "USA") * (1 - wet)
        lines = np.maximum(lines, draw(L, w, h, [f"ne_{scale}_admin_0_boundary_lines_land"], line=thick) * (1 - wet))
        # light from the north-west, steep slopes compressed so that the Rockies do not drown the Appalachians
        zs = gaussian_filter(np.maximum(z, 0) * (1 - wet), L["soft"]); gy, gx = np.gradient(zs); gx, gy = gx * L["px"] * L["z"], -gy * L["px"] * L["z"]; g = np.hypot(gx, gy); c = np.arcsinh(g * 1.6) / 1.6 / np.maximum(g, 1e-6); gx, gy = gx * c, gy * c
        shade = np.clip((-gx * -.62 - gy * .52 + .58) / np.sqrt(1 + gx * gx + gy * gy), 0, 1.5) / .58
        high = np.clip(zs / 2600, 0, 1) ** .7
        # stored at twice the brightness the page shows it, which keeps the dark steps apart
        rgb = np.array([.045, .052, .064]) + np.clip(shade - .30, 0, 2)[..., None] ** 1.9 * np.array([.150, .150, .154]) * (1 + high[..., None] * np.array([.62, .52, .40]))
        rgb += lines[..., None] * np.array([.060, .064, .070])
        shelf = np.clip(gaussian_filter(1 - wet, 14 * L["px"] ** .5), 0, 1)[..., None]
        sea = np.array([.012, .019, .030]) + shelf * np.array([.012, .024, .036]); rgb = 2 * (rgb * (1 - wet[..., None]) + sea * wet[..., None])
        Image.fromarray((np.clip(rgb, 0, 1) * 255 + np.random.default_rng(1).random(rgb.shape) * .9).astype("u1")).save(os.path.join(OUT, L["name"] + ".webp"), quality=66, method=6)
        if L["name"] == "wide": # ground shape, square root of metres so that low hills keep their steps
            n = (meta["height"]["w"], meta["height"]["h"]); hz = np.asarray(Image.fromarray(gaussian_filter(zs, 4)).resize(n, Image.BOX)); Image.fromarray(np.clip(np.sqrt(np.maximum(hz, 0)) * 4, 0, 255).astype("u1")).save(os.path.join(OUT, "height.png"), optimize=True)
        print(L["name"], w, h, os.path.getsize(os.path.join(OUT, L["name"] + ".webp")) // 1000, "kB", flush=True)
    old = os.path.join(OUT, "atlas.json") # the still maps' cameras, which home.mjs writes, stay
    if os.path.exists(old) and "still" in (was := json.load(open(old))): meta["still"] = was["still"]
    json.dump(meta, open(os.path.join(OUT, "atlas.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    bake([a for a in sys.argv[1:] if a[0] != "-"]) # names of pictures bake only those
    if "--keep" not in sys.argv: shutil.rmtree(CACHE)
