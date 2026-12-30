"""Real fronts for whole blocks of a town: windows set into the wall, piers, belts of stone, cornices, shops on the ground floor, some windows lit.
`fronts(...)` takes the mapped outlines near the photo spots and draws each building; a place script passes the look of the ones it knows by name."""
from kit import *

LOOKS = {      # wall, trim, metres between windows, share of a bay that is glass, height of the glass in a floor, metres a floor, how deep it is set, cornice
    "stone": (STONE, WARM, 3.3, .46, .56, 3.9, .34, 1.1), "pale": (WARM, MARBLE, 3.4, .48, .56, 3.9, .34, 1.2), "brick": (BRICK, WARM, 3.1, .42, .55, 3.8, .30, .9), "dark": (DARK_BRICK, WARM, 3.2, .44, .55, 3.8, .30, .9),
    "modern": (PALE, PALE, 4.2, .80, .48, 3.9, .20, .25), "glass": (DARK_METAL, BRIGHT, 3.0, .92, .80, 3.9, .08, .15), "garage": (PALE, PALE, 6.5, .90, .46, 3.2, .9, .2)}
LIT = [49]
DIM = []      # what windows without a lamp are made of, when it is not plain glass, of which the page lights a share by itself
pane_ = lambda r, lit: r.choice(LIT) if r.random() < lit else r.choice(DIM) if DIM else GLASS


def soften(m, mats, turn=40):
    """Rounds the look of a drawn body: corners shared by faces of these materials that turn less than `turn` degrees get one normal."""
    lim = math.cos(math.radians(turn)); at = {}
    for i, v in enumerate(m.v):
        if v[6] in mats: at.setdefault(tuple(round(c, 3) for c in v[:3]), []).append(i)
    new = {}
    for L in at.values():
        U = {tuple(round(c, 3) for c in m.v[i][3:6]) for i in L}
        for i in L:
            n = np.array(m.v[i][3:6]); s = sum((np.array(u) for u in U if np.dot(u, n) > lim), np.zeros(3)); l = np.linalg.norm(s); new[i] = tuple(s / l) if l > 1e-6 else tuple(n)
    for i, n in new.items(): m.v[i] = (*m.v[i][:3], *n, m.v[i][6])
    return m


def limb(m, a, b, r0, r1, mat, n=7):
    """A round branch from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (1., 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); P, N = [], []
    for k in range(n + 1): t = TAU * k / n; o = u * math.cos(t) + w * math.sin(t); P += [tuple(a + o * r0), tuple(b + o * r1)]; N += [tuple(o)] * 2
    m.add(P, N, [f for k in range(n) for f in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))], mat)


def wall_out(o, w):
    """Quads on a wall: out(s0, s1, z0, z1, depth) with s along it, seen from outside."""
    a, d, n = w
    return lambda s0, s1, z0, z1, e=0.: [(*(a + d * s0 + n * e), z0), (*(a + d * s1 + n * e), z0), (*(a + d * s1 + n * e), z1), (*(a + d * s0 + n * e), z1)]


def opening(m, q, s0, s1, z0, z1, deep, wall, pane, sill=None, bars=0, frame=DARK_METAL):
    """A window set `deep` into the wall, with its sides, its sill and its sash."""
    A, B = q(s0, s1, z0, z1), q(s0, s1, z0, z1, -deep); m.face(B, pane)
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)): m.face([A[i], A[j], B[j], B[i]], wall)
    if sill is not None: m.face(q(s0 - .12, s1 + .12, z0 - .22, z0, .12), sill); t = q(s0 - .12, s1 + .12, z0, z0, .12), q(s0 - .12, s1 + .12, z0, z0, -deep * .5); m.face([t[0][0], t[0][1], t[1][1], t[1][0]], sill)
    if bars: zm = z0 + (z1 - z0) * .5; m.face(q(s0, s1, zm - .05, zm + .05, -deep + .05), frame)
    if bars > 1: sm = (s0 + s1) / 2; m.face(q(sm - .035, sm + .035, z0, z1, -deep + .05), frame)


def block(m, ring, z0, h, look="stone", fine=True, seen=lambda a, b, n: True, shops=True, lit=.16, seed=0, floors=None, belts=(1,), roof=True, first=5.2):
    """A building over its outline, from the street up. seen(a, b, n): is this side looked at from close by."""
    wall, trim, bay, wide, tall, floor, deep, top = LOOKS[look] if isinstance(look, str) else look; r = random.Random(seed); ring = outline(shapely.Polygon(ring), 0, .4); f = floors or max(1, round((h - first - top) / floor)); fh = (h - first - top) / f
    for a, b in zip(ring, ring[1:]):
        a, b = np.array(a, float), np.array(b, float); L = math.dist(a, b)
        if L < .3: continue
        d = (b - a) / L; n = np.array([d[1], -d[0]]); q = wall_out(None, (a, d, n)); near_ = seen(a, b, n)
        if not near_ or L < 1.6: m.face(q(0, L, z0 - 3, z0 + h), wall); continue
        k = max(1, round(L / bay)); w = L / k
        m.face(q(0, L, z0 - 3, z0 + .5, .05), GRANITE)                                                                    # the plinth
        for i in range(k):                                                                                               # the ground floor
            s0, s1 = i * w + w * .10, (i + 1) * w - w * .10
            if shops and fine:
                on = r.random() < (.30 if DIM else .55); opening(m, q, s0, s1, z0 + .5, z0 + first - 1.3, .45, trim, 49 if on else r.choice(DIM) if DIM else GLASS, None, 2)
            else: m.face(q(s0, s1, z0 + .5, z0 + first - 1.3, .02), GLASS)
        if shops and fine:
            for i in range(k + 1): s = i * w; m.face(q(max(0, s - w * .10), min(L, s + w * .10), z0 + .5, z0 + first - 1.3), trim)
            m.face(q(0, L, z0 + first - 1.3, z0 + first), trim)
        else: m.face(q(0, L, z0 + .5, z0 + first), wall)
        for g in range(f):
            y0, y1 = z0 + first + g * fh, z0 + first + (g + 1) * fh; g0 = y0 + fh * (1 - tall) * .5; g1 = g0 + fh * tall
            if not fine: 
                m.face(q(0, L, y0, y1), wall)
                for i in range(k): m.face(q((i + .5 - wide / 2) * w, (i + .5 + wide / 2) * w, g0, g1, .03), pane_(r, lit))
                continue
            m.face(q(0, L, y0, g0), wall); m.face(q(0, L, g1, y1), wall)
            for i in range(k + 1): m.face(q(max(0, (i - .5 + wide / 2) * w), min(L, (i + .5 - wide / 2) * w), g0, g1), wall)
            for i in range(k): opening(m, q, (i + .5 - wide / 2) * w, (i + .5 + wide / 2) * w, g0, g1, deep, wall, pane_(r, lit), trim if deep > .25 and deep < .6 else None, 1 if deep < .6 else 0)
        for g in belts:                                                                                                  # a belt of stone over the first floors, then the cornice
            y = z0 + first + (g - 1) * fh if g > 0 else z0 + h - top + g * fh; strip(m, a, b, n, y - .18, y + .22, .22, trim, 0)
        y = z0 + h - top; m.face(q(0, L, y, z0 + h), wall)
        if top > .5:
            strip(m, a, b, n, y + top * .35, y + top * .62, .30, trim, 0); strip(m, a, b, n, y + top * .62, y + top * .86, .72, trim, 0)
            if fine:
                for i in range(int(L / .95)): s = (i + .5) * L / int(L / .95); p = a + d * s; post(m, p, n, y + top * .40, y + top * .62, .26, .62, trim)
        else: strip(m, a, b, n, y + top * .5, z0 + h, .12, trim, 0)
    if roof:
        lid(m, ring, z0 + h - .35, ASPHALT); c = shapely.Polygon(ring).buffer(-3.5)
        if not c.is_empty and fine:
            x0, y0_, x1, y1_ = c.bounds
            for _ in range(5):
                p = shapely.Point(r.uniform(x0, x1), r.uniform(y0_, y1_)); u, v, t = r.uniform(1, 2.6), r.uniform(1, 2.6), r.uniform(1.4, 3.2)
                if c.contains(p): m.box(p.x - u, p.x + u, p.y - v, p.y + v, z0 + h - .4, z0 + h + t, r.choice((PALE, DARK_METAL, WEATHERED)))
    return m


def place_block(file, big, small=None, **k):
    """Puts a building drawn in the metres of the place where it stands, with a plainer one for phones."""
    V = np.array(big.v); c = (V[:, :2].min(0) + V[:, :2].max(0)) / 2; at = [[round(float(c[0]), 2), round(float(c[1]), 2), 0, 1, 0]]
    def f(m, file_, **k): m.v = [(x - c[0], y - c[1], *r) for x, y, *r in m.v]; return finish(m, file_, **k)
    k = dict(longest=0, n=16, reach=5) | k; OUT.append(dict(file=f(big, file, **k), at=at, level=True) | (dict(lite=f(small, file + "-lite", **{**k, "n": 8})) if small else {}))


def fronts(reach=170, known={}, skip=(), looks=("stone", "brick", "pale", "dark", "modern"), towers=("modern", "glass"), far=420, spots=None, lit=.16):
    """Every mapped building within `reach` of the spots gets a front. known: {part of a name or (x, y): dict of settings for block, with h}. skip: names or (x, y) that a model of its own replaces.
    Sides that no spot can see within `far` metres stay plain."""
    S_ = spots or SPOTS; tall = {}; low = lambda p: float(np.percentile([z(*q) for q in p.exterior.coords], 25))
    for r, p in blocks():
        if len(p) > 2: tall[tuple(p.mean(0))] = np.frombuffer(r[10:12], "<u2")[0] / 10
    K = np.array(list(tall)); T = list(tall.values()); n_ = 0; done_ = []
    for a in sorted(load("building"), key=lambda a: -a["g"].area):
        g = a["g"]; c = g.centroid
        if g.geom_type != "Polygon" or g.area < 45 or min(math.hypot(c.x - x, c.y - y) for x, y in S_) - math.sqrt(g.area) * .5 > reach: continue
        fits = lambda k: k in name(a) if isinstance(k, str) else g.contains(shapely.Point(k))
        if any(fits(k) for k in skip): continue
        s = next((v for k, v in known.items() if fits(k)), {}); s = dict(s); seed = int(abs(c.x * 7 + c.y * 13)); j = int(np.argmin(((K - (c.x, c.y)) ** 2).sum(1))); h = s.pop("h", None) or (a.get("height") if (a.get("height") or 0) > 4 else None) or ((a.get("num_floors") or 0) * 3.95 + 2.4 if a.get("num_floors") else None) or (T[j] if math.dist(K[j], (c.x, c.y)) < 15 else 11)
        look = s.pop("look", None) or (random.Random(seed).choice(towers) if h > 45 else random.Random(seed).choice(looks)); ring = list(g.simplify(.35).exterior.coords); z0 = low(g)
        def seen(p, q, n):
            m_ = (p + q) / 2; return any((np.array(v) - m_) @ n > 0 and math.dist(v, m_) < far for v in S_)
        r_ = dict(seed=seed, seen=seen, lit=lit) | s; e = max(1, h > 100 and 1); big, small = Mesh(), Mesh(); block(big, ring, z0, h, look, True, **r_); block(small, ring, z0, h, look, False, **r_)
        if len(big.v) > 200000: print("large", name(a), len(big.v)); big = small
        AREAS.append([[round(v, 1) for v in p] for p in ring]); place_block(f"block-{n_}", big, small); n_ += 1; done_.append((name(a), round(c.x), round(c.y), round(h), look))
    print("fronts", n_, done_)
