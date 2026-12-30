"""Turns drawn landmarks into finished models with Blender (pip install bpy): long faces are cut up, soft shadows are baked into every corner
with Blender's ray caster, and equal corners are shared. Writes the landmark format of ../README.md with one more byte a corner for the baked light."""
import hashlib, math, os, sys
import bpy, numpy as np
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from landmarks import *            # noqa: the drawing tools and the landmarks of format 2
from landmarks import Mesh

BRONZE, GRANITE, WEATHERED, WARM, RED, BLUE, DARK_BRICK, HEDGE, PALE, ASPHALT, SILVER, SETTS, HONED, SLATE, CURTAIN, MURAL, STEEL, POLISH = range(11, 29); BLACK, LAMPLIT, GOLD, SPRAY, STATUE, TURF, ASTRO = 33, 34, 35, 36, 37, 38, 39
PAINT = lambda k: 50 + k      # the k-th color in `rich.paints` of the settings, up to 14, each [red, green, blue, gloss 0 to 1] in linear light
W = os.path.join(HERE, "..", "..", "site", "w", "landmarks")


def cut(V, T, longest):
    """Split wide triangles until no edge is longer than `longest`. Thin ones stay whole."""
    V = [tuple(v) for v in V]; out = []; todo = [tuple(t) for t in T]; mids = {}
    while todo:
        t = todo.pop(); e = [math.dist(V[t[k]][:3], V[t[(k + 1) % 3]][:3]) for k in range(3)]; k = max(range(3), key=e.__getitem__)
        if e[k] <= longest or min(e) < longest * .35: out.append(t); continue
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; key = (min(a, b), max(a, b))
        if key not in mids: mids[key] = len(V); V.append(tuple((p + q) / 2 for p, q in zip(V[a][:6], V[b][:6])) + (V[a][6],))
        m = mids[key]; todo += [(a, m, c), (m, b, c)]
    return V, out


def rays(n):
    """Directions over a hemisphere around z, more of them toward the middle, as light counts on a surface."""
    g = math.pi * (3 - math.sqrt(5)); return [(math.sqrt((k + .5) / n) * math.cos(g * k), math.sqrt((k + .5) / n) * math.sin(g * k), math.sqrt(1 - (k + .5) / n)) for k in range(n)]


def finish(m, name, longest=0, reach=14., ground=None, n=48, soft=None, dim=1.):
    """Bake and write a drawn Mesh. reach: metres beyond which nothing darkens. ground: height of the ground plane under it. dim: how much of the light it gets, for what stands black against the sky. Returns its address and size."""
    V, T = m.v, np.array(m.i).reshape(-1, 3).tolist()
    if longest: V, T = cut(V, T, longest)
    A = np.array(V, float); A[:, 3:6] = np.round(A[:, 3:6] * 40) / 40; A = np.round(A, 4); key, back = np.unique(A, axis=0, return_inverse=True); back = back.ravel(); T = back[np.array(T)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    P = [Vector(p) for p in key[:, :3]]; faces = T.tolist(); R = float(np.abs(key[:, :3]).max()) * 3 + 50
    solid = P + ([Vector((x * R, y * R, ground)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if ground is not None else []); k = len(P)
    tree = BVHTree.FromPolygons(solid, faces + ([(k, k + 1, k + 2, k + 3)] if ground is not None else []))
    middle = np.zeros((len(key), 3)); count = np.zeros(len(key))
    for c in range(3): np.add.at(middle, T[:, c], key[T][:, :, :3].mean(1)); np.add.at(count, T[:, c], 1)
    middle /= np.maximum(count, 1)[:, None]; dirs = rays(n); open_ = np.ones(len(key))
    for i, row in enumerate(key):
        N = Vector(row[3:6]); N = N.normalized() if N.length else Vector((0, 0, 1)); t = N.orthogonal().normalized(); b = N.cross(t)
        o = P[i].lerp(Vector(middle[i]), .06) + N * .04; hit = 0.
        for x, y, z in dirs:
            at = tree.ray_cast(o, t * x + b * y + N * z, reach)
            if at[0] is not None: hit += 1 - (at[3] / reach) ** 1.5 * .8
        open_[i] = (1 - hit / n) * dim
    if longest:                                                                 # soften the baked light between neighbours that face the same way, so that no triangle shows
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = E[(key[E[:, 0], 3:6] * key[E[:, 1], 3:6]).sum(1) > .9]
        for _ in range(3): s = open_.copy(); c = np.ones(len(key)); np.add.at(s, E[:, 0], open_[E[:, 1]]); np.add.at(s, E[:, 1], open_[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); open_ = s / c
    assert len(key) <= 65535 and T.size <= 240000, (name, len(key), T.size)
    order = np.full(len(key), -1); seq = []                                     # corners in the order they are used: compresses better
    for v in T.ravel():
        if order[v] < 0: order[v] = len(seq); seq.append(v)
    key, open_, T = key[seq], open_[seq], order[T]; size = float(np.abs(key[:, :3]).max()); rec = np.zeros(len(key), dtype=[("p", "<i2", 3), ("n", "i1", 3), ("m", "u1")])
    rec["p"], rec["n"], rec["m"] = np.round(key[:, :3] / size * 32767), np.round(np.clip(key[:, 3:6], -1, 1) * 127), key[:, 6]
    data = np.array([len(key), T.size], "<u4").tobytes() + np.array([size], "<f4").tobytes() + rec.tobytes() + T.astype("<u2").tobytes() + np.round(np.clip(open_, 0, 1) * 255).astype("u1").tobytes()
    h = hashlib.sha256(data).hexdigest()[:8]; os.makedirs(os.path.join(W, h), exist_ok=True); open(os.path.join(W, h, name + ".bin"), "wb").write(data)
    print(f"{name}: {len(key)} corners, {T.size // 3} triangles, {len(data) // 1024} KB, open {open_.mean():.2f}", flush=True); return f"/w/landmarks/{h}/{name}.bin"


def from_blender(m, obj, mat, smooth=.7):
    """Add a Blender object, with its modifiers applied, to a drawn Mesh. Edges sharper than `smooth` radians stay sharp."""
    me = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces); b.normal_update()
    for f in b.faces:
        ns = []
        for l in f.loops:
            q = Vector((0, 0, 0))
            for g in l.vert.link_faces:
                if g.normal.dot(f.normal) > math.cos(smooth): q += g.normal * g.calc_area()
            ns.append((q.normalized() if q.length > 1e-9 else f.normal)[:])
        m.add([l.vert.co[:] for l in f.loops], ns, [(0, 1, 2)], mat)
    b.free()


def body(points, bones, detail=2, keep=.35):
    """A figure from a stick drawing, by Blender's skin modifier: points are {name: (x, y, z, thickness[, thickness across])}."""
    names = list(points); me = bpy.data.meshes.new("body"); me.from_pydata([points[k][:3] for k in names], [(names.index(a), names.index(b)) for a, b in bones], []); o = bpy.data.objects.new("body", me); bpy.context.collection.objects.link(o)
    o.modifiers.new("skin", "SKIN"); s = o.modifiers.new("smooth", "SUBSURF"); s.levels = s.render_levels = detail; d = o.modifiers.new("fewer", "DECIMATE"); d.ratio = keep
    for k, v in zip(names, me.skin_vertices[0].data): p = points[k]; v.radius = (p[3], p[4] if len(p) > 4 else p[3])
    me.skin_vertices[0].data[0].use_root = True; return o
