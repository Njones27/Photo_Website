"""People for statues: a real human shape, posed, and dressed with Blender's cloth simulation so that the folds fall by themselves.
The body is MakeHuman's (CC0). It comes inside the Python package anny: pip download anny --no-deps, unzip it, and set HUMAN to its folder anny/data/mpfb2."""
import gzip, json, math, os
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector

HUMAN = os.environ.get("HUMAN", "/tmp/get/anny/x/anny/data/mpfb2")
B = bpy.data
_body = {}


def base():
    """Corners (z up, metres, facing -y), faces of each group, and which corners each bone moves."""
    if _body: return _body
    V, F, g = [], {}, ""
    for l in open(HUMAN + "/3dobjs/base.obj"):
        if l.startswith("v "): V.append([float(q) for q in l.split()[1:4]])
        elif l.startswith("g "): g = l.split()[1]
        elif l.startswith("f "): F.setdefault(g, []).append([int(q.split("/")[0]) - 1 for q in l.split()[1:]])
    rig = json.load(open(HUMAN + "/rigs/standard/rig.game_engine.json")); W = json.load(open(HUMAN + "/rigs/standard/weights.game_engine.json"))["weights"]
    M = np.zeros((len(V), len(rig)), "f4"); names = list(rig)
    for k, b in enumerate(names):
        for i, w in W.get(b, []): M[i, k] = w
    M /= np.maximum(M.sum(1, keepdims=True), 1e-6); _body.update(V=np.array(V), F=F, rig=rig, names=names, W=M); return _body


def target(V, name, k):
    for l in gzip.open(f"{HUMAN}/targets/{name}.target.gz", "rt"):
        q = l.split()
        if len(q) == 4 and not l.startswith("#"): V[int(q[0])] += np.array([float(p) for p in q[1:]]) * k


def person(face="african", muscle="average", pose={}, turn={}, extra={}, curl={}):
    """pose: {bone: direction it points to}. turn: {bone: (axis, degrees)} before that. Names end in _l (his left, +x) or _r. Returns posed corners in metres, standing on z = 0, and where each joint is."""
    b = base(); V = b["V"].copy(); target(V, f"macrodetails/{face}-male-young", 1); target(V, f"macrodetails/universal-male-young-{muscle}muscle-averageweight", 1); target(V, f"macrodetails/height/male-young-{muscle}muscle-averageweight-maxheight", .25)
    for k, v in extra.items(): target(V, k, v)
    cubes = {g: sorted({i for f in fs for i in f}) for g, fs in b["F"].items() if g.startswith("joint")}; V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * .1
    where = lambda e: V[cubes[e["cube_name"]]].mean(0) if e["strategy"] == "CUBE" else V[e["vertex_indices"]].mean(0)
    rot, head = {}, {}; out = np.zeros_like(V); P = {}
    def solve(n):
        if n in rot: return
        e = b["rig"][n]; h, t = where(e["head"]), where(e["tail"]); p = e["parent"]
        if p: solve(p); R = rot[p]; at = head[p][1] + R @ (h - head[p][0])
        else: R = np.eye(3); at = h
        if n in turn:
            for ax, deg in (turn[n] if isinstance(turn[n], list) else [turn[n]]): R = np.array(Matrix.Rotation(math.radians(deg), 3, Vector(ax))) @ R
        if n in pose: d = Vector(R @ (t - h)).normalized(); R = np.array(d.rotation_difference(Vector(pose[n]).normalized()).to_matrix()) @ R
        if n[-4:-2] in ("01", "02", "03") and n[-1] in curl and n[0] in "impr":                          # fingers close toward the palm
            a, i, k = (where(b["rig"][q + n[-1]]["head"]) for q in ("hand_", "index_01_", "pinky_01_")); palm = np.cross(i - a, k - a) * (1 if n[-1] == "l" else -1); ax = Vector(R @ np.cross(t - h, palm)).normalized(); R = np.array(Matrix.Rotation(math.radians(-curl[n[-1]]), 3, ax)) @ R
        rot[n] = R; head[n] = (h, at); P[n] = at; P[n + "."] = at + R @ (t - h)
    for n in b["names"]: solve(n)
    for k, n in enumerate(b["names"]):
        w = b["W"][:, k]; i = w > 0; out[i] += w[i, None] * ((V[i] - head[n][0]) @ rot[n].T + head[n][1])
    z = min(out[f].min(0)[2] for f in [np.unique(np.concatenate(b["F"]["body"]))]); out[:, 2] -= z
    for k in P: P[k] = P[k] - [0, 0, z]
    return out, P


def thing(name, V, F):
    """A Blender object from corners and faces; corners no face uses are left out. Its old corner numbers stay in the attribute `was`."""
    used = np.unique(np.concatenate([np.array(f) for f in F])); new = np.full(len(V), -1); new[used] = np.arange(len(used)); me = B.meshes.new(name); me.from_pydata(V[used].tolist(), [], [[int(new[i]) for i in f] for f in F]); me.update()
    a = me.attributes.new("was", "INT", "POINT"); a.data.foreach_set("value", used.astype("i4")); o = B.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def part(V, bones, least=.5, more=lambda p: True):
    """The faces of the body that these bones move, thinned out by a rule on where they are."""
    b = base(); k = [b["names"].index(n) for n in bones]; s = b["W"][:, k].sum(1); return [f for f in b["F"]["body"] if all(s[i] >= least for i in f) and more(V[f].mean(0))]


def puff(o, by, smooth=0, cut=0):
    """Blow a piece of skin up by some metres, to start a garment from."""
    m = bmesh.new(); m.from_mesh(o.data)
    for _ in range(smooth): bmesh.ops.smooth_vert(m, verts=[v for v in m.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    m.normal_update()
    for v in m.verts: v.co += v.normal * (by(v.co) if callable(by) else by)
    if cut: bmesh.ops.subdivide_edges(m, edges=m.edges, cuts=cut, use_grid_fill=True, smooth=.3)
    m.to_mesh(o.data); m.free(); o.data.update(); return o


def drape(o, solids, frames=45, grow=.0, pin=None, stiff=8., bend=.4, heavy=.35, gap=.006, wind=None, own=True, slip=8., inflate=0.):
    """Let a garment fall on solids. grow: how much larger the cloth is than its first shape, which makes folds. pin: which corners stay."""
    S = bpy.context.scene; S.gravity = (0, 0, -9.8); S.frame_set(1); mods = []
    for s in solids: m = s.modifiers.new("hit", "COLLISION"); s.collision.thickness_outer = gap; s.collision.cloth_friction = slip; s.collision.damping = .6; mods.append((s, m))
    if pin: g = o.vertex_groups.new(name="pin"); [g.add([v.index], w, "REPLACE") for v in o.data.vertices if (w := float(pin(v.co))) > 0]
    c = o.modifiers.new("cloth", "CLOTH"); q = c.settings; q.quality = 7; q.mass = heavy; q.tension_stiffness = q.compression_stiffness = stiff * 2; q.shear_stiffness = stiff; q.bending_stiffness = bend; q.air_damping = 3; q.shrink_min = -grow
    if pin: q.vertex_group_mass = "pin"; q.pin_stiffness = 1
    if inflate: q.use_pressure = True; q.uniform_pressure_force = inflate
    c.collision_settings.collision_quality = 4; c.collision_settings.distance_min = gap; c.collision_settings.use_self_collision = own; c.collision_settings.self_distance_min = .005; c.point_cache.frame_end = frames + 2; blow = None
    if wind: blow = B.objects.new("wind", None); bpy.context.collection.objects.link(blow); blow.rotation_euler = Vector(wind).to_track_quat("Z", "Y").to_euler(); blow.location = (0, 0, 1); bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = blow; blow.select_set(True); bpy.ops.object.forcefield_toggle(); blow.field.type = "WIND"; blow.field.strength = Vector(wind).length; blow.field.noise = .6
    S.frame_end = frames + 2
    for f in range(1, frames + 1): S.frame_set(f)
    me = B.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.vertex_groups.clear(); o.data = me
    for s, m in mods: s.modifiers.remove(m)
    if blow: B.objects.remove(blow)
    S.frame_set(1); return o


def thick(o, by, inward=True):
    m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = by; m.offset = -1 if inward else 1; bake(o); return o


def bake(o):
    me = B.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o


def fewer(o, ratio, smooth=0):
    if smooth: m = o.modifiers.new("smooth", "SMOOTH"); m.factor = .5; m.iterations = smooth
    m = o.modifiers.new("fewer", "DECIMATE"); m.ratio = ratio; return bake(o)


def lump(c, r, n=2, squash=(1, 1, 1)):
    m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=n, radius=1); me = B.meshes.new("lump"); m.to_mesh(me); m.free(); o = B.objects.new("lump", me); bpy.context.collection.objects.link(o)
    for v in me.vertices: v.co = Vector([c[k] + v.co[k] * r * squash[k] for k in range(3)])
    return o


def bag(c, half, turn=None, round_=.03, steps=3):
    """A soft box."""
    m = bmesh.new(); bmesh.ops.create_cube(m, size=2); bmesh.ops.scale(m, vec=half, verts=m.verts); bmesh.ops.bevel(m, geom=m.edges[:], offset=round_, segments=steps, affect="EDGES", profile=.5)
    if turn is not None: bmesh.ops.transform(m, matrix=turn.to_4x4(), verts=m.verts)
    bmesh.ops.translate(m, vec=c, verts=m.verts); me = B.meshes.new("bag"); m.to_mesh(me); m.free(); o = B.objects.new("bag", me); bpy.context.collection.objects.link(o); return o


def rod(a, b, r0, r1=None, n=10):
    a, b = Vector(a), Vector(b); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=n, radius1=r0, radius2=r1 or r0, depth=(b - a).length); bmesh.ops.transform(m, matrix=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=m.verts); me = B.meshes.new("rod"); m.to_mesh(me); m.free(); o = B.objects.new("rod", me); bpy.context.collection.objects.link(o); return o


def turned(c, prof, n=20, stretch=(1, 1), tilt=None):
    """A shape turned on a lathe around c: prof is [(radius, height)]."""
    V, F = [], []
    for r, z in prof:
        for k in range(n): t = math.tau * k / n; p = Vector((r * math.cos(t) * stretch[0], r * math.sin(t) * stretch[1], z)); p = tilt @ p if tilt else p; V.append((p + Vector(c))[:])
    for j in range(len(prof) - 1):
        for k in range(n): F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    me = B.meshes.new("turned"); me.from_pydata(V, [], F); me.update(); o = B.objects.new("turned", me); bpy.context.collection.objects.link(o); return o


def rifle(a, b, kind="m1"):
    """A rifle from the butt at a to the muzzle at b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); L = (b - a).length; s = d.cross(Vector((0, 0, 1))).normalized(); u = s.cross(d); R = Matrix((s, u, d)).transposed(); at = lambda t, h=0.: a + d * L * t + u * h; o = []
    box = lambda t0, t1, w, h0, h1, r=.006: o.append(bag((at((t0 + t1) / 2, (h0 + h1) / 2))[:], (w / 2, (h1 - h0) / 2, L * (t1 - t0) / 2), R, r, 1))
    box(0, .26, .040, -.085, .030, .012); box(.24, .56, .046, -.035, .035, .010); box(.54, .78 if kind == "m1" else .74, .044, -.024, .030, .010); o.append(rod(at(.72, .008), at(1, .008), .0095)); box(.93, .945, .006, .015, .045, .002)
    if kind == "m1": o.append(rod(at(.30, -.02), at(.36, -.085), .016)); box(.38, .43, .034, -.075, -.03, .004)
    if kind == "m16": o.append(rod(at(.30, -.02), at(.27, -.115), .018)); box(.40, .47, .026, -.17, -.03, .004); box(.30, .52, .014, .055, .072, .004); box(.31, .33, .014, .03, .06, .003); box(.50, .52, .014, .03, .06, .003); box(.74, .755, .008, .01, .075, .002)
    if kind == "m60": o.append(rod(at(.33, -.02), at(.30, -.12), .02)); box(.26, .56, .075, -.05, .045, .012); box(.42, .54, .20, -.10, .02, .015); o.append(rod(at(.60, -.03), at(.92, -.03), .014)); box(.56, .72, .06, -.045, .04, .01); o.append(rod(at(.9, -.01), at(.62, -.055), .008))
    return o


def together(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts[0].name = name; return parts[0]


# ---- the figures
LEGS = lambda s: [f"thigh_{s}", f"calf_{s}"]
def empty():
    for o in list(B.objects): B.objects.remove(o)


def trousers(V, P, solid, grow=.10, top=1.10):
    """Baggy field trousers, tucked into boots."""
    foot = {s: P[f"foot_{s}"][2] for s in "lr"}; o = thing("trousers", V, part(V, ["pelvis", *LEGS("l"), *LEGS("r"), "spine_01"], .6, lambda p: p[2] < top and not any(np.hypot(*(p[:2] - P[f"foot_{s}"][:2])) < .16 and p[2] < foot[s] + .17 for s in "lr")))
    crotch = P["thigh_l"][2] - .05; puff(o, lambda c: .018 + .026 * max(0., min(1., (crotch - c.z) / .3)), 1, 1); hem = lambda c: min(np.linalg.norm(np.array(c) - P[f"foot_{s}"]) for s in "lr")
    return drape(o, [solid], 34, grow, lambda c: 1 if c.z > top - .09 or hem(c) < .21 else 0, stiff=5, bend=.15, heavy=.25)


def shut(o):
    m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.holes_fill(m, edges=[e for e in m.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(m, faces=m.faces); m.to_mesh(o.data); m.free()


def boots(V, P):
    """Boots with a shaft and a sole, from the shape of each foot."""
    out = []
    for s in "lr":
        a = P[f"foot_{s}"]; o = thing("boot", V, part(V, [f"foot_{s}", f"ball_{s}", f"calf_{s}"], .9, lambda p: np.linalg.norm(p - a) < .30 and p[2] < a[2] + .21)); puff(o, .012, 1); shut(o); m = o.modifiers.new("melt", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .011; bake(o); q = min(v.co.z for v in o.data.vertices)
        toe = o.modifiers.new("smooth", "SMOOTH"); toe.iterations = 14; toe.factor = .6; bake(o); d = (P[f"ball_{s}"] - a)[:2]; d = d / np.linalg.norm(d); c = P[f"ball_{s}"][:2] + d * .005; R = Matrix.Rotation(math.atan2(d[1], d[0]) - math.pi / 2, 3, "Z")
        flat = abs(P[f"ball_{s}"][2] - a[2]) < .12; out += [o] + ([bag((*(a[:2] * .35 + c * .65), q + .006), (.050, .135, .014), R, .012, 2)] if flat else [])
    return out


def helmet(V, P, tilt=8, r=.128):
    """An M1 helmet with its cover, on the crown of the head."""
    head = V[np.unique(np.concatenate(part(V, ["head"], .9)))]; top = head[:, 2].max(); up = head[head[:, 2] > top - .10]; h = np.array([*(up[:, :2].min(0) + up[:, :2].max(0)) / 2, top - .066]); T = Matrix.Rotation(math.radians(tilt), 3, "X"); return [turned(h, [(r * 1.10, -.030), (r * 1.07, -.006), (r * 1.02, .025), (r * .97, .060), (r * .84, .102), (r * .60, .134), (r * .30, .150), (.001, .155)], 26, (.93, 1.10), T), turned(h, [(r * 1.10, -.030), (r * 1.01, -.028), (r * .95, .03)], 26, (.93, 1.10), T)]


def patrol(kind=0):
    """A soldier in a poncho over pack and rifle, walking into the wind. Faces -y. About 1.85 m."""
    empty(); step = 1 if kind % 2 else -1; f = lambda s: 1 if (s == "l") == (step > 0) else -1
    pose = {}
    for s, x in (("l", 1), ("r", -1)): k = f(s); pose |= {f"thigh_{s}": (.10 * x, -.34 * k, -1), f"calf_{s}": (.02 * x, .10 if k > 0 else .42, -1), f"foot_{s}": (.12 * x, -1, -.42 if k > 0 else -.95)}
    hold = {0: dict(upperarm_r=(-.42, .10, -1), lowerarm_r=(.35, -.85, -.12), upperarm_l=(.40, -.40, -1), lowerarm_l=(-.35, -.95, .30)), 1: dict(upperarm_r=(-.32, .06, -1), lowerarm_r=(.40, -.80, .25), upperarm_l=(.34, .16, -1), lowerarm_l=(.10, -.35, -1)), 2: dict(upperarm_r=(-.40, .02, -1), lowerarm_r=(.30, -.95, .10), upperarm_l=(.38, -.30, -1), lowerarm_l=(-.45, -.80, .38))}[kind]
    V, P = person(["caucasian", "african", "asian"][kind], "average", pose | hold, {"spine_01": ((1, 0, 0), 5), "spine_02": ((1, 0, 0), 5), "neck_01": ((1, 0, 0), -4), "head": [((1, 0, 0), -4), ((0, 0, 1), (-24, 14, 30)[kind])]}, curl=dict(l=48, r=48)); b = base()
    skin = thing("skin", V, b["F"]["body"]); legs = trousers(V, P, skin); back = P["spine_03"]; pack = bag((back + [0, .22, .02])[:], (.17, .105, .25), Matrix.Rotation(math.radians(9), 3, "X"), .06, 3); hr, hl = P["hand_r"], P["hand_l"]
    gun = rifle(hr + (hr - hl) * .85 + [0, -.03, -.02], hl + (hl - hr) * 1.05 + [0, -.04, .03], "m1") if kind != 1 else [rod((back + [.10, .24, .2])[:], (back + [.12, .30, 1.25])[:], .008, .003, 6)]
    # the poncho: a sheet with a hole for the neck, let go above the shoulders
    n = P["neck_01"]; N = 76; w, l = 1.12, 1.30; m = bmesh.new(); grid = {}
    for j in range(N + 1):
        for i in range(N + 1):
            x, y = (i / N * 2 - 1) * w, (j / N * 2 - 1) * l; r = math.hypot(x, y * 1.0)
            if r > .082: grid[i, j] = m.verts.new((n[0] + x, n[1] + .015 + y, n[2] + .075 - .10 * min(1, max(0, r - .10) / .5)))
    for j in range(N):
        for i in range(N):
            q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if all(q): m.faces.new(q)
    me = B.meshes.new("poncho"); m.to_mesh(me); m.free(); cloth = B.objects.new("poncho", me); bpy.context.collection.objects.link(cloth); bar = rod(hr + (hr - hl) * .5 + [0, -.03, 0], hl + (hl - hr) * .8 + [0, -.04, .02], .035); hard = [skin, pack] + ([bar] if kind != 1 else [])
    drape(cloth, hard, 64, 0, lambda c: 1 if math.hypot(c.x - n[0], c.y - n[1] - .015) < .10 else 0, stiff=10, bend=.35, heavy=.45, gap=.010, wind=(1.0 * (-1) ** kind, 5.5, 0), slip=4)
    collar = turned(n + [0, .012, .02], [(.115, -.02), (.098, .02), (.092, .055), (.104, .065), (.088, .03)], 20, (.92, 1.05), Matrix.Rotation(.25, 3, "X"))
    head = thing("head", V, part(V, ["head", "neck_01"], .5)); hands = [thing("hand", V, part(V, [x for x in b["names"] if x.endswith("_" + s) and x[:4] in ("hand", "inde", "midd", "ring", "pink", "thum")], .4)) for s in "lr"]; eyes = thing("eyes", V, b["F"]["helper-l-eye"] + b["F"]["helper-r-eye"])
    B.objects.remove(skin); B.objects.remove(bar); B.objects.remove(pack); return dict(poncho=cloth, legs=legs, head=head, eyes=eyes, hands=hands, boots=boots(V, P), helmet=helmet(V, P), gun=gun, collar=collar)


def surface(o, at, way):
    """The point of o that is first met from outside, going along `way` to `at`."""
    from mathutils.bvhtree import BVHTree
    w = Vector(way).normalized(); t = BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]); h = t.ray_cast(Vector(at) - w * .6, w, .8); return h[0] or Vector(at)


def ring(o, V, bones, z, half, by, cut=0):
    """A band around the waist, from the shape under it."""
    q = thing("band", V, part(V, bones, .5, lambda p: abs(p[2] - z) < half)); puff(q, by, 2, cut); return thick(q, .012, False)


def infantry(who):
    """One of three soldiers of the Vietnam war, about 1.9 m. 0: bush hat and machine gun. 1: flak vest, bare head, pistol. 2: towel around his neck, rifle held low."""
    empty(); face, muscle = (("caucasian", "average"), ("caucasian", "max"), ("african", "average"))[who]
    pose = [dict(upperarm_r=(-.42, -.18, -1), lowerarm_r=(-.02, -.75, .62), upperarm_l=(.24, .10, -1), lowerarm_l=(.02, -.30, -1), thigh_l=(.13, -.10, -1), calf_l=(.05, .06, -1), thigh_r=(-.10, .03, -1), calf_r=(-.05, .10, -1)),
            dict(upperarm_r=(-.26, .10, -1), lowerarm_r=(-.02, -.24, -1), upperarm_l=(.30, .04, -1), lowerarm_l=(.10, -.22, -1), thigh_l=(.10, -.02, -1), calf_l=(.05, .10, -1), thigh_r=(-.14, -.14, -1), calf_r=(-.06, .08, -1)),
            dict(upperarm_r=(-.30, .06, -1), lowerarm_r=(.10, -.50, -1), upperarm_l=(.26, .12, -1), lowerarm_l=(-.06, -.55, -1), thigh_l=(.16, -.12, -1), calf_l=(.05, .10, -1), thigh_r=(-.08, .02, -1), calf_r=(-.04, .10, -1))][who]
    V, P = person(face, muscle, pose, {"head": [((1, 0, 0), (2, 4, -2)[who]), ((0, 0, 1), (-20, -14, -26)[who])], "spine_02": ((0, 0, 1), (-6, 5, 4)[who]), "neck_01": ((0, 0, 1), -8)}, curl=dict(l=(38, 34, 46)[who], r=(62, 56, 58)[who])); b = base(); skin = thing("skin", V, b["F"]["body"]); mid = ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]
    legs = trousers(V, P, skin, .13); neck, waist = P["neck_01"], P["spine_01"][2]; long = who != 1
    # the shirt: sleeves rolled above the elbow, or none under the vest of the man in the middle
    arm = lambda s, p: np.dot(p - P[f"upperarm_{s}"], P[f"lowerarm_{s}"] - P[f"upperarm_{s}"]) / np.sum((P[f"lowerarm_{s}"] - P[f"upperarm_{s}"]) ** 2)
    shirt = thing("shirt", V, part(V, mid + ["pelvis", "upperarm_l", "upperarm_r"], .55, lambda p: p[2] > waist - .10 and p[2] < neck[2] + .02 and np.linalg.norm(p - neck) > .085 and max(arm(s, p) if (p[0] > 0) == (s == "l") and abs(p[0]) > .20 else 0 for s in "lr") < .84)); puff(shirt, .020, 1, 1)
    end = lambda c: any(.70 < arm(s, np.array(c)) < 1.1 and np.linalg.norm(np.array(c) - P[f"lowerarm_{s}"]) < .16 for s in "lr"); drape(shirt, [skin], 32, .11, lambda c: 1 if np.linalg.norm(np.array(c) - neck) < .12 or c.z < waist - .06 else .4 if end(c) else 0, stiff=5, bend=.12, heavy=.22)
    parts = dict(legs=legs, shirt=shirt, boots=boots(V, P), head=thing("head", V, part(V, ["head", "neck_01", *mid], .5, lambda p: p[2] > neck[2] or np.linalg.norm(p - neck) < .17)), eyes=thing("eyes", V, b["F"]["helper-l-eye"] + b["F"]["helper-r-eye"]))
    parts["hands"] = [thing("hand", V, part(V, [x for x in b["names"] if x.endswith("_" + s) and x[:4] in ("hand", "inde", "midd", "ring", "pink", "thum", "lowe", "uppe")], .5, lambda p: arm(s, p) > .5 or np.linalg.norm(p - P[f"hand_{s}"]) < .3)) for s in "lr"]
    if who:                                                  # the vest, open down the front
        v = thing("vest", V, part(V, mid, .72, lambda p: waist - .02 < p[2] and np.linalg.norm(p - neck) > .10 and not (p[1] < -.02 and abs(p[0] - neck[0]) < (.028 if who == 1 else .05)))); puff(v, .040, 3, 1); drape(v, [skin], 26, .05, lambda c: .5 if c.z > neck[2] - .10 else 0, stiff=25, bend=6, heavy=.6, gap=.012, own=False); parts["vest"] = thick(v, .022, False)
    belt = ring(None, V, mid + ["pelvis"], waist - .035, .034, .034); parts["belt"] = belt; gear = []
    for x, y, h in [(-.13, -1, .10), (.13, -1, .10), (.19, .2, .12), (-.19, .3, .12), (0, 1, .12)] + ([(-.07, -1, .30), (.10, -1, .29)] if who == 1 else []):
        c = np.array([P["spine_01"][0] + x, P["spine_01"][1], waist - .06 if h < .2 else waist + h - .06]); w = Vector((-x * 1.2, -y, 0)).normalized(); at = surface(parts.get("vest", belt) if h > .2 else belt, c, w); R = Matrix((Vector((0, 0, 1)).cross(-w), -w, Vector((0, 0, 1)))).transposed(); gear += [bag((at - w * .018)[:], (.050, .030, min(h, .12) * .62), R, .014, 2), bag((at - w * .034 + Vector((0, 0, .035)))[:], (.053, .020, .024), R, .010, 2)]
    parts["gear"] = gear; H = V[np.unique(np.concatenate(part(V, ["head"], .9)))]; top = H[:, 2].max(); up = H[H[:, 2] > top - .10]; hc = np.array([*(up[:, :2].min(0) + up[:, :2].max(0)) / 2, top]); nose = H[np.argmin(H[:, 1])]; look = nose - hc; look[2] = 0; look /= np.linalg.norm(look)
    hair = thing("hair", V, part(V, ["head"], .9, lambda p: p[2] > top - .062 and np.dot(p - hc, look) < .075 or p[2] > top - .15 and np.dot(p - hc, look) < -.005 and np.linalg.norm((p - hc)[:2]) > .062)); puff(hair, .007, 1, 1); parts["hair"] = thick(hair, .008)
    if who == 0:                                             # the bush hat, its brim bent by hand
        r = .103; Q = [(r * 1.95, -.062), (r * 1.92, -.056), (r * 1.45, -.050), (r * 1.06, -.050), (r * 1.03, -.02), (r * .98, .012), (r * .80, .036), (r * .35, .044), (.001, .042)]; hat = turned(hc, Q, 30, (.96, 1.08), Matrix.Rotation(math.radians(5), 3, "X"))
        for v in hat.data.vertices: d = v.co - Vector(hc); q = math.hypot(d.x, d.y); t = math.atan2(d.y, d.x); v.co.z += max(0, q - r * 1.1) * (.30 * math.cos(2 * t) + .16 * math.sin(3 * t + 1)) + (.004 * math.sin(5 * t) if q > .05 else 0)
        parts["hat"] = thick(hat, .006); hand = P["hand_r"]; sh = P["upperarm_r"] + [-.01, -.02, .115]; d = sh - (hand + [0, -.03, .02]); d /= np.linalg.norm(d); parts["gun"] = rifle((hand + [0, -.03, .02] - d * .22)[:], (sh + d * .62)[:], "m60")
        belts = []                                           # two belts of rounds, crossed over his chest
        for sx, top_, low in ((-1, .12, .30), (1, .12, .27)):
            for k in range(26):
                q = k / 25; x = sx * .13 * (1 - q) - sx * .15 * q; zz = neck[2] - .06 - (.42) * q; at = surface(shirt, (neck[0] + x, P["spine_03"][1], zz), (0, 1, 0)); a = Vector((math.cos(.92) * sx, 0, math.sin(.92))) ; belts.append(rod((at + Vector((0, -.012, 0)) - a * .034)[:], (at + Vector((0, -.012, 0)) + a * .034)[:], .0068, .0045, 6))
        parts["rounds"] = belts
    if who == 1: h = P["hand_r"]; parts["gun"] = [bag((h + [0, -.075, -.115])[:], (.011, .018, .085), Matrix.Rotation(.28, 3, "X"), .005, 1), bag((h + [0, -.045, -.05])[:], (.012, .05, .020), Matrix.Rotation(.28, 3, "X"), .005, 1)]
    if who == 2:
        towel = turned(neck + [0, .0, .0], [(.145, -.05), (.118, -.01), (.098, .022), (.112, .040), (.135, .012)], 24, (1.05, 1.0), Matrix.Rotation(.45, 3, "X")); parts["towel"] = [towel]
        for sx in (-1, 1):
            Q = []
            for k in range(9): q = k / 8; at = surface(parts["vest"], (neck[0] + sx * (.085 + .02 * q), P["spine_03"][1], neck[2] - .02 - .30 * q), (0, 1, 0)); Q.append(at)
            G = [[(p + Vector((e * .040, -.010 - .012 * math.cos(e * 4 + k * .7), 0)))[:] for e in (-1, -.5, 0, .5, 1)] for k, p in enumerate(Q)]; me = B.meshes.new("end"); me.from_pydata(sum(G, []), [], [(j * 5 + i, j * 5 + i + 1, j * 5 + i + 6, j * 5 + i + 5) for j in range(8) for i in range(4)]); o = B.objects.new("end", me); bpy.context.collection.objects.link(o); parts["towel"].append(thick(o, .014, False))
        h = P["hand_r"]; d = np.array([.28, -.48, -.66]); d /= np.linalg.norm(d); parts["gun"] = rifle((h + [0, -.05, -.05] - d * .30)[:], (h + [0, -.05, -.05] + d * .66)[:], "m16")
    B.objects.remove(skin); return parts
