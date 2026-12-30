"""Puts the finished models where they stand in Washington and lists them for pack.py: python3 scripts/bake/rich/washington.py
Places come from Overture Maps (OpenStreetMap); heights from the terrain of the place. Writes models.json, credit.json and gone.json (blocks a model replaces)."""
import json, math, random, sys
import shapely, shapely.ops
from models import *
from data import P, WORK, dem, load, name

rnd = random.Random(7); z = lambda x, y: float(np.ravel(dem(x, y))[0]); SPOTS = [(s["x"], s["y"]) for s in P["spots"]]; near = lambda x, y: min(math.hypot(x - a, y - b) for a, b in SPOTS)
OUT, GONE = [], []


def turned(m, deg):
    """The drawing turned so that a front at heading `deg` faces north, as the format asks."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); m.v = [(x * c - y * s, x * s + y * c, h, nx * c - ny * s, nx * s + ny * c, nz, mat) for x, y, h, nx, ny, nz, mat in m.v]; return m


def one(name, x, y, h, yaw, big, small, front=0, **k):
    OUT.append(dict(file=finish(turned(big, front), name, ground=0, **k), lite=finish(turned(small, front), name + "-lite", ground=0, n=24), x=round(x, 2), y=round(y, 2), z=round(h, 2), yaw=yaw))


def many(name, spots, big, small=None, few=None, hd=False, **k):
    """spots: [(x, y, yaw, size, height above the ground)]. few: how many of them a phone draws."""
    if not spots: return
    r = [[round(x, 2), round(y, 2), round(yaw % 360, 1), round(s, 3), round(h, 2)] for x, y, yaw, s, h in spots]; f = finish(big, name, ground=0, **k)
    if few is None or few >= len(r):
        OUT.append(dict(file=f, at=r) | (dict(hd=True) if hd else dict(lite=finish(small, name + "-lite", ground=0, n=24)) if small else {}))
    else: OUT.extend([dict(file=f, at=r[:few]), dict(file=f, at=r[few:], hd=True)])


def world(name, m, big=False, soft=0, yaw=0, **k):
    """A drawing in the place's own metres and heights above sea level. yaw: which way it is turned when it is put back, for paving."""
    V = np.array(m.v); c = (V[:, :2].min(0) + V[:, :2].max(0)) / 2; C, S = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); back = lambda x, y: (x * C - y * S, x * S + y * C); m.v = [(*back(x - c[0], y - c[1]), h, *back(nx, ny), *r) for x, y, h, nx, ny, *r in m.v]
    OUT.append(dict(file=finish(m, name, **k), at=[[round(float(c[0]), 2), round(float(c[1]), 2), round(yaw, 3), 1, 0]], level=True) | (dict(hd=True) if big else {}))


def rail(m, a, b, z0, z1, w, mat):
    """A straight wall from a to b."""
    d = np.array(b) - a; l = np.hypot(*d); n = np.array([-d[1], d[0]]) / l * w / 2; m.prism([tuple(p) for p in (np.array(a) - n, np.array(b) - n, np.array(b) + n, np.array(a) + n)], z0, z1, mat)


def loft(m, rows, mat, flip=False):
    """Quads between neighbouring rows of points."""
    for A, B in zip(rows, rows[1:]):
        for k in range(len(A) - 1): f = [A[k], A[k + 1], B[k + 1], B[k]]; m.face([tuple(map(float, p)) for p in (f[::-1] if flip else f)], mat)


# ---- the great memorials
for q in P["models"]:
    n = q["file"].split("/")[-1][:-4]
    if n == "monument": one(n, q["x"], q["y"], q["z"], 0, monument(), monument(False), longest=12, reach=20)
    if n == "lincoln": one(n, q["x"], q["y"], q["z"], 90, lincoln(), lincoln(False), front=90, longest=4.2)
    if n in ("jefferson", "capitol"):
        import landmarks
        a = turned(getattr(landmarks, n)(), q["yaw"]); f = finish(a, n, longest=5 if n == "capitol" else 3.2, ground=0, reach=18); OUT.append(dict(file=f, lite=q["file"], x=q["x"], y=q["y"], z=q["z"], yaw=q["yaw"]))

I = load("infrastructure"); B = load("building"); pt = lambda a: (a["g"].centroid.x, a["g"].centroid.y); of = lambda k: [a for a in I if a["class"] == k]

# ---- clipped hedges and yews around the Lincoln Memorial, and fifty flags around the Monument
m = Mesh()
for a in of("hedge"):
    if -1300 < pt(a)[0] < -1100 and 900 < pt(a)[1] < 1160 and a["g"].geom_type == "LineString": hedge(m, a["g"], 1.5, 1.25, z)
world("lincoln-hedges", m, longest=2.5, n=24, reach=3); L0 = (-1227.8, 1029.4); m = Mesh()
for ring_, gap, size in ((shapely.box(L0[0] - 31, L0[1] - 40, L0[0] + 25, L0[1] + 40).exterior, 3.1, 1.25), (shapely.box(L0[0] - 35, L0[1] - 44, L0[0] + 24, L0[1] + 44).exterior, 4.2, .9)):
    for s_ in np.arange(0, ring_.length, gap):
        p = ring_.interpolate(s_)
        if p.x > L0[0] + 19 and abs(p.y - L0[1]) < 26: continue
        x, y = p.x + rnd.uniform(-.7, .7), p.y + rnd.uniform(-.7, .7); bush(m, x, y, z(x, y) - .2, size * rnd.uniform(.75, 1.3), size * rnd.uniform(.7, 1.1), rnd)
world("lincoln-yews", m, n=20, reach=3)
many("flag-ring", [(66.2 + 39.6 * math.sin(t), 1051.9 + 39.6 * math.cos(t), math.degrees(t) + 90 + rnd.uniform(-25, 25), .72, 0) for t in np.arange(50) * TAU / 50], flag(False), n=20, reach=3)

# ---- the lodge beside the Monument
one("lodge", 226.8, 1051.7, min(z(x, y) for x in (221, 232.6) for y in (1045, 1058.4)) + .25, 0, lodge(), lodge(False), longest=3, reach=6); GONE.append([227, 1051.7, 9])

# ---- World War II Memorial
ring = [(a, pt(a)) for a in B if 0 < a["g"].area < 6 and math.hypot(pt(a)[0] + 392, pt(a)[1] - 1043) < 75]; mid = np.mean([p for _, p in ring], 0); print("pillars", len(ring))
many("ww2-pillar", [(x, y, math.degrees(math.atan2(mid[0] - x, mid[1] - y)), 1, 0) for _, (x, y) in ring], pillar(), pillar(False)); many("ww2-arch", [(-390.8, 989, 0, 1, 0), (-393, 1098.5, 180, 1, 0)], pavilion(), pavilion(False))
# its sunken plaza of pale granite, the Rainbow Pool with its fountains, and the wall of gold stars
import mapbox_earcut as cutter
PLAZA, RAIN = .95, .74; RAINBOW = next(a for a in load("water") if name(a) == "Rainbow Pool")["g"].simplify(.15); oval = shapely.Polygon([(-391.5 + 39.5 * np.sign(math.cos(t)) * abs(math.cos(t)) ** .8, 1043.8 + 43 * np.sign(math.sin(t)) * abs(math.sin(t)) ** .8) for t in np.linspace(0, TAU, 72, endpoint=False)])
def sheet(m, g, h, mat, down=0., cell=0):
    """A flat floor in the shape of g, with sides."""
    for part in getattr(g, "geoms", [g]):
        o = shapely.geometry.polygon.orient(part); rings = [np.array(r_.coords)[:-1] for r_ in (o.exterior, *o.interiors)]; V = np.concatenate(rings); T_ = cutter.triangulate_float64(V, np.cumsum([len(r_) for r_ in rings]).astype(np.uint32)).reshape(-1, 3)
        for t in T_: f = [(*V[k], h) for k in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)
        if down:
            for r_ in rings:
                for p, q in zip(r_, np.roll(r_, -1, 0)): m.face([(*p, h - down), (*q, h - down), (*q, h), (*p, h)], mat)
m = Mesh(); sheet(m, oval.difference(RAINBOW.buffer(.9, join_style=2)), PLAZA, PALE, 1.); sheet(m, RAINBOW.buffer(.9, join_style=2).difference(RAINBOW), PLAZA + .16, WARM, 1.2)
for k in (-1, 1): sheet(m, shapely.Point(-391.5, 1043.8 + k * 33.5).buffer(6.2).difference(shapely.Point(-391.5, 1043.8 + k * 33.5).buffer(5.6)).intersection(oval).difference(RAINBOW.buffer(1)), PLAZA + .02, HONED)
sheet(m, shapely.box(-443.2, 1017.5, -431, 1070), 1.86, PALE, 2.); rail(m, (-431.2, 1029.5), (-431.2, 1058), 0, PLAZA + 3.1, .8, PALE); rail(m, (-430.76, 1031), (-430.76, 1056.5), PLAZA + .7, PLAZA + 2.75, .06, DARK_METAL)
for i in range(46):                                    # a gold star for every hundred who died
    for j in range(5 if i % 2 else 4):
        y, h = 1031.6 + i * .54, PLAZA + 1.02 + j * .36 + (0 if i % 2 else .18); c_ = [(-430.70, y + r_ * math.sin(a), h + r_ * math.cos(a)) for k in range(10) for r_, a in ((.12 if k % 2 == 0 else .05, TAU * k / 10),)]
        for k in range(10): m.face([(-430.69, y, h), c_[k], c_[(k + 1) % 10]][::-1], GOLD)
world("ww2-plaza", m, longest=7, n=24, reach=6); m = Mesh(); r_ = random.Random(4)
E_ = RAINBOW.buffer(-3.2).exterior
for s_ in np.arange(0, E_.length, 4.4):
    p = E_.interpolate(s_); d_ = np.array((-391.5 - p.x, 1043.8 - p.y)); d_ /= np.linalg.norm(d_); drops(m, (p.x, p.y, RAIN), (d_[0] * 3.1, d_[1] * 3.1, 6.6), r_, 44, .03)
for k in (-1, 1):
    for q in range(26): a = r_.random() * TAU; drops(m, (-391.5, 1043.8 + k * 15, RAIN), (math.cos(a) * .55, math.sin(a) * .55, r_.uniform(8.5, 10.6)), r_, 40, .042)
world("ww2-fountains", m, n=4, reach=.3)
GONE += [[-430, 1043, 12]] + [[round(x, 1), round(y, 1), 2] for _, (x, y) in ring] + [[-390.8, 989, 9], [-393, 1098.5, 9]]

# ---- Korean War Veterans Memorial: nineteen soldiers crossing a field toward the pool, and the wall beside them
men = sorted(p for p in map(pt, of("artwork")) if -1042 < p[0] < -990 and 856 < p[1] < 886); print("soldiers", len(men))
for k in range(3): many(f"soldier-{k}", [(x, y, 98 + rnd.uniform(-16, 16), 1 + rnd.uniform(-.03, .03), .1) for x, y in men[k::3]], soldier(k), soldier(k, False), n=64, reach=3)
KW = next(a for a in I if name(a) == "The Mural Wall")["g"].coords; KW = (min(KW), max(KW)); TOP = [round(z(*KW[0]) + 2.5, 2), round(z(*KW[1]) + 2.4, 2)]      # the mural: black granite that holds the whole field like a mirror
m = Mesh(); n = 41
for k in range(n):
    (x0, y0), (x1, y1) = (tuple(np.array(KW[0]) + (np.array(KW[1]) - KW[0]) * t) for t in (k / n, (k + 1) / n)); t0, t1 = (TOP[0] + (TOP[1] - TOP[0]) * t for t in (k / n, (k + 1) / n)); d = .11
    f = lambda y, a, b: [(x0, y0 + y, min(z(x0, y0), z(x1, y1)) - .6), (x1, y1 + y, min(z(x0, y0), z(x1, y1)) - .6), (x1, y1 + y, b), (x0, y0 + y, a)]; m.face(f(-d, t0, t1), MURAL); m.face(f(d, t0, t1)[::-1], MURAL); m.face([(x0, y0 - d, t0), (x1, y1 - d, t1), (x1, y1 + d, t1), (x0, y0 + d, t0)], POLISH)
for (x, y), t, w in ((KW[0], TOP[0], -1), (KW[1], TOP[1], 1)): r = [(x, y - .11, z(x, y) - .6), (x, y + .11, z(x, y) - .6), (x, y + .11, t), (x, y - .11, t)]; m.face(r[::w], POLISH)
world("korean-mural", m, longest=2.5)

def slab(m, a, b, w, lift, mat, n=9, deep=.5):
    """A strip of stone that follows the ground from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.hypot(*(b - a)); s = np.array([-d[1], d[0]]) * w / 2; q = [a + (b - a) * t for t in np.linspace(0, 1, n)]; h = [z(*p) + lift for p in q]
    for p, r, u, v in zip(q, q[1:], h, h[1:]):
        m.face([(*(p - s), u), (*(r - s), v), (*(r + s), v), (*(p + s), u)], mat)
        for e, g, c, f in ((p - s, r - s, u, v), (r + s, p + s, v, u)): m.face([(*e, c - deep), (*g, f - deep), (*g, f), (*e, c)], mat)
    for p, h_, k in ((a, h[0], -1), (b, h[-1], 1)): m.face([(*(p - s * k), h_ - deep), (*(p + s * k), h_ - deep), (*(p + s * k), h_), (*(p - s * k), h_)], mat)

m = Mesh(); FIELD = next(a for a in load("land_use") if name(a) == "The Statues")["g"]
slab(m, (-1042.3, 902.5), (-995.8, 869.4), .62, .32, HONED, 17)                                                                              # the curb with the countries of the United Nations
for a, b in (((-1039.6, 860.6), (-994.6, 858.9)), ((-1039.6, 867.2), (-995.4, 862.0)), ((-1039.4, 874.6), (-998, 865.6)), ((-1039.2, 884), (-1002.5, 869.6))): slab(m, a, b, .62, .05, HONED, 17)       # polished strips the patrol walks across
edge = FIELD.buffer(.35, join_style=2).simplify(.6).exterior; c = [np.array(p) for p in edge.coords]; o = 0.
for a, b in zip(c, c[1:]):
    l = np.hypot(*(b - a))
    for k in range(int(l / 1.7) + 1): x, y = a + (b - a) * min(1, k * 1.7 / l); m.box(x - .045, x + .045, y - .045, y + .045, z(x, y) - .2, z(x, y) + .84, DARK_METAL)
    if l > 1: u, v = z(*a) + .70, z(*b) + .70; s_ = np.array([-(b - a)[1], (b - a)[0]]) / l * .012; m.face([(*(a + s_), u - .02), (*(b + s_), v - .02), (*(b + s_), v + .02), (*(a + s_), u + .02)][::-1], DARK_METAL); m.face([(*(a - s_), u - .02), (*(b - s_), v - .02), (*(b - s_), v + .02), (*(a - s_), u + .02)], DARK_METAL)
POOL = next(a for a in I if name(a) == "Pool of Remembrance")["g"]; C = np.array((-977.6, 858.2)); WET = round(max(z(x, y) for x, y in POOL.exterior.coords) + .06, 2)                        # the pool, to the brim, with a rim of the same black stone
rim = [np.array(p) for p in shapely.geometry.polygon.orient(POOL).exterior.coords]; out_ = [np.array(p) for p in shapely.geometry.polygon.orient(POOL.buffer(.75, join_style=2, mitre_limit=1.5)).exterior.coords]
for a, b in zip(rim, rim[1:]):
    d = (b - a) / (np.hypot(*(b - a)) or 1); s_ = np.array([d[1], -d[0]]) * .7; p, q = a + s_, b + s_; h = WET + .16; m.face([(*p, h - .02), (*q, h - .02), (*b, h), (*a, h)], POLISH); m.face([(*p, h - 1), (*q, h - 1), (*q, h - .02), (*p, h - .02)], POLISH); m.face([(*b, h - 1), (*a, h - 1), (*a, h), (*b, h)], POLISH)
FREE = next(a for a in I if a["class"] == "wall" and abs(a["g"].centroid.x + 981.5) < 1)["g"].coords; a, b = np.array(min(FREE)), np.array(max(FREE)); HF = WET + 1.75; rail(m, a, b, WET - 1, HF, .45, POLISH)
t = letters("FREEDOM IS NOT FREE", .46); mid = (a + b) / 2; e = (b - a) / np.hypot(*(b - a)); f = np.array([-e[1], e[0]]); m.i += [i + len(m.v) for i in t.i]; m.v += [(*(mid + e * x + f * (y + .24)), h + WET + .82, *(e * nx + f * ny), nz, k) for x, y, h, nx, ny, nz, k in t.v]
way_in = lambda t: abs((t - math.pi + math.pi) % TAU - math.pi) < math.radians(64) or any(abs((t - math.radians(g) + math.pi) % TAU - math.pi) < .085 for g in (66, -66))                       # the names: a hundred leaning panels around the grove, open to the west and where two paths come in
ring = [k * TAU / 118 for k in range(118)]; R0 = 19.6
for t in ring:
    if way_in(t) or way_in(t + TAU / 118) or abs((t + math.pi) % TAU - math.pi) > math.radians(116): continue
    p = [C + np.array((math.cos(q), math.sin(q))) * r for r in (R0, R0 + .30, R0 + .55) for q in (t + .002, t + TAU / 118 - .002)]; g = min(z(*p[4]), z(*p[5]), z(*p[0])) ; h0, h1 = g + .18, g + 1.12
    m.face([(*p[1], g - .5), (*p[0], g - .5), (*p[0], h0), (*p[1], h0)], GRANITE); m.face([(*p[1], h0), (*p[0], h0), (*p[2], h1), (*p[3], h1)], GRANITE); m.face([(*p[3], h1), (*p[2], h1), (*p[4], h1 - .04), (*p[5], h1 - .04)], GRANITE); m.face([(*p[4], g - .5), (*p[5], g - .5), (*p[5], h1 - .04), (*p[4], h1 - .04)], GRANITE)
    for k, w in ((0, 1), (1, -1)): m.face([(*p[k], g - .5), (*p[4 + k], g - .5), (*p[4 + k], h1 - .04), (*p[2 + k], h1), (*p[k], h0)][::w], GRANITE)
world("korean-walls", m, longest=5); many("flag", [(-990.3, 860.4, 118, 1, 0)], flag(), flag(False), n=24, reach=3)
KOREA = shapely.union_all([POOL.buffer(12.5), FIELD.buffer(3), shapely.LineString(KW).buffer(3.5)]); in_korea = lambda x, y, r=0: KOREA.distance(shapely.Point(x, y)) <= r
eye = lambda x, y, h: round(z(x, y) + h, 2)
VIA_TREES = [[-1086, 985, 14, 288, -2, 54], [-1066, 1045, 20, 272, -5, 56], [-1038, 1105, 21, 260, -8, 56], [-1024, 1158, 16, 252, -12, 56], [-1034, 1185, 6, 228, -6, 46]]      # from the Lincoln Memorial over the trees to the three soldiers
VIA_MALL = [[104, 1004, 3, 88, 2, 40], [22, 1002, 4, 72, 5, 58], [-92, 1028, 9, 82, 8, 60], [-240, 1043.6, 13, 90, 3, 58], [-345, 1043.6, 11, 90, 0, 58], [-446, 1043.6, 12, 90, -5, 60], [-560, 1040, 5, 90, 0, 50], [-800, 1036, 2.6, 90, -1, 34]]
VIA_BASIN = [[-168, -1180, 34, 351, -3, 56], [-150, -430, 40, 357, -5, 56], [-118, -40, 26, 14, -2, 56], [-126, 150, 14, 28, 3, 58], [-70, 420, 10, 22, 4, 56], [44, 830, 16, 30, 6, 56], [112, 1000, 8, 68, 2, 44]]
STAND = {"dc-reflecting-pool": dict(via=VIA_MALL), "dc-monument-grounds": dict(via=VIA_BASIN), "dc-korean-pool": dict(x=-966.6, y=859, z=eye(-966.6, 859, 1.25), yaw=273, pitch=8.5, hfov=52, expose=1.35, mirror=WET, via=[[-1000, 965, 27, 150, -12, 56], [-978, 915, 25, 196, -26, 56], [-962, 874, 17, 246, -36, 56], [-968.5, 860.5, 5.2, 272, -12, 52]]),
         "dc-korean-memorial": dict(x=-997, y=857.6, z=eye(-997, 857.6, 1.65), yaw=297, pitch=1, hfov=42, expose=1.5, wall=[round(v, 2) for v in (KW[1][0], KW[1][1] + .11, KW[0][0], KW[0][1] + .11)], via=[[-974, 858.6, 1.7, 262, 0, 56], [-984, 857.2, 1.7, 250, 0, 58], [-991, 856.6, 1.65, 262, 0, 54]]),
         "dc-airport-may-17": dict(yaw=349, pitch=11, early=.34), "dc-gravelly-planes-may-29": dict(yaw=190, early=.34), "dc-flyover-june-24": dict(early=.34), "dc-lincoln": dict(via=[[-1005, 855.7, 1.7, 256, 1, 58], [-1018, 855.6, 1.75, 252, 1, 58], [-1034, 855.6, 1.8, 262, 1, 58], [-1052, 856, 6, 296, -1, 58], [-1076, 872, 21, 318, -6, 58], [-1096, 905, 21, 318, -6, 58]]), "dc-three-servicemen": dict(expose=1.9, via=VIA_TREES)}
VWALL = [np.array(p) for p in ((-1068.8, 1199.6), (-1015.0, 1252.7), (-941.3, 1239.5))]; beside = lambda t, off: tuple(np.round(VWALL[1] + (VWALL[0] - VWALL[1]) * t + np.array([.702, -.711]) * off, 2).tolist())      # a place before its western arm: t from the middle (0) to the end (1), and how far off
VIA_WALL = [[-1053, 1181.5, 2.6, 292, -2, 54], [-1059.5, 1190.5, 2.5, 372, -3, 58], [*beside(.90, 2.7), 1.75, 402, 0, 58], [*beside(.62, 2.0), 1.6, 399, 0, 56], [*beside(.30, 1.9), 1.6, 404, 1, 56], [*beside(.07, 2.3), 1.6, 428, 1, 54]]
VLINE = shapely.LineString(VWALL); OPEN = [shapely.LineString([(s_[0], s_[1]) for s_ in ((-1048.6, 1176.8), *VIA_WALL, (-1012.7, 1250.5))]).buffer(5.5), shapely.LineString(VWALL).buffer(13), shapely.LineString([(-1093, 943), *(v[:2] for v in VIA_TREES)]).buffer(6), shapely.LineString([(-1096, 902), (-1092, 944)]).buffer(8)]      # no trees where the camera goes                                             # where the photo of the soldiers was taken: they come toward it
TREES = [pt(a) for a in load("land") if a["class"] == "tree"]; GROVE = [(x, y, 6.6 + rnd.uniform(-.3, .5), 4.9) for x, y in TREES if 10.5 < math.hypot(x - C[0], y - C[1]) < 19 and x > -992 and not (abs(y - 859) < 2.6 and x > C[0])] + [(x, y, 9.6 + rnd.uniform(-.4, .8), 8.4) for x, y in TREES + [(-1009.5, 868.6), (-1016, 873), (-1023.5, 877.2)] if FIELD.buffer(1).contains(shapely.Point(x, y))]       # the young lindens around the pool, and the old trees in the field
s = next(s for s in P["spots"] if s["id"] == "dc-three-servicemen"); t = math.radians(s["yaw"]); GROVE += [(s["x"] + d * math.sin(t + a), s["y"] + d * math.cos(t + a), h, w) for d, a, h, w in ((21, -.33, 11, 9), (24, -.10, 12, 10), (22, .16, 11, 9.5), (26, .36, 12, 10), (31, .02, 13, 11), (31, -.24, 13, 11), (32, .24, 13, 11))]                    # and the trees behind the three
BEDS = [[(round(x, 1), round(y, 1)) for x, y in FIELD.simplify(.4).exterior.coords[:-1]], [(round(s["x"] + d * math.sin(t + a), 1), round(s["y"] + d * math.cos(t + a), 1)) for d, a in ((7.2, -.32), (7.2, .32), (8.9, .30), (8.9, -.30))]]
json.dump(dict(grove=[[round(x, 2), round(y, 2), h, w, round(z(x, y), 2)] for x, y, h, w in GROVE], beds=BEDS, clear=[[[round(x, 1), round(y, 1)] for x, y in g.simplify(.8).exterior.coords[:-1]] for g in (KOREA, *OPEN)], pools=[dict(z=RAIN, ring=[[round(x, 2), round(y, 2)] for x, y in RAINBOW.exterior.coords[:-1]]), dict(z=WET, ring=[[round(x, 2), round(y, 2)] for x, y in POOL.exterior.coords[:-1]])], mural=[*(round(v, 2) for v in KW[0]), TOP[0], round((TOP[1] - TOP[0]) / (KW[1][0] - KW[0][0]), 5)]), open(WORK + "/plants.json", "w"))

# ---- The Three Servicemen, facing the wall
s = next(s for s in P["spots"] if s["id"] == "dc-three-servicemen"); t = math.radians(s["yaw"]); many("servicemen", [(s["x"] + 11 * math.sin(t), s["y"] + 11 * math.cos(t), s["yaw"] + 180 + 12, 1.05, .1)], servicemen(), servicemen(False), n=64, reach=4)

# ---- Vietnam Veterans Memorial: polished black granite in two arms, a lawn that comes down behind it, a stone walk before it
line = VWALL; apex = line[1]; there = None
for arm, end in ((0, line[0]), (1, line[2])):
    m = Mesh(); d = end - apex; L = np.hypot(*d); d = d / L; back = np.array([-d[1], d[0]]); back = back if back[1] > 0 else -back; n = 74 if arm else 74
    ts = np.linspace(0, 1, 40); walk = np.array([max(z(*(apex + d * L * t - back * w)) for w in (0, .8, 1.6, 2.4, 3.2, 3.95)) + .10 for t in ts]); walk = np.maximum(walk, np.maximum(np.append(walk[1:], walk[-1]), np.insert(walk[:-1], 0, walk[0])) - .02); LOW0 = globals().setdefault('LOW0', walk[0] + .02); walk += (LOW0 - walk[0]) * np.exp(-ts * 7); low = lambda t: float(np.interp(t, ts, walk)); up = lambda t: low(t) + .25 + 2.95 * (1 - t); turn_ = .5195; q3 = lambda t, w, h: (*(apex + d * (t * L + max(w, 0) * turn_ * (1 - t)) - back * w), h);      # the two walks meet halfway between the arms
    quad = lambda f, mat, want: m.face(f if np.dot(np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])), want) > 0 else f[::-1], mat); out = (*-back, 0); sky = (0, 0, 1)
    for k in range(n):                                       # one panel after the other, each a little lower than the last
        t0, t1 = k / n, (k + 1) / n; b0, b1 = t0 + .0004, t1 - .0004; top = max(up(t0), up(t1)) + .03; quad([q3(b0, 0, low(t0) - .2), q3(b1, 0, low(t1) - .2), q3(b1, 0, top), q3(b0, 0, top)], GRANITE, out); quad([q3(t0, 0, top), q3(t1, 0, top), q3(t1, -.3, top), q3(t0, -.3, top)], GRANITE, sky)
        for t, way_ in ((t0, -1), (t1, 1)): quad([q3(t, -.01, top - .12), q3(t, -.3, top - .12), q3(t, -.3, top), q3(t, -.01, top)], DARK, (*(d * way_), 0))      # its ends, where it stands above the next
        quad([q3(t0, -.03, low(t0) - .1), q3(t1, -.03, low(t1) - .1), q3(t1, -.03, top - .01), q3(t0, -.03, top - .01)], DARK, out)      # the shadow in the joints
        lay = lambda w0, h0, w1, h1, mat, want: quad([q3(t0, w0, low(t0) + h0), q3(t1, w0, low(t1) + h0), q3(t1, w1, low(t1) + h1), q3(t0, w1, low(t0) + h1)], mat, want)
        lay(.07, -.1, .07, .05, HONED, out); lay(0, .05, .07, .05, HONED, sky); lay(.07, -.06, .27, -.06, HONED, sky)      # the foot of the wall and the gutter
        lay(.27, -.06, .27, .12, HONED, tuple(-c for c in out)); lay(.27, .12, .30, .14, HONED, sky); lay(.30, .14, .45, .14, HONED, sky); lay(.45, .14, .48, .11, HONED, sky); lay(.48, .11, .48, .0, HONED, out)      # a curb of dark granite, its edges taken off
        for w0, w1, mat in ((.48, .72, SETTS), (.72, 1.4, SETTS), (1.4, 2.35, SETTS), (2.35, 3.4, HONED), (3.4, 3.7, SETTS)): lay(w0, .02, w1, .02, mat, sky)      # the walk: rows of granite blocks, smooth slabs further out, blocks again at the lawn
        lay(3.7, .02, 3.95, .0, HONED, sky)
        g = [(q3(t, w, 0)[0], q3(t, w, 0)[1]) for t, w in ((t0, 3.95), (t1, 3.95), (t1, 5.4), (t0, 5.4), (t1, 7.2), (t0, 7.2))]; h = [low(t0) - .0, low(t1) - .0, (low(t1) + z(*g[2])) / 2 + .03, (low(t0) + z(*g[3])) / 2 + .03, z(*g[4]) - .12, z(*g[5]) - .12]; p = [(*a_, b_) for a_, b_ in zip(g, h)]; quad([p[0], p[1], p[2], p[3]], TURF, sky); quad([p[3], p[2], p[4], p[5]], TURF, sky)      # the lawn comes up to it
        for _ in range(27): rnd.uniform(0, 1), rnd.choice("abcd")      # keeps the cars and planes below where they were
    rows = []
    for w in (.3, 3, 7, 12, 18, 24): rows.append([q3(t, -w, up(t) - .05 + (z(*(apex + d * L * t + back * w)) - .4 - up(t)) * ((w - .3) / 23.7) ** 1.4) for t in np.linspace(0, 1, 20)])
    for A_, B_ in zip(rows, rows[1:]):
        for k in range(19): quad([A_[k], A_[k + 1], B_[k + 1], B_[k]], TURF, sky)
    if arm: c = q3(.035, 1.75, low(.035) + 1.55); there = dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), z=round(c[2], 2), yaw=94, pitch=0, wall=[[round(float(v), 2) for v in (*a_, *b_)] for a_, b_ in ((apex, end), (line[0], apex))], via=VIA_WALL)   # wall: a mirror of polished stone, from one end to the other
    if arm: e_ = lambda w, s_: (*(np.array(q3(0, w, 0)[:2]) + d * s_), low(0) + .012); quad([e_(.5, -.06), e_(.5, .06), e_(3.9, .06), e_(3.9, -.06)], HONED, sky)      # under the seam where the two walks meet
    world(f"vietnam-wall-{'we'[arm]}", m, yaw=math.degrees(math.atan2(-d[1], d[0])), reach=5, n=32)      # turned along its arm, which is how the walk is laid
    LEFT = globals().setdefault("LEFT", {}); face = math.degrees(math.atan2(back[0], back[1])); most = .97 if arm else .93       # what people leave at its foot, more of it near the middle
    for _ in range(44):
        t = rnd.random() ** 1.5 * most + .012; kind = rnd.choices(("posy-r", "posy-w", "little-flag", "wreath"), (4, 3, 5, .55))[0]; w = .20 if kind != "wreath" else .62; p = q3(t, w, 0)
        if kind != "wreath" or .05 < t < .5 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > 5 for q in LEFT.get(kind, [])): LEFT.setdefault(kind, []).append((p[0], p[1], face + rnd.uniform(-22, 22) * (kind != "wreath"), rnd.uniform(.9, 1.15), low(t) - z(p[0], p[1]) + (.02 if kind == "wreath" else -.06)))
    p = q3(.985, 4.6, 0); LEFT.setdefault("directory", []).append((p[0], p[1], math.degrees(math.atan2(d[0], d[1])) + 180, 1, 0))
for k, (big, small) in dict([("posy-r", (posy(1), None)), ("posy-w", (posy(2, WHITE, 8), None)), ("little-flag", (little_flag(), None)), ("wreath", (wreath(), None)), ("directory", (directory(), None))]).items(): many(k, LEFT.get(k, []), big, small, n=24, reach=1.5)
many("flagstaff", [(-1071.5, 1181.5, 150, 1.75, 0)], flag(), flag(False), n=24, reach=3)
print("stand", there); json.dump(STAND | {"dc-vietnam-wall": there}, open(WORK + "/stand.json", "w"))

# ---- the stone edge of the Reflecting Pool
from shapely import Polygon
m = Mesh()
for w in P["pools"]:
    r = np.array(w["ring"]); c = r.mean(0)
    if len(r) > 3 and -1080 < r[:, 0].min() and r[:, 0].max() < -420 and 980 < c[1] < 1080:
        q = Polygon(r).simplify(.6); inner = q.buffer(.05, join_style=2); outer = q.buffer(1.5, join_style=2); a = np.array(inner.exterior.coords); b = np.array(outer.exterior.coords); top = w["z"] + .38
        for ring_, lo, hi, flip in ((a, w["z"] - 1, top, True), (b, w["z"] - 1.5, top, False)):
            for p, s in zip(ring_, ring_[1:]):
                f = [(*p, lo), (*s, lo), (*s, hi), (*p, hi)]; ccw = Polygon(ring_).exterior.is_ccw; m.face(f if ccw != flip else f[::-1], WARM)
        import mapbox_earcut as cutter
        o = shapely.geometry.polygon.orient(outer.difference(inner)); V = np.concatenate([np.array(r_.coords)[:-1] for r_ in (o.exterior, *o.interiors)]); E = np.cumsum([len(r_.coords) - 1 for r_ in (o.exterior, *o.interiors)]); T = cutter.triangulate_float64(V, E.astype(np.uint32)).reshape(-1, 3)
        for t in T:
            f = [(*V[k], top) for k in t]; f = f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1]; m.face(f, WARM)
        print("coping", w["z"], len(r))
if m.v: world("pool-edge", m)

# ---- bridges over the river
cars = []
def bridge(a, span, arch=False, mat=PALE, high=9., rails=PALE, deck=True, lanes=2, thick=1.7, steel=False, fine=False):
    g = a["g"]; g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g; q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]
    e0, e1 = ((q[0] + q[1]) / 2, (q[2] + q[3]) / 2) if np.hypot(*(q[1] - q[0])) < np.hypot(*(q[2] - q[1])) else ((q[1] + q[2]) / 2, (q[3] + q[0]) / 2); d = e1 - e0; L = np.hypot(*d); d /= L; o = np.array([-d[1], d[0]]); n = max(6, round(L / 14)); S = []
    for k in range(n + 1):
        t = .004 + .992 * k / n; c = e0 + d * L * t; cut_ = g.intersection(shapely.LineString([c - o * 90, c + o * 90]))
        if cut_.is_empty: continue
        part = max(cut_.geoms, key=lambda s: s.length) if hasattr(cut_, "geoms") else cut_; u = sorted(float((np.array(p) - c) @ o) for p in part.coords); S.append((t, c + o * u[0], c + o * u[-1]))
    wide = np.median([np.hypot(*(l - r)) for _, l, r in S]); S = [(t, (l + r) / 2, l, r) for t, l, r in S]; m = Mesh(); ends = [max(z(*S[0][1]), 2.6), max(z(*S[-1][1]), 2.6)]
    H = lambda t: ends[0] + (ends[1] - ends[0]) * t + (max(high, max(ends)) - (ends[0] + (ends[1] - ends[0]) * t)) * min(1, min(t, 1 - t) / .22) ** .7 * (1 if high > max(ends) else 0) + .12
    top = [[(*l, H(t)), (*(l * .5 + r * .5), H(t) + .12), (*r, H(t))] for t, c, l, r in S]; loft(m, top, ASPHALT if deck else GRANITE, flip=False)
    for side in (2, 3):
        s_ = -1 if side == 2 else 1; E = [s[side] for s in S]; T = [s[0] for s in S]
        for (t0, p), (t1, r) in zip(zip(T, E), zip(T[1:], E[1:])):
            if arch: continue
            f = [(*p, H(t0) - .55), (*r, H(t1) - .55), (*r, H(t1) + .25), (*p, H(t0) + .25)]; m.face(f if s_ < 0 else f[::-1], mat); g0, g1 = p - o * s_ * .9, r - o * s_ * .9
            f = [(*g0, H(t0) - thick), (*g1, H(t1) - thick), (*g1, H(t1) - .5), (*g0, H(t0) - .5)]; m.face(f if s_ < 0 else f[::-1], DARK if steel else WEATHERED); f = [(*g0, H(t0) - .55), (*g1, H(t1) - .55), (*r, H(t1) - .55), (*p, H(t0) - .55)]; m.face(f if s_ < 0 else f[::-1], mat)
            q = r - p; l_ = np.hypot(*q); q = q / l_
            for k in range(int(l_ / 2.8) if fine else 0):    # posts of the railing, and the ribs of the girder below them
                w = p + q * 2.8 * (k + .5); h = H(t0 + (t1 - t0) * 2.8 * (k + .5) / l_); inn = -o * s_
                for half, lo, hi, a_ in ((.05, h + .25, h + 1.2, w + inn * .1),) + (((.07, h - thick, h - .55, w + inn * .74),) if steel else ()): f = [(*(a_ - q * half), lo), (*(a_ + q * half), lo), (*(a_ + q * half), hi), (*(a_ - q * half), hi)]; m.face(f if s_ < 0 else f[::-1], rails); half <.06 and m.face(f[::-1] if s_ < 0 else f, rails)
            for lo, hi in ((1.12, 1.22), (.68, .74)) if fine else (): f = [(*p, H(t0) + lo), (*r, H(t1) + lo), (*r, H(t1) + hi), (*p, H(t0) + hi)]; m.face(f, rails); m.face(f[::-1], rails)
        for (t0, p), (t1, r) in zip(zip(T, E), zip(T[1:], E[1:])):       # walk and parapet
            if fine: continue
            i0, i1 = p - o * s_ * 2.2, r - o * s_ * 2.2
            if deck and wide > 14: f = [(*p, H(t0) + .25), (*r, H(t1) + .25), (*i1, H(t1) + .29), (*i0, H(t0) + .29)]; m.face(f if s_ < 0 else f[::-1], PALE); f = [(*i0, H(t0) - .1), (*i1, H(t1) - .1), (*i1, H(t1) + .29), (*i0, H(t0) + .29)]; m.face(f[::-1] if s_ < 0 else f, PALE)
            for w, inn in ((0, 0), (.35, 1)):
                a_, b_ = p - o * s_ * w, r - o * s_ * w; f = [(*a_, H(t0) + .2), (*b_, H(t1) + .2), (*b_, H(t1) + 1.15), (*a_, H(t0) + 1.15)]; m.face(f if (s_ < 0) != bool(inn) else f[::-1], rails)
            a_, b_ = p - o * s_ * .35, r - o * s_ * .35; f = [(*p, H(t0) + 1.15), (*r, H(t1) + 1.15), (*b_, H(t1) + 1.15), (*a_, H(t0) + 1.15)]; m.face(f if s_ < 0 else f[::-1], rails)
    for A, B_ in zip(S, S[1:]): f = [(*A[2], H(A[0]) - thick), (*A[3], H(A[0]) - thick), (*B_[3], H(B_[0]) - thick), (*B_[2], H(B_[0]) - thick)]; arch or m.face(f, mat)
    at = lambda t: next(((A[1] + (B_[1] - A[1]) * f, A[2] + (B_[2] - A[2]) * f, A[3] + (B_[3] - A[3]) * f) for A, B_ in zip(S, S[1:]) if A[0] - 1e-9 <= t <= B_[0] + 1e-9 for f in [(t - A[0]) / (B_[0] - A[0])]), S[-1][1:])
    spans = max(2, round(L / span)); t0, t1 = S[0][0], S[-1][0]
    for k in range(spans + (0 if arch else -1)):
        if arch:                                             # stone arches, their undersides and piers
            u0, u1 = t0 + (t1 - t0) * k / spans, t0 + (t1 - t0) * (k + 1) / spans; N = 14; pier = .10; rows = []
            for j in range(N + 1):
                f = j / N; u = u0 + (u1 - u0) * (pier + (1 - 2 * pier) * f); spring = .8; crown = H((u0 + u1) / 2) - 1.6; zz = spring + (crown - spring) * math.sin(math.pi * f) ** .62; c, l, r = at(u); rows.append((u, l, r, zz))
            for A, B_ in zip(rows, rows[1:]):
                for i, s_ in ((1, -1), (2, 1)): f = [(*A[i], A[3]), (*B_[i], B_[3]), (*B_[i], H(B_[0]) + .25), (*A[i], H(A[0]) + .25)]; m.face(f if s_ < 0 else f[::-1], mat)
                f = [(*A[1], A[3]), (*A[2], A[3]), (*B_[2], B_[3]), (*B_[1], B_[3])]; m.face(f, mat)
            for ua, ub in ((u0, u0 + (u1 - u0) * pier), (u1 - (u1 - u0) * pier, u1)):
                (c0, l0, r0), (c1, l1, r1) = at(ua), at(ub); hh = H(ua) + .25; e = o * 1.1
                m.prism([tuple(p) for p in (l0 - e * 0, l1 - e * 0, r1 + e * 0, r0 + e * 0)][::1] if np.cross(np.append(l1 - l0, 0), np.append(r1 - l1, 0))[2] > 0 else [tuple(p) for p in (r0, r1, l1, l0)], -4, hh - .05, mat)
        else:
            u = t0 + (t1 - t0) * (k + 1) / spans; c, l, r = at(u); w = np.hypot(*(l - r)) / 2 - 1.2; e = d * 1.0; ccw = lambda f: f if np.cross(np.append(np.subtract(f[1], f[0]), 0), np.append(np.subtract(f[2], f[1]), 0))[2] > 0 else f[::-1]; slab = lambda a_, b_, v: ccw([tuple(p) for p in (c + o * a_ - d * v, c + o * a_ + d * v, c + o * b_ + d * v, c + o * b_ - d * v)]); top_ = H(u) - thick
            if steel: m.prism(ccw([tuple(p) for p in (c - o * (w + 2.2), c - o * w - d * 1.3, c + o * w - d * 1.3, c + o * (w + 2.2), c + o * w + d * 1.3, c - o * w + d * 1.3)][::1]), -4, top_ - .6, WARM, scale=.9); m.prism(slab(-w * .95, w * .95, 1.35), top_ - .6, top_, WARM, bottom=True)      # stone piers with a cutwater at each end
            else:
                m.prism(slab(-w, w, .9), top_ - 1.3, top_, mat, bottom=True); count = max(2, round(w / 3.6))
                for q in range(count): a_ = -w + 1.2 + (2 * w - 2.4) * q / (count - 1); m.lathe([(.8, 1.2), (.8, top_ - 1.3)], 10, mat, *(c + o * a_))
                m.prism(slab(-w - .4, w + .4, 1.5), -4, 1.3, mat)
    if deck:
        for j in range(1, lanes):
            f_ = j / lanes; solid = lanes > 3 and j == lanes // 2
            for i in range(int(L / 12)):
                u = t0 + (t1 - t0) * (i + .2) / int(L / 12); c, l, r = at(u); w = l + (r - l) * (.09 + .82 * f_); h = H(u) + .10 + .10 * (1 - abs(f_ - .5) * 2); q0, q1 = w - d * (6 if solid else 1.8), w + d * (6 if solid else 1.8); t2 = 6 / L; h0, h1 = H(max(0, u - t2 * (1 if solid else .3))) + h - H(u), H(min(1, u + t2 * (1 if solid else .3))) + h - H(u); m.face([(*(q0 - o * .09), h0), (*(q1 - o * .09), h1), (*(q1 + o * .09), h1), (*(q0 + o * .09), h0)], WHITE)
        for i in range(int(L / 32)):
            u = rnd.uniform(.1, .9); c, l, r = at(u); j = rnd.randrange(lanes); w = l + (r - l) * (.09 + .82 * (j + .5) / lanes); two = lanes > 3; way = d if (j < lanes / 2 or not two) else -d; cars.append((*w, math.degrees(math.atan2(*(way if not two else -way if False else way))), H(u) + .17))
    return m, a


by = {name(a): a for a in I if a["class"] == "bridge" and a["g"].area > 1500 and name(a)}; low = dict(ground=0.24)
for nm, args in {"Arlington Memorial Bridge": dict(span=73, arch=True, mat=WARM, rails=WARM, high=11, lanes=6), "Key Bridge": dict(span=62, arch=True, mat=PALE, high=22, lanes=6), "Long Bridge": dict(span=33, mat=DARK, rails=DARK, high=7.2, deck=False, thick=2.3, steel=True, fine=True), "Charles R. Fenwick Bridge": dict(span=60, high=9.2, deck=False, thick=2.1, fine=True), "Arland D. Williams Junior Memorial Bridge": dict(span=43, high=8.2, lanes=4), "George Mason Memorial Bridge": dict(span=43, high=8.4, lanes=4), "Rochambeau Bridge": dict(span=43, high=8.2, lanes=4), "Theodore Roosevelt Bridge": dict(span=58, high=11, lanes=6), "Francis Case Memorial Bridge": dict(span=52, high=12, lanes=6), "Kutz Bridge": dict(span=26, arch=True, mat=WARM, rails=WARM, high=6.2, lanes=6)}.items():
    a = by.get(nm) or next((by[k] for k in by if k.startswith(nm[:18])), None)
    if a is None: print("no", nm); continue
    m, _ = bridge(a, **args); world("bridge-" + nm.split()[0].lower(), m, longest=22, reach=9, n=32, **low)

# ---- the airport: control tower and parked airliners
T = (-668, -2821); many("dca-tower", [(*T, 20, 1, 0)], tower(), tower(False)); GONE.append([*T, 14])
AREAS = []                                                                    # outlines of blocks that a model replaces
def drawn(file, a, h, style):
    p = shapely.Polygon(outline(a["g"], 0, .5)); c = p.centroid; low = float(np.percentile([z(*q) for q in p.exterior.coords], 15)); q = shapely.affinity.translate(p, -c.x, -c.y); AREAS.append([[round(v, 1) for v in k] for k in a["g"].simplify(.5).exterior.coords] if a["g"].geom_type == "Polygon" else [[round(v, 1) for v in k] for k in p.exterior.coords])
    OUT.append(dict(file=finish(hall(q, h, style), file, longest=16, reach=9, ground=0, n=16), lite=finish(hall(q, h, style, False), file + "-lite", ground=0, reach=9, n=12), at=[[round(c.x, 2), round(c.y, 2), 0, 1, round(low, 2)]], level=True))
for k, a in enumerate(sorted((a for a in B if a["g"].area > 900 and -1000 < pt(a)[0] < -300 and -4250 < pt(a)[1] < -2600), key=lambda a: -a["g"].area)):
    n = name(a); s = "garage" if a["class"] == "parking" or n.startswith("Parking") else "terminal" if n.startswith("Terminal") or pt(a)[1] > -3000 else "hangar"; drawn(f"dca-{k}", a, 17.9 if n == "Terminal 2" and a["g"].area > 3e4 else 15 if n == "Terminal 2" else 11 if s == "terminal" else 13.5 if s == "garage" else 15 if a["g"].area > 5000 else 8.5, s)
halls = shapely.union_all([a["g"] for a in B if a["g"].area > 1500 and math.hypot(pt(a)[0] + 640, pt(a)[1] + 2700) < 1100]); planes = []
for x, y in sorted(map(pt, of("airport_gate"))):
    best = max(((halls.distance(shapely.Point(x + 30 * math.sin(t), y + 30 * math.cos(t))) + .4 * halls.distance(shapely.Point(x + 48 * math.sin(t), y + 48 * math.cos(t))), t) for t in np.linspace(0, TAU, 36, endpoint=False)))[1]
    x, y = x + 25 * math.sin(best), y + 25 * math.cos(best); body_ = shapely.LineString([(x - 17 * math.sin(best), y - 17 * math.cos(best)), (x + 17 * math.sin(best), y + 17 * math.cos(best))])
    if halls.distance(body_) > 3 and all(math.hypot(x - a, y - b) > 37 for a, b, _ in planes) and rnd.random() < .85: planes.append((x, y, math.degrees(best) + 180))
planes += [(-289, -2122.5, 88), (-320, -2196, 12), (-436, -2519, 325)]; print("planes", len(planes))      # and three on their way to the runway
for k, c in enumerate((BLUE, RED, DARK_METAL)): many(f"jet-{k}", [(x, y, w, 1, .05) for x, y, w in planes[k::3]], jet(c), jet(c, False))

# ---- the airfield: lights beside the runway and before it, signs, a wind sock and the fence; and the stones along the river at Gravelly Point
m = Mesh(); R0, R1 = np.array((-236.8, -2084.1)), np.array((-65.2, -4265.6)); u_ = (R1 - R0) / np.hypot(*(R1 - R0)); v_ = np.array((-u_[1], u_[0]))
def lamp_box(x, y, h, w=.17, mat=LAMP): m.box(x - w, x + w, y - w, y + w, h - w, h + w, mat, bottom=True)
for k in range(23):
    for s_ in (-1, 1): x, y = R0 + u_ * k * 60 + v_ * s_ * 24.6; g = z(x, y); m.box(x - .05, x + .05, y - .05, y + .05, g - .3, g + .4, DARK_METAL); lamp_box(x, y, g + .5)
for k in range(15): x, y = R0 - u_ * 2.5 + v_ * (k - 7) * 3.1; lamp_box(x, y, z(x, y) + .3, .13)
for k in range(1, 8):                                  # masts that lead a pilot in, the ones in the river on piers
    c = R0 - u_ * 58 * k; g = z(*c); wet_ = g < .3; top = max(5.2, g + 1.4)
    if g > 4: continue
    for s_ in (-1, 0, 1): x, y = c + v_ * s_ * 2.6; m.box(x - .09, x + .09, y - .09, y + .09, min(g, -1), top, WHITE if s_ else RED)
    if wet_: sheet_ = [tuple(c + u_ * a + v_ * b) for a, b in ((-1.2, -4), (1.2, -4), (1.2, 4), (-1.2, 4))]; sheet_ = sheet_ if Polygon(sheet_).exterior.is_ccw else sheet_[::-1]; m.prism(sheet_, 1.6, 2.0, PALE, bottom=True)
    for h_ in (top - .1, top - 1.1): a, b = c - v_ * 3.4, c + v_ * 3.4; rail(m, a, b, h_ - .06, h_ + .06, .12, RED if h_ == top - .1 else WHITE)
    for s_ in range(5): x, y = c + v_ * (s_ - 2) * 1.5; lamp_box(x, y, top + .22, .2)
for x, y, w_ in ((-266, -2107, 3.6), (-268, -2138, 2.6), (-330, -2240, 2.6), (-352, -2268, 3.4), (-283, -2306, 2.6), (-395, -2290, 3.2), (-420, -2321, 2.6), (-520, -2296, 3.0), (-560, -2322, 2.6), (-610, -2298, 3.0), (-630, -2330, 2.4), (-430, -2468, 3.0), (-497, -2478, 2.4)):
    a = np.array((x, y)) - np.array((.35, .94)) * w_ / 2; b = np.array((x, y)) + np.array((.35, .94)) * w_ / 2; g = z(x, y); rail(m, a, b, g + .25, g + 1.15, .22, DARK); mid_ = (a + b) / 2; rail(m, a + (b - a) * .03, a + (b - a) * .60, g + .32, g + 1.08, .25, GOLD); rail(m, a + (b - a) * .64, a + (b - a) * .97, g + .32, g + 1.08, .25, RED)
x, y = -585, -2262; g = z(x, y); tube(m, (x, y, g - .2), (x, y, g + 6.2), .14, .09, WHITE)
for k in range(6): r0, r1 = .46 - .05 * k, .46 - .05 * (k + 1); a, b = np.array((x + .2 + .62 * k, y, g + 6.0 - .05 * k * k)), np.array((x + .2 + .62 * (k + 1), y, g + 6.0 - .05 * (k + 1) ** 2)); loft(m, [[tuple(a + r0 * np.array((0, math.cos(t), math.sin(t)))) for t in np.linspace(0, TAU, 9)], [tuple(b + r1 * np.array((0, math.cos(t), math.sin(t)))) for t in np.linspace(0, TAU, 9)]], (RED, WHITE)[k % 2])
for a in of("fence"):
    g_ = a["g"]
    if g_.geom_type != "LineString" or g_.distance(shapely.Point(-814.6, -2198)) > 260: continue
    for s_ in np.arange(0, g_.length, 3.):
        p, q = g_.interpolate(s_), g_.interpolate(min(g_.length, s_ + 3)); g, e = z(p.x, p.y), z(q.x, q.y); m.box(p.x - .035, p.x + .035, p.y - .035, p.y + .035, g - .2, g + 2.4, SILVER)
        for h_ in (2.38, 1.2, .1): f = [(p.x, p.y, g + h_ - .02), (q.x, q.y, e + h_ - .02), (q.x, q.y, e + h_ + .02), (p.x, p.y, g + h_ + .02)]; m.face(f, SILVER); m.face(f[::-1], SILVER)
world("airfield", m, n=12, reach=2); m = Mesh(); r_ = random.Random(9); BANK = max((a["g"] for a in load("water") if a["class"] == "river"), key=lambda g: g.area).intersection(shapely.Point(-172, -1640).buffer(260)).boundary; here = shapely.Point(-173, -1639)
for s_ in np.arange(0, BANK.length, .95):
    p = BANK.interpolate(s_)
    if p.distance(here) > 175: continue
    for _ in range(2): x, y = p.x + r_.gauss(0, 1.0), p.y + r_.gauss(0, 1.0); rock(m, x, y, min(max(z(x, y), .1), 1.3) * .75 + .05, r_.choice((.28, .4, .55, .75)) * r_.uniform(.8, 1.2), r_)
world("river-stones", m, n=12, reach=2)

# ---- lamps, benches and cars near where he stood
def spread(L, gap, cap):
    out = []
    for p in sorted(L, key=lambda p: near(*p[:2])):
        if len(out) < cap and all(math.hypot(p[0] - q[0], p[1] - q[1]) > gap for q in out): out.append(p)
    return out
paths_ = [a for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString"]; foot_ = [a for a in paths_ if a["class"] in ("footway", "path", "cycleway", "pedestrian")]; road = [a for a in paths_ if a["class"] in ("primary", "secondary", "tertiary", "trunk", "motorway")]; print("road classes", len(foot_), len(road))
flags = lambda a: [v for f in (a.get("road_flags") or []) for v in f["values"]]
def open_view(x, y):
    """Nothing tall stands in front of a picture."""
    for s in P["spots"]:
        d = math.hypot(x - s["x"], y - s["y"]); turn = abs((math.degrees(math.atan2(x - s["x"], y - s["y"])) - s["yaw"] + 540) % 360 - 180)
        if d < 60 and turn < max(s["hfov"] / 2 + 6, 24) or d < 260 and turn < s["hfov"] / 2 + 2: return False
    return True
def along(L, gap, off, reach_):
    for a in L:
        g = a["g"]
        if near(g.centroid.x, g.centroid.y) > reach_ or set(flags(a)) & {"is_bridge", "is_tunnel", "is_indoor"}: continue
        for s in np.arange(gap * .4, g.length, gap): p, q = g.interpolate(s), g.interpolate(min(s + 1, g.length)); w = math.atan2(q.x - p.x, q.y - p.y); yield p.x + off * math.cos(w), p.y - off * math.sin(w), math.degrees(w)
wet = shapely.union_all([Polygon(w["ring"]).buffer(1) for w in P["pools"] if len(w["ring"]) > 3 and Polygon(w["ring"]).is_valid]); dry = lambda p: not wet.contains(shapely.Point(p[:2])) and near(*p[:2]) > 3.5 and halls.distance(shapely.Point(p[:2])) > 1
lamps = spread([p for p in [(*pt(a), 0.) for a in of("street_lamp") if near(*pt(a)) < 900] + list(along(foot_, 34, 2.6, 420)) if dry(p) and open_view(*p[:2]) and math.hypot(p[0] - 66, p[1] - 1052) > 45 and not in_korea(*p[:2], 1) and VLINE.distance(shapely.Point(p[:2])) > 8], 24, 420); many("globe-lamp", [(x, y, w, 1, 0) for x, y, w in lamps], globe_lamp(False), few=110)
hw = spread([p for p in along(road, 46, 7.5, 700) if dry(p) and open_view(*p[:2]) and not -1300 < p[0] < 0 or p[1] < -200], 34, 160); many("road-lamp", [(x, y, w - 90, 1, 0) for x, y, w in hw], road_lamp(False), few=50)
seats = spread([(*pt(a), 0.) for a in of("bench") if near(*pt(a)) < 420], 3, 240)
def face_path(x, y): p = shapely.Point(x, y); g = min(foot_, key=lambda a: a["g"].distance(p))["g"]; q = g.interpolate(g.project(p)); return math.degrees(math.atan2(q.x - x, q.y - y))
many("bench", [(x, y, face_path(x, y), 1, 0) for x, y, _ in seats], bench(), few=60)
street = [(x, y, w, .06) for x, y, w in spread([p for p in along(road, 13, 1.9, 1300) if rnd.random() < .45 and dry(p)], 9, 420)]
rnd.shuffle(street); rnd.shuffle(cars); paints = ((WHITE, .3), (DARK, .3), (SILVER, .25), (RED, .15)); print("cars", len(street), len(cars))
i = j = 0
for k, (c, share) in enumerate(paints):
    n1, n2 = int(len(street) * share), int(len(cars) * share); mesh = finish(car(c, False), f"car-{k}", ground=0); best = finish(car(c), f"car-{k}-near", ground=0); s_, b_ = street[i:i + n1], cars[j:j + n2]; i += n1; j += n2; r1 = lambda v: [round(q, 2) for q in v]
    near_first = sorted(s_, key=lambda p: near(*p[:2])); few = len(near_first) // 4; OUT += [dict(file=best, lite=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in near_first[:few]]), dict(file=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in near_first[few:]], hd=True), dict(file=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in b_], level=True)]

# ---- what flies past between two photo spots: an airliner over Gravelly Point, and four fighters before the flyover photos
from fighter import fighter, skin
RED_JET = next(m for m in OUT if m["file"].endswith("/jet-1.bin")); BEAMS = [[0, 13.5, 1.7, 6.5, 1, 1.0], [-2.7, 4.1, 2.7, 6, 1, .9], [2.7, 4.1, 2.7, 6, 1, .9], [-17.2, -5.8, 4.4, 1.1, 6, .7], [17.2, -5.8, 4.4, 1.1, 7, .7], [-17.2, -6.6, 4.4, 3, 8, .8], [17.2, -6.6, 4.4, 3, 8, .8], [0, -18.6, 5.6, 1.0, 9, .6]]
air = dict(file=RED_JET["file"], lite=RED_JET["lite"], nose=3, lights=BEAMS); final = lambda leg, y, h, east=0: [leg, round(-236.8 - (y + 2084.1) * .07866 + east, 1), y, h, 0, 1]      # a place on the way in: always on the line of the runway, or beside it, so that no aircraft turns
ROLL = [final(2.6, -1500, 38), final(2.85, -1770, 23), final(3.0, -1960, 12), final(3.12, -2100, 5), final(3.3, -2270, 3.8)]      # one that lands on the runway he watched from the trail
skin(WORK + "/f35-skin.webp"); FLIGHTS = [   # see rich.flights in ../README.md for what the numbers mean
    dict(air, path=ROLL),
    dict(air, path=[final(leg, y, round(33 + (y + 1569) * .0524, 1), 90) for leg, y in ((3.5, -739), (3.72, -1219), (3.88, -1469), (3.97, -1569), (4.06, -1709))]),      # over his head, as in his photo
    dict(air, path=[final(leg, y, round(44 + (y + 1500) * .052, 1)) for leg, y in ((11.6, -1500), (11.74, -1690), (11.86, -1840), (12.0, -1990), (12.06, -2070))]),      # and away from him, down to the runway
    dict(file=finish(fighter(), "f35", n=24, reach=3), lite=finish(fighter(False), "f35-lite", n=16, reach=3), skin="f35-skin.webp", trails=dict(tip=[5.33, -2.6, .02], engine=-7.2), group=[[0, 0, 0], [-12, -15, -2], [-24, -30, -4], [-36, -45, -6]],
         path=[[13.5, 20, -330, 62, 0], [13.68, 48, -110, 30, -12], [13.8, 62, 0, 19, -36], [13.92, 160, 74, 40, -46], [14.06, 520, 150, 130, -25]])]
json.dump(FLIGHTS, open(WORK + "/flights.json", "w"))
json.dump(OUT, open(WORK + "/models.json", "w"), separators=(",", ":")); json.dump(dict(near=GONE, areas=AREAS), open(WORK + "/gone.json", "w"))
print(len(OUT), "models,", len(json.dumps(OUT)) // 1024, "KB of list")
