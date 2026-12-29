"""Downloads for one block of land: heights, imagery, tree cover, buildings and water. Everything is cached, so a second bake is offline."""
import json, math, os, subprocess, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import ndimage
from PIL import Image

ELEVATION = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
IMAGERY = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/%d/%d/%d"
NAIP = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer"
CANOPY = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif"
OVERTURE = "2026-12-16.0"
R = 6378137

CREDITS = dict(
    heights=dict(text="Elevation: U.S. Geological Survey, 3D Elevation Program", url="https://www.usgs.gov/3d-elevation-program", license="Public domain"),
    imagery=dict(text="Imagery: USDA, USGS The National Map: Orthoimagery", url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer", license="Public domain"),
    naip=dict(text="Aerial photos: Map services and data available from U.S. Geological Survey, National Geospatial Program", url="https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer", license="Public domain"),
    canopy=dict(text="Tree cover: Meta and World Resources Institute, source imagery © 2016 Maxar", url="https://registry.opendata.aws/dataforgood-fb-forests/", license="CC BY 4.0"),
    osm=dict(text="Buildings and water: © OpenStreetMap contributors, Overture Maps Foundation", url="https://www.openstreetmap.org/copyright", license="ODbL 1.0"))


def curl(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 200: return True
    ok = subprocess.run(["curl", "-fsS", "--retry", "4", "--retry-all-errors", "--max-time", "90", "-o", out + ".part", url], capture_output=True).returncode == 0
    if ok: os.replace(out + ".part", out)
    return ok


class Area:
    """A square of land. Positions are metres east (x) and north (y) of its center."""

    def __init__(self, lat, lng, cache):
        self.lat, self.lng, self.cache = lat, lng, cache
        self.mx, self.my = 111320 * math.cos(math.radians(lat)), 111132.92 - 559.82 * math.cos(math.radians(2 * lat))
        os.makedirs(os.path.join(cache, "tiles"), exist_ok=True)

    def path(self, name): return os.path.join(self.cache, name)
    def xy(self, lat, lng): return (np.asarray(lng) - self.lng) * self.mx, (np.asarray(lat) - self.lat) * self.my
    def bbox(self, half): return self.lng - half / self.mx, self.lat - half / self.my, self.lng + half / self.mx, self.lat + half / self.my

    def heights(self, size, step):
        """Bare-ground heights, north row first, one value every `step` metres. Fetched in 9 pieces because the server drops large requests."""
        n = round(size / step); assert n % 3 == 0, "size / step must divide by 3"
        out = self.path(f"dem_{size}_{step}.npy")
        if os.path.exists(out): return np.load(out)
        m = n // 3; over = max(1, round(step / 10)); part = size / 3; X = lambda l: R * math.radians(l); Y = lambda l: R * math.asinh(math.tan(math.radians(l)))
        def job(ij):
            i, j = ij; w, s, e, nn = (self.lng + (-size / 2 + i * part) / self.mx, self.lat + (-size / 2 + j * part) / self.my,
                                      self.lng + (-size / 2 + (i + 1) * part) / self.mx, self.lat + (-size / 2 + (j + 1) * part) / self.my)
            f = self.path(f"dem_{size}_{step}_{i}{j}.tif"); last = None
            for _ in range(5):
                q = dict(bbox=f"{X(w)},{Y(s)},{X(e)},{Y(nn)}", bboxSR=3857, imageSR=3857, size=f"{m * over},{m * over}", format="tiff", pixelType="F32",
                         interpolation="RSP_BilinearInterpolation", adjustAspectRatio="false", f="image")
                if curl(ELEVATION + "?" + urllib.parse.urlencode(q), f):
                    try: a = np.array(Image.open(f)).astype("f4")
                    except OSError:              # the server cuts a piece that is all open sea a little short: a few KB instead of several MB
                        if os.path.getsize(f) < (m * over) ** 2 * 4 / 100: return i, j, np.zeros((m, m), "f4")
                        os.remove(f); continue
                    bad = ~(np.isfinite(a) & (a > -100) & (a < 6000))
                    if bad.mean() < .001: a[bad] = np.median(a[~bad]); return i, j, a.reshape(m, over, m, over).mean((1, 3))
                    if bad.mean() == last:       # the same gap twice is open sea, not a hiccup. The values around a gap are blended with its filler, so they are dropped too
                        a[bad] = 0; a[ndimage.binary_dilation(bad, iterations=3) | (np.abs(a - ndimage.median_filter(a, 15)) > 40)] = 0; return i, j, a.reshape(m, over, m, over).mean((1, 3))
                    last = bad.mean()
                if os.path.exists(f): os.remove(f)
            raise RuntimeError(f"no heights for piece {ij}")
        A = np.empty((n, n), "f4")
        with ThreadPoolExecutor(3) as ex:
            for i, j, a in ex.map(job, [(i, j) for i in range(3) for j in range(3)]): A[(2 - j) * m:(3 - j) * m, i * m:(i + 1) * m] = a
        np.save(out, A); [os.remove(self.path(f"dem_{size}_{step}_{i}{j}.tif")) for i in range(3) for j in range(3)]; return A

    def imagery(self, size, zoom, n):
        out = self.path(f"img_{size}_{zoom}_{n}.png")
        if os.path.exists(out): return Image.open(out).convert("RGB")
        w, s, e, nn = self.bbox(size / 2); N = 256 * 2 ** zoom
        px = lambda lng: (lng + 180) / 360 * N; py = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * N
        x0, x1, y0, y1 = px(w), px(e), py(nn), py(s); tx, ty = range(int(x0 // 256), int(x1 // 256) + 1), range(int(y0 // 256), int(y1 // 256) + 1)
        tile = lambda x, y: self.path(f"tiles/{zoom}_{x}_{y}.jpg"); jobs = [(x, y) for x in tx for y in ty]
        with ThreadPoolExecutor(8) as ex: ok = list(ex.map(lambda j: curl(IMAGERY % (zoom, j[1], j[0]), tile(*j)), jobs))
        if not all(ok): raise RuntimeError(f"{ok.count(False)} of {len(ok)} imagery tiles failed")
        M = Image.new("RGB", (256 * len(tx), 256 * len(ty)))
        for x, y in jobs: M.paste(Image.open(tile(x, y)).convert("RGB"), ((x - tx[0]) * 256, (y - ty[0]) * 256))
        im = M.resize((n, n), Image.LANCZOS, box=(x0 - tx[0] * 256, y0 - ty[0] * 256, x1 - tx[0] * 256, y1 - ty[0] * 256))
        im.save(out); [os.remove(tile(*j)) for j in jobs]; return im

    def naip(self, x0, y1, size, n, bands="0,1,2"):
        """Aerial photo of the square whose north-west corner is (x0, y1), n pixels wide, about 0.6 m sharp. None where the service has nothing."""
        out = self.path(f"naip_{x0}_{y1}_{size}_{n}_{bands.replace(',', '')}.png")
        if os.path.exists(out): return Image.open(out).convert("RGB")
        k = math.ceil(n / 2048); m = n // k; part = size / k; assert m * k == n
        def job(ij):
            i, j = ij; f = self.path(f"naip_{x0}_{y1}_{size}_{n}_{bands[0]}_{i}{j}.jpg")
            q = dict(bbox=",".join(f"{v:.8f}" for v in (self.lng + (x0 + i * part) / self.mx, self.lat + (y1 - (j + 1) * part) / self.my, self.lng + (x0 + (i + 1) * part) / self.mx, self.lat + (y1 - j * part) / self.my)),
                     bboxSR=4326, imageSR=4326, size=f"{m},{m}", format="jpg", compressionQuality=92, bandIds=bands, interpolation="RSP_BilinearInterpolation", adjustAspectRatio="false", f="image")
            for _ in range(4):
                if curl(NAIP + "/exportImage?" + urllib.parse.urlencode(q), f):
                    try: return ij, Image.open(f).convert("RGB").resize((m, m))
                    except OSError: os.remove(f)
        M = Image.new("RGB", (n, n)); jobs = [(i, j) for i in range(k) for j in range(k)]
        with ThreadPoolExecutor(4) as ex: got = list(ex.map(job, jobs))
        if any(g is None for g in got): print("  no NAIP pictures here, using the older imagery"); return None
        for (i, j), im in got: M.paste(im, (i * m, j * m))
        if (np.asarray(M.resize((64, 64))).max(2) < 4).mean() > .7: print("  NAIP has a hole here, using the older imagery"); return None
        M.save(out); [os.remove(self.path(f"naip_{x0}_{y1}_{size}_{n}_{bands[0]}_{i}{j}.jpg")) for i, j in jobs]; return M

    def flown(self, size):
        """Days the aerial photos of this block were taken, to compare seasons."""
        w, s, e, n = self.bbox(size / 2); q = dict(geometry=json.dumps(dict(xmin=w, ymin=s, xmax=e, ymax=n, spatialReference=dict(wkid=4326))), geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects", where="Category=1", outFields="Name,Year,acquisition_date", returnGeometry="false", f="json")
        f = self.path("flown.json")
        if not curl(NAIP + "/query?" + urllib.parse.urlencode(q), f): return []
        return sorted({a["attributes"]["Name"][-8:] for a in json.load(open(f)).get("features", [])})

    def canopy(self, size, n):
        """Tree height in metres, from satellite and aerial imagery."""
        out = self.path(f"canopy_{size}_{n}.npy")
        if os.path.exists(out): return np.load(out)
        import rasterio
        from rasterio.windows import from_bounds
        from rasterio.enums import Resampling
        w, s, e, nn = self.bbox(size / 2); Z = 2 ** 9; tile = lambda lng, lat: (int((lng + 180) / 360 * Z), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * Z))
        X = lambda l: R * math.radians(l); Y = lambda l: R * math.asinh(math.tan(math.radians(l)))
        A = np.zeros((n, n), "f4"); (ax, ay), (bx, by) = tile(w, nn), tile(e, s)
        for tx in range(ax, bx + 1):
            for ty in range(ay, by + 1):
                key = "".join(str((tx >> b & 1) + 2 * (ty >> b & 1)) for b in range(8, -1, -1))
                with rasterio.open("/vsicurl/" + CANOPY % key) as d:
                    a = d.read(1, window=from_bounds(X(w), Y(s), X(e), Y(nn), d.transform), out_shape=(n, n), boundless=True, fill_value=0, resampling=Resampling.average).astype("f4")
                A = np.maximum(A, np.where(a < 60, a, 0))
        np.save(out, A); return A

    def overture(self, size):
        """Buildings, water, roads and ground surfaces as lists of dicts. `shape` is WKB in degrees."""
        out = self.path(f"overture2_{size}.pkl"); import pickle
        if os.path.exists(out): return pickle.load(open(out, "rb"))
        import duckdb
        w, s, e, n = self.bbox(size / 2); box = f"bbox.xmin < {e} and bbox.xmax > {w} and bbox.ymin < {n} and bbox.ymax > {s}"; geo = "st_aswkb(geometry) as shape"
        looks = f"height, min_height, num_floors, roof_height, roof_shape, roof_direction, roof_material, roof_color, facade_material, facade_color, names.primary as name, {geo}"
        asks = dict(building=("buildings", "building", f"id, class, subtype, {looks}", "not coalesce(is_underground, false)"),
                    part=("buildings", "building_part", f"building_id, {looks}", "not coalesce(is_underground, false)"),
                    water=("base", "water", f"subtype, class, names.primary as name, {geo}", "st_geometrytype(geometry) in ('POLYGON','MULTIPOLYGON')"),
                    land=("base", "land", f"subtype, class, {geo}", "st_geometrytype(geometry) in ('POLYGON','MULTIPOLYGON') and subtype not in ('land', 'physical')"),
                    use=("base", "land_use", f"subtype, class, surface, {geo}", "st_geometrytype(geometry) in ('POLYGON','MULTIPOLYGON')"),
                    road=("transportation", "segment", f"subtype, class, road_surface[1].value as surface, list_contains(flatten(list_transform(road_flags, lambda f: f.values)), 'is_tunnel') as tunnel, {geo}", "subtype in ('road', 'rail')"))
        def ask(k):
            theme, kind, cols, rule = asks[k]; c = duckdb.connect(); c.sql("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
            r = c.sql(f"select {cols} from read_parquet('s3://overturemaps-us-west-2/release/{OVERTURE}/theme={theme}/type={kind}/*', hive_partitioning=1) where {box} and {rule}"); return k, [dict(zip(r.columns, v)) for v in r.fetchall()]
        with ThreadPoolExecutor(3) as ex: res = dict(ex.map(ask, asks))
        pickle.dump(res, open(out, "wb")); return res
