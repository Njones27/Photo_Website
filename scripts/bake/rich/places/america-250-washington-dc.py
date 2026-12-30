"""The flyovers of July 4th, 2026 over the Potomac: the river bank north of Gravelly Point, with the Washington of dc.py around it. The photos are made against the sky, so where he stood is known and which way he looked is a guess."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *
import models; BLUE, RED = models.BLUE, models.RED      # the paints of dc.py again, airshow.py has its own

S0 = P["spots"][0]; ids = [p.rsplit("-", 1)[1] for p in S0["photos"]]; ph = lambda *n: [p for p in S0["photos"] if p.rsplit("-", 1)[1] in n]
SHOW = [("climb", ph("ad0a8435", "ad0a8353"), (-299, -1180.2), 22, 6), ("hover", ph("ad0a8641"), (-302, -1166), 13, 6), ("bombers", ph("ad0a8744"), (-307.5, -1152), 33, 7), ("burner", ph("ad0a9029", "ad0a9159"), (-313, -1138), 10, 6)]
SHOW.append(("presidents", [p for p in S0["photos"] if all(p not in s[1] for s in SHOW)], (-318.5, -1124), 21, 6)); SPOTS[:] = [s[2] for s in SHOW]
near = lambda x, y: min(math.hypot(x - a, y - b) for a, b in SPOTS); P["spots"][:] = [dict(S0, id="america-250-" + n, photos=p, x=x, y=y, yaw=w, pitch=t, hfov=48) for n, p, (x, y), w, t in SHOW]

# the parts of Washington's script that also stand here
part = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dc.py")).read().split("\n# ---- "); take = lambda start: next(p for p in part if p.startswith(start)).split("\n", 1)[1]
in_korea = lambda *a: False; VLINE = shapely.Point(-1050, 1200); halls = shapely.Point(-640, -2700).buffer(500); fine_ = lincoln; lincoln = lambda fine=True: fine_(False)      # two kilometres away
for start in ("the great memorials", "the lodge beside", "bridges over", "lamps, benches"): exec(compile(take(start), "dc.py: " + start, "exec"))

# the bank: rounded boulders of broken stone, sunk into the edge of the water
def boulder(seed, rings):
    """A worn stone about a metre long: a ball cut by a few planes, with rough faces."""
    r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=rings, radius=1); V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    for n in r.normal(size=(11, 3)): n = n / np.linalg.norm(n); over = V @ n - r.uniform(.52, .80); V = V - np.outer(np.where(over > 0, over * .93, 0), n)
    for f, a in ((2.1, .055), (4.7, .028), (9.5, .012)): w = r.normal(size=(5, 3)) * f; V = V * (1 + a * np.sin(V @ w.T + r.uniform(0, 6, 5)).mean(1) * 1.8)[:, None]
    V = V * (.62, .48, .40); T_ = np.array(F); n_ = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T_[:, k], n_) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); m = Mesh(); m.add([tuple(v) for v in V], [tuple(v) for v in N], [tuple(f) for f in F], ROCK_); return m
import bmesh; ROCK_ = PAINT(len(PAINTS)); PAINTS = PAINTS + [[.205, .195, .178, .05]]
r_ = random.Random(9); BANK = max((a["g"] for a in load("water") if a["class"] == "river"), key=lambda g: g.area).intersection(shapely.Point(-300, -1140).buffer(260)).boundary; mid = shapely.Point(-305, -1150); L_ = []
for s_ in np.arange(0, BANK.length, .42):
    p = BANK.interpolate(s_); d = p.distance(mid)
    if d > 110 or r_.random() < (d - 50) / 90: continue
    for _ in range(2): x, y = p.x + r_.gauss(0, .85), p.y + r_.gauss(0, .85); size = r_.choice((.3, .4, .5, .65, .8, 1.1, 1.4)) * r_.uniform(.8, 1.2); L_.append((x, y, r_.uniform(0, 360), size, max(min(z(x, y), 1.4), .05) + size * r_.uniform(-.08, .10)))
print("stones", len(L_)); [OUT.append(dict(file=finish(boulder(k, 4), f"boulder-{k}", reach=1, n=24), lite=finish(boulder(k, 3), f"boulder-{k}-lite", reach=1, n=24), at=[[round(float(v), 2) for v in q] for q in L_[k::5]], level=True)) for k in range(5)]

DAY = {}      # colors of the light in his photos: clear blue, an orange evening, warm gray clouds, and mauve clouds with the sun behind them
GOLD_ = dict(sky=dict(low=[.96, .66, .44], hazeKm=9, air=[1.62, 1.06, .70]), light=dict(sun=[2.6, 1.35, .7], sky=[.46, .34, .30]), dome=1)
GRAY = dict(sky=dict(low=[.66, .62, .57], hazeKm=9, air=[1.12, 1.03, .92]), light=dict(sun=[.8, .72, .62], sky=[.44, .43, .42]), dome=1); PINK = dict(sky=dict(low=[.80, .64, .60], hazeKm=8, air=[1.06, .90, .80]), light=dict(sun=[1.8, 1.2, .95], sky=[.38, .34, .40]), dome=2)
SP = [{**{k: v for k, v in s.items() if k != "sky"}, "z": round(z(s["x"], s["y"]) + 1.7, 2), "estimated": ["yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(mood=q) if q else {})} for k, (s, q) in enumerate(zip(P["spots"], (DAY, GOLD_, GRAY, PINK, DAY)))]
done(spots=SP, plants=dict(rich=dict(paints=PAINTS)))      # no aircraft: only his photos show them
