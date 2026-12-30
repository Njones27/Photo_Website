"""The turf fields of the University of Kentucky at Cooper Drive, after Nathan's flag football photos: three pitches side by side, the blue football field, the fence with its stone pillars and
blue pads, masts with floodlights, goals, the screen before the houses, the indoor track, the television building with its dish and Kroger Field behind it.
On the pitches u runs along their long side and v across, in metres from the western corner."""
from engineering import *

GREEN, LINE, POLE, SIDING, SHINGLE, ORANGE, SCREEN = 50, 51, 53, 59, 60, 61, 62
FIELD_PAINTS = [[.075, .150, .026, 0, 39], [.012, .020, .045, 0], RICH_PAINTS[2], [.30, .31, .32, .35], *RICH_PAINTS[4:9], [.66, .66, .63, .25], [.085, .080, .078, .05], [.85, .16, .03, .3], [.135, .100, .072, .05], RICH_PAINTS[13]]
O, U_, V_ = np.array((257.9, -837.7)), np.array((.8506, -.5259)), np.array((.5259, .8506)); PITCH = [0, 41.2, 82.3]; LONG, WIDE = 91.4, 36.8
at = lambda u, v: tuple(O + U_ * u + V_ * v); HEAD = math.degrees(math.atan2(*U_))                 # the heading of u
box_ = lambda u0, u1, v0, v1: [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
SW = [(338.7, -900.6), (293.3, -873.2), (292.2, -875.1), (248.9, -848.1), (247.3, -850.0), (205.2, -824.0), (203.5, -826.5), (182.3, -813.9), (186.8, -807.3), (183.0, -805.1)]; NE = [(409.5, -782.5), (398.6, -775.4), (275.5, -697.1), (263.7, -689.6)]; EAST = [(341.5, -896.5), (408.5, -787.5)]
HEADS = 42                                      # cool white that glows after dark
MASTS = [(299, -731, 1), (394, -775.5, 1), (247.5, -842, 1), (336.5, -896, 1), (190, -806, 0), (243.5, -704, 0), (240.5, -834, 0)]


def ribbon(m, pts, w, z, lift, mat, step=3., closed=False):
    """A painted line that lies on the ground."""
    pts = [np.array(p, float) for p in pts]; pts = pts + pts[:1] if closed else pts
    for a, b in zip(pts, pts[1:]):
        L = np.hypot(*(b - a)); n = max(1, round(L / step)); o = np.array((-(b - a)[1], (b - a)[0])) / L * w / 2; P = [a + (b - a) * k / n for k in range(n + 1)]; h = [z(*p) + lift for p in P]
        for p, q, u, v in zip(P, P[1:], h, h[1:]): m.face([(*(p - o), u), (*(q - o), v), (*(q + o), v), (*(p + o), u)], mat)


def ring(c, r, a0=0, a1=360, n=64): return [tuple(np.array(c) + r * np.array((math.cos(t), math.sin(t)))) for t in np.radians(np.linspace(a0, a1, n))]


def markings(z):
    """Lines of the three pitches: football in white, soccer and lacrosse in darker colors."""
    m = Mesh(); L = .10
    for v0 in PITCH:
        c = at(LONG / 2, v0 + WIDE / 2); ribbon(m, ring(c, 7.3), .12, z, L + .012, LINE, 2)
        for s in (0, 1):
            e = lambda d: d if s == 0 else LONG - d; v = v0 + WIDE / 2; ribbon(m, [at(e(0), v - 9), at(e(12), v - 9), at(e(12), v + 9), at(e(0), v + 9)], .12, z, L + .012, LINE)
            face = math.degrees(math.atan2(*(U_ * (1 if s == 0 else -1))[::-1])); ribbon(m, ring(at(e(9.5), v), 9.2, face - 78, face + 78, 20), .10, z, L + .018, PAD, 2); ribbon(m, ring(at(e(9), v), 2.7, 0, 360, 18), .10, z, L + .018, PAD, 2)
        ribbon(m, [at(0, v0 + WIDE + 1.1), at(LONG, v0 + WIDE + 1.1)], .12, z, L, LINE)
    return m


def pitches():
    """Where the turf paints its own white lines and mown bands: [corner x, y, heading of the long side, long, wide, metres between lines, where they begin]."""
    a, b = (236.8, -826.4), (294.8, -732.9); return [[*(round(float(q), 2) for q in at(0, v)), round(HEAD, 3), LONG, WIDE, 9.14, 0] for v in PITCH] + [[*a, round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])), 3), round(math.dist(a, b), 2), 49.0, 4.587, 9.14]]


def football(z):
    """The field with the blue end zones."""
    F = [np.array(p) for p in ((236.8, -826.4), (294.8, -732.9), (253.1, -707.2), (195.1, -800.8))]; d = (F[1] - F[0]) / np.hypot(*(F[1] - F[0])); o = (F[3] - F[0]) / np.hypot(*(F[3] - F[0])); L, W_ = np.hypot(*(F[1] - F[0])), np.hypot(*(F[3] - F[0])); g = lambda a, b: tuple(F[0] + d * a + o * b); E = 9.14; m = Mesh()
    paved(m, shapely.Polygon([g(-7, -5), g(L + 6, -5), g(L + 6, W_ + 4), g(-7, W_ + 4)]).difference(shapely.union_all([shapely.Polygon([g(a, 0), g(b, 0), g(b, W_), g(a, W_)]) for a, b in ((0, E), (L - E, L))])), z, .05, GREEN, 5.)
    for a, b in ((0, E), (L - E, L)): paved(m, shapely.Polygon([g(a, 0), g(b, 0), g(b, W_), g(a, W_)]), z, .05, PAD, 5.)
    ribbon(m, [g(0, 0), g(L, 0), g(L, W_), g(0, W_)], .30, z, .085, WHITE, 5, True)
    # the lines across it are painted by the turf itself, see pitches()
    for k in range(101):
        a = E + (L - 2 * E) * k / 100
        if k % 5:
            for b in (.35, W_ * .37, W_ * .63, W_ - .95): ribbon(m, [g(a, b), g(a, b + .6)], .10, z, .085, WHITE, 5)
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; f = f if os.path.exists(f) else None
    def say(t, a, b, tall, way, spread=1.):       # way: which end is up
        for q in words(t, tall, font=f, spread=spread):
            for tri in triangles(q): p = [g(a + way * v, b + way * -u * -1) if False else tuple(F[0] + d * (a + way * v) + o * (b - way * u)) for u, v in tri]; p = [(*c, z(*c) + .09) for c in p]; m.face(p if np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))[2] > 0 else p[::-1], WHITE)
    say("WILDCATS", E / 2 + 2.6, W_ / 2, 5.6, -1, 1.12); say("KENTUCKY", L - E / 2 - 2.6, W_ / 2, 5.6, 1, 1.12)
    for k in range(1, 10): a = E + (L - 2 * E) * k / 10; n = str((min(k, 10 - k)) * 10); say(" ".join(n), a + .9, 9, 1.8, -1); say(" ".join(n), a - .9, W_ - 9, 1.8, 1)
    for a, s in ((-.2, -1), (L + .2, 1)):              # goal posts
        c = np.array(g(a, W_ / 2)) + d * s * 2; h = z(*c); q = c - d * s * 2; tube(m, (*c, h - .3), (*c, h + 3), .16, .16, GOLD); tube(m, (*c, h + 3), (*q, h + 3.05), .14, .14, GOLD); tube(m, (*(q - o * 2.8), h + 3.05), (*(q + o * 2.8), h + 3.05), .12, .12, GOLD)
        for e in (-2.8, 2.8): tube(m, (*(q + o * e), h + 3.05), (*(q + o * e), h + 12), .09, .09, GOLD)
    return m, shapely.Polygon([g(-7, -5), g(L + 6, -5), g(L + 6, W_ + 4), g(-7, W_ + 4)])


def fence(z, line, pads=True, tall=2.25):
    """A black steel fence. With pads: between stone pillars, on a low wall, with tall blue mats where players could run into them."""
    m = Mesh(); s0 = 0
    for a, b in zip(line, line[1:]):
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)); d = (b - a) / L; o = np.array((-d[1], d[0])); n = max(1, round(L / 11)); 
        if L < 5:                                        # where the fence steps back stands a mat as tall as a player and a half
            if pads:
                h = z(*a); q = [tuple(p) for p in (a - o * .3, b - o * .3, b + o * .3, a + o * .3)]; m.prism(q, h - .3, h + 2.75, PAD)
            continue
        for k in range(n):
            p, q = a + d * L * k / n, a + d * L * (k + 1) / n; h, e = z(*p), z(*q); l = L / n; H = lambda t: h + (e - h) * t
            if pads:
                c = [tuple(p + d * i + o * j) for i, j in ((-.33, -.33), (.33, -.33), (.33, .33), (-.33, .33))]; m.prism(c, h - .4, h + 2.55, STONE); m.prism([tuple(p + d * i + o * j) for i, j in ((-.4, -.4), (.4, -.4), (.4, .4), (-.4, .4))], h + 2.55, h + 2.68, PALE, bottom=True)
                if (k + s0) % 2: m.prism([tuple(p + d * i + o * j) for i, j in ((-.42, .3), (.42, .3), (.42, .5), (-.42, .5))], h, h + 2.0, PAD); m.prism([tuple(p + d * i + o * j) for i, j in ((-.42, -.5), (.42, -.5), (.42, -.3), (-.42, -.3))], h, h + 2.0, PAD)
                w = lambda t, j: tuple(p + d * l * t + o * j); m.face([(*w(0, -.12), h + .28), (*w(1, -.12), e + .28), (*w(1, .12), e + .28), (*w(0, .12), h + .28)], PALE); [m.face([(*w(t0, j), H(t0) - .4), (*w(t1, j), H(t1) - .4), (*w(t1, j), H(t1) + .28), (*w(t0, j), H(t0) + .28)], PALE) for j, t0, t1 in ((-.12, 0, 1), (.12, 1, 0))]
                if (k + s0) % 5 == 2: m.prism([w(.04, -.16), w(.42, -.16), w(.42, .16), w(.04, .16)], h - .1, h + 2.7, PAD)
            for r in (.42, tall - .28, tall - .02): tube(m, (*p, h + r), (*q, e + r), .045, .045, DARK)
            N = int(l / .115)
            for i in range(N):
                t = (i + .5) / N; c = p + d * l * t; g = H(t); x = .010
                for j in (o, d): f = [(*(c - j * x), g + .3), (*(c + j * x), g + .3), (*(c + j * x), g + tall + .08), (*(c - j * x), g + tall + .08)]; m.face(f, DARK); m.face(f[::-1], DARK)
            for i in range(1, 5): c = p + d * l * i / 5; m.box(c[0] - .04, c[0] + .04, c[1] - .04, c[1] + .04, H(i / 5) - .2, H(i / 5) + tall + .12, DARK)
        s0 += n
    return m


def screen(z, line=EAST):
    """The tall fence of wire mesh before the houses, its lower half covered with brown cloth."""
    m, cloth = Mesh(), Mesh(); a, b = map(np.array, line); L = np.hypot(*(b - a)); d = (b - a) / L; o = np.array((-d[1], d[0])); n = round(L / 3.05); r = random.Random(2); H = 5.2; P = [a + d * L * k / n for k in range(n + 1)]; h = [z(*p) for p in P]
    for p, g in zip(P, h): tube(m, (*p, g - .3), (*p, g + H), .075, .06, DARK_METAL)
    for k in range(n):
        p, q, g, e = P[k], P[k + 1], h[k], h[k + 1]
        for r_ in (2.35, H - .04): tube(m, (*p, g + r_), (*q, e + r_), .05, .05, DARK_METAL)
        rows = [[(*(p + (q - p) * t + o * (.05 + .05 * math.sin(math.pi * t) * r.uniform(-.2, 1) * math.sin(math.pi * v))), g + (e - g) * t + .05 + 2.25 * v - .06 * math.sin(math.pi * t) * v) for t in (0, .33, .67, 1)] for v in (0, .5, 1)]
        for A, B in zip(rows, rows[1:]):
            for i in range(3): f = [A[i], A[i + 1], B[i + 1], B[i]]; cloth.face(f, SCREEN); cloth.face([(*(np.array(q_[:2]) - o * .01), q_[2]) for q_ in f][::-1], SCREEN)
        for i in range(-8, 13):                           # the mesh above it, coarser than it is
            for s in (1, -1):
                x0, x1 = i * .25, i * .25 + (H - 2.4); y0, y1 = 0., H - 2.4
                if x0 < 0: y0 -= x0; x0 = 0.
                if x1 > 3.05: y1 -= x1 - 3.05; x1 = 3.05
                if y1 <= y0: continue
                w = .005; f0, f1 = (x0 / 3.05, x1 / 3.05) if s > 0 else (1 - x0 / 3.05, 1 - x1 / 3.05); c0, c1 = p + (q - p) * f0, p + (q - p) * f1; f = [(*c0, g + 2.38 + y0 - w), (*c1, g + 2.38 + y1 - w), (*c1, g + 2.38 + y1 + w), (*c0, g + 2.38 + y0 + w)]; m.face(f, SILVER); m.face(f[::-1], SILVER)
    return m, cloth


def mast(fine=True, pad=True):
    """A steel mast with eight floodlights in two rows, looking north, and the boxes with their gear."""
    m = Mesh(); H = 24.; m.lathe([(.34, 0), (.17, H)], 10 if fine else 6, CONCRETE)
    if pad: m.lathe([(.62, 0), (.62, 2.1), (.35, 2.12)], 12 if fine else 8, PAD)
    for s in (-1, 1): m.box(s * .52 - .26, s * .52 + .26, -.2, .2, 4.6, 6.9, SILVER, bottom=True)
    for h in (H - .3, H - 1.5):
        m.box(-2.2, 2.2, -.07, .07, h - .07, h + .07, DARK_METAL, bottom=True)
        for k in range(5): lamp_(m, -1.9 + k * .95, .35, h - .1, fine)
    return m


def lamp_(m, x, y, z, fine):
    """One floodlight, tipped down to the north."""
    t = math.radians(-32); f = np.array((0, math.cos(t), math.sin(t))); u = np.array((0, -math.sin(t), math.cos(t))); r = np.array((1., 0, 0)); c = np.array((x, y, z)); n = 8 if fine else 4; R = lambda rad, d: [tuple(c + f * d + (r * math.cos(a) + u * math.sin(a)) * rad) for a in np.arange(n) * TAU / n]
    A, B, C = R(.12, -.28), R(.33, .02), R(.33, .10)
    for P, Q in ((A, B), (B, C)):
        for k in range(n): j = (k + 1) % n; m.face([P[k], Q[k], Q[j], P[j]], SILVER)
    m.face(A, SILVER) if False else m.face(A[::-1], SILVER); m.face(C[::-1], HEADS); m.face(C, HEADS)


def goal(wide=7.3, tall=2.44, deep=1.9, mat=WHITE, mesh=.24):
    """A goal with its net, open to the north."""
    m = Mesh(); w = wide / 2; r = .11; top = .9 if wide > 3 else .1
    for x in (-w, w): tube(m, (x, 0, 0), (x, 0, tall), r, r, mat); tube(m, (x, 0, .04), (x, -deep, .04), r * .7, r * .7, mat); tube(m, (x, -top, tall), (x, -deep, .04), r * .6, r * .6, mat); tube(m, (x, 0, tall), (x, -top, tall), r * .6, r * .6, mat)
    tube(m, (-w, 0, tall), (w, 0, tall), r, r, mat); tube(m, (-w, -deep, .04), (w, -deep, .04), r * .7, r * .7, mat); e = .006
    def thread(a, b): a, b = np.array(a), np.array(b); d = b - a; o = np.cross(d, (.31, .83, .46)); o = o / np.linalg.norm(o) * e; f = [tuple(a - o), tuple(b - o), tuple(b + o), tuple(a + o)]; m.face(f, WHITE); m.face(f[::-1], WHITE)
    n = round(wide / mesh); B = lambda v: (-top - (deep - top) * v, tall * (1 - v))
    for k in range(n + 1): x = -w + wide * k / n; thread((x, *B(0)), (x, *B(1))); thread((x, 0, tall), (x, -top, tall))
    for k in range(round(tall / mesh) + 1):
        v = k / round(tall / mesh); y, h = B(v); thread((-w, y, h), (w, y, h)); [thread((x, 0, h), (x, y, h)) for x in (-w, w)]
    for k in range(1, round(deep / mesh)): y = -deep * k / round(deep / mesh); h = tall * min(1, (deep + y) / (deep - top)); [thread((x, y, 0), (x, y, h)) for x in (-w, w)]
    return m


def cone(): m = Mesh(); m.lathe([(.17, 0), (.17, .02), (.10, .03), (.025, .28), (0, .285)], 10, ORANGE); return m
def pylon(): m = Mesh(); m.box(-.06, .06, -.06, .06, 0, .46, ORANGE); return m
def marker(t):
    m = Mesh(); m.box(-.29, .29, -.17, .17, 0, .56, ORANGE)
    for s in (1, -1):
        for g in words(t, .34):
            for q in triangles(g): f = [(-u * s, .176 * s, .28 + v - .0) for u, v in q]; n = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); m.face(f if n[1] * s > 0 else f[::-1], WHITE)
    return m


def bleacher():
    m = Mesh()
    for k in range(5): m.box(-6, 6, -.7 * k - .28, -.7 * k, .42 + .32 * k, .46 + .32 * k, BRIGHT, bottom=True); m.box(-6, 6, -.7 * k - .62, -.7 * k - .34, .14 + .32 * k, .18 + .32 * k, BRIGHT, bottom=True)
    for x in np.linspace(-5.8, 5.8, 7): tube(m, (x, 0, .02), (x, -3.2, 1.7), .05, .05, SILVER); tube(m, (x, -3.1, 0), (x, -3.1, 2.7), .05, .05, SILVER); tube(m, (x, 0, .02), (x, -3.1, .02), .05, .05, SILVER)
    for h in (2.1, 2.7): tube(m, (-5.8, -3.1, h), (5.8, -3.1, h), .045, .045, SILVER)
    return m


def view_tower():
    """The steel tower from which the band is watched."""
    m = Mesh(); a = 1.5; H = 8.4
    for x, y in ((-a, -a), (a, -a), (a, a), (-a, a)): tube(m, (x, y, 0), (x, y, H + 1.1), .13, .13, DARK_METAL)
    for h in (2.8, 5.6, H): m.box(-a - .1, a + .1, -a - .1, a + .1, h - .1, h, SILVER, bottom=True)
    for k, h in enumerate((0, 2.8, 5.6)):
        for i in range(9): t = (i + .5) / 9; y = (-1 + 2 * t) * 1.2 * (1 if k % 2 else -1); m.box(.3, 1.2, y - .13, y + .13, h + 2.8 * t - .04, h + 2.8 * t, SILVER, bottom=True)
        for s in (-1, 1): tube(m, (-a, s * a, h), (a, s * a, h + 2.8), .05, .05, DARK_METAL)
    for h in (H + .55, H + 1.1):
        for p, q in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))): tube(m, (*p, h), (*q, h), .05, .05, DARK_METAL)
    return m


def dish(r=4.6):
    m = Mesh(); el = math.radians(38); f = np.array((0, math.cos(el), math.sin(el))); u = np.array((0, -math.sin(el), math.cos(el))); s = np.array((1., 0, 0)); c = np.array((0, 0, 5.6)); n = 24; P = [[tuple(c + f * (q * q * r * .30) + (s * math.cos(a) + u * math.sin(a)) * q * r) for a in np.arange(n) * TAU / n] for q in (.05, .35, .7, 1)]
    for A, B in zip(P, P[1:]):
        for k in range(n): j = (k + 1) % n; q = [A[k], A[j], B[j], B[k]]; m.face(q, WHITE); m.face(q[::-1], PALE)
    tip = tuple(c + f * r * .95)
    for a in (.5, 2.6, 4.7): tube(m, tuple(c + f * r * .30 + (s * math.cos(a) + u * math.sin(a)) * r * .97), tip, .07, .07, SILVER)
    m.lathe([(.9, 0), (.5, 3.6), (.5, 5.2)], 10, SILVER); m.box(-.8, .8, -1.2, .2, 3.6, 5.8, DARK_METAL, bottom=True); return m


def house(m, ring_, low, r, fine=True, brick=.2):
    """A small house: boards or brick, a pitched roof with shingles, windows with white frames, a porch and a chimney."""
    q = np.array(shapely.Polygon(ring_).minimum_rotated_rectangle.exterior.coords)[:4]; q = q if np.hypot(*(q[1] - q[0])) > np.hypot(*(q[2] - q[1])) else np.roll(q, -1, 0); q = q if shapely.Polygon(q).exterior.is_ccw else q[::-1]
    c = q.mean(0); d = q[1] - q[0]; L = np.hypot(*d); d = d / L; o = np.array((-d[1], d[0])); W_ = np.hypot(*(q[2] - q[1])); H = r.choice((3.1, 3.3, 5.6)); mat = UK_BRICK if r.random() < brick else r.choice((SIDING, SIDING, WARM)); rise = W_ * .5 * r.uniform(.55, .85); g = lambda a, b, h: (*(c + d * a + o * b), low + h); l, w = L / 2, W_ / 2; e = .45
    W4 = walls(m, [tuple(g(a, b, 0)[:2]) for a, b in ((-l, -w), (l, -w), (l, w), (-l, w))], low)
    for i, k in enumerate(W4):
        holes = []
        for f in range(1 if H < 4 else 2):
            n = max(1, int(k.L / 3.1))
            for j in range(n):
                s = k.L * (j + .5) / n; door = f == 0 and i == 0 and j == n // 2
                if fine: holes.append(k.window(s, .35 if door else f * 2.7 + 1.0, .95 if door else 1.0, 2.05 if door else 1.45, WHITE, DARK if door else GLASS, .10, (1, 1) if door else (1, 2), sill=WHITE, wide=.09))
                else: k.quad(s - .5, s + .5, f * 2.7 + 1.0, f * 2.7 + 2.4, GLASS, .03)
        k.pierced(holes, -1.5, H, mat); k.quad(0, k.L, -1.5, .3, PALE, .03)
    for s in (-1, 1): m.face([g(s * l, -w * s, H), g(s * l, w * s, H), g(s * l, 0, H + rise)], mat)
    k = rise / w
    for s in (-1, 1):
        a = [g(-(l + e) * s, -(w + e) * s, H - e * k), g((l + e) * s, -(w + e) * s, H - e * k), g((l + e) * s, 0, H + rise), g(-(l + e) * s, 0, H + rise)]; m.face([(*p[:2], p[2] + .18) for p in a], SHINGLE); m.face(a[::-1], WHITE)
        for p, q_ in ((a[0], a[1]), (a[1], a[2]), (a[3], a[0])): m.face([p, q_, (*q_[:2], q_[2] + .18), (*p[:2], p[2] + .18)], WHITE)
    x = r.uniform(-.5, .5) * l; m.box(*sorted((g(x, 0, 0)[0] - .45, g(x, 0, 0)[0] + .45)), *sorted((g(x, 0, 0)[1] - .45, g(x, 0, 0)[1] + .45)), low + H, low + H + rise + .9, UK_BRICK)
    if fine:                                            # the porch
        y = -w - 1.9; B = [(-1.9, y), (1.9, y), (1.9, -w), (-1.9, -w)]; m.prism([g(*p, 0)[:2] for p in B], low - 1, low + .3, PALE); m.prism([g(*p, 0)[:2] for p in ((-2.2, y - .3), (2.2, y - .3), (2.2, -w), (-2.2, -w))], low + 2.65, low + 2.9, WHITE, bottom=True)
        for a in (-1.75, 1.75): p = g(a, y + .15, 0); m.box(p[0] - .08, p[0] + .08, p[1] - .08, p[1] + .08, low + .3, low + 2.65, WHITE)


def parts(R):
    """An outline in pieces that are about rectangles."""
    p = shapely.Polygon(R).buffer(0); q = p.minimum_rotated_rectangle
    if p.area > .74 * q.area or p.area < 90: return [R]
    c = np.array(q.exterior.coords)[:4]; best = None
    for i in (0, 1):
        for t in (.3, .4, .5, .6, .7):
            a, b = c[i] + (c[i + 1] - c[i]) * t, c[(i + 3) % 4] + (c[(i + 2) % 4] - c[(i + 3) % 4]) * t; A, B = shapely.Polygon([c[i], a, b, c[(i + 3) % 4]]).buffer(.01).intersection(p), shapely.Polygon([a, c[i + 1], c[(i + 2) % 4], b]).buffer(.01).intersection(p); A, B = (max(getattr(g, "geoms", [g]), key=lambda g: g.area) for g in (A, B)); full = (A.area + B.area) / (A.minimum_rotated_rectangle.area + B.minimum_rotated_rectangle.area)
            if best is None or full > best[0]: best = (full, A, B)
    return [r for g in best[1:] if g.area > 25 for r in ([list(g.exterior.coords)[:-1]] if best[0] > .8 else parts(list(g.exterior.coords)[:-1]) if g.area < .9 * p.area else [list(g.exterior.coords)[:-1]])]


def shed(m, ring_, low, H, rise, mat=WARM, fine=True, base=UK_BRICK):
    """A long hall with ribbed walls, a band of windows and a pitched roof of metal."""
    q = np.array(shapely.Polygon(ring_).minimum_rotated_rectangle.exterior.coords)[:4]; q = q if np.hypot(*(q[1] - q[0])) > np.hypot(*(q[2] - q[1])) else np.roll(q, -1, 0); q = q if shapely.Polygon(q).exterior.is_ccw else q[::-1]; c = q.mean(0)
    for w in walls(m, [tuple(p) for p in q], low):
        w.quad(0, w.L, -3, 2.4, base, .06); w.quad(0, w.L, 2.4, H, mat); w.block(0, w.L, 2.4, 2.65, .12, PALE); w.block(0, w.L, H - .5, H, .25, WHITE)
        for k in range(int(w.L / 6.1)): s = w.L * (k + .5) / int(w.L / 6.1); w.quad(s - 1.6, s + 1.6, H - 3.0, H - 1.6, GLASS, .05); w.block(s + 2.95, s + 3.15, 2.6, H - .5, .18, mat)
    a, b, d, e = (q - c) * (1 + 1. / 40) + c; p0, p1 = (a + e) / 2, (b + d) / 2; h, t = low + H, low + H + rise; m.face([(*a, h), (*b, h), (*p1, t), (*p0, t)], SILVER); m.face([(*d, h), (*e, h), (*p0, t), (*p1, t)], SILVER); m.face([(*b, h), (*d, h), (*p1, t)], mat); m.face([(*e, h), (*a, h), (*p0, t)], mat)
    for A, B, P, Q in ((a, b, p0, p1), (e, d, p0, p1)):        # its seams
        n = int(np.hypot(*(B - A)) / 2.4)
        for k in range(1, n if fine else 0): f = k / n; tube(m, (*(A + (B - A) * f), h + .05), (*(P + (Q - P) * f), t + .05), .06, .06, SILVER)


def lowrise(m, ring_, low, H, storeys=2):
    """The television building: bands of pale concrete with dark glass between them."""
    st = H / storeys
    for w in walls(m, ring_, low):
        w.quad(0, w.L, -3, H, DARK_METAL)
        for f in range(storeys): w.quad(0, w.L, f * st + 1.1, f * st + st - 1.0, GLASS, .04)
        for f in range(storeys + 1): w.block(0, w.L, -3 if f == 0 else f * st - 1.0, .9 if f == 0 else min(f * st + .9, H + .3), .45, PALE)
        for k in range(int(w.L / 3.) if w.L > 5 else 0): s = 3. * k + 1.5; w.block(s - .07, s + .07, .9, H - .8, .18, DARK_METAL)
    roof(m, ring_, low + H + .3, WEATHERED)


def stadium(m, ring_, low, H=42., deep=44.):
    """A stadium from its outline: ribs of concrete under the raked stands, a dark concourse behind them, and the seats inside."""
    p = shapely.geometry.polygon.orient(shapely.Polygon(ring_).buffer(-6).buffer(6).simplify(3)); R = list(p.exterior.coords); c = np.array(p.centroid.coords[0])
    for a, b, o, l in sides(R, 10.5):
        i0, i1 = (np.array(q) + (c - q) / np.hypot(*(c - q)) * deep for q in (a, b)); q = lambda pt_, out, h: (*(np.array(pt_) + o * out), low + h)
        m.face([q(a, -9, 0), q(b, -9, 0), q(b, -9, H * .62), q(a, -9, H * .62)], DARK); m.face([q(a, 0, 0), q(b, 0, 0), q(b, 0, 5.5), q(a, 0, 5.5)], PALE); m.face([q(a, 0, 5.5), q(b, 0, 5.5), q(b, -9, 5.5), q(a, -9, 5.5)], PALE)
        m.face([q(a, 1.5, H - 4), q(b, 1.5, H - 4), q(b, 1.5, H), q(a, 1.5, H)], CONCRETE); m.face([(*i0, low + 3), q(a, 1.5, H - 4), q(b, 1.5, H - 4), (*i1, low + 3)][::1], CONCRETE); m.face([(*i0, low + 3.4), (*i1, low + 3.4), q(b, 1.5, H), q(a, 1.5, H)], BLUE)
        for h in (11.5, 17.5): m.face([q(a, -4, h), q(b, -4, h), q(b, -4, h + 1.3), q(a, -4, h + 1.3)], CONCRETE)
        for k in (0, 1): P, Q = q(a, .4 if k else -8.5, 0), q(a, 1.2, H - 3.6) if k == 0 else q(a, .4, H - 3.8); tube(m, P, Q, 1., .8, CONCRETE)


def belt(K, off):
    """Trees behind the fences for woods.grow: a thick row behind the houses' wall in the southeast and around the west, and loose groups elsewhere. (x, y, height, width, form, color, light)"""
    r = random.Random(9); z, load = K["z"], K["load"]; pitch = shapely.Polygon(box_(-8, LONG + 9, -9, 129)); near_ = pitch.buffer(75); own = shapely.union_all([shapely.Polygon(a).buffer(0) for a in K["AREAS"] if len(a) > 2] or [shapely.Point(0, 0)]).buffer(3); out = []
    houses = shapely.union_all([a["g"].buffer(0) for a in load("building") if a["g"].area < 480]); own = own.difference(houses.buffer(3.2)); ways = shapely.union_all([a["g"].buffer(5.5) for a in load("segment") if a["g"].distance(pitch) < 90]); lot = shapely.Polygon([(297.6, -660.1), (277, -697), (398.6, -774), (424, -756.5), (429, -738), (357.9, -690.6), (312.5, -662.4)]).buffer(3); no = shapely.union_all([own, ways, lot, off, pitch.buffer(1.5)]); shapely.prepare(no); c = np.array(at(LONG / 2, 60))
    for o_, gap, lo, hi in ((5, 5.2, 7, 11), (11, 5.4, 9, 14), (18, 6, 11, 16), (27, 7, 12, 17), (38, 8, 12, 17), (50, 9, 12, 18)):
        ring_ = pitch.buffer(o_).exterior
        for s in np.arange(0, ring_.length, gap):
            p = np.array(ring_.interpolate(s + r.uniform(-1.5, 1.5)).coords[0]) + (r.uniform(-1.8, 1.8), r.uniform(-1.8, 1.8)); b = math.degrees(math.atan2(*(p - c))) % 360; thick = 1. if 70 < b < 175 else .62 if 200 < b < 330 else .22
            if r.random() > thick or no.intersects(shapely.Point(p)): continue
            h = r.uniform(lo, hi); out.append((float(p[0]), float(p[1]), h, h * r.uniform(.68, .92), 0 if r.random() < .75 else 1, r.choice(("moss", "moss", "olive", "olive", "moss", "moss", "gold")), r.randrange(8, 24)))
    print("trees around the field", len(out)); return out


def grown(K, F):
    """The trees of the town in the kinds and colors of early October."""
    import woods
    woods.grow(clear=F["plants"]["clear"], extra=belt(K, shapely.union_all([F["off"].buffer(3)] + [shapely.Polygon(q).buffer(2.5) for q in F["plants"]["clear"]]))); woods.save()


def lit(power, z, sodium=6.):
    """The light of the masts on the field, and of the lamps along the lot and the street behind it."""
    big = [[round(x, 1), round(y, 1), 24, power, power, round(power * .92, 2), 82] for x, y, e in MASTS]; aimed = [[round(float(p[0]), 1), round(float(p[1]), 1), 22, round(power * w, 2), round(power * w, 2), round(power * w * .92, 2), 40] for u, v, w in ((14, 18, .62), (LONG - 14, 18, .62), (LONG / 2, 60, .34), (12, 100, .5), (LONG - 12, 100, .5)) for p in [at(u, v)]]
    street = [[x, y, 8, sodium, round(sodium * .55, 2), round(sodium * .2, 2), 26] for x, y in ((262, -650), (300, -640), (212, -880), (238, -905), (268, -920), (182, -760), (200, -720))]
    halo = [[x, y, round(z(x, y) + 24.2, 1), x, y, round(z(x, y) + 24.2, 1), 0, 1, "w", s] for x, y, e in MASTS for s in (9, 20)]
    return dict(rich=dict(paints=FIELD_PAINTS, pitches=pitches(), lamps=big + aimed + street, strings=halo))


def turf(kit, lights=True):
    """Puts everything at the field where it stands. Returns trees and the shape that stays clear."""
    K = kit; world, many, z, load, name, one = (K[n] for n in ("world", "many", "z", "load", "name", "one")); r = random.Random(11)
    carpet = shapely.Polygon(box_(-6.5, LONG + 6.5, -6, 125.5)); m = paved(Mesh(), carpet, z, .06, GREEN, 4.); world("turf", m, n=6, reach=2); world("turf-lines", markings(z), n=4, reach=1); m, blue = football(z); world("blue-field", m, n=4, reach=2)
    world("field-fence", fence(z, SW), n=8, reach=2); world("park-fence", fence(z, NE, False), n=8, reach=2); wire, cloth = screen(z); world("screen", wire, n=8, reach=2); world("screen-cloth", cloth, n=4, reach=.03)
    mid = np.array(at(LONG / 2, 62)); L = [(x, y, math.degrees(math.atan2(*(mid - (x, y) if e else np.array((244, -767)) - (x, y)))), 1, 0) for x, y, e in MASTS]; many("mast", L, mast(), mast(False), n=16, reach=2); far = [(446, -745), (366, -688), (300, -648), (120, -1010), (90, -1040)]; many("mast-far", [(x, y, 200, 1.1, 0) for x, y in far], mast(False, False), n=8, reach=2)
    G = [(*at(9, 101), HEAD, 1, .08), (*at(6.5, 62), HEAD, 1, .08), (*at(LONG - 2, 59), HEAD + 180, 1, .08), (*at(LONG - 2, 18), HEAD + 180, 1, .08), (*at(30, -4.6), HEAD - 90, 1, .08)]; many("goal", G, goal(), n=8, reach=2)
    many("lacrosse-goal", [(*at(9.5, 18.4), HEAD, 1, .08), (*at(LONG - 9.5, 100.7), HEAD + 180, 1, .08), (*at(14, -3.5), HEAD - 60, 1, .08)], goal(1.83, 1.83, 2.1, ORANGE, .16), n=8, reach=2)
    C = [(*at(u, v0 + v), 0, 1, .08) for v0 in PITCH for u in (9.1, LONG / 2, LONG - 9.1) for v in (-.1, WIDE + .1)] + [(*at(r.uniform(5, 80), r.uniform(0, 118)), 0, 1, .08) for _ in range(14)]; many("cone", C, cone(), n=8, reach=1)
    many("pylon", [(*at(u, v0 + v), HEAD, 1, .08) for v0 in PITCH for u in (0, 9.1, LONG - 9.1, LONG) for v in (0, WIDE)], pylon(), n=8, reach=1)
    for t, U in (("G", (9.1, LONG - 9.1)), ("20", (27.4, LONG - 27.4)), ("40", (36.6, LONG - 36.6))): many("marker-" + t.lower(), [(*at(u, v0 - .8), HEAD + 90, 1, .08) for v0 in PITCH for u in U], marker(t), n=8, reach=1)
    many("bleacher", [(*at(24, 122.5), HEAD + 90, 1, .08), (*at(62, 122.5), HEAD + 90, 1, .08), (290.5, -738.5, 60, 1, .06)], bleacher(), n=16, reach=2); many("band-tower", [(215.7, -750.4, 60, 1, 0)], view_tower(), n=16, reach=3); K["GONE"].append([215.7, -750.4, 4])
    out = lambda g: K["AREAS"].append([[round(p[0], 1), round(p[1], 1)] for p in g.exterior.coords]); near_, far_, big = Mesh(), Mesh(), Mesh()
    for a in load("building"):
        g = a["g"]; n = name(a); x, y = g.centroid.x, g.centroid.y
        if g.geom_type != "Polygon" or g.area < 18: continue
        R = [(p[0], p[1]) for p in g.simplify(1.).exterior.coords[:-1]]; low = float(np.percentile([z(*p) for p in R], 35)); d = shapely.Polygon(box_(0, LONG, 0, 119)).distance(g)
        if n == "Indoor Track and Field": shed(big, [(454, -619), (422, -675), (322, -623), (364, -566)], low, 9.2, 5.2)
        elif n == "Shively Sports Center": shed(big, R, low, 8.4, 3.2, mat=UK_BRICK)
        elif n == "Kentucky Educational Television": lowrise(big, R, low, 8.6)
        elif n == "Nutter Training Center": q = brick_hall(R, low, 11, 2, None); big.i += [i + len(big.v) for i in q.i]; big.v += q.v
        elif n == "Nutter Field House": shed(far_, R, low, 13, 9, fine=False)
        elif d < 130 and g.area < 480 and x > 300 and g.area > 60 and not n and y > -740: shed(big, R, low, 4.2, 1.4, mat=UK_BRICK)
        elif d < 130 and g.area < 480 and x > 300 and g.area > 60 and not n: pass      # the houses behind the wall stand among trees and hardly show
        else: continue
        out(g)
    k_ = next(a["g"] for a in load("land_use") if name(a) == "Kroger Field"); stadium(far_, list(k_.simplify(3).exterior.coords)[:-1], float(z(-60, -1100))); K["AREAS"].append([[round(v, 1) for v in p] for p in k_.buffer(4).simplify(2).exterior.coords])
    world("field-halls", big, n=8, reach=6, longest=14); near_.v and world("houses-near", near_, n=12, reach=4); far_.v and world("houses-far", far_, n=6, reach=6); many("dish", [(186, -893, 215, 1, 0)], dish(), n=16, reach=3)
    for v, w in ((140, 180), (146.5, 0), (157, 180), (163.5, 0), (174, 180), (180.5, 0)):                       # cars in the lot behind the fence
        for k in range(44):
            p = at(-6 + k * 2.75, v); p = (p[0] - 0, p[1])
            if r.random() < .5 and 285 < p[0] < 424 and shapely.Polygon([(297.6, -660.1), (277, -697), (398.6, -774), (424, -756.5), (429, -738), (357.9, -690.6), (312.5, -662.4)]).buffer(-2.5).contains(shapely.Point(p)): K["cars"].append((*p, HEAD + 90 + w, z(*p) + .04))
    T = [(236, -879, 15, 14), (222, -866, 13, 12), (262, -886, 14, 13), (284, -899, 12, 11), (205, -850, 12, 11), (180, -838, 11, 10)]; e = np.array(EAST[0]); f = np.array(EAST[1]); d = (f - e) / np.hypot(*(f - e)); o = np.array((d[1], -d[0]))
    for k in range(9): p = e + d * (6 + k * 14 + r.uniform(-3, 3)) + o * r.uniform(9, 17); T.append((*p, r.uniform(8, 13), r.uniform(7, 11)))
    solid = shapely.union_all([a["g"] for a in load("building") if a["g"].distance(shapely.Point(at(45, 60))) < 200]); T = [t for t in T if solid.distance(shapely.Point(t[:2])) > 3]
    off = shapely.union_all([carpet, blue]).buffer(1); bare(off); keep = shapely.Polygon([at(-8, -9), at(LONG + 9, -9), at(LONG + 9, 129), at(-8, 129)]).union(blue)
    return dict(off=off, plants=dict(rich=dict(paints=FIELD_PAINTS, pitches=pitches()), grove=[[round(x, 2), round(y, 2), round(h, 1), round(w, 1), round(z(x, y), 2)] for x, y, h, w in T], clear=[[[round(a, 1), round(b, 1)] for a, b in keep.convex_hull.exterior.coords[:-1]]]))
