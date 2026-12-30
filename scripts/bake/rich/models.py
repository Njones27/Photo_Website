"""The models of the rich Washington: python3 scripts/bake/rich/models.py [names]. Shapes follow public dimensions, Nathan's own photos and OpenStreetMap."""
from meshes import *
import bmesh, random, shapely; from mathutils import Matrix

TAU = 2 * math.pi


def fluted(m, x, y, r, z0, z1, mat, flutes=20, levels=4, square=1.18):
    """A Doric column: shallow flutes, a slight swelling, and a real capital."""
    cap = r * .95; zt = z1 - cap; n = flutes * 2; P, N, F = [], [], []
    for j in range(levels + 1):
        t = j / levels; rr = r * (1 - .19 * t ** 1.5)
        for k in range(n + 1):
            a = TAU * k / n; q = rr * (1 if k % 2 == 0 else .925); P.append((x + q * math.cos(a), y + q * math.sin(a), z0 + (zt - z0) * t)); s = a; N.append((math.cos(s), math.sin(s), .02))
    w = n + 1
    for j in range(levels):
        for k in range(n):
            a = j * w + k; e = (P[k + 1][1] - P[k][1], P[k][0] - P[k + 1][0]); l = math.hypot(*e); m.add([P[a], P[a + 1], P[a + w + 1], P[a + w]], [(e[0] / l, e[1] / l, .02)] * 4, [(0, 1, 2), (0, 2, 3)], mat)      # the same direction all the way up, so that no seam shows
    r1 = r * .81; m.lathe([(r1, zt), (r1 * 1.04, zt + cap * .12), (r1 * 1.02, zt + cap * .2), (r * 1.08, zt + cap * .55)], 20, mat, x, y); e = r * square; m.box(x - e, x + e, y - e, y + e, zt + cap * .55, z1, mat, bottom=True)


def half_ring(m, c, u, r, thick, n, mat, sag=1.):
    """A garland hanging between two points on a wall. c: its middle at the top, u: along the wall."""
    out = np.cross(u, [0, 0, 1.]); pts = [np.array(c) + np.array(u) * (-r * math.cos(math.pi * k / n)) + np.array([0, 0, -sag * r * math.sin(math.pi * k / n)]) for k in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        up = np.array([0, 0, thick]); o = out * thick; m.face([tuple(a - up), tuple(b - up), tuple(b + o), tuple(a + o)], mat); m.face([tuple(a + o), tuple(b + o), tuple(b + up), tuple(a + up)], mat)


def seated(z0, faces):
    """The seated Lincoln, 5.8 m high, facing east: a drawing in balls and rods, melted together the way clay is."""
    bpy.ops.object.select_all(action="DESELECT"); parts = []
    def ball(c, r, turn=(0, 0, 0)): bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, location=c); o = bpy.context.object; o.scale = r; o.rotation_euler = turn; parts.append(o)
    def rod(a, b, r0, r1, flat=1.):
        a, b = Vector(a), Vector(b); bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r0, radius2=r1, depth=(b - a).length, location=(a + b) / 2); o = bpy.context.object; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (b - a).to_track_quat("Z", "Y"); o.scale = (1, flat, 1); parts.append(o); ball(a, (r0,) * 3); ball(b, (r1,) * 3)
    def block(x0, x1, y0, y1, h0, h1): bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (h0 + h1) / 2)); o = bpy.context.object; o.scale = (x1 - x0, y1 - y0, h1 - h0); parts.append(o)
    # the chair: a seat, a high back with cloth thrown over it, and arms that end in bundles of rods
    block(-9.0, -6.6, -1.5, 1.5, 0, 1.35); block(-9.25, -8.75, -1.5, 1.5, 0, 4.0); rod((-9.0, -1.5, 4.0), (-9.0, 1.5, 4.0), .27, .27)
    for k in range(9): y = -1.4 + k * .35; rod((-8.72, y, 4.0), (-8.74, y + .05, 1.4), .09, .13)
    for s_ in (-1, 1):
        block(-9.0, -6.3, s_ * 1.72 - .24, s_ * 1.72 + .24, 0, 2.0); block(-9.0, -6.1, s_ * 1.72 - .34, s_ * 1.72 + .34, 2.0, 2.26)
        for k in range(10): a = TAU * k / 10; rod((-6.25 + .27 * math.cos(a), s_ * 1.72 + .27 * math.sin(a), 0), (-6.25 + .27 * math.cos(a), s_ * 1.72 + .27 * math.sin(a), 2.0), .10, .10)
        for h in (.35, 1.05, 1.72): bpy.ops.mesh.primitive_torus_add(location=(-6.25, s_ * 1.72, h), major_radius=.36, minor_radius=.06, major_segments=20, minor_segments=8); parts.append(bpy.context.object)
        # legs, boots and the skirts of the coat
        fwd = .28 if s_ < 0 else -.12; knee = (-5.95 + fwd * .4, s_ * .66, 2.18); foot = (-5.75 + fwd, s_ * .72, .42); rod((-7.9, s_ * .55, 1.85), knee, .56, .40); rod(knee, (foot[0], foot[1], .62), .37, .31); rod((foot[0], foot[1], .62), foot, .33, .29); rod((foot[0] - .12, foot[1], .22), (foot[0] + .62, foot[1] + s_ * .07, .15), .23, .17); rod((-7.3, s_ * .98, 2.05), (-6.35, s_ * 1.02, 1.86), .30, .16); rod((-7.3, s_ * .30, 2.42), (-6.5, s_ * .62, 2.52), .20, .10)
        for k in range(5): rod((-7.6 + k * .32, s_ * (1.06 + .03 * k), 1.75), (-7.55 + k * .30, s_ * (1.20 + .04 * (k % 2)), .55 + .1 * k), .17, .13)
        # shoulders, arms along the chair, hands: one closed, one open
        shoulder = (-8.08, s_ * .93, 3.98); elbow = (-7.72, s_ * 1.62, 2.86); wrist = (-6.45, s_ * 1.66, 2.62); rod(shoulder, elbow, .40, .33); rod(elbow, wrist, .33, .23); [rod((-7.72 - .30 * q, s_ * (1.42 - .5 * q), 3.05 + 1.0 * q), (-7.45 - .30 * q, s_ * (1.72 - .55 * q), 2.80 + 1.0 * q), .07, .05) for q in (0, .22, .42, .7)]; rod((-6.62, s_ * 1.66, 2.62), (-6.50, s_ * 1.66, 2.61), .29, .29); rod(wrist, (-6.2, s_ * 1.66, 2.58), .19, .19)
        if s_ > 0: ball((-5.95, 1.66, 2.55), (.27, .24, .23))
        else:
            ball((-6.0, -1.66, 2.54), (.27, .24, .14))
            for k in range(4): rod((-5.85, -1.82 + k * .11, 2.55), (-5.52, -1.85 + k * .12, 2.36), .062, .05)
        rod((-7.36, s_ * .22, 4.12), (-7.10, s_ * .40, 3.0), .13, .15); rod((-7.10, s_ * .40, 3.0), (-6.95, s_ * .62, 2.25), .15, .13); rod((-7.40, s_ * .50, 4.05), (-7.05, s_ * .62, 2.9), .09, .12); [rod((-7.0 + .5 * q, s_ * (.25 + .1 * q), 2.32 - .05 * q), (-6.6 + .5 * q, s_ * (.95 - .05 * q), 2.36), .07, .05) for q in (0, .6, 1.3)]; [rod((-5.95 + .35 * s_ * -.2 + .03 * q, s_ * (.40 + .13 * q), 1.95), (-5.62 - .02 * q, s_ * (.60 + .08 * q), .62), .07, .10) for q in range(4)]                                    # the open edge of the coat
        ball((-7.63, s_ * .30, 4.25), (.16, .22, .26), (0, 0, s_ * .4))
    rod((-8.2, 0, 1.9), (-8.12, 0, 3.0), .98, .92, 1.); rod((-8.12, 0, 3.0), (-8.12, 0, 3.3), .92, .84); ball((-8.1, 0, 3.92), (.68, 1.10, .50)); rod((-7.30, 0, 3.75), (-7.02, 0, 2.6), .22, .30); rod((-8.05, 0, 4.3), (-7.93, 0, 4.8), .33, .29); ball((-7.55, 0, 4.36), (.12, .20, .10))
    # the head, bent a little forward: skull, brow, long cheeks, nose, beard along the jaw, ears and parted hair
    H_ = Vector((-7.86, 0, 5.12)); at = lambda x, y, z: (H_.x + x * 1.16, H_.y + y * 1.16, H_.z + z * 1.16); ball0 = ball; ball = lambda c, r, turn=(0, 0, 0): ball0(c, tuple(v * 1.16 for v in r), turn); ball(at(-.05, 0, .14), (.43, .345, .40)); ball(at(.06, 0, -.10), (.34, .29, .42)); ball(at(.17, 0, -.42), (.21, .21, .17)); ball(at(.09, 0, -.36), (.27, .285, .17)); rod(at(.36, 0, .10), at(.455, 0, -.115), .045, .072); ball(at(.33, 0, -.25), (.075, .125, .035)); ball(at(.33, 0, -.30), (.07, .10, .035)); rod(at(.315, -.20, .135), at(.315, .20, .135), .062, .062)
    for s_ in (-1, 1):
        ball(at(.27, s_ * .19, -.09), (.10, .085, .09)); ball(at(-.04, s_ * .335, -.03), (.085, .045, .13)); rod(at(-.02, s_ * .29, -.16), at(.12, s_ * .20, -.42), .075, .085); ball(at(.31, s_ * .125, .045), (.05, .06, .03))
        ball(at(-.02, s_ * .13, .30), (.38, .25, .24), (s_ * -.35, 0, 0)); ball(at(.24, s_ * .22, .27), (.13, .12, .15)); ball(at(.02, s_ * .30, .12), (.24, .09, .20))
        ball(at(-.20, s_ * .27, -.05), (.20, .12, .26))
    me = None; bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); o = bpy.context.object
    r = o.modifiers.new("melt", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .034; r.use_smooth_shade = True; q = o.modifiers.new("soften", "SMOOTH"); q.factor = .5; q.iterations = 2; t = bpy.data.textures.new("folds", "CLOUDS"); t.noise_scale = .42; w = o.modifiers.new("folds", "DISPLACE"); w.texture = t; w.strength = .10; w.mid_level = .5; g = o.vertex_groups.new(name="cloth"); bpy.ops.object.modifier_apply(modifier="melt"); bpy.ops.object.modifier_apply(modifier="soften"); w.vertex_group = "cloth"; g.add([v.index for v in o.data.vertices if v.co.z < 4.35 and abs(v.co.y) < 1.5 and v.co.x > -8.6 and v.co.z > .45], 1, "REPLACE"); d = o.modifiers.new("fewer", "DECIMATE"); d.ratio = min(1, faces / (len(o.data.polygons) * 2)); o.data.transform(Matrix.Translation((0, 0, z0))); return o


def lincoln(fine=True):
    """Lincoln Memorial: 36 fluted columns 13.4 m high around a hall, with its frieze, garlands and stairs. Front to the east."""
    m = Mesh(); F = 7.3; steps = 3
    for k in range(steps): e = .75 * (steps - k); m.box(-18.6 - e, 18.6 + e, -28.6 - e, 28.6 + e, F - 1.3 - (steps - k) * .1 if k else -3, F - .45 * (steps - k), MARBLE)
    m.box(-21.4, 21.4, -31.4, 31.4, -3, F - 3.2, WARM); m.box(-18.6, 18.6, -28.6, 28.6, F - .6, F, MARBLE)
    xs, ys = np.linspace(-17., 17., 8), np.linspace(-27.2, 27.2, 12); ring = [(x, y) for x in xs for y in ys if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]
    for x, y in ring: fluted(m, x, y, 1.13, F, 20.7, MARBLE, 20 if fine else 7, 4 if fine else 1)
    m.box(-18.2, 18.2, -28.4, 28.4, 20.7, 21.5, MARBLE, bottom=True); m.box(-18.35, 18.35, -28.55, 28.55, 21.5, 22.2, MARBLE); m.box(-18.5, 18.5, -28.7, 28.7, 22.2, 22.45, MARBLE, bottom=True); m.box(-18.2, 18.2, -28.4, 28.4, 22.45, 23.6, MARBLE); m.box(-19.2, 19.2, -29.4, 29.4, 23.75, 24.35, MARBLE, WARM, bottom=True); m.box(-18.7, 18.7, -28.9, 28.9, 23.55, 23.8, MARBLE, bottom=True)
    sides = [((18.2, -28.4), (0, 1), 56.8), ((18.2, 28.4), (-1, 0), 36.4), ((-18.2, 28.4), (0, -1), 56.8), ((-18.2, -28.4), (1, 0), 36.4)]
    for (x0, y0), (ux, uy), L in sides:
        u = np.array([ux, uy, 0.]); o = np.array([uy, -ux, 0.]); at = lambda s, z, d=0.: np.array([x0, y0, 0.]) + u * s + o * d + [0, 0, z]
        def slab(s, w, z0, z1, d, mat=MARBLE):
            q = [at(s - w / 2, 0, 0), at(s + w / 2, 0, 0), at(s + w / 2, 0, d), at(s - w / 2, 0, d)]; q = [(p[0], p[1]) for p in q]; q = q if (q[1][0] - q[0][0]) * (q[2][1] - q[1][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[1][0]) > 0 else q[::-1]; m.prism(q, z0, z1, mat, bottom=True)
        n = round(L / 1.6)
        for k in range(n + 1): slab(.6 + (L - 1.2) * k / n, .34, 24.35, 24.95, -.0 + .9 if fine else .9)                         # carved ornaments along the edge of the roof
        if fine:
            for k in range(round(L / .55)): slab((k + .5) * L / round(L / .55), .26, 23.32, 23.6, .34)                            # small blocks under the cornice
            q = round(L / 4.72)
            for k in range(q):                                                                                                 # paired wreaths, one for each state
                for j in (-.95, .95):
                    c = at((k + .5) * L / q + j, 23.0, .0); a = [c + u * .46 * math.cos(TAU * i / 10) + np.array([0, 0, .46 * math.sin(TAU * i / 10)]) for i in range(10)]; m.face([tuple(p + o * .12) for p in a][::1], WARM)
    m.box(-13.4, 13.4, -22.4, 22.4, 24.2, 28.7, MARBLE); m.box(-13.7, 13.7, -22.7, 22.7, 24.2, 25.0, MARBLE); m.box(-13.95, 13.95, -22.95, 22.95, 28.7, 29.1, MARBLE, bottom=True); m.box(-14.2, 14.2, -23.2, 23.2, 29.1, 29.7, MARBLE, WARM, bottom=True); m.box(-10, 10, -19.6, 19.6, 29.6, 30.1, GLASS)
    for (x0, y0), u, L, n in (((13.4, -22.4), (0, 1, 0), 44.8, 14), ((13.4, 22.4), (-1, 0, 0), 26.8, 8), ((-13.4, 22.4), (0, -1, 0), 44.8, 14), ((-13.4, -22.4), (1, 0, 0), 26.8, 8)):
        for k in range(n): s = (k + .5) * L / n; half_ring(m, (x0 + u[0] * s, y0 + u[1] * s, 27.9), np.array(u, float), L / n * .42, .24, 8 if fine else 4, MARBLE, .72)
    for y in (-20.5, 20.5): m.box(-12.5, 12.5, min(y, y * .95), max(y, y * .95), F, 20.7, MARBLE)
    m.box(-12.5, -11.5, -20.5, 20.5, F, 20.7, MARBLE); m.face([(-11.45, -9.2, F), (-11.45, 9.2, F), (-11.45, 9.2, 20.2), (-11.45, -9.2, 20.2)], LAMPLIT); m.face([(-11.4, -9.2, F + .03), (11.4, -9.2, F + .03), (11.4, 9.2, F + .03), (-11.4, 9.2, F + .03)], HONED)
    for y in (-9.2, 9.2): f = [(-11.4, y, F), (11.4, y, F), (11.4, y, 20.2), (-11.4, y, 20.2)]; m.face(f if y > 0 else f[::-1], LAMPLIT)
    for a, b in ((-20.5, -6.7), (6.7, 20.5)): m.box(11.5, 12.5, a, b, F, 20.7, MARBLE)
    m.box(-11.5, 11.5, -19.5, 19.5, 20.2, 20.7, WARM, bottom=True); m.box(-3, 1, -3, 3, 20.0, 20.2, LAMP, bottom=True)
    for y in (-3.1, 3.1): fluted(m, 10.8, y, .95, F, 20.2, MARBLE, 12, 1)
    # Lincoln in his chair
    m.box(-9.7, -4.3, -2.6, 2.6, F, F + .35, LAMPLIT); m.box(-9.5, -4.6, -2.35, 2.35, F + .35, F + 2.8, LAMPLIT); m.box(-9.7, -4.4, -2.55, 2.55, F + 2.8, F + 3.1, LAMPLIT, bottom=True)
    from_blender(m, seated(F + 3.1, 9000 if fine else 1100), STATUE, 1.1)
    # two flights of stairs between stone cheeks, each with its tripod urn
    n = 26 if fine else 9; m.steps(20.4, 34, -11.6, 11.6, .6, F - .1, "E", n, WARM); m.steps(38, 50, -19, 19, -3, .6, "E", n // 2, WARM); m.box(33, 38.4, -19, 19, -3, .6, WARM)
    for s in (-1, 1):
        y = s * 13.7; m.box(19.5, 31, y - 2., y + 2., -3, F - .7, WARM); m.box(19.4, 31.2, y - 2.2, y + 2.2, F - .7, F - .2, MARBLE, bottom=True); m.lathe([(1.15, F - .2), (.9, F + .1), (.55, F + .7), (.6, F + 1.6), (1.25, F + 2.5), (1.35, F + 2.8), (.2, F + 2.9)], 14 if fine else 8, MARBLE, 28.6, y)
        m.box(38, 51, min(s * 19, s * 21.6), max(s * 19, s * 21.6), -3, .9, WARM)
    return m


def monument(fine=True):
    """Washington Monument with its round plaza, benches and fifty flags."""
    m = Mesh(); sq = lambda w: [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)]; w = lambda z: 16.8 - 6.3 * z / 152.4; levels = [0, 6, 16, 30, 45.7, 70, 95, 120, 140, 152.4]
    for a, b in zip(levels, levels[1:]): m.prism(sq(w(a)), a, b, WARM if b < 46 else MARBLE, scale=w(b) / w(a))
    m.prism(sq(10.5), 152.4, 169.1, MARBLE, scale=.02); m.prism(sq(.3), 168.9, 169.3, BRIGHT, scale=.05)
    for k in range(4):
        c, s = [(0, -1), (1, 0), (0, 1), (-1, 0)][k]; t = np.array([-s, c], float); n = np.array([c, s], float)
        for u in (-1.6, 1.6):
            for z, e, wd in ((153.4, .9, .9), (156.6, .3, .35)):
                d = lambda zz: 5.25 * (1 - .98 * (zz - 152.4) / 16.7) + .04; p = lambda uu, zz: (*(n * d(zz) + t * uu), zz); m.face([p(u - wd / 2, z), p(u + wd / 2, z), p(u + wd / 2, z + e * .7), p(u - wd / 2, z + e * .7)], DARK)
    c, s = 1, 0; m.face([(8.42, -1.2, 0), (8.42, 1.2, 0), (8.32, 1.2, 4.2), (8.32, -1.2, 4.2)], DARK_METAL)
    for a, b in ((30, 34), (19, 19.35)): m.lathe([(a, .02), (a, .16), (b, .16), (b, -.6)], 64 if fine else 32, WARM)
    for k in range(12):           # curved stone benches
        t0 = TAU * k / 12 + .06; P = [(math.cos(t0 + .4 * i / 4), math.sin(t0 + .4 * i / 4)) for i in range(5)]
        for (a, b), (c, d) in zip(P, P[1:]): m.prism([(a * 26, b * 26), (a * 26.9, b * 26.9), (c * 26.9, d * 26.9), (c * 26, d * 26)], 0, .5, MARBLE)
    n = 5 if fine else 1; strips = 13 if fine else 3
    for q, (x, y) in enumerate(circle(50, 36.)):
        m.column(x, y, .075, 0, 7.8, BRIGHT, 6 if fine else 3, False); m.dome(.13, 7.8, .13, 6, BRIGHT, x, y, 2)
        way = np.array([.91, .40]); side = np.array([-.40, .91]); L, H, top = 2.9, 1.55, 7.6; g = lambda i, z: (*(np.array([x, y]) + way * L * i / n + side * .22 * math.sin(i / n * 7 + q * 1.7) * i / n), z - .25 * (i / n) ** 2 - .05 * math.sin(i * 1.3 + q))
        for j in range(strips):
            for i in range(n):
                star = i < n * .42 and j < strips * .54; a, b = top - H * j / strips, top - H * (j + 1) / strips; f = [g(i, b), g(i + 1, b), g(i + 1, a), g(i, a)]; mat = BLUE if star else RED if j % 2 == 0 else WHITE; m.face(f, mat); m.face(f[::-1], mat)
    return m


def pillar(fine=True):
    """One of the 56 granite pillars of the World War II Memorial, front to the north, with its bronze wreath."""
    m = Mesh(); m.box(-1.35, 1.35, -.55, .55, -.5, .7, PALE)
    for s in (-1, 1): m.box(min(s * .42, s * 1.3), max(s * .42, s * 1.3), -.45, .45, .7, 4.6, PALE)
    m.box(-1.3, 1.3, -.45, .45, 4.6, 5.0, PALE, bottom=True); m.box(-1.42, 1.42, -.58, .58, 5.0, 5.25, PALE, bottom=True); n = 12 if fine else 6
    for y in (-.46, .46):
        for k in range(n):
            a, b = TAU * k / n, TAU * (k + 1) / n; q = lambda t, r, d=0.: (r * math.cos(t), y + (d if y > 0 else -d), 3.3 + r * math.sin(t)); f = [q(a, .48), q(a, .62, .1), q(b, .62, .1), q(b, .48)]; g = [q(a, .62, .1), q(a, .76), q(b, .76), q(b, .62, .1)]
            for h in (f, g): m.face(h if y < 0 else h[::-1], BRONZE); m.face(h[::-1] if y < 0 else h, BRONZE)
    return m


def pavilion(fine=True):
    """The 13 m arch at each end of the World War II Memorial."""
    m = Mesh(); a, b = 3.4, 1.55
    for x in (-1, 1):
        for y in (-1, 1): m.box(min(x * a, x * (a - b)), max(x * a, x * (a - b)), min(y * a, y * (a - b)), max(y * a, y * (a - b)), -.5, 7.4, PALE); fluted(m, x * 1.35, y * 1.35, .32, .4, 6.6, BRONZE, 8, 1)
    n = 10 if fine else 5; r = a - b
    for turn in range(4):         # the round arches and the wall over them
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][turn]; q = lambda u, v, z: (u * c - v * s, u * s + v * c, z)
        for k in range(n):
            t0, t1 = math.pi * k / n, math.pi * (k + 1) / n; x0, x1, z0, z1 = r * math.cos(t0), r * math.cos(t1), 7.4 + r * math.sin(t0), 7.4 + r * math.sin(t1)
            m.face([q(x1, -a, z1), q(x0, -a, z0), q(x0, -a, 10.2), q(x1, -a, 10.2)], PALE); m.face([q(x0, -a, z0), q(x1, -a, z1), q(x1, -a + b, z1), q(x0, -a + b, z0)], PALE); m.face([q(x0, -a + b, z0), q(x1, -a + b, z1), q(x1, -a + b, 10.2), q(x0, -a + b, 10.2)], PALE)
        for s2 in (-1, 1): m.face([q(*p) for p in ([(r, -a, 7.4), (a, -a, 7.4), (a, -a, 10.2), (r, -a, 10.2)] if s2 > 0 else [(-a, -a, 7.4), (-r, -a, 7.4), (-r, -a, 10.2), (-a, -a, 10.2)])], PALE)
    m.box(-3.7, 3.7, -3.7, 3.7, 10.2, 10.9, PALE, bottom=True); m.box(-3.3, 3.3, -3.3, 3.3, 10.9, 12.4, PALE); m.box(-3.6, 3.6, -3.6, 3.6, 12.4, 12.9, PALE, bottom=True); return m


_dressed = {}
def dressed(who, k):
    """A dressed figure from figure.py. Letting its clothes fall takes a few minutes, so it is kept in WORK."""
    import figure; from data import WORK; f = f"{WORK}/{who}{k}.blend"
    if (who, k) in _dressed: return _dressed[who, k]
    if not os.path.exists(f):
        made = getattr(figure, who)(k)
        for n, o in made.items():
            for q in o if isinstance(o, list) else [o]: q.name = n
        bpy.ops.wm.save_as_mainfile(filepath=f, copy=True)
    with bpy.data.libraries.load(f) as (src, dst): dst.objects = src.objects
    for o in dst.objects: o.name.startswith("scene") or bpy.context.collection.objects.link(o)
    _dressed[who, k] = [o for o in dst.objects if o.type == "MESH"]; return _dressed[who, k]


def outward(o):
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()


def stand(m, who, k, mat, budget, size, x=0., y=0., turn=0., lift=0.):
    """Put a dressed figure into a drawing, front to the north. budget: triangles for each kind of part."""
    c, s = -math.cos(turn), -math.sin(turn); first = len(m.v)
    for o in dressed(who, k):
        n = o.name.split(".")[0]; many = sum(q.name.split(".")[0] == n for q in dressed(who, k)); most = budget.get(n, budget["rest"]) / many
        if most < 1: continue
        outward(o) if n in ("gear", "gun", "towel", "belt", "hat", "rounds", "collar", "boots", "helmet") else None; d = o.modifiers.new("fewer", "DECIMATE"); tris = sum(len(p.vertices) - 2 for p in o.data.polygons); d.ratio = min(1, most / tris); from_blender(m, o, mat, 2.9 if n in ("poncho", "legs", "shirt", "head", "hands", "hair", "boots", "vest") else .7); o.modifiers.remove(d)
    m.v[first:] = [((p[0] * c - p[1] * s) * size + x, (p[0] * s + p[1] * c) * size + y, p[2] * size + lift, p[3] * c - p[4] * s, p[3] * s + p[4] * c, *p[5:]) for p in m.v[first:]]


def soldier(kind=0, fine=True):
    """A soldier on patrol in a rain poncho, 2.2 m tall, after the figures of the Korean War Veterans Memorial. Front to the north."""
    m = Mesh(); stand(m, "patrol", kind, SILVER, dict(poncho=3000, legs=500, head=900, eyes=0, hands=500, boots=400, helmet=500, gun=300, collar=80, rest=100) if fine else dict(poncho=1000, legs=140, head=280, eyes=0, hands=130, boots=120, helmet=160, gun=90, collar=40, rest=20), 1.17, lift=.05)
    m.box(-.30, .30, -.62, .50, -.3, .035, HONED)
    for x in (-.55, .55): m.lathe([(.07, -.1), (.07, .05), (.055, .07)], 6 if fine else 4, DARK, x, .75); m.face([(x + .05, .80, .071), (x - .05, .80, .071), (x - .05, .70, .071), (x + .05, .70, .071)], LAMP)      # the lights at his feet
    return m


def letters(text, tall, deep=.03):
    """Raised letters standing up, middle at 0, seen from the north."""
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.align_x = "CENTER"; c.size = tall / .70; c.extrude = deep / 2; c.resolution_u = 2; c.space_character = 1.12; o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    m = Mesh(); from_blender(m, o, STEEL, .5); bpy.data.objects.remove(o); m.v = [(-x, z, y, -nx, nz, ny, k) for x, y, z, nx, ny, nz, k in m.v]; return m


def flag(fine=True):
    """The flag of the United States, 1.5 m by 2.4 m, hanging in still air from a pole of 10.7 m."""
    m = Mesh(); tube(m, (0, 0, 0), (0, 0, 10.6), .085, .05, STEEL); m.dome(.11, 10.66, .11, 8, LAMP, rings=3); m.lathe([(.45, -.3), (.45, .12), (.12, .2)], 12, POLISH)
    nu, nv = (26, 26) if fine else (13, 13); W_, H_ = 2.4, 1.5; P = np.zeros((nv + 1, nu + 1, 3))
    for j in range(nv + 1):
        v = j / nv; out = np.zeros(2)
        for k in range(nu + 1):
            u = k / nu; a = .30 + 1.15 * math.sin(u * 13.5 + v * 1.3) * min(1, u * 5) * (.75 + .25 * v)                                     # it folds as it falls
            if k: out = out + np.array([math.cos(a), math.sin(a)]) * W_ / nu * (.40 + .10 * v)
            P[j, k] = (.07 + out[0], out[1], 10.35 - v * H_ - u ** .8 * 1.35 - .10 * u * math.sin(v * 5 + 1))
    n = np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]); N = np.zeros_like(P)
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)): N[a:nv + a, b:nu + b] += n
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    for j in range(nv):
        for k in range(nu):
            q = [(j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1)]; canton = k / nu < .4 and j / nv < 7 / 13; star = canton and (j + k) % 2 == 0
            mat = BLUE if canton else RED if (j * 13 // nv) % 2 == 0 else WHITE
            m.add([tuple(P[a]) for a in q], [tuple(N[a]) for a in q], [(0, 1, 2), (0, 2, 3)], mat); m.add([tuple(P[a]) for a in q], [tuple(-N[a]) for a in q], [(0, 2, 1), (0, 3, 2)], mat)
            if star and fine:
                c = sum(P[a] for a in q) / 4; e, f = (P[j, k + 1] - P[j, k]) * .22, (P[j + 1, k] - P[j, k]) * .32
                for side in (1, -1): w = N[j, k] * .012 * side; r = [c - e - f + w, c - e + f + w, c + e + f + w, c + e - f + w][::side]; m.add([tuple(x) for x in r], [tuple(N[j, k] * side)] * 4, [(0, 1, 2), (0, 2, 3)], WHITE)
    return m


def rock(m, x, y, z0, r, rnd):
    """A block of broken stone, half sunk in the bank."""
    P = []; a0 = rnd.random() * TAU
    for j, (h, w) in enumerate(((-.5, .75), (.12, 1.), (.52, .62))):
        for k in range(5): a = a0 + TAU * (k + j * .4) / 5; e = r * w * rnd.uniform(.72, 1.18); P.append((x + e * math.cos(a), y + e * math.sin(a) * .8, z0 + r * h * rnd.uniform(.8, 1.2)))
    c = np.array((x, y, z0 - r * .2)); N = [tuple((np.array(p) - c) / np.linalg.norm(np.array(p) - c)) for p in P]; m.add(P, N, [t for j in (0, 5) for k in range(5) for t in ((j + k, j + (k + 1) % 5, j + 5 + (k + 1) % 5), (j + k, j + 5 + (k + 1) % 5, j + 5 + k))] + [(10, 11, 12), (10, 12, 13), (10, 13, 14)], WEATHERED)


def drops(m, p, v, r, n=26, size=.05, g=9.8, end=0.):
    """Water thrown from p at the speed v: drops along its arc, more scattered the longer they fly."""
    T = (v[2] + math.sqrt(v[2] ** 2 + 2 * g * max(0, p[2] - end))) / g
    n = int(n * 2.4)                                        # thin streaks along the way each drop flies, as a camera sees falling water
    for k in range(n):
        t = T * (k + r.random()) / n; j = .010 + .09 * (t / T) ** 2 * math.hypot(*v) / 6; c = np.array((p[0] + v[0] * t + r.gauss(0, j), p[1] + v[1] * t + r.gauss(0, j), p[2] + v[2] * t - g * t * t / 2)); e = size * r.uniform(.5, 1.5); a = r.random() * math.pi
        w = np.array((v[0], v[1], v[2] - g * t)); w *= e * 2.4 / max(1.5, np.linalg.norm(w)); u = np.array((math.cos(a), math.sin(a), 0)) * e * .42
        m.face([tuple(c - u - w * .5), tuple(c + u - w * .1), tuple(c + w)], SPRAY)


def hedge(m, line, w, h, z):
    """A clipped hedge along a line on the map, its faces a little uneven, as leaves are. z: the height of the ground at a place."""
    r = random.Random(5); n = max(2, int(line.length / .8)); rows = []
    for k in range(n + 1):
        p, q = line.interpolate(line.length * k / n), line.interpolate(min(line.length, line.length * k / n + .4)); a = line.interpolate(max(0, line.length * k / n - .4)); d = np.array((q.x - a.x, q.y - a.y)); d /= np.linalg.norm(d); o = np.array((-d[1], d[0])); g = z(p.x, p.y); j = lambda e=.07: r.uniform(-e, e)
        rows.append([(p.x + o[0] * u, p.y + o[1] * u, g + v) for u, v in ((-w / 2 + j(), -.2), (-w / 2 - .04 + j(), h * .55), (-w / 2 + .10 + j(), h - .10 + j()), (-w * .2, h + j()), (w * .2, h + j()), (w / 2 - .10 + j(), h - .10 + j()), (w / 2 + .04 + j(), h * .55), (w / 2 + j(), -.2))])
    for A, B in zip(rows, rows[1:]):
        for k in range(7): f = [A[k], A[k + 1], B[k + 1], B[k]]; m.face(f if np.dot(np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])), np.subtract(A[k], np.mean(A, 0))) > 0 else f[::-1], HEDGE)
    for A in (rows[0], rows[-1]): m.face(A, HEDGE); m.face(A[::-1], HEDGE)


def bush(m, x, y, z0, w, h, r):
    """A rounded evergreen: a lumpy dome with leaves standing out of it."""
    n, rings = 9, 4; P = [[None] * n for _ in range(rings)]
    for j in range(rings):
        t = j / (rings - .4); rr = w * math.cos(t * 1.45) ** .55
        for k in range(n): e = r.uniform(.86, 1.12); a = TAU * k / n; P[j][k] = (x + rr * e * math.cos(a), y + rr * e * math.sin(a), z0 + h * 1.15 * math.sin(t * 1.5) * r.uniform(.95, 1.05))
    c = np.array((x, y, z0 + h * .3)); nor = lambda p: tuple((np.array(p) - c) / np.linalg.norm(np.array(p) - c)); top = (x, y, z0 + h * 1.15)
    for j in range(rings - 1):
        for k in range(n): q = [P[j][k], P[j][(k + 1) % n], P[j + 1][(k + 1) % n], P[j + 1][k]]; m.add(q, [nor(p) for p in q], [(0, 1, 2), (0, 2, 3)], HEDGE)
    for k in range(n): q = [P[-1][k], P[-1][(k + 1) % n], top]; m.add(q, [nor(p) for p in q], [(0, 1, 2)], HEDGE)


def little_flag():
    """A flag on a stick, 30 cm, as people leave them in the lawn or against a wall."""
    m = Mesh(); tube(m, (0, 0, 0), (0, .10, .42), .004, .003, WARM); q = lambda u, v: (.004 + u * .2, .10 * (.40 - v * .13) / .42 + .012 * math.sin(u * 7), .40 - v * .13 - u * .03)
    for j in range(7):
        for k in range(5):
            mat = BLUE if k < 2 and j < 4 else RED if j % 2 == 0 else WHITE; f = [q(k / 5, j / 7), q(k / 5, (j + 1) / 7), q((k + 1) / 5, (j + 1) / 7), q((k + 1) / 5, j / 7)]; m.face(f, mat); m.face(f[::-1], mat)
    return m


def posy(seed=0, color=RED, n=7):
    """A bunch of flowers in paper, lying against a wall. The wall is north of it."""
    r = random.Random(seed); m = Mesh(); lean = lambda p: (p[0], p[1] * .55 + p[2] * .34, p[2] * .9 + p[1] * -.12)
    ring = [(.022, 0), (.10, .26)]; N_ = 8
    for k in range(N_): a, b = TAU * k / N_, TAU * (k + 1) / N_; f = [lean((R_ * math.cos(t), R_ * math.sin(t), h)) for (R_, h), t in ((ring[0], a), (ring[0], b), (ring[1], b), (ring[1], a))]; m.face(f, WHITE); m.face(f[::-1], PALE)
    for k in range(n):
        a = TAU * k / n + r.random(); d = .085 * math.sqrt((k + .4) / n); c = lean((d * math.cos(a), d * math.sin(a), .29 + r.uniform(-.02, .04))); tube(m, lean((0, 0, .1)), c, .004, .004, HEDGE)
        for ring_ in range(2):
            for q in range(5):
                t0 = TAU * (q + ring_ * .5) / 5; e = .030 - .010 * ring_; tip = [(c[0] + e * math.cos(t0 + w) * s_, c[1] + e * math.sin(t0 + w) * s_ * .8, c[2] + .010 + .014 * ring_ + z_) for w, s_, z_ in ((0, .15, -.012), (-.62, .9, .004), (0, 1.12, .012), (.62, .9, .004))]; m.face(tip, color); m.face(tip[::-1], color)
    for k in range(6): a = TAU * k / 6 + .3; p = [lean((d * math.cos(a + w), d * math.sin(a + w), h)) for d, w, h in ((.03, 0, .2), (.12, -.2, .27), (.17, 0, .30), (.12, .2, .27))]; m.face(p, HEDGE); m.face(p[::-1], HEDGE)
    return m


def wreath(color=RED):
    """A wreath on a wire stand, 1.5 m high, its front to the south."""
    r = random.Random(3); m = Mesh()
    for a, b in (((-.32, -.12, 0), (0, .10, 1.46)), ((.32, -.12, 0), (0, .10, 1.46)), ((0, .55, 0), (0, .10, 1.46)), ((-.22, -.05, .42), (.22, -.05, .42))): tube(m, a, b, .009, .009, DARK_METAL)
    c = np.array((0, -.04, .98)); up, side = np.array((0, .15, .99)), np.array((1, 0, 0)); out = np.array((0, -.99, .15))
    for k in range(170):                    # leaves and blossoms around a ring
        a = r.random() * TAU; b = r.random() * TAU; mid = c + (side * math.cos(a) + up * math.sin(a)) * (.31 + .075 * math.cos(b)) + out * .075 * abs(math.sin(b)); n = (mid - c) * .5 + out * .5 + np.array([r.uniform(-.2, .2) for _ in range(3)]); n /= np.linalg.norm(n); t = np.cross(n, (.3, .2, .9)); t /= np.linalg.norm(t); u = np.cross(n, t); bloom = k % 5 == 0; e = .052 if bloom else .062
        f = [tuple(mid + n * (.02 if bloom else 0) + (t * math.cos(w) + u * math.sin(w) * (.9 if bloom else .42)) * e) for w in np.linspace(0, TAU, 7 if bloom else 5)[:-1]]; m.face(f, color if bloom else HEDGE); m.face(f[::-1], HEDGE)
    for s_ in (-1, 1): f = [(s_ * .02, -.14, .72), (s_ * .10, -.15, .70), (s_ * .17, -.15, .36), (s_ * .07, -.15, .34)][::s_]; m.face(f, WHITE); m.face(f[::-1], WHITE)
    return m


def directory():
    """The stand with the book of names, 1.1 m high, read from the south."""
    m = Mesh(); m.box(-.20, .20, -.10, .10, 0, .96, POLISH); q = [(-.34, -.24, .98), (.34, -.24, .98), (.34, .24, 1.16), (-.34, .24, 1.16)]; m.face(q, POLISH); m.face([(x, y, z - .05) for x, y, z in q][::-1], POLISH)
    for a, b in zip(q, q[1:] + q[:1]): m.face([(a[0], a[1], a[2] - .05), (b[0], b[1], b[2] - .05), b, a], POLISH)
    for s_ in (-1, 1): f = [(s_ * .01, -.17, 1.035), (s_ * .26, -.17, 1.022), (s_ * .26, .16, 1.145), (s_ * .01, .16, 1.158)][::s_]; m.face(f, WHITE)
    return m


def servicemen(fine=True):
    """Three bronze soldiers standing close together, after The Three Servicemen. Front to the north."""
    m = Mesh(); b = dict(legs=1500, shirt=1900, vest=1500, head=1700, hands=900, hair=500, eyes=60, boots=500, belt=160, gear=700, hat=500, gun=420, rounds=900, towel=500, rest=100)
    for i, (x, y, turn) in enumerate(((.80, .10, .10), (0., .02, 0.), (-.74, -.16, -.12))): stand(m, "infantry", i, BRONZE, b if fine else {k: v * .30 for k, v in b.items()}, 1.27, x, y, turn, .24)
    m.prism(circle(18, 1.75), -.5, .22, WEATHERED, scale=.96); return m


def tower(fine=True):
    """The control tower of Reagan National: ribbed concrete bands that widen toward the cab, after Nathan's photo of it. 61 m."""
    m = Mesh(); n = 16 if fine else 10; prof = []; z = 0
    for k in range(11):
        r = 4.5 if k < 6 else 4.5 + (k - 5) * .16; h = 4.05; prof += [(r, z), (r + .28, z + .5), (r + .28, z + h * .52), (r + .02, z + h * .66), (r + .02, z + h * .70)]
        if k in (5, 7, 9, 10): m.lathe([(r + .06, z + h * .72), (r + .06, z + h * .92)], n, GLASS)
        prof += [(r, z + h * .72), (r, z + h)]; z += h
    m.lathe(prof, n, PALE); m.lathe([(5.4, z), (6.5, z + .8), (6.7, z + .8), (6.7, z + 1.2), (5.7, z + 1.2)], n, PALE); m.lathe([(6.62, z + 1.2), (6.62, z + 2.2)], n, BRIGHT)
    m.lathe([(5.5, z + 1.2), (5.5, z + 2.4)], n, PALE); m.lathe([(5.55, z + 2.4), (6.35, z + 6.0)], n, GLASS); z += 6.0; m.lathe([(6.9, z), (7.0, z + .5), (7.0, z + 1.3), (6.1, z + 1.6), (0, z + 1.7)], n, PALE)
    for x, y in circle(n, 6.0, start=TAU / n / 2): tube(m, (x * .93, y * .93, z - 3.6), (x * 1.06, y * 1.06, z), .22, .22, PALE)
    for r, h in ((6.6, 1.0), (6.6, 1.8)):
        for (a, b), (c, d) in zip(circle(n, r), circle(n, r)[1:] + circle(n, r)[:1]): tube(m, (a, b, z + 1.3 + h), (c, d, z + 1.3 + h), .08, .08, BRIGHT)
    m.lathe([(3.4, z + 1.6), (3.4, z + 3.4), (0, z + 3.6)], n, PALE); m.dome(1.2, z + 3.4, 1.6, 12, WHITE, .8, .6, 4)
    for k, (x, y) in enumerate(circle(11, 4.9)): tube(m, (x, y, z + 1.4), (x, y, z + 5 + (k * 7 % 5) * 1.1), .10, .04, BRIGHT)
    return m


def jet(tail=BLUE, fine=True):
    """A parked airliner, 36 m long, nose to the north."""
    m = Mesh(); n = 20 if fine else 10; R = 1.95; ys = [(18, .06), (17.6, .55), (16.8, 1.1), (15.4, 1.6), (13.2, 1.92), (10, 1.95), (-7, 1.95), (-11, 1.6), (-15, .85), (-17.8, .25)]; H = 3.6; P = []
    for k, (y, r) in enumerate(ys):
        up = max(0, (-7 - y)) * .115 - max(0, y - 13) * .10
        for j in range(n): t = TAU * j / n; P.append((r * math.sin(t), y, H + up + r * math.cos(t)))
    me = bpy.data.meshes.new("jet"); me.from_pydata(P, [], [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j)[::-1] for k in range(len(ys) - 1) for j in range(n)]); o = bpy.data.objects.new("jet", me); bpy.context.collection.objects.link(o); from_blender(m, o, WHITE, 1.2)
    def wing(root, tip, thick, mat, both=True):
        for s in (-1, 1) if both else (1,):
            a, b, c, d = [np.array((p[0] * s, p[1], p[2])) for p in (*root, *tip)]; e = np.array([0, 0, thick]) if both else np.array([thick, 0, 0]); f = e * .3
            for q in ([a + e, b + e * .4, d + f * .4, c + f], [a - e, c - f, d - f * .4, b - e * .4], [a + e, c + f, c - f, a - e], [b + e * .4, b - e * .4, d - f * .4, d + f * .4]): m.face([tuple(p) for p in (q if s > 0 else q[::-1])], mat)
    wing(((1.5, 4.2, 2.7), (1.5, -3.2, 2.6)), ((16.6, -4.6, 4.0), (16.6, -6.4, 4.0)), .32, BRIGHT); wing(((16.55, -4.7, 4.0), (16.55, -6.4, 4.0)), ((17.3, -6.5, 6.3), (17.3, -7.3, 6.3)), .08, tail); wing(((.7, -13.6, 5.2), (.7, -16.6, 5.2)), ((6.2, -16.8, 5.9), (6.2, -18.2, 5.9)), .14, WHITE)
    wing(((0, -10.4, 5.4), (0, -16.8, 5.3)), ((0, -16.6, 11.6), (0, -18.8, 11.6)), .20, tail, False)
    for s in (-1, 1):
        Q = []; prof = [(3.9, .95), (4.3, 1.08), (3.2, 1.15), (1.2, .95), (.2, .62)]
        for y, r in prof[::-1]:
            for j in range(12): t = TAU * j / 12; Q.append((s * 5.6 + r * math.sin(t), y + 1.2, 1.75 + r * math.cos(t)))
        me = bpy.data.meshes.new("engine"); me.from_pydata(Q, [], [(k * 12 + j, k * 12 + (j + 1) % 12, (k + 1) * 12 + (j + 1) % 12, (k + 1) * 12 + j) for k in range(4) for j in range(12)]); o = bpy.data.objects.new("engine", me); bpy.context.collection.objects.link(o); from_blender(m, o, tail if tail != RED else BRIGHT, 1.1); m.face([(s * 5.6 + .93 * math.sin(TAU * j / 12), 5.0, 1.75 + .93 * math.cos(TAU * j / 12)) for j in range(12)], DARK)
        for y in np.linspace(12.6, -8.6, 34 if fine else 0): m.face([(s * 1.945, y + d, z) for d, z in ((-.13 * s, 3.95), (.13 * s, 3.95), (.13 * s, 4.32), (-.13 * s, 4.32))], DARK)
        tube(m, (s * 2.8, -.8, 2.4), (s * 2.8, -.8, .4), .25, .25, BRIGHT); m.box(s * 2.8 - .45, s * 2.8 + .45, -1.3, -.3, 0, .95, DARK)
    tube(m, (0, 13.4, 2.2), (0, 13.4, .3), .2, .2, BRIGHT); m.box(-.3, .3, 13, 13.8, 0, .7, DARK); m.face([(-1.0, 16.55, 4.05), (-.75, 16.95, 3.75), (.75, 16.95, 3.75), (1.0, 16.55, 4.05), (.6, 16.1, 4.45), (-.6, 16.1, 4.45)][::-1], DARK); return m


def car(paint=WHITE, fine=True):
    """A saloon car, front to the north: a rounded body with wheel arches, windows that lean in, and real wheels."""
    #        along  half width, hood or window line, roof, half width of the roof
    S = [(-2.30, .70, .62, .62, .60), (-2.24, .82, .90, .90, .66), (-1.75, .89, .96, .99, .66), (-1.15, .91, .97, 1.36, .58), (-.55, .92, .95, 1.44, .60), (.15, .92, .93, 1.43, .60), (.62, .92, .92, 1.30, .60), (1.12, .91, .90, .95, .66), (1.75, .88, .82, .85, .62), (2.18, .80, .70, .72, .56), (2.32, .66, .55, .55, .50)]
    m = Mesh(); arch = lambda y, z: max(z, .34 + math.sqrt(max(0, .39 ** 2 - min(abs(y - 1.38), abs(y + 1.38)) ** 2)) if min(abs(y - 1.38), abs(y + 1.38)) < .39 else 0); Y = sorted({q[0] for q in S} | {w + d for w in (-1.38, 1.38) for d in ((-.40, -.36, -.2, 0, .2, .36, .40) if fine else (-.41, -.3, 0, .3, .41))}); at = lambda y, k: float(np.interp(y, [q[0] for q in S], [q[k] for q in S])); P, N, F = [], [], []
    rows = []
    for y in Y: w, h, t, g = (at(y, k) for k in (1, 2, 3, 4)); lo = arch(y, .20 if abs(y) < 2.25 else .32); rows.append([(w * .97, lo), (w, max(lo, .52)), (w * .985, max(lo, .74)), (w * .93, h), (g + .06, h + (t - h) * .90), (g * .6, t), (0, t + .02)])
    for (y0, A), (y1, C) in zip(zip(Y, rows), zip(Y[1:], rows[1:])):
        for k in range(6):
            for s in (-1, 1):
                q = [(s * A[k][0], y0, A[k][1]), (s * A[k + 1][0], y0, A[k + 1][1]), (s * C[k + 1][0], y1, C[k + 1][1]), (s * C[k][0], y1, C[k][1])]; mid = (y0 + y1) / 2; lift = A[4][1] - A[3][1] + C[4][1] - C[3][1]
                m.face(q if s < 0 else q[::-1], GLASS if (k == 3 and lift > .30 and abs(mid + .28) > .06) or (k >= 4 and (.62 <= mid <= 1.12 or -1.75 <= mid <= -1.15)) else paint)
    n = 12 if fine else 8
    for x in (-.80, .80):
        for y in (-1.38, 1.38):
            for r, x0, mat in ((.33, .115, DARK), (.21, .118, BRIGHT))[:2 if fine else 1]:
                for s in (-1, 1): m.face([(x + s * x0, y + r * math.cos(TAU * k / n) * s, .33 + r * math.sin(TAU * k / n)) for k in range(n)], mat)
            for k in range(12 if fine else 0): a, b = TAU * k / 12, TAU * (k + 1) / 12; m.face([(x - .11, y + .33 * math.cos(a), .33 + .33 * math.sin(a)), (x - .11, y + .33 * math.cos(b), .33 + .33 * math.sin(b)), (x + .11, y + .33 * math.cos(b), .33 + .33 * math.sin(b)), (x + .11, y + .33 * math.cos(a), .33 + .33 * math.sin(a))], DARK)
    for s in (-1, 1): m.face([(s * .74, 2.215, .56), (s * .42, 2.30, .54), (s * .42, 2.27, .66), (s * .74, 2.19, .69)][::s], LAMP); m.face([(s * .80, -2.262, .66), (s * .46, -2.29, .66), (s * .46, -2.262, .84), (s * .78, -2.25, .84)][::-s], RED); m.box(min(s * .90, s * 1.02), max(s * .90, s * 1.02), .70, .84, .92, 1.03, paint)
    m.face([(-.62, 2.33, .24), (.62, 2.33, .24), (.62, 2.33, .44), (-.62, 2.33, .44)][::-1], DARK); return m


def globe_lamp(fine=True):
    """The Washington globe lamp that stands along the Mall."""
    m = Mesh(); n = 8 if fine else 5; m.lathe([(.26, 0), (.26, .35), (.15, .55), (.075, 1.1), (.055, 3.7), (.13, 3.8), (.10, 3.95)], n, DARK); m.dome(.2, 4.18, .24, n, LAMP, rings=3); m.lathe([(.1, 3.95), (.2, 4.18)], n, LAMP); return m


def road_lamp(fine=True):
    m = Mesh(); tube(m, (0, 0, 0), (0, 0, 8.6), .2, .12, BRIGHT); tube(m, (0, 0, 8.5), (0, 2.1, 9.1), .1, .08, BRIGHT); m.box(-.16, .16, 1.9, 2.7, 9.05, 9.2, DARK_METAL); m.box(-.13, .13, 1.95, 2.65, 8.97, 9.06, LAMP, bottom=True); return m


def bench(fine=True):
    m = Mesh()
    for k in range(4): m.box(-.95, .95, -.05 + k * .13, .05 + k * .13, .43, .47, DARK_BRICK, bottom=True)
    for k in range(3): m.box(-.95, .95, -.14, -.10, .56 + k * .14, .66 + k * .14, DARK_BRICK, bottom=True)
    for x in (-.85, .85): m.box(x - .03, x + .03, -.12, .42, 0, .43, DARK); m.box(x - .03, x + .03, -.17, -.12, 0, .98, DARK)
    return m


# ---- buildings drawn from their real outline: the airport and the lodge by the Washington Monument
def sides(ring, bay):
    """The outline in pieces of about `bay` metres, counterclockwise: both ends, and the way out."""
    for a, b in zip(ring, ring[1:]):
        a, b = np.array(a, float), np.array(b, float); L = math.dist(a, b)
        if L < .3: continue
        n = max(1, round(L / bay)); o = np.array([(b - a)[1], -(b - a)[0]]) / L
        for k in range(n): yield a + (b - a) * k / n, a + (b - a) * (k + 1) / n, o, L / n


def outline(p, by=0., ease=1.): return list(shapely.geometry.polygon.orient(max(getattr(p.buffer(by, join_style=2), "geoms", [p.buffer(by, join_style=2)]), key=lambda g: g.area).simplify(ease)).exterior.coords)


def lid(m, ring, z, mat):
    import mapbox_earcut as cutter
    V = np.array(ring)[:-1]
    for t in cutter.triangulate_float64(V, np.array([len(V)], "<u4")).reshape(-1, 3):
        f = [(*V[k], z) for k in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)


def strip(m, a, b, o, z0, z1, out, mat, top=None):
    """A flat band on a wall, standing out from it. top: how far its upper edge leads back in."""
    p, q = a + o * out, b + o * out; m.face([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], mat)
    if top is not None: r, s = a + o * top, b + o * top; m.face([(*p, z1), (*q, z1), (*s, z1), (*r, z1)], mat); m.face([(*r, z0), (*s, z0), (*q, z0), (*p, z0)], mat) if top < out else None


def post(m, p, o, z0, z1, wide, deep, mat):
    d = np.array([-o[1], o[0]]) * wide / 2; c = [p - d, p - d + o * deep, p + d + o * deep, p + d]
    for u, v in ((c[1], c[0]), (c[2], c[1]), (c[3], c[2])): f = [(*u, z0), (*v, z0), (*v, z1), (*u, z1)]; m.face(f[::-1], mat)


def hall(p, h, style, fine=True, seed=1):
    """p: the outline in metres. style: terminal, hangar or garage."""
    m = Mesh(); rnd = random.Random(seed); ring = outline(p, 0, .8 if fine else 2.5); bay = {"terminal": 6.2, "hangar": 7.5, "garage": 9.}[style] * (1 if fine else 4)
    for a, b, o, l in sides(ring, bay):
        d = (b - a) / l; at = lambda s: a + d * s
        if style == "terminal":
            floors = [(.9, 6.6), (8., h - 2.4)] if h > 13 else [(.9, h - 2.)]; strip(m, a, b, o, -2, .9, .12, PALE, 0)
            for z0, z1 in floors:
                strip(m, a, b, o, z0, z1, 0, CURTAIN)
            if h > 13: strip(m, a, b, o, 6.6, 8., .30, PALE, 0)
            if fine: post(m, a, o, -1, h - 2, .42, .55, WHITE)
        elif style == "garage":
            z = 0
            while z < h - 1:
                strip(m, a, b, o, z - (2 if z == 0 else 0), z + 1.15, .15, PALE, -.6); strip(m, a, b, o, z + 1.15, z + 3.3, -.9 if fine else 0, DARK); z += 3.3
            post(m, a, o, -1, z, .7, .1, PALE); strip(m, a, b, o, z - .1, z + 1.1, .15, PALE, -.2); h_ = z
        else:
            big = l > 5 and math.dist(a, b) > 5; strip(m, a, b, o, -2, 1.1, .10, PALE, 0); strip(m, a, b, o, 1.1, h - 3.4, 0, PALE); strip(m, a, b, o, h - 3.4, h - 1.7, -.05, GLASS); strip(m, a, b, o, h - 1.7, h, 0, PALE)
            if fine:
                for k in range(int(l / 2.5)): post(m, at(1.2 + k * 2.5), o, 1.1, h - 3.4, .22, .16, WHITE)
                post(m, a, o, -1, h, .6, .35, DARK_METAL)
        if style != "garage": strip(m, a, b, o, h - (2.4 if h > 13 else 1.6), h + .5, .9 if style == "terminal" else .35, WHITE, 0)
    top = h_ if style == "garage" else h; lid(m, ring, top, ASPHALT if style == "garage" else WEATHERED)
    if style == "garage": return m
    for a, b, o, l in sides(ring, 40): strip(m, b, a, -o, top - .1, top + .5, 0, PALE)       # the inside of the roof edge
    q = shapely.Polygon(ring); r = np.array(q.minimum_rotated_rectangle.exterior.coords); u = r[1] - r[0]; u = u / np.hypot(*u); v = np.array([-u[1], u[0]]); wide, slim = q.buffer(-10), q.buffer(-4); c = np.array(q.centroid.coords[0])
    P = (r[:4] - c) @ np.array([u, v]).T; G = 13.7                                                      # the domes of Terminal 2 stand on a grid of 45 feet
    for i in np.arange(P[:, 0].min(), P[:, 0].max(), G):
        for j in np.arange(P[:, 1].min(), P[:, 1].max(), G):
            x, y = c + u * (i + G / 2) + v * (j + G / 2); here = shapely.Point(x, y)
            if style == "terminal" and h > 13 and wide.contains(here):
                n = 12 if fine else 6; m.lathe([(6.3, top), (6.3, top + .7)], n, WHITE, x, y); m.dome(6.1, top + .7, 2.3, n, PALE, x, y, 4 if fine else 2, 1.2); m.lathe([(1.2, top + 2.9), (1.2, top + 3.5), (0, top + 3.7)], 8 if fine else 5, GLASS, x, y)
            elif slim.contains(here) and rnd.random() < (.42 if style == "terminal" else .3):
                w, l_, t = rnd.uniform(1.2, 3), rnd.uniform(1.6, 5), rnd.uniform(1.1, 2.6); k = [tuple(np.array([x, y]) + u * sx * l_ + v * sy * w) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m.prism(k, top, top + t, rnd.choice((PALE, PALE, WHITE, DARK_METAL)))
                if fine: m.prism([tuple(np.array([x, y]) + u * (sx * l_ * .4 + l_ * .3) + v * sy * w * .5) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], top + t, top + t + .5, DARK_METAL)
    return m


def lodge(fine=True):
    """The Washington Monument Lodge: a small house of white marble under a hipped roof of slate, a porch with columns to the east and west. 12 by 13.8 m."""
    m = Mesh(); X, Y, H = 5.6, 6.5, 4.5; P = 1.35                                                     # P: how far the porches are cut in
    m.box(-X - .25, X + .25, -Y - .25, Y + .25, -1, .32, WARM)
    for s in (-1, 1): m.box(-X, X, min(s * 2.6, s * Y), max(s * 2.6, s * Y), .32, H, MARBLE)
    m.box(-X + P, X - P, -2.6, 2.6, .32, H, MARBLE)
    for s in (-1, 1):
        for y in (-1.45, 1.45): m.column(s * (X - .3), y, .24, .32, H - .1, MARBLE, 16 if fine else 8)
        for y in (-2.45, 2.45): m.box(*sorted((s * (X - .55), s * (X + .06))), y - .24, y + .24, .32, H, MARBLE)
        x = s * (X - P); m.box(*sorted((x, x + s * .10)), -.95, .95, .32, 3.15, WHITE); m.box(*sorted((x, x + s * .14)), -.72, .72, .32, 2.55, DARK_METAL); m.box(*sorted((x, x + s * .15)), -.72, .72, 2.62, 3.02, GLASS)      # the door and the light over it
        for k in range(3): m.box(*sorted((s * X, s * (X + 1.1 - k * .36))), -2.2, 2.2, -.6, -.05 + k * .13, WARM)
    def window(p, o, w=1.05, z0=1.25, z1=3.35):
        o = np.array(o, float); d = np.array([-o[1], o[0]]); p = np.array(p, float); a, b = p + d * w / 2, p - d * w / 2; f = d * .17
        g = lambda u, v: (u, v) if np.cross(np.append(v - u, 0), (0, 0, 1)) @ np.append(o, 0) > 0 else (v, u)
        A, B = g(a, b); strip(m, A, B, o, z0, z1, .02, GLASS)
        for q in (a + f / 2, b - f / 2): post(m, q, o, z0 - .1, z1 + .1, .17, .11, WHITE)
        A, B = g(a + f, b - f); strip(m, A, B, o, z1, z1 + .26, .16, MARBLE, 0); strip(m, A, B, o, z0 - .20, z0, .20, MARBLE, 0)
        if fine: post(m, p, o, z0, z1, .05, .06, WHITE); A, B = g(a, b); [strip(m, A, B, o, z - .03, z + .03, .06, WHITE) for z in (z0 + (z1 - z0) * k / 3 for k in (1, 2))]
    for s in (-1, 1):
        for y in (-4.7, 4.7): window((s * X, y), (s, 0))
        for x in (-3.4, 0, 3.4): window((x, s * Y), (0, s))
    for z0, z1, e in ((H, H + .36, .06), (H + .36, H + .58, .22), (H + .58, H + .74, .42)): m.box(-X - e, X + e, -Y - e, Y + e, z0, z1, MARBLE, bottom=True)
    if fine:
        for x0, x1, y0, y1 in ((-X - .30, X + .30, -Y - .30, -Y - .06), (-X - .30, X + .30, Y + .06, Y + .30)):                      # little blocks under the eaves
            for k in range(28): x = x0 + (x1 - x0) * (k + .25) / 28; m.box(x, x + .2, y0, y1, H + .44, H + .58, MARBLE, bottom=True)
        for s in (-1, 1):
            for k in range(32): y = -Y + 2 * Y * (k + .25) / 32; m.box(*sorted((s * (X + .06), s * (X + .30))), y, y + .2, H + .44, H + .58, MARBLE, bottom=True)
    m.hip(-X - .46, X + .46, -Y - .46, Y + .46, H + .74, H + 3.3, SLATE, flat=.03); m.box(-.45, .45, .9, 1.7, H + 2.2, H + 4.2, BRICK); m.box(-.55, .55, .8, 1.8, H + 4.2, H + 4.4, PALE, bottom=True)
    return m
