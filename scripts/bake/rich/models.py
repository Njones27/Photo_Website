"""The models of the rich Washington: python3 scripts/bake/rich/models.py [names]. Shapes follow public dimensions, Nathan's own photos and OpenStreetMap."""
from meshes import *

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
            a = j * w + k; m.face([P[a], P[a + 1], P[a + w + 1], P[a + w]], mat)
    r1 = r * .81; m.lathe([(r1, zt), (r1 * 1.04, zt + cap * .12), (r1 * 1.02, zt + cap * .2), (r * 1.08, zt + cap * .55)], 20, mat, x, y); e = r * square; m.box(x - e, x + e, y - e, y + e, zt + cap * .55, z1, mat, bottom=True)


def half_ring(m, c, u, r, thick, n, mat, sag=1.):
    """A garland hanging between two points on a wall. c: its middle at the top, u: along the wall."""
    out = np.cross(u, [0, 0, 1.]); pts = [np.array(c) + np.array(u) * (-r * math.cos(math.pi * k / n)) + np.array([0, 0, -sag * r * math.sin(math.pi * k / n)]) for k in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        up = np.array([0, 0, thick]); o = out * thick; m.face([tuple(a - up), tuple(b - up), tuple(b + o), tuple(a + o)], mat); m.face([tuple(a + o), tuple(b + o), tuple(b + up), tuple(a + up)], mat)


def lincoln(fine=True):
    """Lincoln Memorial: 36 fluted columns 13.4 m high around a hall, with its frieze, garlands and stairs. Front to the east."""
    m = Mesh(); F = 7.3; steps = 3
    for k in range(steps): e = .75 * (steps - k); m.box(-18.6 - e, 18.6 + e, -28.6 - e, 28.6 + e, F - 1.3 - (steps - k) * .1 if k else -3, F - .45 * (steps - k), MARBLE)
    m.box(-21.4, 21.4, -31.4, 31.4, -3, F - 3.2, WARM); m.box(-18.6, 18.6, -28.6, 28.6, F - .6, F, MARBLE)
    xs, ys = np.linspace(-17., 17., 8), np.linspace(-27.2, 27.2, 12); ring = [(x, y) for x in xs for y in ys if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]
    for x, y in ring: fluted(m, x, y, 1.13, F, 20.7, MARBLE, 20 if fine else 7, 2 if fine else 1)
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
    m.box(-12.5, -11.5, -20.5, 20.5, F, 20.7, MARBLE)
    for a, b in ((-20.5, -6.7), (6.7, 20.5)): m.box(11.5, 12.5, a, b, F, 20.7, MARBLE)
    m.box(-11.5, 11.5, -19.5, 19.5, 20.2, 20.7, WARM, bottom=True); m.box(-3, 1, -3, 3, 20.0, 20.2, LAMP, bottom=True)
    for y in (-3.1, 3.1): fluted(m, 10.8, y, .95, F, 20.2, MARBLE, 12, 1)
    # Lincoln in his chair
    m.box(-9.6, -4.2, -2.7, 2.7, F, F + 1.1, WARM); m.box(-9.4, -4.6, -2.4, 2.4, F + 1.1, F + 3.1, WARM); m.box(-9.2, -8.3, -2., 2., F + 3.1, F + 6.6, MARBLE)
    for y in (-1.75, 1.75): m.box(-8.6, -5.6, y - .38, y + .38, F + 3.1, F + 5.1, MARBLE)
    who = body(dict(hip=(-8, 0, F + 4., .95, .8), chest=(-8.1, 0, F + 5.7, .95, .7), neck=(-8., 0, F + 6.7, .34), head=(-7.9, 0, F + 7.5, .52, .58), sl=(-8., 1., F + 6.1, .42), el=(-7.5, 1.6, F + 5.2, .33), hl=(-6., 1.75, F + 5.2, .25), sr=(-8., -1., F + 6.1, .42), er=(-7.5, -1.6, F + 5.2, .33), hr=(-6., -1.75, F + 5.2, .25), kl=(-6.1, .7, F + 4.2, .48), fl=(-5.7, .75, F + 1.3, .36), kr=(-6.1, -.7, F + 4.2, .48), fr=(-5.9, -.75, F + 1.3, .36)),
               [("hip", "chest"), ("chest", "neck"), ("neck", "head"), ("chest", "sl"), ("sl", "el"), ("el", "hl"), ("chest", "sr"), ("sr", "er"), ("er", "hr"), ("hip", "kl"), ("kl", "fl"), ("hip", "kr"), ("kr", "fr")], 2, .4 if fine else .15); from_blender(m, who, MARBLE)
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


def soldier(kind=0, fine=True):
    """A soldier on patrol in a rain poncho, 2.2 m tall, after the figures of the Korean War Veterans Memorial. Front to the north."""
    m = Mesh(); n = 26 if fine else 12; rows = 9 if fine else 5; lean = .13; mat = SILVER; P = []
    prof = [(.62, .42), (.60, .75), (.54, 1.05), (.46, 1.32), (.40, 1.52), (.36, 1.66), (.29, 1.76), (.17, 1.84), (.11, 1.92), (.10, 1.98)] if fine else [(.62, .42), (.54, 1.05), (.42, 1.5), (.33, 1.72), (.12, 1.9), (.10, 1.98)]
    for j, (r, z) in enumerate(prof):
        fold = max(0., (1.74 - z)) * .15
        for k in range(n):
            t = TAU * k / n; q = r * (1 + fold * math.sin(t * 5 + kind * 2 + z * 1.5) + fold * .7 * math.sin(t * 9 + kind + z * 3)); wide = 1.12 if z < 1.7 else 1.; hem = .10 * math.sin(t * 3 + kind) if j == 0 else 0; bag = .16 * max(0, -math.sin(t)) * max(0, 1 - abs(z - 1.35) * 2.2); arm = .14 * max(0, math.sin(t)) * max(0, 1 - abs(z - 1.22) * 3)
            P.append((q * wide * math.cos(t), (q * .82 + bag + arm) * math.sin(t) + lean * (z - .4), z + hem))
    F = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]; me = bpy.data.meshes.new("poncho"); me.from_pydata(P, [], F); o = bpy.data.objects.new("poncho", me); bpy.context.collection.objects.link(o); from_blender(m, o, mat, .8)
    y = lean * 1.6; m.dome(.125, 1.98, .02, 10, mat, 0, y + .02, 1); m.lathe([(.09, 1.92), (.115, 2.02), (.10, 2.13)], 10, mat, 0, y + .03); m.lathe([(.205, 2.07), (.19, 2.1)], 14 if fine else 8, mat, 0, y + .02); m.dome(.175, 2.09, .17, 14 if fine else 8, mat, 0, y + .02, 4)      # face and helmet
    for s in (-1, 1):
        step = .22 * s * (1 if kind % 2 else -1); m.lathe([(.12, .06), (.105, .3), (.14, .62)], 8, mat, s * .19, step); m.box(s * .19 - .09, s * .19 + .09, step - .12, step + .24, 0, .12, mat)
    if kind != 1: tube(m, (-.44, .50, 1.00), (.56, .60, 1.40), .06, .045, mat); tube(m, (-.44, .50, 1.00), (-.68, .48, .90), .10, .07, mat)       # rifle
    else: tube(m, (.1, -.45, 1.2), (.1, -.52, 2.75), .03, .012, mat)                                                                     # radio aerial
    m.box(-.5, .5, -.45, .5, -.3, .04, GRANITE); return m


def servicemen(fine=True):
    """Three bronze soldiers standing close together, after The Three Servicemen. Front to the north."""
    m = Mesh()
    for i, (x, y, turn, tall) in enumerate(((-.72, -.12, .25, 1.0), (0., .14, 0., 1.03), (.70, -.05, -.22, .99))):
        k = 1.28 * tall; c, s = math.cos(turn), math.sin(turn); p = lambda a, b, z, *r: ((a * c - b * s) * k + x, (a * s + b * c) * k + y, z * k + .25, *(q * k for q in r)); w = .03 * (i - 1)
        pts = dict(hip=p(w, 0, .98, .150, .125), belt=p(w, .01, 1.08, .165, .13), waist=p(w * .6, .01, 1.18, .16, .12), rib=p(0, .02, 1.32, .195, .14), chest=p(0, .02, 1.43, .19, .125), neck=p(0, .03, 1.55, .062), jaw=p(0, .065, 1.61, .070, .075), head=p(0, .05, 1.70, .088, .105), crown=p(0, .04, 1.79, .075, .085),
                   sl=p(.215, 0, 1.46, .075), ul=p(.285, .0, 1.33, .066), el=p(.32, .02 + .04 * i, 1.18, .055), wl=p(.27, .17, 1.05, .040), hl=p(.23, .25, 1.01, .045), sr=p(-.215, 0, 1.46, .075), ur=p(-.285, -.01, 1.33, .066), er=p(-.315, .0, 1.18, .055), wr=p(-.28, .12 - .04 * i, .99, .040), hr=p(-.26, .18 - .05 * i, .93, .045),
                   gl=p(.10 + w, .0, .90, .115, .11), kl=p(.15 + w, .05, .54, .082), cl=p(.165, .0, .34, .078), al=p(.17, .0, .12, .058), fl=p(.18, .07, .05, .052), tl=p(.19, .17, .045, .045), gr=p(-.10 + w, .0, .90, .115, .11), kr=p(-.14 + w, .03, .54, .082), cr=p(-.16, -.04, .34, .078), ar=p(-.17, -.05, .12, .058), fr=p(-.18, .02, .05, .052), tr=p(-.19, .12, .045, .045))
        chain = lambda t: list(zip(t.split(), t.split()[1:])); o = body(pts, sum(map(chain, ("hip belt waist rib chest neck jaw head crown", "chest sl ul el wl hl", "chest sr ur er wr hr", "hip gl kl cl al fl tl", "hip gr kr cr ar fr tr")), []), 2, .34 if fine else .2); from_blender(m, o, BRONZE, .9)
        hx, hy, hz = p(0, .045, 1.775)[:3]
        tube(m, p(0, .125, 1.715)[:3], p(0, .165, 1.665)[:3], .022, .036, BRONZE); tube(m, p(-.055, .135, 1.722)[:3], p(.055, .135, 1.722)[:3], .02, .02, BRONZE); tube(m, p(-.03, .143, 1.632)[:3], p(.03, .143, 1.632)[:3], .018, .018, BRONZE)       # nose, brow and mouth
        for q in (-1, 1): m.dome(.024, p(q * .092, .045, 1.67)[2], .04, 6, BRONZE, *p(q * .092, .045, 1.67)[:2], 2)
        if i == 0: m.lathe([(.25, hz - .03), (.235, hz), (.15, hz + .02)], 16, BRONZE, hx, hy); m.lathe([(.16, hz - .01), (.25, hz - .035)], 16, BRONZE, hx, hy); m.dome(.148, hz + .01, .125, 16, BRONZE, hx, hy, 4)                                     # the bush hat
        elif i == 1: m.dome(.128, hz - .03, .11, 14, BRONZE, hx, hy, 4)
        if i == 0:
            gun = [p(-.34, .06, 1.62)[:3], p(.24, .26, .98)[:3]]; tube(m, gun[0], gun[1], .05, .045, BRONZE); g2 = [tuple(np.array(gun[0]) + (np.array(gun[0]) - gun[1]) * f) for f in (0, .35)]; tube(m, *g2, .028, .022, BRONZE)
            for q in range(14 if fine else 0):                  # the belt of rounds over his shoulder
                f = q / 13; e = p(.17 - .36 * f, .155 + .035 * math.sin(math.pi * f), 1.47 - .36 * f)[:3]; m.box(e[0] - .018, e[0] + .018, e[1] - .03, e[1] + .012, e[2] - .045, e[2] + .045, BRONZE, bottom=True)
        if i == 2: tube(m, p(-.27, .10, 1.02)[:3], p(-.34, .34, .52)[:3], .035, .05, BRONZE); tube(m, p(-.34, .34, .52)[:3], p(-.38, .44, .30)[:3], .016, .014, BRONZE)
        for a in (-1, 1):                                       # pouches and vest edges
            for zz in (1.02, 1.30) if i != 2 else (1.02,): e = p(a * .10, .145, zz)[:3]; m.box(e[0] - .062, e[0] + .062, e[1] - .06, e[1] + .02, e[2] - .07, e[2] + .06, BRONZE, bottom=True)
    m.prism(circle(18, 1.75), -.5, .22, GRANITE, scale=.96); return m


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
    m = Mesh(); L, B = 2.25, .9; low = [(-B, -L), (B, -L), (B, L), (-B, L)]; m.prism(low, .28, .62, paint, scale=1.0, bottom=True); m.prism([(-B, -L), (B, -L), (B, L), (-B, L)], .62, .88, paint, scale=.95); m.prism([(-.80, -1.75), (.80, -1.75), (.80, 1.0), (-.80, 1.0)], .88, 1.38, DARK, top=paint, scale=.78)
    for x in (-.86, .86):
        for y in (-1.4, 1.4):
            for s in (-1, 1): m.face([(x + s * .06, y + .33 * math.cos(TAU * k / 8) * s, .33 + .33 * math.sin(TAU * k / 8)) for k in range(8)], DARK)
    for x in (-.62, .62): m.face([(x + .2, L + .01, .55), (x - .2, L + .01, .55), (x - .2, L + .01, .72), (x + .2, L + .01, .72)], LAMP); m.face([(x - .2, -L - .01, .58), (x + .2, -L - .01, .58), (x + .2, -L - .01, .74), (x - .2, -L - .01, .74)], RED)
    return m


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
