"""Seattle after dark, and the container port south of downtown: lamps along the streets, cars on the avenues, lights on the far hills. Used by the stories with pictures from the top of the Space Needle."""
from places.seattle_city import *

LAMPS, STRINGS = [], []
import data as _d
_n = P["far"]["n"]; _o = _d.o + 2 * _d.n; _fx = np.frombuffer(_d.b, "<f4", _n, _o).astype(float); _lo = np.frombuffer(_d.b, "u1", _n * _n, _o + 4 * _n).astype(int); _hi = np.frombuffer(_d.b, "u1", _n * _n, _o + 4 * _n + _n * _n).astype(int)
_z = _lo | _hi << 8; _dd = ((_z >> 1) ^ -(_z & 1)).reshape(_n, _n); _dd[:, 0] = np.cumsum(_dd[:, 0]); _FH = np.cumsum(_dd, 1) / 8 + 100


def land(x, y):
    """The ground also beyond the eight kilometres of the place, as the far hills are drawn."""
    if max(abs(x), abs(y)) < 3950: return z(x, y)
    i, j = (int(np.clip(np.searchsorted(_fx, v) - 1, 0, _n - 2)) for v in (x, y)); u, v = (x - _fx[i]) / (_fx[i + 1] - _fx[i]), (y - _fx[j]) / (_fx[j + 1] - _fx[j])
    return float((_FH[j, i] * (1 - u) + _FH[j, i + 1] * u) * (1 - v) + (_FH[j + 1, i] * (1 - u) + _FH[j + 1, i + 1] * u) * v)


lamp = lambda x, y, up, c, reach: LAMPS.append([round(float(x)), round(float(y)), up, *c, reach])
SODIUM, WHITE_, HOT = (2.7, 1.15, .22), (1.7, 1.7, 1.7), (8.0, 2.9, .30)
QUAY, EAST = -302, -75                                                        # the two sides of the East Waterway


def bulb(x, y, h, color, size): STRINGS.append([round(float(x), 1), round(float(y), 1), round(float(h), 1), round(float(x), 1), round(float(y), 1), round(float(h), 1), 0, 1, color, round(float(size), 1)])


def streets(cx, cy, reach, least=None):
    """Lamps every 55 m on the larger streets, and the cars that long exposures turn into bands of light."""
    I = [a for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString" and not set(flags(a)) & {"is_tunnel", "is_indoor"}]; r = random.Random(9)
    for a in I:
        c = a["g"].centroid; d = math.hypot(c.x - cx, c.y - cy); big = a["class"] in ("primary", "secondary", "trunk", "motorway", "tertiary")
        if d > reach or not (big or a["class"] == "residential" and d < reach * .75): continue
        g = a["g"]; hot = a["class"] in ("motorway", "trunk", "primary")
        for s in np.arange(r.uniform(4, 30), g.length, 48 if big else 75):
            p, q = g.interpolate(s), g.interpolate(min(s + 1, g.length)); w = math.atan2(q.x - p.x, q.y - p.y); e = r.choice((-7, 7)); x, y = p.x + e * math.cos(w), p.y - e * math.sin(w); h = 10 if big else 7
            lamp(x, y, h, HOT if hot else SODIUM if r.random() < .75 else WHITE_, 36 if big else 24); bulb(x, y, z(x, y) + h, "a" if hot or r.random() < .6 else "y", 2.2)
        if big and d < reach * .8:
            for s in np.arange(r.uniform(0, 9), g.length, 13 if hot else 19):
                p, q = g.interpolate(s), g.interpolate(min(s + 1, g.length)); w = math.atan2(q.x - p.x, q.y - p.y); e = r.choice((-3, 3)); x, y = p.x + e * math.cos(w), p.y - e * math.sin(w); bulb(x, y, z(x, y) + 1, "r" if e > 0 and r.random() < .7 else "y", 1.3)


def port():
    """Terminal 18 on Harbor Island and Terminal 30 across the waterway, with a ship at each quay."""
    r = random.Random(3); g = 4.6; T18 = [(-2640, 0), (-2690, 0), (-2738, 0), (-2790, 1), (-2850, 0), (-3080, 0), (-3190, 0), (-3420, 1)]; T30 = [(-3150, 0), (-3205, 0), (-3262, 0), (-3420, 1)]
    put = lambda L: [(x, y, w, 1, g - z(x, y)) for x, y, w in L]
    for up, name_ in ((0, "port-crane"), (1, "port-crane-up")): many(name_, put([(QUAY - 4, y, 0) for y, u in T18 if u == up] + [(EAST + 4, y, 180) for y, u in T30 if u == up]), S.crane(True, up), S.crane(False, up), n=12, reach=8)
    for name_, x, y, yaw, o in (("ship-east", QUAY + 24, -2700, 180, dict(L=290, B=43, paint=DARK)), ("ship-west", EAST - 19, -3235, 0, dict(L=250, B=35, paint=WEATHERED, seed=8, high=6))): OUT.append(dict(file=finish(S.ship(True, **o), name_, reach=8, n=12), lite=finish(S.ship(False, **o), name_ + "-lite", reach=8, n=8), x=x, y=y, z=.4, yaw=yaw))
    rows = [(x, y) for x in (-395, -425, -455, -500, -530, -560) for y in range(-3560, -2540, 112)] + [(x, y) for x in (15, 45, 80) for y in range(-3560, -3060, 112)]; r.shuffle(rows); rows = rows[: int(len(rows) * .86)]; AREAS.append([[-590, -3640], [QUAY, -3640], [QUAY, -2480], [-590, -2480]])
    for k in range(3): many(f"yard-{k}", put([(x, y, 180 * (r.random() < .5)) for x, y in rows[k::3]]), S.yard(True, k + 1), n=10, reach=5)
    many("yard-crane", put([(x, y + r.uniform(-30, 30), 0) for x, y in rows[::7]]), S.gantry(), n=8, reach=5)
    poles = [(x, y) for x in (-378, -478, -580) for y in range(-3600, -2500, 95)] + [(x, y) for x in (-5, 100) for y in range(-3600, -3060, 95)] + [(x, -2508) for x in range(-560, -320, 60)]
    many("port-mast", put([(x, y, 0) for x, y in poles]), S.mast(), n=8, reach=3)
    for x, y in poles: lamp(x, y, 24, (6.5, 5.2, 3.2), 110); bulb(x, y, g + 32, "w", 7)
    for ys, x, s in ((T18, QUAY, -1), (T30, EAST, 1)):
        for y, _ in ys:
            for e in (6, 22, 42): lamp(x + s * e, y, 24, (8.0, 4.1, 1.1), 100)
            for e in (-46, -30, -14, 2, 18, 34): bulb(x - s * e * -1, y, g + 41, "a", 9)
    for name_, x0, x1, y0, y1 in (("quay-west", -640, QUAY, -3640, -2480), ("quay-east", EAST, 150, -3640, -3050)):                                # the paving of the yards, which takes the light of the lamps
        m = Mesh(); X, Y = np.linspace(x0, x1, 12), np.linspace(y0, y1, 24); [m.face([(a, c, g + .12), (b, c, g + .12), (b, d_, g + .12), (a, d_, g + .12)], PAINT(1)) for a, b in zip(X, X[1:]) for c, d_ in zip(Y, Y[1:])]; m.box(x0, x1, y1, y1 + .5, .2, g + .12, PALE); world(name_, m, reach=.1, n=2)
        for x in np.arange(x0 + 30, x1, 70):
            for y in np.arange(y0 + 30, y1, 85): lamp(x, y, 24, (7.0, 3.5, .8), 66)
    m = Mesh(); s_ = 20; dry = {(i, j) for i in range(-75, 1000, s_) for j in range(-3960, -1400, s_) if all(not wet_at(i + a, j + b) for a in (0, s_) for b in (0, s_))}                       # the streets and rail yards of SoDo behind the east quay
    for i, j in dry: m.face([(a, b, z(a, b) + .35) for a, b in ((i, j), (i + s_, j), (i + s_, j + s_), (i, j + s_))], PAINT(1))
    world("sodo", m, reach=.1, n=2)
    for i, j in sorted(dry):
        if r.random() < .085: lamp(i, j, 11, (5., 2.2, .45) if r.random() < .7 else (3.4, 3.0, 2.2), r.uniform(38, 62)); bulb(i, j, z(i, j) + 11, r.choice("aaayyw"), 4)
    for _ in range(70): bulb(r.choice((-385, -470, -345)) + r.uniform(-9, 9), r.uniform(-3600, -2530), g + 2, "y", 4)                                       # trucks and tractors


def horizon():
    """The industrial valley behind the port, West Seattle and Beacon Hill as thousands of small lights, and red ones on the masts."""
    r = random.Random(21); w = [(r.uniform(.25, 1.3), r.uniform(0, 6)) for _ in range(6)]; top = lambda a: 170 + 2.2 * sum(math.sin(a * q + p) for q, p in w); m = Mesh(); A = [math.radians(a) for a in np.arange(160, 190.1, .5)]; L = [(-541 + 6600 * math.sin(a), 813 + 6600 * math.cos(a), top(math.degrees(a))) for a in A]
    for a, b in zip(L, L[1:]): S.both(m, [(*a[:2], -40), (*b[:2], -40), b, a], PAINT(0))
    OUT.append(dict(file=finish(m, "night-ridge", reach=.1, n=2), x=0, y=0, z=0, yaw=0))      # the hills of Burien and SeaTac, dark blue against the sky
    for _ in range(620):
        y = -3700 - 2000 * r.random() ** 1.5; x = -541 + (y - 813) * math.tan(math.radians(r.uniform(-13, 8))); h = land(x, y)
        if h < 1.5: continue
        bulb(x, y, h + r.uniform(6, 16), r.choice("wwyyya"), r.uniform(4, 11) * (1 + (-3700 - y) / 7000))
    for x, y, h in ((-150, -4400, 60), (60, -4700, 75), (-420, -4900, 90), (300, -5200, 60), (-60, -5900, 80), (-300, -4150, 48), (500, -6400, 70)): bulb(x, y, land(x, y) + h, "r", 14)
    for _ in range(900):                                                      # north and east, seen past Lake Union
        a, d = math.radians(r.uniform(0, 75)), 1500 + 5600 * r.random() ** .8; x, y = -535 + d * math.sin(a), 854 + d * math.cos(a)
        if not wet_at(x, y) and land(x, y) > 5.4: bulb(x, y, land(x, y) + r.uniform(5, 10), r.choice("yyyaaw"), 3 + d / 1100)


def porches(most=3800):
    """A small warm light at the houses around Lake Union, as they show between the trees at dusk."""
    r = random.Random(17); B_ = [shapely.Polygon(p) for _, p in blocks() if len(p) > 2]; C_ = [(g.centroid.x, g.centroid.y, math.sqrt(g.area)) for g in B_]; C_ = [(x, y, a) for x, y, a in C_ if y > 950 and -25 < math.degrees(math.atan2(x + 535, y - 854)) < 85 and 180 < math.hypot(x + 535, y - 854) < 4300]; r.shuffle(C_)
    for x, y, a in C_[:most]: w = r.uniform(0, 6.28); X, Y = x + a * .7 * math.cos(w), y + a * .7 * math.sin(w); bulb(X, Y, z(X, Y) + r.uniform(3, 6), r.choice("yyyaaw"), 1.7 + math.hypot(x + 535, y - 854) / 1500)


def light(): return dict(paints=[[.028, .045, .15, 0], [.115, .105, .092, 0, 3]], lamps=[[round(v, 2) for v in q] for q in LAMPS], strings=STRINGS)
