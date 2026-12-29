"""Turn one story into a 3D place: python3 scripts/bake/bake.py <album id>

Reads content/locations.json, site/portfolio.js and stories.json. Writes site/loc/<album id>/ and site/w/<album id>/ in format 2 (see README.md).
Sunlight and season are painted into the ground, so files belong to a story, not to a place."""
import argparse, gzip, hashlib, json, math, os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC, distance_transform_edt as EDT, label

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import pins, geo, city, landmarks

PIXEL = {"Canon EOS R5": 36 / 8192, "Canon EOS Rebel SL3": 22.3 / 6000}     # mm of sensor behind one pixel
PHONE, COMPUTER = 3.5, 8       # MB a place may weigh, compressed
lin = lambda c: (np.asarray(c, float) / 255) ** 2.2


# ---------- light and season ----------

# sun's height in degrees -> direct light, light from the whole sky, how high the baked sun stands
LIGHT = [(-12, (0, 0, 0), (.10, .13, .26), 8),
         (-6, (.10, .07, .09), (.22, .26, .46), 8), (-1.3, (1.9, .98, .64), (.42, .42, .62), 7), (5.7, (4.3, 3.18, 2.02), (.36, .475, .72), 5.7),
         (20, (2.75, 2.3, 1.75), (.31, .39, .56), 20), (45, (1.95, 1.78, 1.52), (.27, .33, .45), 45), (90, (1.9, 1.76, 1.55), (.27, .33, .45), 90)]


def look(A, at):
    """map_coordinates in strips on all cores."""
    cut = np.array_split(np.arange(len(at[0])), 8)
    with ThreadPoolExecutor(8) as ex: return np.concatenate(list(ex.map(lambda k: MC(A, [at[0][k[0]:k[-1] + 1], at[1][k[0]:k[-1] + 1]], order=1, mode="nearest"), cut)))


class Light:
    def __init__(self, sun):
        el = sun["elevation"]; ks = [k[0] for k in LIGHT]; at = lambda f: float(np.interp(el, ks, [f(k) for k in LIGHT]))
        self.warm, self.cool = (np.array([at(lambda k: k[j][c]) for c in range(3)]) for j in (1, 2))
        self.el, self.az = max(at(lambda k: k[3]), 3.), sun["azimuth"]
        a, e = math.radians(self.az), math.radians(self.el); self.dir = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
        self.soft = 1 if el > 3 else 3                          # after sunset the glow is wide, so shadows have no hard edge
        self.sky = "day" if el > 12 else "golden" if el > 0 else "dusk" if el > -8 else "night"

    def shade(self, H, px, floor, ao_m):
        """Direct light (with cast shadows) and sky light on the heights H, north row first."""
        gy, gx = np.gradient(H, px); N = np.dstack([-gx, gy, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        lam = np.clip((N @ self.dir + .10) / 1.10, 0, 1).astype("f4"); n = H.shape[0]; yy, xx = np.mgrid[0:n, 0:n].astype("f4")
        sh = np.ones_like(H); Hs = G(H, 1 if px > 2.5 else .6); t = math.tan(math.radians(self.el)); step = max(1., 12 / px) if self.el < 12 else 1.
        dx, dy = math.sin(math.radians(self.az)), -math.cos(math.radians(self.az)); top = H.max(); d = step * 1.5
        while d * px * t < top - floor and d < n * 1.5:
            q = look(Hs, [yy + dy * d, xx + dx * d]); sh = np.minimum(sh, np.clip(.5 + (Hs + d * px * t - q) / (4 + d * px * .012) / self.soft, 0, 1)); d = d * (1.045 if d > 20 else 1) + step
        ao = np.clip(1 - (G(H, ao_m / px) - H) / 70, .45, 1.15); return lam * sh, ao * (.5 + .5 * N[..., 2]), sh

    def mix(self, albedo, direct, ambient): return albedo * (direct[..., None] * self.warm + ambient[..., None] * self.cool)


def tone(c): c = c / (1 + c * .28); return (np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype("u1")


FALL = [[158, 112, 46], [146, 86, 42], [118, 60, 38], [122, 110, 50], [80, 88, 44], [46, 58, 36], [118, 92, 72]]    # gold rust red olive green pine bare
SPRING = [[112, 124, 58], [96, 116, 52], [130, 132, 72], [84, 104, 50], [150, 128, 118], [52, 66, 40], [118, 104, 82]]
SUMMER = [[74, 92, 44], [66, 86, 42], [84, 100, 50], [58, 76, 40], [92, 104, 56], [44, 60, 36], [70, 82, 48]]
WINTER = [[112, 98, 84], [102, 90, 78], [120, 106, 90], [96, 88, 74], [88, 84, 70], [46, 58, 38], [108, 92, 78]]
SEASONS = {"fall": (FALL, [.24, .20, .09, .17, .14, .10, .06]), "spring": (SPRING, [.22, .24, .12, .2, .05, .1, .07]),
           "summer": (SUMMER, [.2, .22, .14, .18, .1, .08, .08]), "winter": (WINTER, [.22, .2, .16, .14, .1, .12, .06])}


def season(when, lat):
    """Trees turn earlier in the north. Good enough for the lower 48 states."""
    d = when.timetuple().tm_yday + (lat - 38) * 3
    return "winter" if d < 80 or d > 325 else "spring" if when.timetuple().tm_yday - (lat - 38) * 3 < 125 else "fall" if d > 278 else "summer"


def fill(c, hole):
    """Close a hole in a picture with the colors around it, fine detail first."""
    out = c.copy(); left = hole.copy(); ok = (~hole).astype("f4")
    for s in (2, 5, 12, 30, 80):
        w = G(ok, s); new = left & (w > .08); v = np.dstack([G(c[..., k] * ok, s) for k in range(3)]) / np.maximum(w, 1e-4)[..., None]; out[new] = v[new]; left &= ~new
        if not left.any(): break
    grain = c.mean(2) / np.maximum(G(c.mean(2), 3), .002); r, q = np.nonzero(hole); out[hole] *= np.clip(grain[r, (q + hole.any(0).sum() + 20) % c.shape[1]], .7, 1.3)[:, None]; return out


def small3(a, k): n = len(a) // k; return np.dstack([a[..., i].reshape(n, k, n, k).mean((1, 3)) for i in range(3)])


def noise(n, cell, seed):   # smooth value noise, 0..1
    r = np.random.default_rng(seed); k = int(n / cell) + 3; return np.clip(MC(r.random((k, k)), np.mgrid[0:n, 0:n] / cell, order=2, mode="wrap").astype("f4"), 0, 1)


class Bake:
    def __init__(self, story):
        private = os.path.join(ROOT, "content", "locations.private.json"); pins.LOCATIONS = private if os.path.exists(private) else pins.LOCATIONS       # not in git: it names towns of private shoots
        loc, pf = pins.load(); cfg = json.load(open(os.path.join(HERE, "stories.json"))); more = os.path.join(HERE, "stories.private.json"); cfg.update(json.load(open(more)) if os.path.exists(more) else {})
        self.cfg = c = cfg.get(story, {}); self.marks = json.load(open(os.path.join(HERE, "landmarks.json"))); self.city = c.get("city", True)
        self.story = story; self.place = next((p for p in loc["places"].values() if story in p["albums"]), None)
        if not self.place: sys.exit(f"{story} has no place in content/locations.json")
        lat, lng = c.get("center", (self.place["lat"], self.place["lng"])); self.size = c.get("size_m", 2 * self.place["radius_m"]); self.half = self.size / 2
        self.big = self.size > 15000; self.step, self.far = (10, 60000) if self.big else (5, 30000); self.data = math.ceil(self.size / 30) * 30; self.a = geo.Area(lat, lng, os.path.join(HERE, "cache", f"{lat}_{lng}_{self.size}"))     # downloads are a touch larger than the block
        self.photos = {p["id"]: p for p in pf["photos"]}; sun = self.place["albums"][story]["sun"]; self.pf = pf
        st = pf["stories"].get(story) or dict(cover=sun["photo"], photos=[]); self.cover, self.order = st["cover"], [st["cover"], *st["photos"]]       # albums only in the archive have no story
        assert sun["photo"] == self.cover, "locations.json is out of date: run pins.py sun"
        self.light = Light(sun); self.sun_el = sun["elevation"]; self.origin = c.get("origin", [0, 0]); self.sun = sun["dir"]; when = datetime.strptime(self.photos[self.cover]["exif"]["taken"], "%Y-%m-%d %H:%M:%S")
        inside = lambda m: max(abs(float(v)) for v in self.a.xy(m["lat"], m["lng"])) < self.half - 150
        self.models = [dict(m, name=k) for k, m in self.marks.items() if hasattr(landmarks, k) and inside(m)]; self.wide = bool(self.place.get("wide"))
        self.season = c.get("season") or season(when, lat); self.palette, self.share = SEASONS[self.season]; self.rng = np.random.default_rng(7)
        print(f"{story}: {self.season}, {self.light.sky} light")

    # rasters cover the data square, or the far square; positions are metres from the center
    def at(self, A, X, Y, ext=None, order=1):
        if np.ndim(X) == 0: return float(self.at(A, [X], [Y], ext, order)[0])
        ext = ext or self.data; n = A.shape[0]; return MC(A, [(ext / 2 - np.asarray(Y)) / ext * n - .5, (np.asarray(X) + ext / 2) / ext * n - .5], order=order, mode="nearest")

    def load(self):
        a = self.a; jobs = [lambda: a.heights(self.data, self.step), lambda: a.heights(self.far, self.far // 750), lambda: a.imagery(self.data, 15 if self.big else 16, 8192), lambda: a.imagery(self.far, 13 if self.big else 14, 2048), lambda: a.canopy(self.data, 4096), lambda: a.overture(self.data), lambda: a.flown(self.data)]
        with ThreadPoolExecutor(4) as ex: self.A, self.F, self.img, self.fimg, self.can, self.ov, days = ex.map(lambda f: f(), jobs)
        print(f"aerial photos from {', '.join(days) or 'unknown days'}"); self.leafless = any(d[4:6] in ('11', '12', '01', '02', '03', '04') for d in days); self.aerial = {}; self.find_water()

    def photo(self, x0, y1, size, n):
        """Aerial colors of a square. The sharp photos were flown on different days, so their broad color is matched to the older, even picture."""
        key = (x0, y1, size, n)
        if key not in self.aerial:
            k = 8192 / self.data; o = self.data / 2; box = ((x0 + o) * k, (o - y1) * k, (x0 + size + o) * k, (o - y1 + size) * k); im = self.a.naip(x0, y1, size, n)
            if im is None: self.aerial[key] = np.array(self.img.resize((n, n), Image.LANCZOS, box=box)); return self.aerial[key]
            old = self.img.resize((n, n), Image.BILINEAR, box=box); gone = np.asarray(im).max(2) < 5; gone = Image.fromarray(gone).resize((512, 512), Image.BOX) if gone.mean() > .002 else None
            if gone is not None: im = Image.composite(old, im, Image.fromarray(np.where(np.asarray(gone.convert("L")) > 200, 255, 0).astype("u1")).resize((n, n), Image.BILINEAR))       # nothing was flown over open sea
            m = 512; s = max(40 / (size / m), 1); soft = lambda q: np.dstack([G(q[..., i], s) for i in range(3)]); new = lin(im.resize((m, m), Image.BOX)); old = lin(self.img.resize((m, m), Image.BOX, box=box))
            gain = np.clip((soft(old) + .008) / (soft(new) + .008), .4, 2.6); even = gain.mean(2, keepdims=True); gain = even * (gain / even) ** .6; gain = np.dstack([np.array(Image.fromarray(gain[..., i].astype("f4")).resize((n, n), Image.BICUBIC)) for i in range(3)])
            c = np.clip(lin(im) * gain, 0, 1).astype("f4"); g = c.mean(2, keepdims=True); blue = np.clip((c[..., 2:] - c[..., :1]) / (g + .004) * 3, 0, 1) * np.clip(1.4 - g / .07, 0, 1); c = g + (c - g) * (1 - .9 * blue)       # shadows in the photos are blue: drain them
            gone = [shapely.transform(shapely.Polygon(ring), lambda q, m=m: q + np.array([float(v) for v in self.a.xy(m["lat"], m["lng"])])) for m in self.models for ring in m.get("erase", [])]
            if gone:            # a tower's own lean and shadow, photographed at another time of day, filled in from around it
                hole = self.raster([(g, 1.) for g in gone], n, size, x0, y1) > 0; j, i = np.flatnonzero(hole.any(0)), np.flatnonzero(hole.any(1))
                if len(i): e = int(60 * n / size); cut = np.s_[max(i[0] - e, 0):i[-1] + e, max(j[0] - e, 0):j[-1] + e]; c[cut] = fill(c[cut], hole[cut])
            self.aerial[key] = (c ** (1 / 2.2) * 255).astype("u1")
        return self.aerial[key]

    def green(self, x0, y1, size, n):
        """0 to 1: how surely something living grows there, from the near-infrared photo."""
        im = self.a.naip(x0, y1, size, 2048, "3,0,1")
        if im is None: f = self.photo(x0, y1, size, n).astype("f4"); v = np.clip((f[..., 1] - np.maximum(f[..., 0], f[..., 2]) * .98) / 10, 0, 1); return v
        f = np.asarray(im).astype("f4"); v = (f[..., 0] - f[..., 1]) / (f[..., 0] + f[..., 1] + 1); return np.array(Image.fromarray(np.clip((v - .10) / .14, 0, 1)).resize((n, n), Image.BILINEAR))

    def height_of(self, w):
        """The middle height of a shape. One point is not enough: it can land on a bridge."""
        a, b, c, d = np.clip(w.bounds, -self.data / 2, self.data / 2); X, Y = (g.ravel() for g in np.meshgrid(np.linspace(a, c, 40), np.linspace(b, d, 40))); k = shapely.contains_xy(w, X, Y)
        if not k.any(): p = w.representative_point(); X, Y, k = np.array([p.x]), np.array([p.y]), np.array([True])
        return float(np.median(self.at(self.A, X[k], Y[k])))

    def find_water(self):
        A = self.A; self.ponds = []; v, k = np.unique(np.round(A / .1).astype(int), return_counts=True); best = None
        base = np.median(A[abs(A - v[k.argmax()] * .1) < .1]); flat = abs(A - base) < .12; lab, m = label(flat); size = np.bincount(lab.ravel()); size[0] = 0
        keep = np.flatnonzero(size > 4000); flat = np.isin(lab, keep[np.argsort(size[keep])[::-1][:4]])
        if self.city:
            shapes = city.water(self.ov["water"], self.a); poly = self.raster([(w, 1.) for w in shapes], len(A), self.data) > 0
            if poly.mean() > .01:
                base = float(np.median(A[poly])); level = lambda w: abs(self.height_of(w) - base) < 1.5
                self.ponds = [w for w in shapes if w.area > 60 and not level(w)]; flat = (self.raster([(w, 1.) for w in shapes if level(w)], len(A), self.data) > 0) & (abs(A - base) < 2.5)
        self.wet = flat if flat.mean() > .01 else np.zeros_like(flat); self.water = bool(self.wet.any())
        self.base = round(float(base), 2) if self.water else round(float(A.min()), 2)
        self.sd = (EDT(self.wet) - EDT(~self.wet)) * self.step if self.water else np.full_like(A, -999.)    # metres inside the water
        print(f"water {self.wet.mean():.0%}, base {self.base} m, land {A.min():.0f} to {A.max():.0f} m")

    def raster(self, shapes, n, ext, x0=None, y1=None):
        """Paint outlines, lowest value first, on a picture whose north-west corner is (x0, y1)."""
        x0 = -ext / 2 if x0 is None else x0; y1 = ext / 2 if y1 is None else y1; im = Image.new("F", (n, n)); d = ImageDraw.Draw(im); k = n / ext
        for g, v in sorted(shapes, key=lambda s: s[1]):
            p = lambda ring: [((x - x0) * k - .5, (y1 - y) * k - .5) for x, y in ring]
            if not g.interiors: d.polygon(p(g.exterior.coords), fill=v); continue
            m = Image.new("1", (n, n)); q = ImageDraw.Draw(m); q.polygon(p(g.exterior.coords), fill=1); [q.polygon(p(i.coords), fill=0) for i in g.interiors]; im.paste(v, (0, 0), m)
        return np.array(im)

    def paint(self, rgb, forest, px, seed):
        """Aerial colors -> the story's season, as unlit color."""
        f = rgb.astype("f4"); r, g, b = f[..., 0], f[..., 1], f[..., 2]; lum = .3 * r + .59 * g + .11 * b; n = len(lum); fall = self.season == "fall"
        pick = .30 * noise(n, max(11 / px, 1.01), seed) + .32 * noise(n, 70 / px, seed + 1) + .38 * noise(n, 420 / px, seed + 2)
        order = [5, 4, 3, 0, 1, 2, 6]; idx = np.searchsorted(np.quantile(pick[::4, ::4], np.cumsum(np.array(self.share)[order])[:-1]), pick)
        tree = lin(self.palette)[np.array(order)][idx]; tree = np.dstack([G(tree[..., i], max(.8, 4 / px)) for i in range(3)])
        tree *= (np.clip(lum / np.maximum(G(lum, 30 / px), 20), .45, 1.7) ** 1.25)[..., None]
        land = lin(np.dstack([r * 1.04 + 6, g * .95, b * .80])) * .8 if fall else self.calm(rgb) * .8
        if self.season == "winter": land = land * .7 + land.mean(2, keepdims=True) * lin([190, 176, 150]) * .75
        return land * (1 - forest[..., None]) + tree * forest[..., None]

    @staticmethod
    def calm(rgb):          # city imagery is hazy and a little blue: pull the haze out and warm it
        c = lin(rgb) * [1.04, 1., .86]; g = c.mean(-1, keepdims=True); return np.clip((g + (c - g) * 1.15) * 1.08 - .03, .004, 1)

    def patch(self, x0, y1, size, n, seed, name):
        c = (np.arange(n) + .5) * size / n; X, Y = x0 + c[None, :].repeat(n, 0), y1 - c[:, None].repeat(n, 1); px = size / n; get = lambda A, ext=None: look(A, [((ext or self.data) / 2 - Y) / (ext or self.data) * len(A) - .5, (X + (ext or self.data) / 2) / (ext or self.data) * len(A) - .5])
        rgb = self.photo(x0, y1, size, n); h = get(self.A); depth = get(self.sd); w = np.clip(depth / px + .5, 0, 1); tall = get(self.can); B = self.raster([(b.shape, b.top) for b in self.blocks] + self.stand, n, size, x0, y1); live = self.green(x0, y1, size, n)
        forest = np.clip((tall - 2.5) / 2.5, 0, 1) * np.clip(live * 1.6, 0, 1)
        if not self.city:       # open country: dark green says more than satellite tree heights
            if self.leafless: forest = np.maximum(forest, np.clip((tall - 5) / 4, 0, 1))        # photographed before the leaves were out
            f = rgb.astype("f4"); lum = G(f @ [.3, .59, .11], 2 / px); forest = np.maximum(forest, live * np.clip((118 - lum) / 30, 0, 1))
        forest = G(forest, 1.6 / px) * (1 - w) * (B <= 0); alb = self.paint(rgb, forest, px, seed)
        crown = forest * (np.clip(tall, 4, 25) * .8 if self.city else np.clip(tall, 13, 28) * .8 + (5 * noise(n, max(8 / px, 1.01), seed + 9) if px < 6 else 0)); H = h + np.maximum(G(crown, 1.2 / px), 0)
        direct, amb, sh = self.light.shade(np.maximum(H, B), px, self.base, 45 if self.city else 120); lit = self.light.mix(alb, direct, amb)
        t = float(np.clip((-self.sun_el - 3) / 5, 0, 1))
        if t: road = (self.raster([q for q in self.surfaces() if q[1] == 6], n, size, x0, y1) > 0).astype("f4"); lit = lit + alb * (t * (G(road, 16 / px) * .9 + G(road, 3 / px) * .5) * (B <= 0))[..., None] * [1.9, 1.15, .55]       # street lights
        if self.water:
            rim = np.exp(-(np.clip(-depth, 0, 99) / 7) ** 2) * (1 - w) * (0 if self.city else .65); lit = lit * (1 - rim[..., None]) + rim[..., None] * self.light.mix(np.broadcast_to(lin([168, 146, 112]), lit.shape), direct, amb)
            lit = lit * (1 - w[..., None]) + w[..., None] * self.deep()
        if self.ponds: p = G(self.raster([(g, 1.) for g in self.ponds], n, size, x0, y1), .6)[..., None] * .85; lit = lit * (1 - p) + p * self.deep() * 1.6
        self.save(lit, name + "-hd", 2600); self.save(np.dstack([lit[..., i].reshape(n // 2, 2, n // 2, 2).mean((1, 3)) for i in range(3)]), name, 1000)
        return forest, sh, live, B

    def surfaces(self):
        if not hasattr(self, "_surf"): self._surf = [(p, float(v)) for p, v in city.surfaces(self)]
        return self._surf

    def save(self, lit, name, most_kb):
        """Lower the quality until the picture fits."""
        im = Image.fromarray(tone(lit))
        for q in (76, 70, 64, 58, 52, 46, 40, 34, 28):
            im.save(f"{self.files}/{name}.webp", quality=q, method=4)
            if os.path.getsize(f"{self.files}/{name}.webp") <= most_kb * 1024: break
        print(f"  {name}: quality {q}")

    def kinds(self):
        """What the close ground is made of, for its texture up close."""
        x0, y1, size = self.near; n = 1024; px = size / n; k = 4096 // n; small = lambda a: a.reshape(n, k, n, k).mean((1, 3)); c = (np.arange(n) + .5) * px; X, Y = np.meshgrid(x0 + c, y1 - c)
        rgb = small3(self.photo(*self.near, 4096), k); forest, live, B = small(self.f1), small(self.g1), small(self.B1 > 0); h = self.at(self.A, X, Y); depth = self.at(self.sd, X, Y); gy, gx = np.gradient(h, px); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        lum = rgb.mean(2); warm = (rgb[..., 0] - rgb[..., 2]) / (lum + 1); shore = -depth; near = shapely.box(x0, y1 - size, x0 + size, y1); S = [q for q in self.surfaces() if q[0].intersects(near)]; at = lambda *kinds: self.raster([(p, v) for p, v in S if v in kinds], n, size, x0, y1)
        lawn, sand, hard = at(1), at(3), at(3, 4, 5, 6); K = np.full((n, n), 1 if self.city else 4, "u1")         # dry lawns look like bare soil from above
        K[(warm < .16) & (lawn == 0)] = 6 if self.city else 4; K[(warm > .06) & (lum > 120) & (live < .3) & (EDT(sand == 0) * px < 60)] = 3; K[slope > 34] = 5; K[live > .35] = 1; K[forest > .45] = 2
        K = np.where((hard > 0) & (forest < .5), hard, K).astype("u1"); K[B > .5] = 6
        K[(depth > -2.5)] = 7
        for g in self.pools: K[self.raster([(g["poly"], 1.)], n, size, x0, y1) > 0] = 7
        Image.fromarray(K).save(f"{self.files}/kind.png", optimize=True); self.kind = K; print("  ground kinds", {v: f"{(K == v).mean():.0%}" for v in range(8) if (K == v).any()})

    def deep(self): return np.array([.012, .035, .075]) * float(np.clip(self.light.cool[2] / .72, .3, 1))

    def ground(self):
        self.near = list(self.cfg["near"]) if "near" in self.cfg else None
        if not self.near:
            fit = lambda v: min(max(v, -self.half + side / 2), self.half - side / 2); S, wide_m = [], 3600        # around the cover, with every other spot that fits
            for s in self.spots:
                q = [*S, s]; spread = max(max(k[c] for k in q) - min(k[c] for k in q) for c in "xy")
                if spread + 900 <= wide_m: S = q
            xs, ys = [s["x"] for s in S], [s["y"] for s in S]; side = min(self.size * .5, max(2400, max(max(xs) - min(xs), max(ys) - min(ys)) + 900)); turn = math.radians(self.spots[0]["yaw"]); reach = 1500 if self.wide else 300 if len(S) == 1 else 0
            if self.wide: side = min(self.size * .5, 3200)
            self.near = [round(fit((max(xs) + min(xs)) / 2 + math.sin(turn) * reach) - side / 2), round(fit((max(ys) + min(ys)) / 2 + math.cos(turn) * reach * (1 if self.wide else .3)) + side / 2), round(side)]
        self.stand = [(shapely.Point(*map(float, self.a.xy(m["lat"], m["lng"]))).buffer(m.get("shade_m", 14)), float(self.at(self.A, *map(float, self.a.xy(m["lat"], m["lng"])))) + m["top_m"] * .8) for m in self.models]       # so landmarks throw a shadow too
        self.f0, self.sh0, self.g0, _ = self.patch(-self.half, self.half, self.size, 4096, 11, "ground"); self.f1, self.sh1, self.g1, self.B1 = self.patch(*self.near, 4096, 31, "near"); self.kinds()
        if self.water:
            n = 1024; c = (np.arange(n) + .5) * self.size / n - self.half; X, Y = np.meshgrid(c, -c)
            Image.fromarray(np.clip(128 + self.at(self.sd, X, Y) * 2.2, 0, 255).astype("u1")).save(f"{self.files}/water.png", optimize=True)
        n = 1024; px = self.far / n; c = (np.arange(n) + .5) * px - self.far / 2; X, Y = np.meshgrid(c, -c); h = self.at(self.F, X, Y, self.far); rgb = np.array(self.fimg.resize((n, n), Image.LANCZOS))
        f = rgb.astype("f4"); forest = G(np.clip((f[..., 1] - np.maximum(f[..., 0], f[..., 2]) * .98) / 10, 0, 1) * np.clip((150 - f @ [.3, .59, .11]) / 40, 0, 1), 1.2)
        d, amb, _ = self.light.shade(h + forest * 13, px, float(h.min()), 300); lit = self.light.mix(self.paint(rgb, forest, px, 51), d, amb)
        if self.water: w = G((abs(h - self.base) < (.6 if self.city else .3)).astype("f4"), .6)[..., None]; lit = lit * (1 - w) + w * self.deep() * [1.7, 1.7, 1.6]
        Image.fromarray(tone(lit)).save(f"{self.files}/far.webp", quality=66, method=6)

    # ---------- the ground's shape ----------

    def grid(self):
        E = self.half; relief = float(np.percentile(self.A, 98) - np.percentile(self.A, 2)); k = max(1, self.size / 9000); steps = (9, 28 * k) if relief > 60 else (16, 48 * k)
        fx0, fy0, fx1, fy1 = self.cfg.get("fine") or [self.near[0] + 300, self.near[1] - self.near[2] + 300, self.near[0] + self.near[2] - 300, self.near[1] - 300]
        def axis(lo, hi):
            m = list(np.arange(max(lo, -E + 1), min(hi, E - 1), steps[0])); l, r = [m[0]], [m[-1]]
            while l[0] > -E: l.insert(0, max(-E, l[0] - min(steps[1], steps[0] + (m[0] - l[0]) * .02)))
            while r[-1] < E: r.append(min(E, r[-1] + min(steps[1], steps[0] + (r[-1] - m[-1]) * .02)))
            a = l[:-1] + m + r[1:]
            if len(a) % 2 == 0: a.insert(-1, (a[-1] + a[-2]) / 2)       # an odd number of lines, so phones can take every other one
            return np.array(a, "f4")
        self.gx, self.gy = axis(fx0, fx1), axis(fy0, fy1); X, Y = np.meshgrid(self.gx, self.gy); wet = self.at(self.sd, X, Y); h = self.at(self.A, X, Y)
        near = np.min([np.hypot(X - s["x"], Y - s["y"]) for s in self.spots], 0)
        if not self.city: h = h + np.minimum(self.at(G(self.f0, 3), X, Y, self.size) * 11, 9) * (wet < -5) * np.clip((near - 60) / 160, 0, 1)      # a closed forest: the land rises into the crowns, so no bare slope shows between trees
        for g in self.pools: h = np.where(shapely.contains_xy(g["poly"], X, Y), np.minimum(h, g["z"] - .8), h)
        self.H = np.where(wet > 3, self.base - 6, np.where(wet > 0, np.minimum(h, self.base - 1), h)); self.fx = np.linspace(-self.far / 2, self.far / 2, 241); X, Y = np.meshgrid(self.fx, self.fx); self.FH = self.at(self.F, X, Y, self.far) + (0 if self.city else 9)

    def ground_at(self, x, y):
        """Height of the drawn mesh, so nobody stands under it."""
        i = min(max(np.searchsorted(self.gx, x) - 1, 0), len(self.gx) - 2); j = min(max(np.searchsorted(self.gy, y) - 1, 0), len(self.gy) - 2)
        return float(max(self.H[j:j + 2, i:i + 2].max(), self.at(self.A, x, y)))

    def clear(self, T):
        """Trees that would stand in front of what a photo shows clearly are left out."""
        ok = np.ones(len(T), bool); base = self.at(self.A, T[:, 1], T[:, 2]); tall = self.at(self.can, T[:, 1], T[:, 2])
        for s in [s for s in self.spots if s["_up"] < 5]:
            dx, dy = T[:, 1] - s["x"], T[:, 2] - s["y"]; d = np.hypot(dx, dy) + .1; off = np.abs((np.degrees(np.arctan2(dx, dy)) - s["yaw"] + 540) % 360 - 180); vfov = s["hfov"] * s["_aspect"]
            near = d < (s["_reach"] if s["_ties"] else 130); wide = s["hfov"] / 2 + np.degrees(np.arctan(8 / d))
            ok &= ~(near & (off < wide) & (np.degrees(np.arctan2(base + np.maximum(tall, 6) * 1.1 - s["z"], d)) > s["pitch"] - s["_clear"] * vfov)) & (d > 9)
        return ok

    def trees(self, most=60000):
        """-> records of format 2, the ones closest to the photos first. Forms and colors go together: dark ones are conifers, bare ones have no leaves."""
        N, T, seen = self.near, [], set(); rng = self.rng; n1, n0 = len(self.f1), len(self.f0); inn = lambda x, y, A: MC(A, [(N[1] - y) / N[2] * n1 - .5, (x - N[0]) / N[2] * n1 - .5], order=1, mode="constant", cval=0)
        for s in self.spots if self.city else [s for s in self.spots if not s.get("estimated")] or self.spots:
            n = 260000; far = 1500 if self.city else 1900; yaw = math.radians(s["yaw"]); ang = yaw + rng.uniform(-1, 1, n) * math.pi; r = np.sqrt(rng.random(n)) * far + 8
            ahead = np.abs((ang - yaw + math.pi) % (2 * math.pi) - math.pi) < math.radians(62); x, y = s["x"] + np.sin(ang) * r, s["y"] + np.cos(ang) * r
            ok = (np.maximum(inn(x, y, self.f1), self.at(self.f0, x, y, self.size) * ((r > 700) | (inn(x, y, np.ones((n1, n1))) < .5))) > .45) & (ahead | (r < 330)); x, y, r = x[ok], y[ok], r[ok]
            for i in np.argsort(r):
                cell = 6.2 if r[i] < 260 else 8.2 if r[i] < 520 else 11 if r[i] < 1000 else 14; key = (round(x[i] / cell), round(y[i] / cell), cell)
                if key not in seen: seen.add(key); T.append((r[i], x[i], y[i], cell))
        n = 700000; x, y = rng.uniform(-self.half, self.half, (2, n)); ok = self.at(self.f0, x, y, self.size) > .5; cell = 11 if self.city else 22       # parks and streets on the rest of the block, so it is green from above too
        for a, b in zip(x[ok], y[ok]):
            key = (round(a / cell), round(b / cell), cell)
            if key not in seen: seen.add(key); T.append((5000 + rng.random(), a, b, cell))
        T.sort(); T = np.array(T); o = self.origin; T = T[(np.abs(T[:, 1] - o[0]) < 8190) & (np.abs(T[:, 2] - o[1]) < 8190)]; T = T[self.clear(T)][:most]; r, x, y = T[:, 0], T[:, 1], T[:, 2]; z = self.at(self.A, x, y); z0 = math.floor(z.min()); tall = self.at(self.can, x, y)
        if not self.city: tall = np.where(tall < 9, 19, np.clip(tall * 1.1, 14, 32))
        tall = np.clip(tall * rng.normal(1.05, .12, len(T)), 2, 45); share = np.array(self.share, float); pick = rng.choice(7, len(T), p=share / share.sum()); form = np.where(rng.random(len(T)) < .3, 1, 0); dark = self.cfg.get("conifer", 3); form[pick == 5] = dark
        if self.season == "winter": form[pick != 5] = 5
        if self.season == "fall": form[pick == 6] = 5
        for f, part in self.cfg.get("forms", {}).items(): form[rng.random(len(T)) < part] = int(f)
        form[tall < 3.4] = 6; wide = tall * np.choose(form, [.62, .46, .36, .42, .5, .55, 1.1]) * rng.normal(1, .1, len(T)); wide = np.clip(np.maximum(wide, np.where(form < 2, T[:, 3] * .95, 0) * (tall > 9)), 1.4, 24 if self.city else 28)
        lit = np.where(inn(x, y, np.ones((n1, n1))) > .5, inn(x, y, self.sh1), self.at(self.sh0, x, y, self.size)); rec = np.zeros(len(T), dtype=[("x", "<i2"), ("y", "<i2"), ("z", "<u2"), ("h", "u1"), ("w", "u1"), ("f", "u1"), ("c", "u1")])
        rec["x"], rec["y"], rec["z"], rec["h"], rec["w"] = np.round((x - o[0]) * 4), np.round((y - o[1]) * 4), np.round((z - z0) * 32), np.round(tall * 4), np.round(wide * 8); rec["f"], rec["c"] = form * 32 + rng.integers(0, 32, len(T)), pick * 32 + np.round(np.clip(lit, 0, 1) * 31)
        print(f"  {len(T)} trees, {(r < 5000).sum()} near the photos, forms {np.bincount(form, minlength=7)}"); return rec, dict(count=len(T), origin=o, z0=z0, palette=[[round(float(v), 4) for v in lin(p)] for p in self.palette])

    # ---------- where the camera was ----------

    def find_spots(self):
        out = []
        for s in self.place["spots"]:
            c = self.cfg.get("spots", {}).get(s["id"], {})
            if s["album"] != self.story or c.get("skip") or s["lat"] is None and not self.wide: continue
            ids = [p["id"] for p in pins.photos_at(s, self.place, self.pf)]; ids.sort(key=lambda i: self.order.index(i) if i in self.order else 999)
            lead = self.photos[c.get("lead", ids[0])]
            if self.wide: out.append(self.over(s["id"], ids)); continue
            x, y = map(float, self.a.xy(c.get("lat", s["lat"]), c.get("lng", s["lng"]))); guess = ["x", "y"] if s["pin"] == "estimate" else []; drone = s["height_from"] == "takeoff"
            if "x" in c: q = {k: c[k] for k in ("x", "y", "z", "yaw", "pitch", "hfov")}
            else:
                q = dict(x=x, y=y, z=None, yaw=s["heading"], pitch=c.get("pitch", s.get("pitch") or 0))
                if "yaw" in c: q["yaw"] = c["yaw"]
                if "hfov" in c: q["hfov"] = c["hfov"]
                elif drone: q["hfov"] = 71.6 if lead["exif"]["focal"] < 10 else 29.
                else:       # counts pixels, so a crop narrows the view. Long lenses show the place a little wider than the photo
                    f = lead["exif"]["focal"] or 50; q["hfov"] = math.degrees(2 * math.atan(lead["w"] * PIXEL.get(lead["exif"]["camera"], 36 / 8192) / 2 / f))
                    low = self.cfg.get("hfov_min", 30)
                    if q["hfov"] < low and "ties" not in c: q["hfov"] = float(low); guess += ["hfov"]
                if drone: q["z"] = self.cfg["takeoff_m"] + s["height_m"]; guess += ["z", "yaw"]
                else: guess += ["yaw"] * (s["heading_from"] != "drone") + ["pitch"] + ["hfov"] * ("hfov" in c)
            q.update(id=s["id"], photos=ids, _up=s["height_m"], _step=c.get("step_m", 0), _ties=c.get("ties"), _clear=c.get("clear", .22), _aspect=lead["h"] / lead["w"], _cover=self.cover in ids)
            if c.get("sky"): q["sky"] = True
            if guess: q["estimated"] = guess
            q["_far"] = max(abs(x), abs(y)) > self.half; out.append(q)
            if q["_far"]: print("  outside the block:", s["id"])
        self.spots = sorted((s for s in out if not s["_far"]), key=lambda s: (not s["_cover"], min(self.order.index(i) if i in self.order else 999 for i in s["photos"])))

    def over(self, name, ids):
        """A view from high above the middle of a wide area. It says nothing about where the photos were taken."""
        x, y = self.cfg.get("look", (0, 0)); yaw = self.cfg.get("view", (self.sun["azimuth"] if isinstance(self.sun, dict) else math.degrees(math.atan2(self.sun[0], self.sun[1]))) + 130) % 360; a = math.radians(yaw); x, y = x - math.sin(a) * 1500, y - math.cos(a) * 1500
        g = np.mgrid[-1:1:21j, -1:1:21j].reshape(2, -1) * 700; top = float(np.percentile(self.at(self.A, x + g[0], y + g[1]), 98)); z = max(top + 300, self.at(self.A, x, y) + 380); mid = self.at(self.A, x + math.sin(a) * 1500, y + math.cos(a) * 1500)
        return dict(id=name, photos=ids, x=x, y=y, z=z, yaw=yaw, pitch=-math.degrees(math.atan2(z - mid, 1500)) + 3, hfov=60., arrive="over", _up=400, _step=0, _ties=None, _clear=.22, _aspect=.66, _cover=self.cover in ids, _far=False)

    def aim(self):
        """Stand every ground spot on the mesh, then turn it so known landmarks fall where they do in the photo."""
        for s in self.spots:
            for m in self.models:       # a photo from the top of a landmark: stand at its edge
                x, y = map(float, self.a.xy(m["lat"], m["lng"])); a = math.radians(s["yaw"])
                if s["_up"] > 50 and s["z"] is None and math.hypot(s["x"] - x, s["y"] - y) < 40: s["x"], s["y"] = x + math.sin(a) * m.get("edge_m", 0), y + math.cos(a) * m.get("edge_m", 0); s["z"] = float(self.at(self.A, x, y)) + s["_up"]
            here = float(self.at(self.A, s["x"], s["y"])) + s["_up"]; inside = next((b.shape for b in self.blocks if s["z"] is None and here < b.top + 1.5 and b.shape.buffer(4).contains(shapely.Point(s["x"], s["y"]))), None)
            if inside is not None:      # a pin on a building: step out of its near side, the way the camera faced
                a = math.radians(s["yaw"]); d = next(d for d in range(1, 400) if all(not b.shape.buffer(4).contains(shapely.Point(s["x"] + math.sin(a) * d, s["y"] + math.cos(a) * d)) for b in self.blocks if here < b.top + 1.5)); d = max(d, s["_step"])
                s["x"] += math.sin(a) * d; s["y"] += math.cos(a) * d; s["estimated"] = sorted({*(s.get("estimated") or []), "x", "y"}); print(f"  {s['id']}: the pin is on a building, moved {d} m off it")
            if s["_up"] < 5 and s["z"] is None and not s["_ties"]:        # nose to a wall, as in a portrait against one: step back until the building is in view
                a = math.radians(s["yaw"]); at = lambda d: shapely.Point(s["x"] + math.sin(a) * d, s["y"] + math.cos(a) * d); near = [b.shape for b in self.blocks if b.top > here - .5 and b.shape.distance(at(0)) < 60]; free = lambda d: all(n.distance(at(d)) > 3 for n in near)
                wall = next((d for d in range(0, 24) if any(n.contains(at(d)) for n in near)), None)
                if wall is not None:
                    back = 0
                    while back < 24 - wall and free(-back - 1): back += 1
                    s["x"], s["y"] = at(-back).x, at(-back).y; s["estimated"] = sorted({*(s.get("estimated") or []), "x", "y"}); print(f"  {s['id']}: a wall {wall} m ahead, moved {back} m back")
            if s["z"] is None: s["z"] = self.ground_at(s["x"], s["y"]) + s["_up"] if s["_up"] < 5 else here
            if not s["_ties"]: continue
            f = .5 / math.tan(math.radians(s["hfov"] / 2)); yaws, ups = [], []
            for u, v, name in s["_ties"]:
                m = self.marks[name]; x, y = map(float, self.a.xy(m["lat"], m["lng"])); d = math.hypot(x - s["x"], y - s["y"]); s["_reach"] = d; top = float(self.at(self.A, x, y)) + m["top_m"] - d * d / 14.65e6
                yaws.append(math.degrees(math.atan2(x - s["x"], y - s["y"])) - math.degrees(math.atan((u - .5) / f))); ups.append(math.degrees(math.atan2(top - s["z"], d)) - math.degrees(math.atan((.5 - v) * s["_aspect"] / f)))
            print(f"  {s['id']}: heading {s['yaw']} -> {[round(v, 2) for v in yaws]}, pitch {[round(v, 2) for v in ups]}"); s["yaw"], s["pitch"] = float(np.mean(yaws)) % 360, float(np.mean(ups))
            s["estimated"] = [e for e in s["estimated"] if e not in ("yaw", "pitch")] or None

    def find_pools(self):
        """Smaller water above or below the main water, the largest first."""
        frame = shapely.box(-self.half + 5, -self.half + 5, self.half - 5, self.half - 5); self.pools = []
        for w in sorted(self.ponds, key=lambda w: -w.area)[:60]:
            for p in shapely.get_parts(w.intersection(frame)):
                if p.geom_type != "Polygon" or p.area < 500: continue
                p = next((q for q in (p.simplify(t) for t in (.6, 1.2, 2.5, 5, 10, 20)) if q.geom_type == "Polygon" and len(q.exterior.coords) <= 200), None)
                if p is not None: p = shapely.geometry.polygon.orient(shapely.Polygon(p.exterior)); self.pools.append(dict(poly=p, z=round(self.height_of(p), 2)))
        self.pools = self.pools[:30]

    def mirrors(self):
        """Which water lies in front of each camera, when it is not the main one."""
        for s in self.spots:
            a = math.radians(s["yaw"]); d = np.arange(4, 1500, 4.); x, y = s["x"] + np.sin(a) * d, s["y"] + np.cos(a) * d; main = np.flatnonzero(self.at(self.sd, x, y) > 0) if self.water else []
            first = min(((np.flatnonzero(k)[0], g) for g in self.pools if (k := shapely.contains_xy(g["poly"], x, y)).any()), key=lambda t: t[0], default=None)
            if first and (not len(main) or first[0] < main[0]): s["mirror"] = first[1]["z"]

    def trail(self):
        """The show line of an air show, or a rocket's path, above the ground it starts from."""
        T = self.place.get("trail")
        if not T: return None
        x0, y0 = map(float, self.a.xy(*T[0][:2])); z0 = max(self.at(self.A, x0, y0), self.base); return dict(kind=self.cfg.get("trail", "smoke"), points=[[round(float(v), 1) for v in (*self.a.xy(a, b), z0 + h)] for a, b, h in T])

    # ---------- files ----------

    def pack(self, h):      # 0.125 m steps, differences along rows, low bytes then high bytes: compresses well
        q = np.round((h - 100) * 8).astype("i4"); d = np.diff(q, axis=1, prepend=0); d[1:, 0] = np.diff(q[:, 0]); z = ((d << 1) ^ (d >> 31)).astype("u2").ravel(); return np.r_[(z & 255).astype("u1"), (z >> 8).astype("u1")].tobytes()

    def run(self, site):
        out = os.path.join(site, "loc", self.story); self.out = out + ".new"; self.files = os.path.join(site, "w", self.story, "new")
        for d in (self.out, self.files): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        self.load(); self.find_pools(); self.find_spots(); self.blocks = city.blocks(self); self.ground(); self.grid(); self.aim(); self.mirrors(); rec, trees = self.trees(); builds = None
        body = b"".join([self.gx.astype("<f4").tobytes(), self.gy.astype("<f4").tobytes(), self.pack(self.H), self.fx.astype("<f4").tobytes(), self.pack(self.FH), rec.tobytes()]); open(f"{self.files}/place.bin", "wb").write(body)
        if self.blocks: raw, builds = city.pack(self.blocks, self); open(f"{self.files}/buildings.bin", "wb").write(raw)
        models = []
        for m in self.models: x, y = map(float, self.a.xy(m["lat"], m["lng"])); models.append(dict(file=landmarks.write(m["name"], m["front"])[0], x=round(x, 2), y=round(y, 2), z=round(self.ground_at(x, y) + m.get("lift_m", 0), 2), yaw=m["front"]))
        names = sorted(os.listdir(self.files)); h = hashlib.sha256(b"".join(open(f"{self.files}/{f}", "rb").read() for f in names)).hexdigest()[:8]; home = os.path.join(site, "w", self.story, h)
        r4 = lambda v: round(float(v), 4); r = lambda v: round(float(v), 2); spots = [{**{k: s[k] for k in ("id", "photos")}, **{k: r(s[k]) for k in ("x", "y", "z", "yaw", "pitch", "hfov")}, **{k: s[k] for k in ("arrive", "mirror", "sky", "estimated") if s.get(k) is not None}} for s in self.spots]
        json.dump(dict(version=2, story=self.story, files=f"/w/{self.story}/{h}/", size_m=self.size, base_m=self.base, grid=[len(self.gx), len(self.gy)], far=dict(n=len(self.fx), size_m=self.far), near=dict(x=self.near[0], y=self.near[1], size_m=self.near[2]),
                       water=self.water, pools=[dict(z=g["z"], ring=[[r(x), r(y)] for x, y in g["poly"].exterior.coords[:-1]]) for g in self.pools], wide=self.wide, sun=self.sun, light=dict(dir=[r4(v) for v in self.light.dir], sun=[r4(v) for v in self.light.warm], sky=[r4(v) for v in self.light.cool]),
                       sky=self.cfg.get("sky", self.light.sky), season=self.season, trees=trees, buildings=builds, models=models, trail=self.trail(), credit=[geo.CREDITS[k] for k in ("heights", "naip", "imagery", "canopy", "osm")], spots=spots), open(f"{self.out}/place.json", "w"), ensure_ascii=False)
        for f in ("poster.webp", "poster-tall.webp"):       # kept from the last bake: they are pictures of the finished scene
            if os.path.exists(f"{out}/{f}"): shutil.copy(f"{out}/{f}", self.out)
        size = lambda p: len(gzip.compress(open(p, "rb").read())) if p.endswith((".bin", ".json")) else os.path.getsize(p); S = {f: size(f"{self.files}/{f}") for f in names}; S["place.json"] = size(f"{self.out}/place.json"); S["landmarks"] = sum(size(site + m["file"]) for m in models)
        for f, v in S.items(): print(f"  {f:18}{v / 1024:7.0f} KB")
        phone = sum(v for f, v in S.items() if "-hd" not in f) / 2 ** 20; computer = sum(v for f, v in S.items() if f not in ("ground.webp", "near.webp")) / 2 ** 20
        print(f"  phone {phone:.2f} MB, computer {computer:.2f} MB, grid {len(self.gx)} x {len(self.gy)}, {trees['count']} trees, {len(self.blocks)} buildings, {len(models)} landmarks, {len(self.pools)} pools")
        if phone > PHONE or computer > COMPUTER: sys.exit(f"over the limit of {PHONE} MB for phones or {COMPUTER} MB for computers; the last good place was kept")
        shutil.rmtree(home, ignore_errors=True); os.replace(self.files, home); [shutil.rmtree(os.path.join(site, "w", self.story, d)) for d in os.listdir(os.path.join(site, "w", self.story)) if d != h]; shutil.rmtree(out, ignore_errors=True); os.replace(self.out, out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("story"); ap.add_argument("--keep", action="store_true", help="keep the downloads for another bake")
    o = ap.parse_args(); b = Bake(o.story); b.run(os.path.normpath(os.path.join(ROOT, "site")))
    if not o.keep: shutil.rmtree(b.a.cache)
