"""The hills beyond the drawn square, as a model, for a spot that looks out over them. The land around the block (`far`) has a height only every 125 m.
Heights: the open Terrain Tiles on AWS (Mapzen terrarium, from USGS 3DEP), kept in ROOM/terrain."""
import math, os, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from data import P, ROOM, center, scale

ZOOM = 12; N = 2 ** ZOOM; TILES = {}


def tile(x, y):
    if (x, y) not in TILES:
        f = f"{ROOM}/terrain/{ZOOM}-{x}-{y}.png"; os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f): d = urllib.request.urlopen(urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{x}/{y}.png", headers={"User-Agent": "asset-fetch/1.0"}), timeout=40).read(); open(f, "wb").write(d)
        a = np.asarray(Image.open(f).convert("RGB")).astype(float); TILES[x, y] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return TILES[x, y]


def height(x, y):
    """Metres above the sea at x, y of the place, as far out as you like."""
    (lat, lng), (mx, my) = center(), scale(center()[0]); la, lo = np.radians(np.asarray(y) / my + lat), np.asarray(x) / mx + lng; u, v = (lo + 180) / 360 * N * 256 - .5, (1 - np.log(np.tan(la) + 1 / np.cos(la)) / np.pi) / 2 * N * 256 - .5
    x0, x1, y0, y1 = int(u.min() // 256), int((u.max() + 1) // 256), int(v.min() // 256), int((v.max() + 1) // 256); M = np.block([[tile(i, j) for i in range(x0, x1 + 1)] for j in range(y0, y1 + 1)]); return map_coordinates(M, [v - y0 * 256, u - x0 * 256], order=1, mode="nearest")


def hills(m, x0, y0, z0, yaw, wide, cols, rows, colors, start=lambda a: 500., end=14000., lift=14., seed=4, rough=9., at=(0, 0), past=0.):
    """A sheet of woods that fans out from x0, y0. colors(distance, height, random numbers) gives a paint for every point. past: how far it goes on beyond the land around the block, for the last blue ridges. at: where the drawing's own middle stands in the place."""
    r = np.random.default_rng(seed); A = np.radians(np.linspace(yaw - wide, yaw + wide, cols)); s = np.linspace(0, 1, rows); D = np.stack([start(a) * (end / start(a)) ** s for a in A], 1); X, Y = x0 + np.sin(A)[None] * D, y0 + np.cos(A)[None] * D; e = P["far"]["size_m"] / 2 - 200 + past; ok = (abs(X + at[0]) < e) & (abs(Y + at[1]) < e)
    H = height(X.ravel() + at[0], Y.ravel() + at[1]).reshape(X.shape); G = np.gradient(H, axis=0) / np.gradient(D, axis=0), np.gradient(H, axis=1) / (np.gradient(A)[None] * D)
    X += r.normal(0, .02 * rough + 1e-9, X.shape) * np.cos(A)[None] * D * (A[1] - A[0]); Z = H - D ** 2 / 14650000 + lift + rough * (r.random(X.shape) - .5) * np.minimum(1, D / 1500 + .5)
    nx, ny = -(G[0] * np.sin(A)[None] + G[1] * np.cos(A)[None]), -(G[0] * np.cos(A)[None] - G[1] * np.sin(A)[None]); nx, ny = nx + r.normal(0, .02 * rough, X.shape), ny + r.normal(0, .02 * rough, X.shape); n = 1 / np.sqrt(nx ** 2 + ny ** 2 + 1)
    C = np.asarray(colors(D, H, r.random(X.shape))); see = ok
    F = [t for i in range(rows - 1) for j in range(cols - 1) if see[i:i + 2, j:j + 2].all() for a, b, c, d in [(i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j)] for t in ((a, d, c), (a, c, b))]
    used = np.zeros(X.size, bool); used[np.array(F).ravel()] = True; at = np.cumsum(used) - 1; k = len(m.v); V = np.stack([X, Y, Z, nx * n, ny * n, n], -1).reshape(-1, 6)[used].tolist(); m.v += [(*v, int(c)) for v, c in zip(V, C.ravel()[used])]; m.i += (at[np.array(F)] + k).ravel().tolist(); print("hills:", int(used.sum()), "points,", len(F), "triangles"); return m


def coarse(x, y):
    """How high the land around the block is drawn at x, y, the higher of its fine and its phone lines."""
    from data import b, gw, gh, P
    n = P["far"]["n"]; o = (gw + gh) * 4 + gw * gh * 2 + n * 4; k = n * n; z = np.frombuffer(b, "u1", k, o).astype(int) | np.frombuffer(b, "u1", k, o + k).astype(int) << 8; d = ((z >> 1) ^ -(z & 1)).reshape(n, n); d[:, 0] = np.cumsum(d[:, 0]); F = np.cumsum(d, 1) / 8 + 100; g = np.linspace(-.5, .5, n) * P["far"]["size_m"]
    at = lambda t: map_coordinates(F[::t, ::t], [np.interp(y, g[::t], np.arange(len(g[::t]))), np.interp(x, g[::t], np.arange(len(g[::t])))], order=1); return np.maximum(at(1), at(2)) - 3