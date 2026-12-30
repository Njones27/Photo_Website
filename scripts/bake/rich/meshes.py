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

BRONZE, GRANITE, WEATHERED, WARM, RED, BLUE, DARK_BRICK, HEDGE, PALE, ASPHALT, SILVER, SETTS, HONED, SLATE, CURTAIN, MURAL, STEEL, POLISH = range(11, 29); BLACK, LAMPLIT, GOLD, SPRAY, STATUE, TURF = 33, 34, 35, 36, 37, 38
# paints of the UK and Lexington places. The numbers are places in MATERIALS, see geometry.js
OLIVE, OLIVE_DARK, COCKPIT, RUBBER, BLADE, WEBBING, FAINT, LAMP_OFF, PAD = range(50, 59); PURPLE = 59; UK_BRICK = 63; RED_WALK, FRAME, SLAT = 60, 61, 62; ASTRO = 39  # noqa BADGE
#         color, how rough, how much of a metal, how much light it gives (for preview.py)
PAINTS = {MARBLE: ((.78, .75, .69), .6, 0, 0), STONE: ((.55, .51, .43), .7, 0, 0), CONCRETE: ((.42, .41, .39), .8, 0, 0), GLASS: ((.03, .04, .05), .05, 0, 0), BRIGHT: ((.62, .63, .65), .3, 1, 0), DARK_METAL: ((.05, .05, .055), .4, .5, 0), WHITE: ((.72, .73, .73), .4, 0, 0), DARK: ((.02, .021, .024), .5, 0, 0), BRICK: ((.30, .13, .09), .9, 0, 0),
          COPPER: ((.1, .35, .2), .5, 0, 0), RED: ((.36, .03, .035), .4, 0, 0), BLUE: ((.03, .05, .16), .4, 0, 0), STEEL: ((.45, .46, .45), .4, .8, 0), BLACK: ((.006, .006, .007), .8, 0, 0), LAMP: ((1, .8, .5), .5, 0, 6), GOLD: ((.6, .4, .1), .3, 1, 0), ASPHALT: ((.06, .06, .062), .9, 0, 0), PALE: ((.52, .50, .46), .8, 0, 0),
          OLIVE: ((.058, .054, .040), .55, 0, 0), OLIVE_DARK: ((.022, .021, .017), .7, 0, 0), COCKPIT: ((.035, .045, .055), .04, 0, 0), RUBBER: ((.012, .012, .013), .85, 0, 0), BLADE: ((.030, .030, .030), .6, 0, 0), WEBBING: ((.030, .030, .025), .9, 0, 0), FAINT: ((.16, .155, .14), .7, 0, 0), LAMP_OFF: ((.6, .6, .58), .1, 0, 0), PAD: ((.008, .07, .36), .5, 0, 0), TURF: ((.13, .17, .05), 1, 0, 0), WARM: ((.62, .59, .53), .7, 0, 0), HEDGE: ((.05, .10, .025), 1, 0, 0), WEATHERED: ((.30, .285, .26), .9, 0, 0), HONED: ((.12, .12, .125), .6, 0, 0), UK_BRICK: ((.205, .078, .052), .9, 0, 0), PURPLE: ((.18, .05, .5), .5, 0, 0), RED_WALK: ((.24, .105, .075), .9, 0, 0), FRAME: ((.07, .085, .11), .45, 0, 0), SLAT: ((.33, .38, .45), .4, 0, 0), ASTRO: ((.045, .13, .035), .95, 0, 0)}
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


def finish(m, name, longest=0, reach=14., ground=None, n=48, soft=None):
    """Bake and write a drawn Mesh. reach: metres beyond which nothing darkens. ground: height of the ground plane under it. Returns its address and size."""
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
        open_[i] = 1 - hit / n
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
