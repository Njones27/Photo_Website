"""Loose stones on a shore: worn boulders, and riprap that lies on the drawn ground from the dry bank down into the water."""
import math
import bmesh, numpy as np, shapely
from scipy.ndimage import distance_transform_edt as far_
from data import P, dem, load
from models import Mesh


def boulder(seed, rings, mat):
    """A worn stone about a metre long: a ball cut by a few planes, with rough faces."""
    r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=rings, radius=1); V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    for n in r.normal(size=(11, 3)): n = n / np.linalg.norm(n); over = V @ n - r.uniform(.52, .80); V = V - np.outer(np.where(over > 0, over * .93, 0), n)
    for f, a in ((2.1, .055), (4.7, .028), (9.5, .012)): w = r.normal(size=(5, 3)) * f; V = V * (1 + a * np.sin(V @ w.T + r.uniform(0, 6, 5)).mean(1) * 1.8)[:, None]
    V = V * (.62, .48, .40); T_ = np.array(F); n_ = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T_[:, k], n_) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); m = Mesh(); m.add([tuple(v) for v in V], [tuple(v) for v in N], [tuple(f) for f in F], mat); return m


def riprap(rnd, mid, reach, dry=2.0, wet=2.4, sizes=((1.5, .05), (1.1, .12), (.8, .3), (.55, .6), (.38, .8)), keep=None, off=None, deep=1.25, step=.5):
    """Stones around `mid`, as rows for a list of models with level=True. They lie from `dry` metres up the bank to `wet` metres into the water, the big ones first and smaller ones in the gaps, each about a third in the ground. keep, off: shapes they stay inside and out of."""
    L, base, G = [], P["base_m"], np.arange(-reach - 7, reach + 7.1, step); X, Y = np.meshgrid(mid[0] + G, mid[1] + G); Z = dem(X, Y) - base; up = np.where(Z > 0, far_(Z > 0), -far_(Z <= 0)) * step; at = np.argwhere((up > -wet) & (up < dry) & (Z > -deep)); order = list(range(len(at))); rnd.shuffle(order); taken = {}
    for big, share in sizes:
        for k in order:
            j, i = at[k]; x, y = X[j, i] + rnd.uniform(-.25, .25), Y[j, i] + rnd.uniform(-.25, .25); d = math.hypot(x - mid[0], y - mid[1])
            if d > reach or rnd.random() < (d - reach * .5) / (reach * .6) or rnd.random() > share or off is not None and off.contains(shapely.Point(x, y)) or keep is not None and not keep.contains(shapely.Point(x, y)): continue
            size = big * rnd.uniform(.85, 1.15); g = float(dem(x, y)); w = max(big for big, _ in sizes); c = (int(x // w), int(y // w))
            if g + size * .42 < base + .14 or any(math.hypot(x - q[0], y - q[1]) < (size + q[2]) * .40 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in taken.get((c[0] + a, c[1] + b), ())): continue      # nothing that only just shows above the water, nothing inside another stone
            taken.setdefault(c, []).append((x, y, size)); L.append((x, y, rnd.uniform(0, 360), size, g + size * rnd.uniform(.02, .13)))
    return L
