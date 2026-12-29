"""Downloads for one block of land: heights, imagery, tree cover, buildings and water. Everything is cached, so a second bake is offline."""
import json, math, os, subprocess, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

ELEVATION = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
IMAGERY = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/%d/%d/%d"
CANOPY = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/%s.tif"
OVERTURE = "2026-12-16.0"
R = 6378137

CREDITS = dict(
    heights=dict(text="Elevation: U.S. Geological Survey, 3D Elevation Program", url="https://www.usgs.gov/3d-elevation-program", license="Public domain"),
    imagery=dict(text="Imagery: USDA, USGS The National Map: Orthoimagery", url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer", license="Public domain"),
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
            f = self.path(f"dem_{size}_{step}_{i}{j}.tif"); bad = None
            for _ in range(5):
                q = dict(bbox=f"{X(w)},{Y(s)},{X(e)},{Y(nn)}", bboxSR=3857, imageSR=3857, size=f"{m * over},{m * over}", format="tiff", pixelType="F32",
                         interpolation="RSP_BilinearInterpolation", adjustAspectRatio="false", f="image")
                if curl(ELEVATION + "?" + urllib.parse.urlencode(q), f):
                    a = np.array(Image.open(f)).astype("f4"); bad = ~(np.isfinite(a) & (a > -100) & (a < 6000))
                    if bad.mean() < .001: a[bad] = np.median(a[~bad]); return i, j, a.reshape(m, over, m, over).mean((1, 3))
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
        """Building and water outlines as rows of plain values. Geometry is WKB in degrees."""
        out = self.path(f"overture_{size}.pkl"); import pickle
        if os.path.exists(out): return pickle.load(open(out, "rb"))
        import duckdb
        c = duckdb.connect(); c.sql("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
        w, s, e, n = self.bbox(size / 2); res = dict(release=OVERTURE)
        box = f"bbox.xmin < {e} and bbox.xmax > {w} and bbox.ymin < {n} and bbox.ymax > {s}"
        src = lambda theme, kind: f"read_parquet('s3://overturemaps-us-west-2/release/{OVERTURE}/theme={theme}/type={kind}/*', hive_partitioning=1)"
        cols = "height, min_height, num_floors, min_floor, roof_height, roof_shape, names.primary, st_aswkb(geometry), list_transform(sources, lambda x: x.dataset)"
        res["building"] = c.sql(f"select id, has_parts, class, {cols} from {src('buildings', 'building')} where {box} and not coalesce(is_underground, false)").fetchall()
        res["part"] = c.sql(f"select id, building_id, null, {cols} from {src('buildings', 'building_part')} where {box} and not coalesce(is_underground, false)").fetchall()
        res["water"] = c.sql(f"select id, subtype, class, names.primary, st_aswkb(geometry) from {src('base', 'water')} where {box} and st_geometrytype(geometry) in ('POLYGON','MULTIPOLYGON')").fetchall()
        pickle.dump(res, open(out, "wb")); return res
