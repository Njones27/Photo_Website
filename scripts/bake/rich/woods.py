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
    n = len(WET); s = P["size_m"]; return (map_coordinates(WET, [(HALF - np.asarray(y, float)) / s * n - .5, (np.asarray(x, float) + HALF) / s * n - .5], order=1, mode="nearest") - 128) / 2.2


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
    global T
    r = np.random.default_rng(seed); n = len(T["x"]); x, y = T["x"], T["y"]; z = dem(x, y); D = [drifts(r, 150), drifts(r, 45)]; lone = drifts(r, 100); wood = drifts(r, 130); broad = T["form"] <= 1; green = NAMES.index("pine")
    u, W, e = paint(x, y, z, r, D); u = np.argsort(np.argsort(u)) / n; pick = np.minimum((u[:, None] > W).sum(1), len(NAMES) - 1); T["color"] = np.where(broad | (T["form"] >= 5), pick, green)
    near = np.clip(lone(x, y) * 2 - .3, .1, 1.7); v = r.random(n); bare = broad & (v < (F.get("bare", .05) * (1 - e) + F.get("bare_top", F.get("bare", .05)) * e) * near); thin = broad & ~bare & (r.random(n) < (F.get("thin", .10) * (1 - e) + F.get("thin_top", F.get("thin", .10)) * e) * near); T["form"][bare] = 5; T["form"][thin] = 7
    pines = broad & ~bare & ~thin & (r.random(n) < (F.get("pines", .05) * (1 - e) + F.get("pines_top", F.get("pines", .05)) * e) * 2 * wood(x, y)); T["form"][pines] = np.where(e[pines] > .5, F.get("kind_top", F.get("kind", 3)), F.get("kind", 3)); T["color"][pines] = green
    s = r.uniform(.82, 1.18, n); T["h"] = np.where(T["h"] > 6, T["h"] * s, T["h"]); c = F.get("crown", 1.12); T["w"] = np.where(T["form"] <= 1, np.clip(T["w"] * c, T["h"] * .42, T["h"] * .95), T["w"]); T["w"][pines] = T["h"][pines] * .46
    gone = shapely.union_all([shapely.Polygon(q) for q in clear] + [g.buffer(1.4) for g in paths.make()[0]]); shapely.prepare(gone); ok = ~shapely.contains_xy(gone, x, y) & ~np.isin(np.arange(n), []); T["z"] = z; T["vary"] = r.integers(0, 32, n)
    order = slice(None); T = {k: v[ok][order] for k, v in T.items()}; print("trees", n, "off roads and clearings", int((~ok).sum()), "bare", int(bare.sum()), "thin", int(thin.sum()), "pines", int(pines.sum()))
    if len(extra):
        A = list(zip(*extra)); m = len(extra); new = dict(x=np.array(A[0], float), y=np.array(A[1], float), h=np.array(A[2], float), w=np.array(A[3], float), form=np.array(A[4]), color=np.array([NAMES.index(k) for k in A[5]]), light=np.array(A[6]), vary=r.integers(0, 32, m)); new["z"] = dem(new["x"], new["y"]); T = {k: np.concatenate([new[k], T[k]]) for k in T}


def save(most=60000):
    A = {k: v[:most] for k, v in T.items()}; o = np.zeros(len(A["x"]), REC); o["x"], o["y"] = np.round((A["x"] - t_["origin"][0]) * 4), np.round((A["y"] - t_["origin"][1]) * 4); o["z"] = np.round(np.maximum(A["z"] - t_["z0"], 0) * 32); o["h"], o["w"] = np.clip(np.round(A["h"] * 4), 1, 255), np.clip(np.round(A["w"] * 8), 1, 255); o["f"], o["c"] = A["form"] << 5 | A["vary"], A["color"] << 5 | A["light"]
    open(WORK + "/trees.bin", "wb").write(o.tobytes()); json.dump([F["palette"][k] for k in NAMES], open(WORK + "/palette.json", "w")); print("forest", len(o))
