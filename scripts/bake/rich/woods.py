"""The forest of a place in open country, for its script in places/: gives the baked trees the colors and kinds in the photos and writes WORK/trees.bin and palette.json, which pack.py uses.
Settings are `forest` in places/<id>.json: palette and mix (names with red, green and blue, and how common each is; neighbours in the list grow side by side, `top` is the mix higher up,
`from` where that starts, in metres above the sea), bare and thin (share of trees without leaves and with few), pines, kind (3 pine, 2 fir). The page draws it with `rich.forest`, see README.md."""
import json, math
import numpy as np, shapely
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from data import CFG, HALF, P, S, WORK, b, dem
import paths

REC = np.dtype([("x", "<i2"), ("y", "<i2"), ("z", "<u2"), ("h", "u1"), ("w", "u1"), ("f", "u1"), ("c", "u1")]); F = CFG.get("forest", {}); NAMES = list(F.get("mix", {}))
t_ = P["trees"]; q = np.frombuffer(b, REC, offset=len(b) - t_["count"] * 10)
T = dict(x=q["x"] / 4 + t_["origin"][0], y=q["y"] / 4 + t_["origin"][1], h=q["h"] / 4., w=q["w"] / 8., form=(q["f"] >> 5).astype(int), color=(q["c"] >> 5).astype(int), light=(q["c"] & 31).astype(int))
WET = np.asarray(Image.open(S + "water.png")).astype(float) if P["water"] else None


def wet(x, y):
    """Metres inside the edge of the water, less than 0 on land."""
    if WET is None: return np.full(np.shape(x), -99.)
    x, y = np.atleast_1d(x), np.atleast_1d(y); n = len(WET); s = P["size_m"]; return (map_coordinates(WET, [(HALF - np.asarray(y, float)) / s * n - .5, (np.asarray(x, float) + HALF) / s * n - .5], order=1, mode="nearest") - 128) / 2.2


def drifts(r, m, N=1024):
    """Even noise from 0 to 1 in lumps of about m metres, read at any x and y."""
    f = gaussian_filter(r.standard_normal((N, N)), m / (2 * HALF) * N, mode="wrap"); f = np.argsort(np.argsort(f.ravel())).reshape(N, N) / N ** 2
    return lambda x, y: map_coordinates(f, [(HALF - np.asarray(y)) / (2 * HALF) * N, (np.asarray(x) + HALF) / (2 * HALF) * N], order=1, mode="nearest")


def paint(x, y, h0, r, D):
    """A color for each tree: drifts across the hill, and single trees that differ."""
    e = np.clip((h0 - F.get("from", 1e9)) / F.get("over", 300), 0, 1)[:, None]; low, top = (np.array([m.get(k, 0) for k in NAMES], float) for m in (F["mix"], F.get("top", F["mix"]))); W = low / low.sum() * (1 - e) + top / top.sum() * e; W = np.cumsum(W, 1)
    u = .5 + (D[0](x, y) - .5) * .5 + (D[1](x, y) - .5) * .4 + r.normal(0, F.get("apart", .26), len(x)); return u, W, e[:, 0]


def grow(clear=(), extra=(), seed=11):
    """clear: outlines without trees. extra: trees planted by hand, before all others: (x, y, height, width, form, name of the color, light 0 to 31)."""
    global T, HAND
    HAND = len(extra); r = np.random.default_rng(seed); n = len(T["x"]); x, y = T["x"], T["y"]; z = dem(x, y); D = [drifts(r, 150), drifts(r, 45)]; lone = drifts(r, 100); wood = drifts(r, 130); broad = T["form"] <= 1; green = NAMES.index("pine")
    u, W, e = paint(x, y, z, r, D); u = np.argsort(np.argsort(u)) / n; pick = np.minimum((u[:, None] > W).sum(1), len(NAMES) - 1); T["color"] = np.where(broad | (T["form"] >= 5), pick, green)
    near = np.clip(lone(x, y) * 2 - .3, .1, 1.7); v = r.random(n); bare = broad & (v < (F.get("bare", .05) * (1 - e) + F.get("bare_top", F.get("bare", .05)) * e) * near); thin = broad & ~bare & (r.random(n) < (F.get("thin", .10) * (1 - e) + F.get("thin_top", F.get("thin", .10)) * e) * near); T["form"][bare] = 5; T["form"][thin] = 7
    pines = broad & ~bare & ~thin & (r.random(n) < (F.get("pines", .05) * (1 - e) + F.get("pines_top", F.get("pines", .05)) * e) * 2 * wood(x, y)); T["form"][pines] = np.where(e[pines] > .5, F.get("kind_top", F.get("kind", 3)), F.get("kind", 3)); T["color"][pines] = green
    s = r.uniform(.82, 1.18, n); T["h"] = np.where(T["h"] > 6, T["h"] * s, T["h"]); c = F.get("crown", 1.12); T["w"] = np.where(T["form"] <= 1, np.clip(T["w"] * c, T["h"] * .42, T["h"] * .95), T["w"]); T["w"][pines] = T["h"][pines] * .46
    gone = shapely.union_all([shapely.Polygon(q) for q in clear] + [g.buffer(1.4) for g in paths.make()[0]]); shapely.prepare(gone); ok = ~shapely.contains_xy(gone, x, y) & ~np.isin(np.arange(n), []); T["z"] = z; T["vary"] = r.integers(0, 32, n)
    T = {k: v[ok] for k, v in T.items()}; print("trees", n, "off roads and clearings", int((~ok).sum()), "bare", int(bare.sum()), "thin", int(thin.sum()), "pines", int(pines.sum()))
    if len(extra):
        A = list(zip(*extra)); m = len(extra); new = dict(x=np.array(A[0], float), y=np.array(A[1], float), h=np.array(A[2], float), w=np.array(A[3], float), form=np.array(A[4]), color=np.array([NAMES.index(k) for k in A[5]]), light=np.array(A[6]), vary=r.integers(0, 32, m)); new["z"] = dem(new["x"], new["y"]); T = {k: np.concatenate([new[k], T[k]]) for k in T}


def seen(x, y, lift=12., wider=8.):
    """How far each point is from the nearest photo spot that has it in its picture, over the hills between them. Infinite where no picture shows it."""
    best = np.full(len(x), np.inf); h = dem(x, y) + lift; t = np.linspace(.04, .96, 22)[:, None]
    for s in P["spots"]:
        dx, dy = x - s["x"], y - s["y"]; d = np.hypot(dx, dy); on = np.abs((np.degrees(np.arctan2(dx, dy)) - LOOK.get(s["id"], s["yaw"]) + 540) % 360 - 180) < s["hfov"] / 2 + wider; i = np.nonzero(on & (d < best))[0]
        if not len(i): continue
        X, Y = s["x"] + dx[i] * t, s["y"] + dy[i] * t; clear = (dem(X.ravel(), Y.ravel()).reshape(X.shape) + 6 < s["z"] + (h[i] - s["z"]) * t).all(0); i = i[clear]; best[i] = d[i]
    return best


HAND = 0      # how many trees at the front of the list were planted by hand
LOOK = {}      # headings that a place script has measured again


def reach_out(clear=(), most=60000, near=420., reach=4300., gap=8.5, dark=118, seed=5):
    """Takes trees that no picture shows and plants the far hills with them, where the picture from the air shows woods. Farther trees stand wider apart and are drawn wider. Phones load the first ones, so what is close and in view comes first, and then an even part of all the rest."""
    global T
    r = np.random.default_rng(seed); at = np.array([(s["x"], s["y"]) for s in P["spots"]]); away = lambda x, y: np.min([np.hypot(x - a, y - b) for a, b in at], 0); im = np.asarray(Image.open(S + "ground-hd.webp").convert("RGB")).astype("f4") @ np.array([.3, .6, .1], "f4"); im = gaussian_filter(im, 2.5); n = len(im)
    K = np.asarray(Image.open(WORK + "/kind.png")); b_ = P["near"]; u_ = lambda x, y: (((b_["y"] - y) / b_["size_m"] * len(K)).astype(int), ((x - b_["x"]) / b_["size_m"] * len(K)).astype(int)); inside = lambda x, y: (x > b_["x"]) & (x < b_["x"] + b_["size_m"]) & (y < b_["y"]) & (y > b_["y"] - b_["size_m"]); kind = lambda x, y: K[tuple(np.clip(v, 0, len(K) - 1) for v in u_(x, y))]
    keep = shapely.union_all([g.buffer(3) for g in paths.make()[0]] + [shapely.Polygon(q) for q in clear]); shapely.prepare(keep); C = []
    for lo, hi, k in ((650, 1100, 1.35), (1100, 1800, 1.8), (1800, 2800, 2.6), (2800, reach, 3.6)):
        c = at.mean(0); u = np.arange(-reach - 900, reach + 900, gap * k); x, y = (v.ravel() for v in np.meshgrid(u, u)); x, y = x + c[0] + r.uniform(-.45, .45, len(x)) * gap * k, y + c[1] + r.uniform(-.45, .45, len(y)) * gap * k; d = away(x, y); ok = (d >= lo) & (d < hi) & (np.abs(x) < HALF - 60) & (np.abs(y) < HALF - 60); x, y = x[ok], y[ok]
        v = im[np.clip(((HALF - y) / (2 * HALF) * n).astype(int), 0, n - 1), np.clip(((x + HALF) / (2 * HALF) * n).astype(int), 0, n - 1)]; ok = np.where(inside(x, y), kind(x, y) == 2, v < dark) & (wet(x, y) < -9) & ~shapely.contains_xy(keep, x, y); C.append(np.c_[x[ok], y[ok], np.full(ok.sum(), k)])
    C = np.concatenate(C); d = seen(C[:, 0], C[:, 1]); C, d = C[np.isfinite(d)], d[np.isfinite(d)]; e = away(T["x"], T["y"]); stay = (e < 650) | (r.random(len(e)) < .12) | (np.arange(len(e)) < HAND); T = {k: v[stay] for k, v in T.items()}; old = shapely.STRtree(shapely.points(np.c_[T["x"], T["y"]])); far_ = old.query_nearest(shapely.points(C[:, :2]), return_distance=True, all_matches=False)[1]; ok = far_ > gap * .55 * C[:, 2]; C, d = C[ok], d[ok]
    big = np.nonzero(T["h"] > 9)[0]; pick = r.choice(big, len(C)); height = dem(T["x"][big], T["y"][big]) if "from" in F else None; 
    if height is not None: o = np.argsort(height); at_ = np.searchsorted(height[o], dem(C[:, 0], C[:, 1])) + r.integers(-250, 251, len(C)); pick = big[o[np.clip(at_, 0, len(big) - 1)]]      # with the colors of the height they grow at
    e = away(T["x"], T["y"]); q = seen(T["x"], T["y"]); score = np.where(np.isfinite(q), np.minimum(q, np.where(e < near, e, 1e9)), np.where(e < near, 900 + 2 * e, 1e5 + e)); down = [(s["x"], s["y"]) for s in P["spots"] if s["pitch"] < -60]; score = np.where(np.min([np.full(len(e), 1e9)] + [np.hypot(T["x"] - a, T["y"] - b) for a, b in down], 0) < 160, e, score); wide = 1 + (C[:, 2] - 1) * .72
    new = {k: v[pick].copy() for k, v in T.items()}; new["x"], new["y"] = C[:, 0], C[:, 1]; new["z"] = dem(C[:, 0], C[:, 1]); new["w"] = new["w"] * wide; new["h"] = new["h"] * (1 + (wide - 1) * .22); T = {k: np.concatenate([T[k], new[k]]) for k in T}; score = np.concatenate([score, d]); i = np.argsort(score, kind="stable")[:most]; k = int(CFG.get("phone", {}).get("trees", 26000) * .56); i = np.r_[i[:k], i[k:][r.permutation(len(i) - k)]]; print("far hills", len(C), "new trees, kept", int((i >= len(e)).sum()), "of", most, "the last one", round(float(score[i].max())), "m away"); T = {k: v[i] for k, v in T.items()}


def beyond(x0, y0, z0, yaw, wide, colors, start, end=11000., step=.22, rise=.15, first=.35, seed=6):
    """Trees on the hills outside the square, as one spot sees them: from x0, y0, z0 (above the sea) it plants up every slope in view, evenly over the picture, so the far ones are wide and stand for many. colors(metres away, random number): (name, light 0 to 31). They come after `first` of what a phone loads."""
    global T
    from hills import coarse, height
    r = np.random.default_rng(seed); D = np.geomspace(100, end, 900); N = []; e_ = P["far"]["size_m"] / 2 - 150
    for a in np.radians(np.arange(yaw - wide, yaw + wide, step)):
        thin = min(1., (wide - abs(math.degrees(a) - yaw)) / 7); a += math.radians(r.uniform(-.4, .4) * step); X, Y = x0 + math.sin(a) * D, y0 + math.cos(a) * D; Z = np.maximum(height(X, Y), coarse(X, Y)) + 2; up = np.degrees(np.arctan2(Z - z0, D)); last, s0 = up[D < start(a)].max(), rise * r.random()
        for x, y, z, u, d in zip(X, Y, Z, up, D):
            if d > start(a) and u > last + s0 and r.random() < thin * min(1., (end - d) / 2500 + .1) and abs(x) < e_ and abs(y) < e_: last, s0 = u, rise * r.uniform(.7, 1.3); N.append((x, y, z, max(13., min(44., d * .0062)) * r.uniform(.8, 1.2), min(31.5, max(9., d * .0085) * r.uniform(.8, 1.25)), r.choice([0, 1, 5], p=[.6, .26, .14]), *(lambda c: (NAMES.index(c[0]), c[1]))(colors(d, r.random())), r.integers(0, 32)))
    N = np.array(N); new = dict(zip(("x", "y", "z", "h", "w", "form", "color", "light", "vary"), N.T)); k = int(CFG.get("phone", {}).get("trees", 26000) * first); T = {q: np.concatenate([T[q][:k], new[q].astype(T[q].dtype), T[q][k:]]) for q in T}; print("beyond the square", len(N), "trees")


def save(most=60000):
    A = {k: v[:most] for k, v in T.items()}; per = 4 if max(np.abs(A["x"] - t_["origin"][0]).max(), np.abs(A["y"] - t_["origin"][1]).max()) < 8190 else 2; json.dump(per, open(WORK + "/per.json", "w")); o = np.zeros(len(A["x"]), REC); o["x"], o["y"] = np.round((A["x"] - t_["origin"][0]) * per), np.round((A["y"] - t_["origin"][1]) * per); o["z"] = np.round(np.maximum(A["z"] - t_["z0"], 0) * 32); o["h"], o["w"] = np.clip(np.round(A["h"] * 4), 1, 255), np.clip(np.round(A["w"] * 8), 1, 255); o["f"], o["c"] = A["form"] << 5 | A["vary"], A["color"] << 5 | A["light"]
    open(WORK + "/trees.bin", "wb").write(o.tobytes()); json.dump([F["palette"][k] for k in NAMES], open(WORK + "/palette.json", "w")); print("forest", len(o))
