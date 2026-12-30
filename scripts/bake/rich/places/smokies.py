"""The Great Smoky Mountains on a gray November day: the Gatlinburg Bypass, the golden slope above Cherokee Orchard, the valley below Morton Overlook, and Newfound Gap.
Far from the square with drawn ground the roads are models: a ribbon of asphalt that follows the hill, with its lines and a low stone wall on the side of the valley."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import trees3d, woods, shapely.ops

S = {s["id"]: s for s in P["spots"]}; ROADS = [(a, a["g"]) for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString"]; TAR, YELLOW, CHALK, WALL, LINER, TERRACE = (PAINT(k) for k in range(8, 14)); LEAF = PAINT(7); BARK, RUST, OLIVE, AMBER, GOLD_, RED_, NEEDLE = (PAINT(k) for k in range(7)); LITTER, DRY = LINER, TERRACE; r = np.random.default_rng(8)
BIG = [(a, g) for a, g in ROADS if a["class"] in ("trunk", "primary", "secondary", "residential")]; near_box = shapely.box(P["near"]["x"], P["near"]["y"] - P["near"]["size_m"], P["near"]["x"] + P["near"]["size_m"], P["near"]["y"])
ground = lambda x, y: float(dem(np.array([x]), np.array([y]))[0])


def level(L, t):
    """How high the road is at t metres along it: the ground under it, smoothed the way a road is built."""
    def row(u): p, q = L.interpolate(max(0, u - 4)), L.interpolate(min(L.length, u + 4)); c = L.interpolate(u); d = np.array([q.x - p.x, q.y - p.y]); d /= max(1e-6, np.hypot(*d)); return c, np.array([d[1], -d[0]])
    H = [max(ground(c.x + s[0] * o, c.y + s[1] * o) for o in (-3.8, 0, 3.8)) for c, s in (row(np.clip(t + e, 0, L.length)) for e in range(-18, 19, 4))]; return np.mean([max(H[k:k + 3]) for k in range(len(H) - 2)])


def ribbon(m, L, a, b, lift, mat, step=7., t0=0, t1=1e9):
    """A strip along a road, from a to b metres right of its middle line."""
    t1 = min(t1, L.length); rows = []
    for t in np.linspace(t0, t1, max(2, int((t1 - t0) / step))):
        p, q = L.interpolate(max(0, t - 4)), L.interpolate(min(L.length, t + 4)); c = L.interpolate(t); d = np.array([q.x - p.x, q.y - p.y]); d /= max(1e-6, np.hypot(*d)); s = np.array([d[1], -d[0]]); h = level(L, t) + lift
        rows.append([(c.x + s[0] * a, c.y + s[1] * a, h), (c.x + s[0] * b, c.y + s[1] * b, h)])
    loft(m, rows, mat, flip=True); return rows


def road(name, L, wall=0):
    m = Mesh(); ribbon(m, L, -4.0, 4.0, .30, TAR); ribbon(m, L, -5.4, -4.0, .24, LITTER); ribbon(m, L, 4.0, 5.4, .24, LITTER)
    for a, b, c in ((-.17, -.06, YELLOW), (.06, .17, YELLOW), (-3.45, -3.33, CHALK), (3.33, 3.45, CHALK)): ribbon(m, L, a, b, .37, c)
    if wall:
        A = ribbon(Mesh(), L, wall * 5.2, wall * 5.7, 0, WALL, 3.); 
        for (a, b), (c, d) in zip(A, A[1:]): m.prism([a[:2], c[:2], d[:2], b[:2]][::-1 if wall > 0 else 1], min(a[2], c[2]) - 1.2, (a[2] + c[2]) / 2 + .62 + r.uniform(-.05, .05), WALL)
    world(name, m, n=12)


# The road photo shows a pull-off on the outside of a bend to the left. The pin lies in the woods 60 m above the Bypass, which is straight there (63 to 69 degrees for 250 m). The nearest bend to the left with a pull-off side that is not a bank begins here, 150 m from the pin.
by = min((g for a, g in BIG if a["class"] == "trunk"), key=lambda g: g.distance(shapely.Point(-4838, 5553))); t0 = by.project(shapely.Point(-4838, 5553)); go = 1 if by.interpolate(t0 + 10).x > by.interpolate(t0).x else -1; t0 += go * 128
HERE_ = shapely.ops.substring(by, *sorted((t0 - go * 58, t0 + go * 124))).buffer(9)      # drawn by itself, further down

# the roads around the two high stops
K = []
for i, (key, far) in enumerate((("smokies-valley", 1500), ("smokies-spruce", 700), ("smokies-golden-trees", 420), ("smokies-ridge-spot", 520))):
    c = shapely.Point(S[key]["x"], S[key]["y"]).buffer(far)
    for a, g in BIG:
        q = g.intersection(c).difference(HERE_).difference(shapely.union_all([k.buffer(6) for k in K]) if K else shapely.Point(0, 0).buffer(.01))
        for part in getattr(q, "geoms", [q]):
            if part.geom_type == "LineString" and part.length > 60: K.append(part); road(f"way-{len(K)}", part, wall=0)
OFF = shapely.union_all([k.buffer(7.5) for k in K] + [g.buffer(5.5) for a, g in BIG if g.intersects(near_box)]); shapely.prepare(OFF)

smooth = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (v - a) / (b - a))))


from scipy.ndimage import gaussian_filter1d
U_ = np.arange(-110, 311, 1.); LINE = gaussian_filter1d(np.array([by.interpolate(t0 + go * u).coords[0][:2] for u in U_]), 7, axis=0, mode="nearest"); WAY_ = np.gradient(LINE, axis=0); WAY_ /= np.hypot(*WAY_.T)[:, None]      # the map gives the bend as a few straight pieces
LEVEL = gaussian_filter1d([level(by, t0 + go * u) for u in U_[::4]], 2.2, mode="nearest")


def beside(t, o, h=0.):
    """A point t metres up the road from where he stood and o metres to its right, h above the asphalt."""
    x, y, a, b = (np.interp(t, U_, v) for v in (*LINE.T, *WAY_.T))
    return x + b * o, y - a * o, np.interp(t, U_[::4], LEVEL) + .34 + h, math.degrees(math.atan2(a, b))


edge = lambda t: 3.95 + 7.2 * smooth(-34, -20, t) * (1 - smooth(6, 27, t))      # where the asphalt of the pull-off ends
ex, ey, ez, _ = beside(0, 7.0); fx, fy, *_ = beside(62, 0); way = math.degrees(math.atan2(fx - ex, fy - ey))
stand = {"smokies-road-spot": dict(mood=dict(light=dict(sun=[.80, .68, .52], sky=[.25, .27, .30])), x=round(ex, 1), y=round(ey, 1), z=round(ez + 1.6, 1), yaw=round(way), pitch=6., estimated=["x", "y", "yaw", "pitch", "hfov"]), "smokies-golden-trees": dict(yaw=42., pitch=8.), "smokies-spruce": dict(yaw=152.), "smokies-ridge-spot": dict(yaw=139., x=round(S["smokies-ridge-spot"]["x"] + 9.5, 1), y=round(S["smokies-ridge-spot"]["y"] - 11, 1), estimated=["x", "y", "yaw", "pitch", "hfov"])}
T = []; free = lambda x, y: not OFF.contains(shapely.Point(x, y)); pick = lambda **k: r.choice(list(k), p=np.array(list(k.values())) / sum(k.values()))
def plant(x, y, h, w, form, color, light): T.append((x, y, h, w, int(form), color, int(light)))

ts = np.arange(-36, 96, 2.); m = Mesh(); loft(m, [[beside(t, 3.7, .045)[:3], beside(t, max(3.75, edge(t)), .04)[:3]] for t in ts if -36 < t < 28], TAR); world("pull-off", m, n=12)
m = Mesh(); tr = np.arange(-60, 128, 2.); loft(m, [[beside(t, -4.05, .05)[:3], beside(t, 0, .07)[:3], beside(t, 3.95, .05)[:3]] for t in tr], TAR)      # the road here once more, in short pieces, over the one drawn above
for a, b, c in ((-.18, -.06, YELLOW), (.06, .18, YELLOW), (-3.46, -3.33, CHALK), (3.33, 3.46, CHALK)): loft(m, [[beside(t, a, .10)[:3], beside(t, b, .10)[:3]] for t in tr], c)
loft(m, [[beside(t, -8., 1.05)[:3], beside(t, -5.4, .50)[:3], beside(t, -4., .03)[:3]] for t in tr], LITTER); world("road-here", m, n=12)
bank = lambda t, d: .02 + .30 * smooth(0, 1.6, d) + .28 * math.sin(t * .21 + d) * smooth(.8, 3, d) - .9 * smooth(5, 11, d)      # a low bank of leaves behind it, before the hill falls away
m = Mesh(); D_ = (0, .5, 1.2, 2.2, 3.6, 5.2, 7.5, 11); loft(m, [[beside(t, edge(t) + d, bank(t, d))[:3] for d in D_] for t in ts], LITTER); world("bank", m, longest=0, n=12)
m = Mesh(); t = -16.                                                          # a low guard of dark logs on stones, as along the older roads of the park
while t < 92:
    a, b = np.array(beside(t, edge(t) + .75, .46)[:3]), np.array(beside(t + 3.5, edge(t + 3.5) + .75, .46)[:3]); trees3d.limb(m, a, b, .15, .13, BARK, 7); w_ = math.radians(beside(t, 0)[3]); u, v = np.array([math.sin(w_), math.cos(w_)]) * .24, np.array([math.cos(w_), -math.sin(w_)]) * .22; m.prism([tuple(a[:2] + q) for q in (-u - v, -u + v, u + v, u - v)], a[2] - .8, a[2] - .12, WALL); t += 3.5
world("guard", m, n=16)

for name, n, few in (("leaves", 420, True), ("leaves-more", 1100, False)):      # fallen leaves, most of them along the edges
    m = Mesh()
    for _ in range(n):
        t = -4 + 44 * r.random() ** 1.5; v = r.random(); near__ = r.random() < .3; t = r.uniform(1, 16) if near__ else t; o = r.uniform(3.5, max(3.6, edge(t))) if near__ else edge(t) - abs(r.normal(0, .8)) if v < .42 else edge(t) + r.uniform(0, 2.5) if v < .66 else r.uniform(3.4, max(3.6, edge(t))) if v < .92 else r.uniform(-4, 3.5); x, y, h, _ = beside(t, o, bank(t, o - edge(t)) + .02 if o > edge(t) else .06)
        trees3d.maple_leaf(m, r, x, y, h, r.uniform(0, 6.28), r.choice([.035, .05, .065, .085], p=[.3, .35, .25, .1]), r.choice([LEAF, DRY, RUST, AMBER, GOLD_], p=[.28, .32, .2, .15, .05]))
    world(name, m, big=not few, n=4)

m = Mesh()                                                                    # and the ones that cover the ground beside the asphalt
for _ in range(2600):
    t = -6 + 66 * r.random() ** 1.3; side = r.random() < .62; d = abs(r.normal(0, 2.6)); x, y, h, _ = beside(t, edge(t) + d, bank(t, d) + .03) if side else beside(t, -4.1 - min(d, 3.8), float(np.interp(min(d, 3.8) + 4.1, (4, 5.6, 8), (.03, .54, 1.05))) + .03); w_ = r.uniform(0, 6.28); l = r.uniform(.09, .17); u, v = np.array([math.cos(w_), math.sin(w_), r.uniform(-.2, .3)]) * l, np.array([-math.sin(w_), math.cos(w_), r.uniform(-.2, .3)]) * l * .45; c = np.array([x, y, h])
    m.add([tuple(c - u), tuple(c + v), tuple(c + u), tuple(c - v)], [(0, 0, 1.)] * 4, [(0, 1, 2), (0, 2, 3)], r.choice([LEAF, DRY, RUST, AMBER, GOLD_], p=[.30, .26, .20, .17, .07]))
world("leaf-floor", m, n=4)

# the trees beside him, leaf by leaf: dark ones around the pull-off, and the light where the road goes on
KINDS = dict(rust=(((RUST, 5), (DRY, 2.5), (AMBER, 2)), dict(low=.40)), olive=(((OLIVE, 6), (RUST, 1.4), (AMBER, .6)), dict(low=.36)), gold=(((GOLD_, 7), (AMBER, 3)), dict(low=.24)), red=(((RED_, 7), (RUST, 1)), dict(H=8., low=.22, wide=2.6, lean=.8, trunk=.08, twigs=130, per=11, size=.13)))
WOOD = {k: trees3d.broad(Mesh(), i + 3, BARK, c, **{**dict(twigs=330, per=19, size=.15, lean=2.9, wide=5.6), **o}) for i, (k, (c, o)) in enumerate(KINDS.items())}; AT = {k: [] for k in WOOD}; taken = []
def tree(k, t, o, s):
    x, y, _, w = beside(t, o)
    if any(math.hypot(x - a, y - b) < 2.4 for a, b in taken) or math.hypot(x - ex, y - ey) < 8.5: return
    taken.append((x, y)); AT[k].append((x, y, w + (90 if o < 0 else -90) + r.uniform(-28, 28), s, -.2))
for t in np.arange(-9, 100, 3.9):
    for side in (-1, 1):
        for row, d in enumerate((2.6, 7.4, 12.)):
            if row == 2 and t > 60: continue
            q = t + r.uniform(-1.5, 1.5) + row * 1.7; o = side * ((edge(q) if side > 0 else 4.2) + d + r.uniform(-.7, 1.1)); far_ = q > 36 + r.uniform(-8, 8); tree(pick(gold=9, rust=1.4) if far_ else pick(rust=5, olive=4, gold=1.6 if q > 34 else .001), q, o, r.uniform(.82, 1.12) * (1.22 if row == 0 and 8 < q < 60 else 1))
for t, o in ((13, -7.4), (24, -6.6), (33, -7.2), (41, 7.), (52, 7.2), (56, -7), (30, 8.8), (70, -7.5), (78, 8), (85, -7), (93, 7), (98, -7)): AT["red"].append((*beside(t, o)[:2], r.uniform(0, 360), r.uniform(.7, 1.1) * (1.5 if t > 60 else 1), -.1))
for k, a in AT.items():      # phones get every tree, those farther than 34 m with fewer and larger leaves
    a.sort(key=lambda q: math.hypot(q[0] - ex, q[1] - ey)); n = 0 if k == "gold" else len(a) if k == "olive" else sum(math.hypot(q[0] - ex, q[1] - ey) < 34 for q in a); print(k, n, len(a)); c, o = KINDS[k]
    if k == "red": many("tree-red", a, WOOD[k], n=10); continue
    if n: many("tree-" + k, a[:n], WOOD[k], n=10)
    if a[n:]: many("tree-far-" + k, a[n:], WOOD[k], trees3d.broad(Mesh(), 9, BARK, c, **{**dict(size=.36, wide=5.6, lean=2.9), **o, "twigs": 200, "per": 8}), n=10)
RV = S["smokies-ridge-spot"]; view = shapely.Polygon([(RV["x"], RV["y"])] + [(RV["x"] + math.sin(math.radians(139 + a)) * 130, RV["y"] + math.cos(math.radians(139 + a)) * 130) for a in range(-52, 53, 8)]).union(shapely.Point(RV["x"], RV["y"]).buffer(24)); shapely.prepare(view)
# the edge of the overlook at Newfound Gap, with its low wall; the spruces grow on the slope right below
EX, EY = 4605.4, -5651.6; EZ = ground(EX, EY) + 1.8; m = Mesh(); w_ = np.array([math.cos(math.radians(144)), -math.sin(math.radians(144))]); o_ = np.array([math.sin(math.radians(144)), math.cos(math.radians(144))])
for k in range(-14, 14):
    a, b = np.array([EX, EY]) + o_ * 1.5 + w_ * k * 1.5, np.array([EX, EY]) + o_ * 1.5 + w_ * (k + 1) * 1.5; rail(m, a, b, EZ - 5, EZ - 1.15 + r.uniform(-.04, .04), .5, WALL)
world("overlook", m, big=True, n=16); stand["smokies-spruce"] = dict(x=EX, y=EY, z=round(EZ, 1), yaw=152., pitch=-9., estimated=["x", "y", "yaw", "pitch", "hfov"])

# the woods behind them, and along the road farther on
for t in np.arange(-34, 260, 3.4):
    for side in (-1, 1):
        for row in range(5):
            o = side * ((19.5 if t < 104 else 8.5) + row * 5. + r.uniform(-1.4, 1.8)); x, y, *_ = beside(t, o)
            if not free(x, y) or view.contains(shapely.Point(x, y)): continue
            dark = t < 34; h = r.uniform(19, 27); plant(x, y, h, h * r.uniform(.5, .72), pick(**{"0": .5, "1": .24, "7": .14, **({"2": .12} if t < 34 else {})}), pick(brown=1.5, rust=6, pine=3, amber=4, olive=1.5) if dark else pick(gold=9, amber=5, rust=1, red=1.6), r.integers(5, 14) if dark else r.integers(22, 32))
# the golden slope
g = S["smokies-golden-trees"]; gx, gy = g["x"], g["y"]
for a in np.arange(-3, 90, 1.0):
    for d in np.arange(46, 420, 5.6):
        if r.random() > d / 330 * .9 + .05: continue
        w = math.radians(a + r.uniform(-.6, .6)); d_ = d + r.uniform(-2.5, 2.5); x, y = gx + math.sin(w) * d_, gy + math.cos(w) * d_
        if free(x, y): h = r.uniform(11, 20); plant(x, y, h, h * r.uniform(.55, .8), pick(**{"0": .5, "1": .36, "7": .08, "2": .06}), pick(gold=8, amber=8, olive=4, rust=1.5, brown=1.5, red=.4), r.integers(18, 32))
for _ in range(900):
    a, d = math.radians(r.uniform(-12, 98)), r.uniform(9, 80); x, y = gx + math.sin(a) * d, gy + math.cos(a) * d
    if free(x, y): h = r.uniform(1.4, 3.4) if d < 30 else r.uniform(3, 9); plant(x, y, h, h * r.uniform(.9, 1.4), 6 if h < 4 else r.choice([0, 1]), pick(gold=6, amber=4, olive=5, rust=2, brown=2), r.integers(16, 30))
# the dark spruces that stand up into the picture at Newfound Gap, and the ones below them
near_ = []
for a, d, up in ((151.5, 17, -2.6), (162, 20, -5.2), (166, 22, -4.4), (170.5, 21, -6), (137.5, 24, -15.5), (143, 27, -19), (157, 25, -13), (174, 20, -5), (133, 26, -17), (128, 24, -13), (179, 22, -4), (147, 30, -21), (185, 24, -6), (122, 25, -11)):
    x, y = EX + math.sin(math.radians(a)) * d, EY + math.cos(math.radians(a)) * d; b = ground(x, y); h = max(5., EZ + math.tan(math.radians(up)) * d - b); near_.append((x, y, r.uniform(0, 360), h / 16, 0)) if d < 23 else plant(x, y, h, h * .52, 2, "night", 0)
# a closed row of trees where the drawn ground ends, a kilometre and a half out, so no gap shows against the hills behind it
for x in np.arange(EX - 300, P["size_m"] / 2 - 40, 4.5):
    for y in (9 - P["size_m"] / 2, 17 - P["size_m"] / 2, 26 - P["size_m"] / 2):
        h = r.uniform(26, 34); plant(x + r.normal(0, 1), y + r.normal(0, 1), h, h * r.uniform(.7, .95), pick(**{"0": .5, "1": .3, "2": .2}), pick(brown=6, rust=2, amber=1, pine=2), r.integers(12, 26))
many("spruce", near_, trees3d.spruce(Mesh(), 5, BARK, NEEDLE), n=10)
clear = [view.exterior.coords] + [k.buffer(7).exterior.coords for k in K] + [shapely.Polygon([(EX, EY)] + [(EX + math.sin(math.radians(152 + a)) * 75, EY + math.cos(math.radians(152 + a)) * 75) for a in range(-48, 49, 8)]).exterior.coords, shapely.Polygon([beside(t, -18)[:2] for t in range(-30, 104, 4)] + [beside(t, 18)[:2] for t in range(102, -31, -4)]).buffer(0).exterior.coords, shapely.Point(S["smokies-ridge-spot"]["x"], S["smokies-ridge-spot"]["y"]).buffer(16).exterior.coords, shapely.Point(gx, gy).buffer(120).exterior.coords]
from PIL import Image
f = WORK + "/kind.png"; M = np.asarray(Image.open(f)).copy(); M[M == 1] = 2; u = P["near"]["size_m"] / len(M); town = shapely.union_all([shapely.Polygon(p).buffer(22) for _, p in blocks() if len(p) > 2]); X, Y = np.meshgrid(P["near"]["x"] + (np.arange(len(M)) + .5) * u, P["near"]["y"] - (np.arange(len(M)) + .5) * u); M[np.isin(M, (4, 5, 6)) & ~shapely.contains_xy(town, X, Y)] = 2; Image.fromarray(M).save(f, optimize=True)      # no lawns in these woods
[q.update({k: v for k, v in stand.get(q['id'], {}).items() if k in 'xyz'}) for q in P['spots']]      # the woods are planted for where the page stands now
woods.LOOK.update({k: v["yaw"] for k, v in stand.items()}); woods.grow(clear=clear, extra=T); woods.reach_out(clear=clear, reach=8200, dark=135); woods.save(); done(keep=[], stand=stand)
