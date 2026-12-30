"""The Great Smoky Mountains on a gray November day: the Gatlinburg Bypass, the golden slope above Cherokee Orchard, the valley below Morton Overlook, and Newfound Gap.
Far from the square with drawn ground the roads are models: a ribbon of asphalt that follows the hill, with its lines and a low stone wall on the side of the valley."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import woods, shapely.ops

S = {s["id"]: s for s in P["spots"]}; ROADS = [(a, a["g"]) for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString"]; TAR, YELLOW, CHALK, WALL, LINER, TERRACE = (PAINT(k) for k in range(8, 14)); LEAF = PAINT(7); r = np.random.default_rng(8)
BIG = [(a, g) for a, g in ROADS if a["class"] in ("trunk", "primary", "secondary", "residential")]; near_box = shapely.box(P["near"]["x"], P["near"]["y"] - P["near"]["size_m"], P["near"]["x"] + P["near"]["size_m"], P["near"]["y"])
ground = lambda x, y: float(dem(np.array([x]), np.array([y]))[0])


def level(L, t):
    """How high the road is at t metres along it: the ground under it, smoothed the way a road is built."""
    def row(u): p, q = L.interpolate(max(0, u - 4)), L.interpolate(min(L.length, u + 4)); c = L.interpolate(u); d = np.array([q.x - p.x, q.y - p.y]); d /= max(1e-6, np.hypot(*d)); return c, np.array([d[1], -d[0]])
    return np.mean([max(ground(c.x + s[0] * o, c.y + s[1] * o) for o in (-3.2, 0, 3.2)) for c, s in (row(np.clip(t + e, 0, L.length)) for e in (-14, -7, 0, 7, 14))])


def ribbon(m, L, a, b, lift, mat, step=7., t0=0, t1=1e9):
    """A strip along a road, from a to b metres right of its middle line."""
    t1 = min(t1, L.length); rows = []
    for t in np.linspace(t0, t1, max(2, int((t1 - t0) / step))):
        p, q = L.interpolate(max(0, t - 4)), L.interpolate(min(L.length, t + 4)); c = L.interpolate(t); d = np.array([q.x - p.x, q.y - p.y]); d /= max(1e-6, np.hypot(*d)); s = np.array([d[1], -d[0]]); h = level(L, t) + lift
        rows.append([(c.x + s[0] * a, c.y + s[1] * a, h), (c.x + s[0] * b, c.y + s[1] * b, h)])
    loft(m, rows, mat, flip=True); return rows


def road(name, L, wall=0):
    m = Mesh(); ribbon(m, L, -4.0, 4.0, .30, TAR); ribbon(m, L, -4.7, -4.0, .27, WALL); ribbon(m, L, 4.0, 4.7, .27, WALL)
    for a, b, c in ((-.17, -.06, YELLOW), (.06, .17, YELLOW), (-3.45, -3.33, CHALK), (3.33, 3.45, CHALK)): ribbon(m, L, a, b, .37, c)
    if wall:
        A = ribbon(Mesh(), L, wall * 5.2, wall * 5.7, 0, WALL, 3.); 
        for (a, b), (c, d) in zip(A, A[1:]): m.prism([a[:2], c[:2], d[:2], b[:2]][::-1 if wall > 0 else 1], min(a[2], c[2]) - 1.2, (a[2] + c[2]) / 2 + .62 + r.uniform(-.05, .05), WALL)
    world(name, m, n=12)


# the roads around the two high stops
K = []
for i, (key, far) in enumerate((("smokies-valley", 1500), ("smokies-spruce", 700), ("smokies-golden-trees", 420), ("smokies-ridge-spot", 520))):
    c = shapely.Point(S[key]["x"], S[key]["y"]).buffer(far)
    for a, g in BIG:
        q = g.intersection(c).difference(shapely.union_all([k.buffer(6) for k in K]) if K else shapely.Point(0, 0).buffer(.01))
        for part in getattr(q, "geoms", [q]):
            if part.geom_type == "LineString" and part.length > 60: K.append(part); road(f"way-{len(K)}", part, wall=0)
OFF = shapely.union_all([k.buffer(7.5) for k in K] + [g.buffer(5.5) for a, g in BIG if g.intersects(near_box)]); shapely.prepare(OFF)

# he stood on the edge of the pull-off beside the Bypass, with the road on his left; the pin lies in the woods 60 m above it
by = min((g for a, g in BIG if a["class"] == "trunk"), key=lambda g: g.distance(shapely.Point(-4838, 5553))); p = by.interpolate(by.project(shapely.Point(-4838, 5553))); q = by.interpolate(by.project(p) + 12); way = math.atan2(q.x - p.x, q.y - p.y); way += math.pi if math.sin(way) < 0 else 0; ex, ey = p.x + math.cos(way) * 5.4, p.y - math.sin(way) * 5.4
stand = {"smokies-road-spot": dict(mood=dict(light=dict(sun=[.62, .54, .44], sky=[.27, .29, .32])), x=round(ex, 1), y=round(ey, 1), z=round(ground(ex, ey) + 1.9, 1), yaw=round(math.degrees(way) - 3), pitch=5., estimated=["x", "y", "yaw", "pitch", "hfov"]), "smokies-golden-trees": dict(yaw=42., pitch=8.), "smokies-spruce": dict(yaw=152.), "smokies-ridge-spot": dict(yaw=139., x=round(S["smokies-ridge-spot"]["x"] + 9.5, 1), y=round(S["smokies-ridge-spot"]["y"] - 11, 1), estimated=["x", "y", "yaw", "pitch", "hfov"])}
T = []; free = lambda x, y: not OFF.contains(shapely.Point(x, y)); pick = lambda **k: r.choice(list(k), p=np.array(list(k.values())) / sum(k.values()))
def plant(x, y, h, w, form, color, light): T.append((x, y, h, w, int(form), color, int(light)))

far_, shoulder = by.project(p), Mesh(); go = 1 if math.sin(math.atan2(q.x - p.x, q.y - p.y)) > 0 else -1; ribbon(shoulder, by, *((3.9, 12.5) if go > 0 else (-12.5, -3.9)), .31, TAR, 3., *((far_ - 45, far_ + 16) if go > 0 else (far_ - 16, far_ + 45))); world("pull-off", shoulder, n=12)
leaves = Mesh()      # fallen leaves on the asphalt
for _ in range(2200):
    a, o, w, l = far_ + go * r.uniform(-3, 34), go * (r.uniform(-4, 11.5) if r.random() < .8 else r.uniform(3.6, 5.5)), r.uniform(0, 6.28), r.uniform(.022, .045); c, d = by.interpolate(a), by.interpolate(a + 1); u = np.array([d.x - c.x, d.y - c.y]); u /= np.hypot(*u); x, y = c.x + u[1] * o, c.y - u[0] * o; h = level(by, a) + .40
    leaves.face([(x + math.cos(w + k * 1.571) * l * (1 if k % 2 else .6), y + math.sin(w + k * 1.571) * l * (1 if k % 2 else .6), h) for k in range(4)], LEAF)
world("leaves", leaves, n=4)
RV = S["smokies-ridge-spot"]; view = shapely.Polygon([(RV["x"], RV["y"])] + [(RV["x"] + math.sin(math.radians(139 + a)) * 130, RV["y"] + math.cos(math.radians(139 + a)) * 130) for a in range(-52, 53, 8)]).union(shapely.Point(RV["x"], RV["y"]).buffer(24)); shapely.prepare(view)
# the edge of the overlook at Newfound Gap, with its low wall; the spruces grow on the slope right below
EX, EY = 4605.4, -5651.6; EZ = ground(EX, EY) + 1.8; m = Mesh(); w_ = np.array([math.cos(math.radians(144)), -math.sin(math.radians(144))]); o_ = np.array([math.sin(math.radians(144)), math.cos(math.radians(144))])
for k in range(-14, 14):
    a, b = np.array([EX, EY]) + o_ * 1.5 + w_ * k * 1.5, np.array([EX, EY]) + o_ * 1.5 + w_ * (k + 1) * 1.5; rail(m, a, b, EZ - 5, EZ - 1.15 + r.uniform(-.04, .04), .5, WALL)
world("overlook", m, big=True, n=16); stand["smokies-spruce"] = dict(x=EX, y=EY, z=round(EZ, 1), yaw=152., pitch=-9., estimated=["x", "y", "yaw", "pitch", "hfov"])

# tall woods on both sides of the road, golden where the light falls in farther on
t0, back = by.project(p), 1 if math.sin(math.atan2(q.x - p.x, q.y - p.y)) > 0 else -1
for t in np.arange(-30, 330, 3.4):
    c, d = by.interpolate(t0 + back * t), by.interpolate(t0 + back * (t + 3)); u = np.array([d.x - c.x, d.y - c.y]); u /= max(1e-6, np.hypot(*u)); s = np.array([u[1], -u[0]])
    for side in (-1, 1):
        for row in range(5):
            o = side * (8.2 + row * 5.2 + r.uniform(-1.4, 1.8) + (7 if side > 0 and t < 20 else 0)); x, y = c.x + s[0] * o + r.normal(0, .8), c.y + s[1] * o + r.normal(0, .8)
            if not free(x, y) or math.hypot(x - ex, y - ey) < 9 or view.contains(shapely.Point(x, y)): continue
            dark = t < 46; h = r.uniform(20, 31) if row else r.uniform(16, 26); plant(x, y, h, h * r.uniform(.5, .72), pick(**{"0": .5, "1": .24, "7": .14, "2": .12}), pick(brown=1.5, rust=6, pine=3, amber=4, olive=1.5, red=.5) if dark else pick(gold=9, amber=5, olive=2, rust=1, red=1.6), r.integers(5, 14) if dark else r.integers(22, 32))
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
for a, d, up in ((151.5, 17, -2.6), (162, 20, -5.2), (166, 22, -4.4), (170.5, 21, -6), (137.5, 24, -15.5), (143, 27, -19), (157, 25, -13), (174, 20, -5), (133, 26, -17), (128, 24, -13), (179, 22, -4), (147, 30, -21), (185, 24, -6), (122, 25, -11)):
    x, y = EX + math.sin(math.radians(a)) * d, EY + math.cos(math.radians(a)) * d; b = ground(x, y); h = max(5., EZ + math.tan(math.radians(up)) * d - b); plant(x, y, h, h * .52, 2, "night", 0)
# a closed row of trees where the drawn ground ends, a kilometre and a half out, so no gap shows against the hills behind it
for x in np.arange(EX - 300, P["size_m"] / 2 - 40, 4.5):
    for y in (9 - P["size_m"] / 2, 17 - P["size_m"] / 2, 26 - P["size_m"] / 2):
        h = r.uniform(26, 34); plant(x + r.normal(0, 1), y + r.normal(0, 1), h, h * r.uniform(.7, .95), pick(**{"0": .5, "1": .3, "2": .2}), pick(brown=6, rust=2, amber=1, pine=2), r.integers(12, 26))
clear = [view.exterior.coords] + [k.buffer(7).exterior.coords for k in K] + [shapely.Polygon([(EX, EY)] + [(EX + math.sin(math.radians(152 + a)) * 75, EY + math.cos(math.radians(152 + a)) * 75) for a in range(-48, 49, 8)]).exterior.coords, shapely.Point(ex, ey).buffer(7).exterior.coords, shapely.Point(S["smokies-ridge-spot"]["x"], S["smokies-ridge-spot"]["y"]).buffer(16).exterior.coords, shapely.Point(gx, gy).buffer(120).exterior.coords]
from PIL import Image
f = WORK + "/kind.png"; M = np.asarray(Image.open(f)).copy(); M[M == 1] = 2; u = P["near"]["size_m"] / len(M); town = shapely.union_all([shapely.Polygon(p).buffer(22) for _, p in blocks() if len(p) > 2]); X, Y = np.meshgrid(P["near"]["x"] + (np.arange(len(M)) + .5) * u, P["near"]["y"] - (np.arange(len(M)) + .5) * u); M[np.isin(M, (4, 5, 6)) & ~shapely.contains_xy(town, X, Y)] = 2; Image.fromarray(M).save(f, optimize=True)      # no lawns in these woods
[q.update({k: v for k, v in stand.get(q['id'], {}).items() if k in 'xyz'}) for q in P['spots']]      # the woods are planted for where the page stands now
woods.LOOK.update({k: v["yaw"] for k, v in stand.items()}); woods.grow(clear=clear, extra=T); woods.reach_out(clear=clear, reach=8200, dark=135); woods.save(); done(keep=[], stand=stand)
