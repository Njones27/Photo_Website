"""Cave Run Lake, for the two stories above it (cr24 and cr25): the broken sandstone and driftwood along the shore, the intake tower of the dam with its bridge, the rail on the crest, the boat ramp with its dock and trailers, and the forest.
Sizes come from the photos, the survey and OpenStreetMap."""
from kit import *
import woods
from PIL import Image
from scipy.ndimage import gaussian_filter

LAKE = P["base_m"]; SAND, SHADE, TOWER, DRIFT, DECK, ZINC, RIPRAP, TIRE = (PAINT(k) for k in range(8)); U = np.array
CREST = shapely.LineString([(-1630.5, 1987), (-1620.4, 2110.7), (-1587.3, 2517.4), (-1557, 2889.2), (-1545.7, 2924.6), (-1530.4, 2943.5)]); TOWER_AT = U((-1491.4, 2509.)); near_ = lambda x, y: np.min([np.hypot(x - a, y - b) for a, b in SPOTS], 0)


def block(m, c, half, yaw, tilt, mat, r):
    """A broken slab: a bent box with sharp edges, lying as it fell."""
    k = r.randint(4, 6); a0 = r.random() * TAU; A_ = [a0 + TAU * (j + r.uniform(-.27, .27)) / k for j in range(k)]; ring = [(math.cos(a) * half[0] * e, math.sin(a) * half[1] * e) for a in A_ for e in (r.uniform(.72, 1.25),)]; C, S = math.cos(yaw), math.sin(yaw); t1, t2 = tilt
    at = lambda x, y, h: (c[0] + x * C - y * S, c[1] + x * S + y * C, c[2] + h + x * t1 + y * t2); low, top = [at(x * 1.06, y * 1.06, -half[2]) for x, y in ring], [at(x, y, half[2] * r.uniform(.8, 1.1)) for x, y in ring]
    m.face(top, mat)
    for j in range(k): i = (j + 1) % k; m.face([low[j], low[i], top[i], top[j]], mat)


def rubble(seed, n=17, long=7.5, deep=6.5, big=1., mats=None):
    """Slabs over a stretch of shore: x along the water, y up the bank, which rises 21 cm a metre."""
    r = random.Random(seed); m = Mesh()
    for i in range(n):
        y = -1.6 + (deep + 1.6) * r.random() ** 1.25; s = big * r.uniform(.3, 1.0) * (1.15 - .06 * y); block(m, (r.uniform(-long / 2, long / 2), y, max(-.3, y * .21) + s * .10), (s, s * r.uniform(.5, .8), s * r.uniform(.16, .38)), r.uniform(-.7, .7), (r.uniform(-.25, .25), r.uniform(-.12, .4)), (mats or (SAND, WEATHERED, SHADE, WEATHERED))[r.randrange(3 if mats else 4)], r)
    return m


def limb(m, a, b, r0, r1, mat, n=5):
    a, b = U(a, float), U(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, (0, 0, 1)); u /= np.linalg.norm(u) + 1e-9; v = np.cross(u, d); N = [u * math.cos(TAU * k / n) + v * math.sin(TAU * k / n) for k in range(n)]
    m.add([tuple(a + q * r0) for q in N] + [tuple(b + q * r1) for q in N], [tuple(q) for q in N] * 2, [t for k in range(n) for t in ((k, k + n, (k + 1) % n + n), (k, (k + 1) % n + n, (k + 1) % n))], mat)


def snag(seed):
    """A dead tree that slid down the bank, top toward the water (-y)."""
    r = random.Random(seed); m = Mesh(); L = r.uniform(9, 14); p, q = U((0, 5., 2.2)), U((r.uniform(-3, 3), 5 - L, .25)); limb(m, p, q, .26, .09, DRIFT, 6)
    for _ in range(9):
        t = r.uniform(.4, .97); o = p + (q - p) * t; w = r.uniform(1., 3.4) * (1.2 - t * .6); e = o + U((r.choice((-1, 1)) * w, -w * r.uniform(.2, .8), r.uniform(.1, .9) * w)); limb(m, o, e, .08, .025, DRIFT, 4); f = o + (e - o) * .55; limb(m, f, f + U((r.uniform(-1, 1), -.8, r.uniform(-.2, .8))) * w * .4, .04, .015, DRIFT, 3)
    return m


def shoreline(reach):
    """Points each 2.5 m along the water near the photo spots: x, y and the way up the bank."""
    f = gaussian_filter(woods.WET, .8); n = len(f); s = P["size_m"]; g = s / n; c = Image  # the picture's own grid is about ten metres: the line is found between its points
    X, Y = np.meshgrid(np.arange(-3600, 1400, 2.5), np.arange(900, 4300, 2.5)); W = woods.wet(X, Y); W = gaussian_filter(W, 1.2); gy, gx = np.gradient(W, 2.5); on = (np.abs(W) < 1.3) & (near_(X, Y) < reach); x, y, l = X[on], Y[on], np.hypot(gx, gy)[on] + 1e-6; return x, y, -gx[on] / l, -gy[on] / l, W[on]


def tower_and_bridge(fine=True):
    x, y = TOWER_AT; m = Mesh(); a = math.radians(4.5); C, S = math.cos(a), math.sin(a); w = lambda u, v: (x + u * C - v * S, y + u * S + v * C); box = lambda u0, u1, v0, v1, h0, h1, mat, **k: m.prism([w(u0, v0), w(u1, v0), w(u1, v1), w(u0, v1)], h0, h1, mat, **k); top = 244.6
    box(-6.4, 6.4, -6.9, 6.9, 205, LAKE + 1.5, TOWER); box(-5., 5., -5.6, 5.6, LAKE + 1.5, top, TOWER); box(-5.25, 5.25, -5.85, 5.85, top, top + .55, TOWER, bottom=True); box(-1.6, 1.4, -1.8, 1.6, top + .55, top + 1.5, ZINC)
    if fine:
        for h in np.arange(LAKE + 4.5, top - 1, 3.05): box(-5.03, 5.03, -5.63, 5.63, h, h + .07, SHADE)                   # joints between the pours
    for h in (239.3,):
        for u in (-3.1, -.6, 1.9): 
            for v0, v1 in ((-5.66, -5.5), (5.5, 5.66)): box(u, u + 1.05, v0, v1, h, h + 1.25, BLACK)
        for v in (-3.6, -.6, 2.4):
            for u0, u1 in ((-5.06, -4.9), (4.9, 5.06)): box(u0, u1, v, v + 1.05, h, h + 1.25, BLACK)
    if fine:
        for u in np.linspace(-6.2, 6.2, 9):
            for v in (-6.7, 6.7): box(u - .04, u + .04, v - .04, v + .04, LAKE + 1.5, LAKE + 2.6, ZINC)
    A, B = U((-1589.5, 2516.2)), U(w(-5, .4)); d = B - A; L = np.hypot(*d); d /= L; o = U((-d[1], d[0])); h0, h1 = 239.7, 236.6; H = lambda t: h0 + (h1 - h0) * t; q = lambda t, s: A + d * L * t + o * s; n = 24
    for t0, t1 in zip(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1)[1:]):
        for lo, hi, a_, b_, mat in ((-.12, .12, -1.7, 1.7, TOWER), (-1.5, -.12, -1.35, -1.15, ZINC), (-1.5, -.12, 1.15, 1.35, ZINC), (1.12, 1.2, -1.68, -1.6, ZINC), (1.12, 1.2, 1.6, 1.68, ZINC)) + (((.62, .67, -1.66, -1.62, ZINC), (.62, .67, 1.62, 1.66, ZINC)) if fine else ()):
            c = [q(t0, a_), q(t1, a_), q(t1, b_), q(t0, b_)]; e = [H(t0), H(t1), H(t1), H(t0)]; m.face([(*p, h + hi) for p, h in zip(c, e)], mat); m.face([(*p, h + lo) for p, h in zip(c, e)][::-1], mat)
            m.face([(*c[0], e[0] + lo), (*c[1], e[1] + lo), (*c[1], e[1] + hi), (*c[0], e[0] + hi)], mat); m.face([(*c[2], e[2] + lo), (*c[3], e[3] + lo), (*c[3], e[3] + hi), (*c[2], e[2] + hi)], mat)
        if fine:
            for s in (-1.64, 1.64):
                for t in (t0, (t0 + t1) / 2): c = q(t, s); m.prism([(c[0] - .04, c[1] - .04), (c[0] + .04, c[1] - .04), (c[0] + .04, c[1] + .04), (c[0] - .04, c[1] + .04)], H(t), H(t) + 1.15, ZINC)
    for s in (-1.1, 1.1): c = q(.50, s); m.lathe([(.48, z(*c) - 1), (.48, H(.5) - 2.3)], 12, TOWER, *c)
    c = [q(.50 - .008, -2), q(.50 + .008, -2), q(.50 + .008, 2), q(.50 - .008, 2)]; m.prism([tuple(p) for p in c], H(.5) - 2.3, H(.5) - 1.45, TOWER, bottom=True); return m


def crest_rail(side, a, b, posts=True):
    """The guardrail beside the road on the dam."""
    m = Mesh(); L = np.arange(a, b, 3.81); P_ = []
    for s in L: p, q = CREST.interpolate(s), CREST.interpolate(s + 1); d = U((q.x - p.x, q.y - p.y)); d /= np.hypot(*d); o = U((-d[1], d[0])) * side; c = U((p.x, p.y)) + o; P_.append((c, max(z(*c), 238.2) if s > 125 else z(*c), d))
    for (c, h, d), (e, k, _) in zip(P_, P_[1:]):
        o = U((-d[1], d[0])) * .05; m.face([(*(c - o), h + .46), (*(e - o), k + .46), (*(e - o), k + .77), (*(c - o), h + .77)], ZINC); m.face([(*(c + o), h + .46), (*(e + o), k + .46), (*(e + o), k + .77), (*(c + o), h + .77)][::-1], ZINC); m.face([(*(c - o), h + .77), (*(e - o), k + .77), (*(e + o), k + .77), (*(c + o), h + .77)], ZINC)
        if posts: m.prism([(c[0] - .09, c[1] - .09), (c[0] + .09, c[1] - .09), (c[0] + .09, c[1] + .09), (c[0] - .09, c[1] + .09)], h - .3, h + .84, DRIFT)
    return m


def dock(fine=True):
    """The gangway and the floating dock with its three fingers, x along the pier away from the shore."""
    m = Mesh(); f = lambda x0, x1, y0, y1, h0, h1, mat: m.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h0, h1, mat, bottom=True)
    f(20, 30.5, -1.6, 1.6, -.25, .5, DECK); [f(a, a + 1.9, 1.6, 9., -.25, .5, DECK) for a in (20, 24.4, 28.6)]; f(24.4, 26.3, -6.5, -1.6, -.25, .5, DECK)
    n = 10; X = np.linspace(-1.5, 20.4, n + 1); H = lambda x: 2.0 - (x + 1.5) / 21.9 * 1.45
    for a, b in zip(X, X[1:]):
        for y0, y1, lo, hi, mat in ((-.75, .75, -.1, 0, ZINC), (-.8, -.72, 1., 1.08, ZINC), (.72, .8, 1., 1.08, ZINC), (-.8, -.72, .1, .2, ZINC), (.72, .8, .1, .2, ZINC)):
            m.face([(a, y0, H(a) + hi), (b, y0, H(b) + hi), (b, y1, H(b) + hi), (a, y1, H(a) + hi)], mat); m.face([(a, y0, H(a) + lo), (b, y0, H(b) + lo), (b, y0, H(b) + hi), (a, y0, H(a) + hi)], mat); m.face([(b, y1, H(b) + lo), (a, y1, H(a) + lo), (a, y1, H(a) + hi), (b, y1, H(b) + hi)], mat)
        for y in (-.76, .76): f(a - .04, a + .04, y - .04, y + .04, H(a), H(a) + 1.05, ZINC); fine and limb(m, (a, y, H(a) + .1), (b, y, H(b) + 1.), .03, .03, ZINC, 4)
    if fine:
        for x, y in ((20.3, 8.6), (29.9, 8.6), (25.3, -6.1), (30.1, -1.3), (20.3, -1.3)): m.lathe([(.11, -4), (.11, 2.2)], 8, ZINC, x, y)
        for x in np.arange(20.4, 30.4, .9): f(x, x + .03, -1.6, 1.6, .5, .512, SHADE)
    return m


def pickup(paint, fine=True):
    """A crew cab pickup, front to the north."""
    m = car(paint, fine); V = [list(v) for v in m.v]
    for v in V: v[0] *= 1.10; v[1] *= 1.27; v[2] *= 1.28
    m.v = [tuple(v) for v in V]; b = lambda x0, x1, y0, y1, h0, h1, mat: m.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h0, h1, mat)
    b(-.98, .98, -2.92, -1.05, .75, 1.26, paint); b(-.84, .84, -2.80, -1.15, 1.262, 1.268, TIRE); [b(x - .06, x + .06, -2.92, -1.05, 1.26, 1.33, paint) for x in (-.92, .92)]; b(-.98, .98, 2.86, 2.98, .55, .82, ZINC); return m


def trailer(boat=True, fine=True):
    """A boat trailer behind a pickup, hitch to the north."""
    m = Mesh(); b = lambda x0, x1, y0, y1, h0, h1, mat: m.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h0, h1, mat, bottom=True)
    b(-.05, .05, .6, 3.4, .50, .60, ZINC); [b(x - .05, x + .05, -3.2, 1.2, .50, .62, ZINC) for x in (-.8, .8)]; [b(-.8, .8, y, y + .1, .48, .58, ZINC) for y in (-3., -1.4, .2, 1.1)]; limb(m, (-.8, 1.2, .55), (0, 2.6, .55), .05, .05, ZINC, 4); limb(m, (.8, 1.2, .55), (0, 2.6, .55), .05, .05, ZINC, 4)
    for x in (-1.02, 1.02):
        for y in (-1.75, -.95): limb(m, (x - .11, y, .34), (x + .11, y, .34), .34, .34, TIRE, 10); m.face([(x + .111 * np.sign(x), y + .2 * math.cos(t), .34 + .2 * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False)[::int(np.sign(x))]], ZINC)
        b(x - .16, x + .16, -2.25, -.45, .74, .79, TIRE)
    if boat:
        rows = [[(-w * 1., y, 1.42 + u), (-w * .82, y, .95 + u), (0, y, .68 + u * 1.6), (w * .82, y, .95 + u), (w, y, 1.42 + u)] for y, w, u in ((-3.6, 1.05, 0), (-1.5, 1.12, 0), (.6, 1.02, .02), (1.9, .66, .12), (2.9, .10, .28))]; loft(m, rows, RED if boat == 2 else BLUE, flip=False); loft(m, [[(r_[0][0], r_[0][1], r_[0][2]), (0, r_[0][1], r_[0][2] - .02), (r_[4][0], r_[4][1], r_[4][2])] for r_ in rows], SILVER); b(-.25, .25, -4.1, -3.6, .7, 1.75, TIRE); b(-.55, .55, -.9, -.2, 1.42, 1.95, TIRE)
    return m


def shore(reach=950, rocks=1500, phone=420, crest=True):
    """Slabs along the whole shore near the photos, denser where he flew low, and gray stone on the face of the dam."""
    r = np.random.default_rng(5); x, y, ux, uy, w = shoreline(reach); face = CREST.buffer(125); ramp = shapely.LineString([(-1391, 2013), (-1412, 2075)]).buffer(6.5); pier = shapely.LineString([(-1396, 2046), (-1384, 2078)]).buffer(3); clear = ~shapely.contains_xy(face, x, y) & ~shapely.contains_xy(ramp, x, y) & ~shapely.contains_xy(pier, x, y); x, y, ux, uy = x[clear], y[clear], ux[clear], uy[clear]
    order = np.argsort(near_(x, y) + r.uniform(0, 260, len(x))); S, seen = [], {}
    for i in order:
        c = (int(x[i] // 5.2), int(y[i] // 5.2)); 
        if c in seen: continue
        seen[c] = 1
        if z(x[i] + ux[i] * 9, y[i] + uy[i] * 9) - LAKE < .9: continue                   # a gentle bank is sand and grass
        h = LAKE - z(x[i], y[i]); yaw = math.degrees(math.atan2(-(-uy[i]), ux[i])) if False else math.degrees(math.atan2(ux[i], uy[i])); S.append((x[i], y[i], yaw, r.uniform(.8, 1.25), float(np.clip(h, -1.6, .8)) - .05))
        if len(S) >= rocks: break
    for k in range(4): many(f"slabs-{k}", S[k::4], rubble(20 + k), few=phone // 4, longest=0, n=16)
    D = [S[i] for i in r.permutation(min(len(S), 900))[:84]]
    for k in range(3): many(f"snag-{k}", [(a, b, c + r.uniform(-35, 35), s * .9, h) for a, b, c, s, h in D[k::3]], snag(40 + k), few=14, n=12)
    print("shore", len(x), "stretches of slabs", len(S)); return x, y, ux, uy


def planted(line, r, colors, most=6500):
    """Bushes and young trees between the slabs and the forest, which the survey from the air is too coarse to have."""
    x, y, ux, uy = line; T, seen = [], set(); foot = {"broad": (0, 1), "thin": (7,), "bare": (5,), "low": (6,)}
    old = shapely.STRtree(shapely.points(np.c_[woods.T["x"], woods.T["y"]][:20000])); road = shapely.union_all([shapely.LineString([(-1391, 2013), (-1412, 2075)]).buffer(16), CREST.buffer(150), shapely.Polygon([(-1470, 1950), (-1390, 1940), (-1375, 2050), (-1470, 2030)])]); shapely.prepare(road)
    for i in r.permutation(len(x)):
        for _ in range(2):
            d = r.uniform(4.5, 24); a, b = x[i] + ux[i] * d + r.normal(0, 2), y[i] + uy[i] * d + r.normal(0, 2); low = d < 9 or r.random() < .3; c = (int(a // (2.6 if low else 4.6)), int(b // (2.6 if low else 4.6)), low)
            if c in seen or shapely.contains_xy(road, a, b) or not (LAKE + .5 < z(a, b) < LAKE + 26) or len(old.query(shapely.Point(a, b).buffer(1.5 if low else 3.2), predicate="intersects")): continue
            seen.add(c); h = r.uniform(1.2, 3.6) if low else r.uniform(6, 15); form = 6 if low else r.choice([0, 1, 7, 5, 3], p=[.36, .24, .24, .10, .06]); T.append((a, b, h, h * r.uniform(.9, 1.3) if low else h * r.uniform(.42, .62), int(form), "pine" if form == 3 else r.choice(list(colors), p=U(list(colors.values())) / sum(colors.values())), int(r.integers(14, 30))))
    n = len(T)
    x0, y0, x1, y1 = UNDER.bounds; step = 4.6 if PLACE == 'cr24' else 6.2; tint = [.28, .18, .12, .03, .16, .17, .06] if PLACE == 'cr24' else [.10, .13, .08, .02, .32, .25, .10]
    for a in np.arange(x0, x1, step):                              # the crowns he looked down on: small, close together, half of them nearly bare
        for b in np.arange(y0, y1, step):
            a_, b_ = a + r.normal(0, 1.3), b + r.normal(0, 1.3)
            if UNDER.contains(shapely.Point(a_, b_)) and woods.wet(np.array([a_]), np.array([b_]))[0] < -7: h = r.uniform(11, 19); T.append((a_, b_, h, h * r.uniform(.42, .60), int(r.choice([0, 1, 7, 5], p=[.24, .24, .32, .20] if PLACE == 'cr24' else [.44, .44, .08, .04])), r.choice(["gold", "amber", "rust", "red", "moss", "olive", "brown"], p=tint), int(r.integers(12, 31))))
    for _ in range(480 if PLACE == "cr25" else 0):                                # the pale bare trees below the fifth photo
        w_, l_ = math.radians(303 + r.normal(0, 17)), r.uniform(38, 210); a_, b_ = -1622.7 + math.sin(w_) * l_, 1087.9 + math.cos(w_) * l_
        if not PAVED.contains(shapely.Point(a_, b_)): h = r.uniform(11, 19); T.append((a_, b_, h, h * r.uniform(.34, .5), int(r.choice([5, 7, 0], p=[.3, .4, .3])), r.choice(["pale", "amber", "gold"], p=[.5, .32, .18]), int(r.integers(22, 32))))
    for _ in range(5200 if PLACE == 'cr24' else 0):                                                # the wild clearing below the first photo
        a_, b_ = r.uniform(-1446, -1244), r.uniform(1665, 1864)
        if BRUSH.contains(shapely.Point(a_, b_)) and not len(old.query(shapely.Point(a_, b_).buffer(3), predicate="intersects")) and not PAVED.contains(shapely.Point(a_, b_)): h = r.uniform(.8, 3.0) if r.random() < .93 else r.uniform(4.5, 10); T.append((a_, b_, h, h * r.uniform(1., 1.5) if h < 4 else h * .5, 6 if h < 4 else r.choice([7, 0, 3, 5]), r.choice(["brown", "olive", "rust", "gold"], p=[.38, .32, .08, .22]), int(r.integers(10, 28))))
    T.sort(key=lambda t: near(t[0], t[1])); print("planted", len(T)); return T[:most]


def kinds():
    """The dam in kind.png: gray stone toward the lake, mown grass behind."""
    f = WORK + "/kind.png"; K = np.asarray(Image.open(f)).copy(); n = len(K); q = P["near"]; g = q["size_m"] / n; X, Y = np.meshgrid(q["x"] + (np.arange(n) + .5) * g, q["y"] - (np.arange(n) + .5) * g); on = shapely.contains_xy(CREST.buffer(110, cap_style=2), X, Y); p = shapely.points(X[on], Y[on]); s = shapely.line_locate_point(CREST, p); c = shapely.line_interpolate_point(CREST, s); east = X[on] - shapely.get_x(c); d = shapely.distance(p, c); w = woods.wet(X[on], Y[on])
    k = K[on]; k = np.where((east > 0) & (w < 1) & (d > 5) & (d < 62), 6, np.where((east > 0) & (w < 1), 0, np.where((east <= 0) & (d < 105) & (k != 2), 1, k))); K[on] = k; meadow = (K != 2) & (K != 6) & (K > 0); K[meadow] = 1 if PLACE == 'cr24' else 2; e_ = woods.wet(X.ravel(), Y.ravel()).reshape(X.shape); K[meadow & (e_ > -26) & ~shapely.contains_xy(CREST.buffer(125), X, Y) & ((Y > 2120) | (Y < 1930) | (X > -1370) | (X < -1660))] = 2; bare = shapely.contains_xy(shapely.Polygon([(-1640, 1960), (-1560, 1930), (-1500, 2010), (-1475, 2060), (-1545, 2110), (-1620, 2090)]), X, Y) & (K != 2); K[bare] = 4; K[(K == 1) & shapely.contains_xy(BRUSH, X, Y)] = 2; lots = shapely.union_all([a['g'] for a in load('infrastructure') if a['class'] == 'parking' and a['g'].area > 1]); K[shapely.contains_xy(lots, X, Y) | shapely.contains_xy(shapely.Polygon(TOWER_LOT[1:4] + TOWER_LOT[9:]), X, Y)] = 3; Image.fromarray(K).save(f, optimize=True)


BRUSH = shapely.Point(-1345, 1765).buffer(98 if PLACE == 'cr24' else .1)
PAVED = shapely.union_all([g.buffer(2.5) for g in woods.paths.make()[0]])
UNDER = shapely.Point(-1340, 1957).buffer(44) if PLACE == 'cr24' else shapely.Point(-1139, 1477).buffer(115)      # where he looked straight down on the crowns
CANAL = [(-1693, 2521.5), (-1693, 2530), (-1745, 2534), (-1748, 2537.5), (-1950, 2552), (-2060, 2561), (-2060, 2545), (-1950, 2536), (-1748, 2520.5), (-1744, 2523)]


def lake(crowd=1., colors=None, seed=3, dam=True):
    """The forest and the shore, and the dam with the boat ramp where they are in view."""
    line = shore(); kinds(); r = np.random.default_rng(seed); dam and works(r, crowd)
    woods.grow(clear=[TOWER_LOT, UNDER.exterior.coords], extra=planted(line, r, colors or {"gold": 4, "amber": 4, "rust": 4, "red": 1.6, "brown": 4, "olive": 4, "moss": 2})); woods.reach_out(clear=[TOWER_LOT, UNDER.exterior.coords, CREST.buffer(118).exterior.coords, shapely.Polygon(CANAL).buffer(14).exterior.coords]); woods.save()


def works(r, crowd):
    """The dam, its tower, the boat ramp and the parking lots. crowd: how full those are."""
    GONE.append([*map(float, TOWER_AT), 9]); world("intake", tower_and_bridge(), longest=6, n=24); s0 = 118
    for k, side in enumerate((-4.3, 4.3)): world(f"crest-{k}", crest_rail(side, s0, CREST.length - 4), n=8)
    one("dock", -1395.2, 2047.6, LAKE, 0, dock(), dock(False), front=70.0)
    ramp = Mesh(); a, b = U((-1398.5, 2033.)), U((-1410.5, 2070.)); d = (b - a) / np.hypot(*(b - a)); o = U((-d[1], d[0])) * 4.6; T = np.linspace(0, 1, 13); H = [max(z(*(a + (b - a) * t)) + .10, LAKE - 1.2) if t < .7 else LAKE + .3 - (t - .7) * 6 for t in T]
    for t0, t1, h0, h1 in zip(T, T[1:], H, H[1:]): p, q = a + (b - a) * t0, a + (b - a) * t1; ramp.face([(*(p - o), h0), (*(p + o), h0), (*(q + o), h1), (*(q - o), h1)][::-1], TOWER); [ramp.face(([(*(p + e), h0 - .6), (*(q + e), h1 - .6), (*(q + e), h1), (*(p + e), h0)])[::w], TOWER) for e, w in ((o, 1), (-o, -1))]
    world("ramp", ramp, n=12); rr = random.Random(9); rip = Mesh()
    for side in (-1, 1):
        for _ in range(130): t = rr.uniform(.35, .98); p = a + (b - a) * t + o / 4.6 * side * (4.9 + 4.4 * rr.random() ** 1.3); e = rr.uniform(.3, .85); block(rip, (*p, max(z(*p), LAKE - .7) + e * .2), (e, e * .75, e * .42), rr.random() * 3, (rr.uniform(-.3, .3), rr.uniform(-.3, .3)), (RIPRAP, RIPRAP, SHADE)[rr.randrange(3)], rr)
    world("ramp-stones", rip, n=12)
    # the lot at the ramp: long spaces for a pickup with its trailer, short ones along the east side
    lots = [((-1444, 1981), 33), ((-1438.6, 1984.5), 33), ((-1433, 1988), 33), ((-1450, 1977.5), 33), ((-1421.5, 1969), 33), ((-1416, 1972.4), 33), ((-1410.6, 1975.8), 33), ((-1427, 1965.6), 33), ((-1427.5, 1991.5), 33)]; r.shuffle(lots); lots = lots[:round(6 * crowd)]; pk, tr = [[], [], []], [[], [], []]
    for k, ((x, y), w) in enumerate(lots): q = math.radians(w); pk[k % 3].append((x, y, w, 1, .04)); tr[k % 3].append((x - math.sin(q) * 6.6, y - math.cos(q) * 6.6, w, 1, .04))
    for k, c in enumerate((WHITE, RED, DARK)): many(f"pickup-{k}", pk[k], pickup(c), pickup(c, False), n=24); many(f"trailer-{k}", tr[k], trailer(k), trailer(k, False), n=16)
    short = [(-1399 - 3.05 * i * .55, 1979.5 + 3.05 * i * .84, 303) for i in range(7)]; more = [(-1531.6, 2036 + 5.6 * i, 262) for i in range(11)] + [(-1886, 2382.5, 4), (-1868, 2384, 4), (-1846, 2385.4, 184), (-1762, 2384, 4), (-1970, 2442, 125), (-1033, 3141, 70), (-835, 3131, 100), (-822, 3114, 170), (-1196, 3127, 50)]; V = [p for p in short + more if r.random() < .55 * crowd + .1]
    for k, c in enumerate((WHITE, DARK, SILVER)): many(f"wagon-{k}", [(x, y, w, 1.06, .04) for x, y, w in V[k::3]], car(c), car(c, False), n=24)


TOWER_LOT = [(-1463, 1993), (-1459, 1981), (-1413, 1951), (-1390, 1955), (-1378, 1970), (-1388, 2014), (-1396, 2046), (-1404, 2048), (-1420, 2028), (-1437, 2027), (-1452, 2015)]
