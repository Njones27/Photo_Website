"""Turn one story into a 3D place: python3 scripts/bake/bake.py <album id>

Reads content/locations.json, site/portfolio.js and stories.json. Writes site/loc/<album id>/ in the version 1 format (see README.md).
Sunlight and season are painted into the ground, so files belong to a story, not to a place."""
import argparse, gzip, json, math, os, shutil, sys
from datetime import datetime
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC, distance_transform_edt as EDT, label

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import pins, geo, city

SEA_PIXEL = 36 / 8192     # mm of a full-frame sensor behind one Canon R5 pixel
FAR = 30000
lin = lambda c: (np.asarray(c, float) / 255) ** 2.2


# ---------- light and season ----------

# sun's height in degrees -> direct light, light from the whole sky, how high the baked sun stands
LIGHT = [(-12, (0, 0, 0), (.10, .13, .26), 8),
         (-6, (.10, .07, .09), (.22, .26, .46), 8), (-1.3, (1.9, .98, .64), (.42, .42, .62), 7), (5.7, (4.3, 3.18, 2.02), (.36, .475, .72), 5.7),
         (20, (2.75, 2.3, 1.75), (.31, .39, .56), 20), (45, (1.95, 1.78, 1.52), (.27, .33, .45), 45), (90, (1.9, 1.76, 1.55), (.27, .33, .45), 90)]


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
            q = MC(Hs, [yy + dy * d, xx + dx * d], order=1, mode="nearest"); sh = np.minimum(sh, np.clip(.5 + (Hs + d * px * t - q) / (4 + d * px * .012) / self.soft, 0, 1)); d = d * (1.045 if d > 20 else 1) + step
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


def noise(n, cell, seed):   # smooth value noise, 0..1
    r = np.random.default_rng(seed); k = int(n / cell) + 3; return np.clip(MC(r.random((k, k)), np.mgrid[0:n, 0:n] / cell, order=2, mode="wrap").astype("f4"), 0, 1)


class Bake:
    def __init__(self, story):
        loc, pf = pins.load(); cfg = json.load(open(os.path.join(HERE, "stories.json"))); self.cfg = c = cfg.get(story, {}); self.marks = cfg["landmarks"]
        self.story = story; self.place = next((p for p in loc["places"].values() if story in p["albums"]), None)
        if not self.place: sys.exit(f"{story} has no place in content/locations.json")
        lat, lng = c.get("center", (self.place["lat"], self.place["lng"])); self.size = c.get("size_m", 2 * self.place["radius_m"]); self.half = self.size / 2
        self.data = math.ceil(self.size / 15) * 15; self.a = geo.Area(lat, lng, os.path.join(HERE, "cache", f"{lat}_{lng}_{self.size}"))     # downloads are a touch larger than the block
        self.photos = {p["id"]: p for p in pf["photos"]}; st = pf["stories"][story]; self.cover, self.order = st["cover"], [st["cover"], *st["photos"]]; self.pf = pf
        sun = self.place["albums"][story]["sun"]; assert sun["photo"] == self.cover, "locations.json is out of date: run pins.py sun"
        self.light = Light(sun); self.sun = sun["dir"]; when = datetime.strptime(self.photos[self.cover]["exif"]["taken"], "%Y-%m-%d %H:%M:%S")
        self.season = season(when, lat); self.palette, self.share = SEASONS[self.season]; self.rng = np.random.default_rng(7)
        print(f"{story}: {self.season}, {self.light.sky} light")

    # rasters cover the data square, or the far square; positions are metres from the center
    def at(self, A, X, Y, ext=None, order=1):
        if np.ndim(X) == 0: return float(self.at(A, [X], [Y], ext, order)[0])
        ext = ext or self.data; n = A.shape[0]; return MC(A, [(ext / 2 - np.asarray(Y)) / ext * n - .5, (np.asarray(X) + ext / 2) / ext * n - .5], order=order, mode="nearest")

    def load(self):
        a = self.a; self.A = a.heights(self.data, 5); self.F = a.heights(FAR, 40); self.img = a.imagery(self.data, 16, 8192)      # 16 is the closest zoom the service has
        self.fimg = a.imagery(FAR, 14, 2048); self.can = a.canopy(self.data, 2048); self.ov = a.overture(self.data) if self.cfg.get("buildings", True) else None
        self.find_water()

    def height_of(self, w):
        """The middle height of a shape. One point is not enough: it can land on a bridge."""
        a, b, c, d = np.clip(w.bounds, -self.data / 2, self.data / 2); X, Y = (g.ravel() for g in np.meshgrid(np.linspace(a, c, 40), np.linspace(b, d, 40))); k = shapely.contains_xy(w, X, Y)
        if not k.any(): p = w.representative_point(); X, Y, k = np.array([p.x]), np.array([p.y]), np.array([True])
        return float(np.median(self.at(self.A, X[k], Y[k])))

    def find_water(self):
        A = self.A; self.ponds = []; v, k = np.unique(np.round(A / .1).astype(int), return_counts=True); best = None
        base = np.median(A[abs(A - v[k.argmax()] * .1) < .1]); flat = abs(A - base) < .12; lab, m = label(flat); size = np.bincount(lab.ravel()); size[0] = 0
        keep = np.flatnonzero(size > 4000); flat = np.isin(lab, keep[np.argsort(size[keep])[::-1][:4]])
        if self.ov:
            shapes = city.water(self.ov["water"], self.a); poly = self.raster([(w, 1.) for w in shapes], len(A), self.data) > 0
            if poly.mean() > .01:
                base = float(np.median(A[poly])); level = lambda w: abs(self.height_of(w) - base) < 1.5
                self.ponds = [w for w in shapes if w.area > 60 and not level(w)]; flat = (self.raster([(w, 1.) for w in shapes if level(w)], len(A), self.data) > 0) & (abs(A - base) < 2.5)
        self.wet = flat if flat.mean() > .01 else np.zeros_like(flat); self.water = bool(self.wet.any())
        self.base = round(float(base), 2) if self.water else round(float(A.min()), 2)
        self.sd = (EDT(self.wet) - EDT(~self.wet)) * 5 if self.water else np.full_like(A, -999.)    # metres inside the water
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

    def patch(self, x0, y1, size, n, seed, name, q):
        c = (np.arange(n) + .5) * size / n; X, Y = x0 + c[None, :].repeat(n, 0), y1 - c[:, None].repeat(n, 1); px = size / n; k = 8192 / self.data; o = self.data / 2
        rgb = np.array(self.img.resize((n, n), Image.LANCZOS, box=((x0 + o) * k, (o - y1) * k, (x0 + size + o) * k, (o - y1 + size) * k))); h = self.at(self.A, X, Y)
        depth = self.at(self.sd, X, Y); w = np.clip(depth / px + .5, 0, 1); tall = self.at(self.can, X, Y); B = self.raster([(b.shape, b.top) for b in self.blocks], n, size, x0, y1)
        if self.ov: forest = G(np.clip((tall - 2.5) / 2.5, 0, 1), .8)
        else:       # open country: the darkness of the green says more than satellite tree heights
            f = rgb.astype("f4"); lum = f @ [.3, .59, .11]; forest = G(np.clip((f[..., 1] - np.maximum(f[..., 0], f[..., 2]) * .98) / 10, 0, 1) * np.clip((150 - lum) / 40, 0, 1), 1.2)
        forest = forest * (1 - w) * (B <= 0); alb = self.paint(rgb, forest, px, seed)
        crown = forest * (np.clip(tall, 4, 25) * .8 if self.ov else 13 + (5 * noise(n, max(8 / px, 1.01), seed + 9) if px < 6 else 0)); H = h + np.maximum(G(crown, .6), 0)
        direct, amb, sh = self.light.shade(np.maximum(H, B), px, self.base, 120 if not self.blocks else 45)
        lit = self.light.mix(alb, direct, amb)
        if self.water:
            rim = np.exp(-(np.clip(-depth, 0, 99) / 7) ** 2) * (1 - w) * (0 if self.ov else .65); lit = lit * (1 - rim[..., None]) + rim[..., None] * self.light.mix(np.broadcast_to(lin([168, 146, 112]), lit.shape), direct, amb)
            lit = lit * (1 - w[..., None]) + w[..., None] * self.deep()
        if self.ponds: p = G(self.raster([(g, 1.) for g in self.ponds], n, size, x0, y1), .6)[..., None] * .85; lit = lit * (1 - p) + p * self.deep() * 1.6      # pools above the main water are only painted
        Image.fromarray(tone(lit)).save(f"{self.out}/{name}.webp", quality=q, method=6); return forest, sh

    def deep(self): return np.array([.012, .035, .075]) * float(np.clip(self.light.cool[2] / .72, .3, 1))

    def ground(self):
        self.f0, self.sh0 = self.patch(-self.half, self.half, self.size, 2048, 11, "ground", self.cfg.get("quality", [72, 74])[0]); self.near = self.cfg.get("near")
        if not self.near:
            S = [s for s in self.spots if not s.get("_far")]; xs, ys = [s["x"] for s in S], [s["y"] for s in S]; side = min(self.size * .5, max(2400, max(max(xs) - min(xs), max(ys) - min(ys)) + 900))
            fit = lambda v: min(max(v, -self.half + side / 2), self.half - side / 2); look = math.radians(self.spots[0]["yaw"]); reach = 300 if len(S) == 1 else 0
            self.near = [round(fit((max(xs) + min(xs)) / 2 + math.sin(look) * reach) - side / 2), round(fit((max(ys) + min(ys)) / 2 + math.cos(look) * reach * .3) + side / 2), round(side)]
        self.f1, self.sh1 = self.patch(*self.near, 2048, 31, "near", self.cfg.get("quality", [72, 74])[1])
        if self.water:
            n = 1024; c = (np.arange(n) + .5) * self.size / n - self.half; X, Y = np.meshgrid(c, -c)
            Image.fromarray(np.clip(128 + self.at(self.sd, X, Y) * 2.2, 0, 255).astype("u1")).save(f"{self.out}/water.png", optimize=True)
        n = 1024; px = FAR / n; c = (np.arange(n) + .5) * px - FAR / 2; X, Y = np.meshgrid(c, -c); h = self.at(self.F, X, Y, FAR); rgb = np.array(self.fimg.resize((n, n), Image.LANCZOS))
        f = rgb.astype("f4"); forest = G(np.clip((f[..., 1] - np.maximum(f[..., 0], f[..., 2]) * .98) / 10, 0, 1) * np.clip((150 - f @ [.3, .59, .11]) / 40, 0, 1), 1.2)
        d, amb, _ = self.light.shade(h + forest * 13, px, float(h.min()), 300); lit = self.light.mix(self.paint(rgb, forest, px, 51), d, amb)
        if self.water: w = G((abs(h - self.base) < (.6 if self.ov else .3)).astype("f4"), .6)[..., None]; lit = lit * (1 - w) + w * self.deep() * [1.7, 1.7, 1.6]
        Image.fromarray(tone(lit)).save(f"{self.out}/far.webp", quality=66, method=6)

    # ---------- the ground's shape ----------

    def grid(self):
        E = self.half; relief = float(np.percentile(self.A, 98) - np.percentile(self.A, 2)); steps = (9, 28) if relief > 60 else (16, 48)
        fx0, fy0, fx1, fy1 = self.cfg.get("fine") or [self.near[0] + 300, self.near[1] - self.near[2] + 300, self.near[0] + self.near[2] - 300, self.near[1] - 300]
        def axis(lo, hi):
            m = list(np.arange(max(lo, -E + 1), min(hi, E - 1), steps[0])); l, r = [m[0]], [m[-1]]
            while l[0] > -E: l.insert(0, max(-E, l[0] - min(steps[1], steps[0] + (m[0] - l[0]) * .02)))
            while r[-1] < E: r.append(min(E, r[-1] + min(steps[1], steps[0] + (r[-1] - m[-1]) * .02)))
            a = l[:-1] + m + r[1:]
            if len(a) % 2 == 0: a.insert(-1, (a[-1] + a[-2]) / 2)       # an odd number of lines, so phones can take every other one
            return np.array(a, "f4")
        self.gx, self.gy = axis(fx0, fx1), axis(fy0, fy1); X, Y = np.meshgrid(self.gx, self.gy); wet = self.at(self.sd, X, Y); h = self.at(self.A, X, Y)
        if not self.ov: h = h + self.at(self.f0, X, Y, self.size) * 10 * (wet < -5)      # forests stand on the terrain itself
        self.H = np.where(wet > 3, self.base - 6, np.where(wet > 0, np.minimum(h, self.base - 1), h)); self.fx = np.linspace(-FAR / 2, FAR / 2, 241); X, Y = np.meshgrid(self.fx, self.fx); self.FH = self.at(self.F, X, Y, FAR) + (0 if self.ov else 9)

    def ground_at(self, x, y):
        """Height of the drawn mesh, so nobody stands under it."""
        i = min(max(np.searchsorted(self.gx, x) - 1, 0), len(self.gx) - 2); j = min(max(np.searchsorted(self.gy, y) - 1, 0), len(self.gy) - 2)
        return float(max(self.H[j:j + 2, i:i + 2].max(), self.at(self.A, x, y)))

    def clear(self, T):
        """Trees that would stand in front of what a photo shows clearly are left out."""
        ok = np.ones(len(T), bool); base = self.at(self.A, T[:, 1], T[:, 2]); tall = self.at(self.can, T[:, 1], T[:, 2])
        for s in [s for s in self.spots if self.ov and s["_up"] < 5]:
            dx, dy = T[:, 1] - s["x"], T[:, 2] - s["y"]; d = np.hypot(dx, dy) + .1; off = np.abs((np.degrees(np.arctan2(dx, dy)) - s["yaw"] + 540) % 360 - 180); vfov = s["hfov"] * s["_aspect"]
            near = d < (s["_reach"] if s["_ties"] else 130); wide = s["hfov"] / 2 + np.degrees(np.arctan(8 / d))
            ok &= ~(near & (off < wide) & (np.degrees(np.arctan2(base + np.maximum(tall, 6) * 1.1 - s["z"], d)) > s["pitch"] - s["_clear"] * vfov)) & (d > 9)
        return ok

    def trees(self, most=34000):
        N, T, seen = self.near, [], set(); rng = self.rng; inn = lambda x, y, A: MC(A, [(N[1] - y) / N[2] * 2048 - .5, (x - N[0]) / N[2] * 2048 - .5], order=1, mode="constant", cval=0)
        for s in self.spots if self.ov else [s for s in self.spots if not s.get("estimated")]:
            n = 150000; far = 900 if not self.ov else 1500; yaw = math.radians(s["yaw"]); ang = yaw + rng.uniform(-1, 1, n) * math.pi; r = np.sqrt(rng.random(n)) * far + 8
            ahead = np.abs((ang - yaw + math.pi) % (2 * math.pi) - math.pi) < math.radians(62); x, y = s["x"] + np.sin(ang) * r, s["y"] + np.cos(ang) * r
            ok = (inn(x, y, self.f1) > .45) & (ahead | (r < 330)); x, y, r = x[ok], y[ok], r[ok]
            for i in np.argsort(r):
                cell = 6.2 if r[i] < 260 else 8.2 if r[i] < 520 else 11; key = (round(x[i] / cell), round(y[i] / cell), cell)
                if key not in seen: seen.add(key); T.append((r[i], x[i], y[i], cell))
        if self.ov:         # parks and streets on the rest of the block, so the city is green from above too
            n = 400000; x, y = rng.uniform(-self.half, self.half, (2, n)); ok = self.at(self.f0, x, y, self.size) > .5
            for a, b in zip(x[ok], y[ok]):
                key = (round(a / 11), round(b / 11), 11)
                if key not in seen: seen.add(key); T.append((5000 + rng.random(), a, b, 11))
        T.sort(); T = np.array(T); T = T[self.clear(T)][:most]; x, y = T[:, 1], T[:, 2]; o = self.cfg.get("tree_origin", [0, 0]); z = self.at(self.A, x, y); z0 = math.floor(z.min())
        if self.ov: size = np.clip(self.at(self.can, x, y) * rng.normal(.42, .06, len(T)), 2.5, 9)
        else: size = np.clip(T[:, 3] * rng.normal(1.12, .2, len(T)), 4, 15)
        lit = np.where(inn(x, y, np.ones((2048, 2048))) > .5, inn(x, y, self.sh1), self.at(self.sh0, x, y, self.size)); pick = rng.choice(7, len(T), p=np.array(self.share) / sum(self.share))
        rec = np.zeros(len(T), dtype=[("x", "<i2"), ("y", "<i2"), ("z", "<u2"), ("s", "u1"), ("c", "u1")])
        rec["x"], rec["y"], rec["z"], rec["s"], rec["c"] = np.round((x - o[0]) * 8), np.round((y - o[1]) * 8), np.round((z - z0) * 32), np.round(size * 16), pick * 32 + np.round(np.clip(lit, 0, 1) * 31)
        return rec, dict(count=len(T), origin=o, z0=z0, palette=[[round(float(v), 4) for v in lin(p)] for p in self.palette])

    # ---------- where the camera was ----------

    def find_spots(self):
        out = []
        for s in self.place["spots"]:
            if s["album"] != self.story or s["lat"] is None: continue
            c = self.cfg.get("spots", {}).get(s["id"], {}); ids = [p["id"] for p in pins.photos_at(s, self.place, self.pf)]; ids.sort(key=lambda i: self.order.index(i) if i in self.order else 999)
            lead = self.photos[c.get("lead", ids[0])]; x, y = map(float, self.a.xy(c.get("lat", s["lat"]), c.get("lng", s["lng"]))); guess = ["x", "y"] if s["pin"] == "estimate" else []; drone = s["height_from"] == "takeoff"
            if "x" in c: q = {k: c[k] for k in ("x", "y", "z", "yaw", "pitch", "hfov")}
            else:
                q = dict(x=x, y=y, z=None, yaw=s["heading"], pitch=c.get("pitch", s.get("pitch", 0)))
                if "hfov" in c: q["hfov"] = c["hfov"]
                elif drone: q["hfov"] = 71.6 if lead["exif"]["focal"] < 10 else 29.
                else: q["hfov"] = math.degrees(2 * math.atan(lead["w"] * SEA_PIXEL / 2 / lead["exif"]["focal"]))     # counts pixels, so a crop narrows the view
                if drone: q["z"] = self.cfg["takeoff_m"] + s["height_m"]; guess += ["z", "yaw"]
                else: guess += ["yaw"] * (s["heading_from"] != "drone") + ["pitch"] + ["hfov"] * ("hfov" in c)
            q.update(id=s["id"], photos=ids, _up=s["height_m"], _step=c.get("step_m", 0), _ties=c.get("ties"), _clear=c.get("clear", .22), _aspect=lead["h"] / lead["w"], _cover=self.cover in ids)
            if c.get("sky"): q["sky"] = True
            if guess: q["estimated"] = guess
            q["_far"] = max(abs(x), abs(y)) > self.half; out.append(q)
            if q["_far"]: print("  outside the block:", s["id"])
        self.spots = sorted((s for s in out if not s["_far"]), key=lambda s: (not s["_cover"], min(self.order.index(i) if i in self.order else 999 for i in s["photos"])))

    def aim(self):
        """Stand every ground spot on the mesh, then turn it so known landmarks fall where they do in the photo."""
        for s in self.spots:
            inside = next((b.shape for b in self.blocks if s["_up"] < 5 and s["z"] is None and b.shape.buffer(4).contains(shapely.Point(s["x"], s["y"]))), None)
            if inside is not None:      # a pin on a building: step out of its near side, the way the camera faced
                a = math.radians(s["yaw"]); d = next(d for d in range(1, 400) if all(not b.shape.buffer(4).contains(shapely.Point(s["x"] + math.sin(a) * d, s["y"] + math.cos(a) * d)) for b in self.blocks)); d = max(d, s["_step"])
                s["x"] += math.sin(a) * d; s["y"] += math.cos(a) * d; s["estimated"] = sorted({*(s.get("estimated") or []), "x", "y"}); print(f"  {s['id']}: the pin is on a building, moved {d} m off it")
            if s["z"] is None: s["z"] = self.ground_at(s["x"], s["y"]) + s["_up"]
            if not s["_ties"]: continue
            f = .5 / math.tan(math.radians(s["hfov"] / 2)); yaws, ups = [], []
            for u, v, name in s["_ties"]:
                m = self.marks[name]; x, y = map(float, self.a.xy(m["lat"], m["lng"])); d = math.hypot(x - s["x"], y - s["y"]); s["_reach"] = d; top = float(self.at(self.A, x, y)) + m["top_m"] - d * d / 14.65e6
                yaws.append(math.degrees(math.atan2(x - s["x"], y - s["y"])) - math.degrees(math.atan((u - .5) / f))); ups.append(math.degrees(math.atan2(top - s["z"], d)) - math.degrees(math.atan((.5 - v) * s["_aspect"] / f)))
            print(f"  {s['id']}: heading {s['yaw']} -> {[round(v, 2) for v in yaws]}, pitch {[round(v, 2) for v in ups]}"); s["yaw"], s["pitch"] = float(np.mean(yaws)) % 360, float(np.mean(ups))
            s["estimated"] = [e for e in s["estimated"] if e not in ("yaw", "pitch")] or None

    # ---------- files ----------

    def pack(self, h):      # 0.125 m steps, differences along rows, low bytes then high bytes: compresses well
        q = np.round((h - 100) * 8).astype("i4"); d = np.diff(q, axis=1, prepend=0); d[1:, 0] = np.diff(q[:, 0]); z = ((d << 1) ^ (d >> 31)).astype("u2").ravel(); return np.r_[(z & 255).astype("u1"), (z >> 8).astype("u1")].tobytes()

    def run(self, out):
        self.out = out + ".new"; shutil.rmtree(self.out, ignore_errors=True); os.makedirs(self.out); self.load(); self.find_spots(); self.blocks = city.blocks(self) if self.ov else []
        self.ground(); self.grid(); self.aim(); rec, trees = self.trees()
        body = b"".join([self.gx.astype("<f4").tobytes(), self.gy.astype("<f4").tobytes(), self.pack(self.H), self.fx.astype("<f4").tobytes(), self.pack(self.FH), rec.tobytes()]); open(f"{self.out}/place.bin", "wb").write(body)
        credit = [geo.CREDITS["heights"], geo.CREDITS["imagery"]] + ([geo.CREDITS["canopy"], geo.CREDITS["osm"]] if self.ov else []); builds = None
        if self.blocks: raw, builds = city.pack(self.blocks, self); open(f"{self.out}/buildings.bin", "wb").write(raw)
        r4 = lambda v: round(float(v), 4); r = lambda v: round(float(v), 2); spots = [{**{k: s[k] for k in ("id", "photos")}, **{k: r(s[k]) for k in ("x", "y", "z", "yaw", "pitch", "hfov")}, **{k: s[k] for k in ("sky", "estimated") if s.get(k)}} for s in self.spots]
        json.dump(dict(version=1, story=self.story, size_m=self.size, base_m=self.base, grid=[len(self.gx), len(self.gy)], far=dict(n=len(self.fx), size_m=FAR), near=dict(x=self.near[0], y=self.near[1], size_m=self.near[2]),
                       water=self.water, sun=self.sun, light=dict(dir=[r4(v) for v in self.light.dir], sun=[r4(v) for v in self.light.warm], sky=[r4(v) for v in self.light.cool]), sky=self.light.sky, season=self.season, trees=trees, buildings=builds, credit=credit, spots=spots), open(f"{self.out}/place.json", "w"), ensure_ascii=False)
        for f in ("poster.webp", "poster-tall.webp"):       # kept from the last bake: they are pictures of the finished scene
            if os.path.exists(f"{out}/{f}"): shutil.copy(f"{out}/{f}", self.out)
        shutil.rmtree(out, ignore_errors=True); os.replace(self.out, out); total = 0
        for f in sorted(os.listdir(out)):
            b = open(f"{out}/{f}", "rb").read(); z = len(gzip.compress(b)) if f.endswith((".bin", ".json")) else len(b); total += 0 if f.startswith("poster") else z; print(f"  {f:18}{z / 1024:7.0f} KB")
        print(f"  {'without posters':18}{total / 1024:7.0f} KB, grid {len(self.gx)} x {len(self.gy)}, {trees['count']} trees, {len(self.blocks)} buildings")
        if total > 3 * 2 ** 20: sys.exit("over the 3 MB limit")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("story"); ap.add_argument("--keep", action="store_true", help="keep the downloads for another bake")
    o = ap.parse_args(); b = Bake(o.story); b.run(os.path.normpath(os.path.join(ROOT, "site", "loc", o.story)))
    if not o.keep: shutil.rmtree(b.a.cache)
