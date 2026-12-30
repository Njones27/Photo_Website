"""The flyovers of July 4th, 2026 over the Potomac: the river bank north of Gravelly Point, with the Washington of dc.py around it. The photos are made against the sky, so where he stood is known and which way he looked is a guess."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *
import models; BLUE, RED = models.BLUE, models.RED      # the paints of dc.py again, airshow.py has its own

S0 = P["spots"][0]; ids = [p.rsplit("-", 1)[1] for p in S0["photos"]]; ph = lambda *n: [p for p in S0["photos"] if p.rsplit("-", 1)[1] in n]
SHOW = [("climb", ph("ad0a8435", "ad0a8353"), (-299, -1180.2), 24, 15), ("hover", ph("ad0a8641"), (-302, -1166), 14, 15), ("bombers", ph("ad0a8744"), (-307.5, -1152), 20, 15), ("burner", ph("ad0a9029", "ad0a9159"), (-313, -1138), 12, 15)]
SHOW.append(("presidents", [p for p in S0["photos"] if all(p not in s[1] for s in SHOW)], (-318.5, -1124), 22, 13)); SPOTS[:] = [s[2] for s in SHOW]
near = lambda x, y: min(math.hypot(x - a, y - b) for a, b in SPOTS); P["spots"][:] = [dict(S0, id="america-250-" + n, photos=p, x=x, y=y, yaw=w, pitch=t, hfov=62) for n, p, (x, y), w, t in SHOW]

# the parts of Washington's script that also stand here
part = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dc.py")).read().split("\n# ---- "); take = lambda start: next(p for p in part if p.startswith(start)).split("\n", 1)[1]
in_korea = lambda *a: False; VLINE = shapely.Point(-1050, 1200); halls = shapely.Point(-640, -2700).buffer(500); fine_ = lincoln; lincoln = lambda fine=True: fine_(False)      # two kilometres away
for start in ("the great memorials", "the lodge beside", "bridges over", "lamps, benches"): exec(compile(take(start), "dc.py: " + start, "exec"))

# the bank: stones at the edge of the water
m = Mesh(); r_ = random.Random(9); BANK = max((a["g"] for a in load("water") if a["class"] == "river"), key=lambda g: g.area).intersection(shapely.Point(-300, -1140).buffer(260)).boundary; mid = shapely.Point(-305, -1150)
for s_ in np.arange(0, BANK.length, .95):
    p = BANK.interpolate(s_)
    if p.distance(mid) > 120: continue
    for _ in range(1 + 2 * (p.distance(mid) < 60)): x, y = p.x + r_.gauss(0, 1.0), p.y + r_.gauss(0, 1.0); rock(m, x, y, min(max(z(x, y), .1), 1.3) * .75 - .06, r_.choice((.16, .24, .34, .5, .9)) * r_.uniform(.7, 1.3), r_)
world("river-stones", m, n=12, reach=2)

DAY = {}      # colors of the light in his photos: clear blue, an orange evening, warm gray clouds, and mauve clouds with the sun behind them
GOLD_ = dict(sky=dict(low=[1.0, .60, .34], hazeKm=9, air=[1.75, .98, .55]), light=dict(sun=[2.6, 1.35, .7], sky=[.46, .34, .30]), dome=1)
GRAY = dict(sky=dict(low=[.66, .62, .57], hazeKm=9, air=[1.12, 1.03, .92]), light=dict(sun=[.8, .72, .62], sky=[.44, .43, .42]), dome=1); PINK = dict(sky=dict(low=[.80, .64, .60], hazeKm=8, air=[1.05, .92, .90]), light=dict(sun=[1.8, 1.2, .95], sky=[.38, .34, .40]), dome=2)
SP = [{**{k: v for k, v in s.items() if k != "sky"}, "z": round(z(s["x"], s["y"]) + 1.7, 2), "estimated": ["yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(mood=q) if q else {})} for k, (s, q) in enumerate(zip(P["spots"], (DAY, GOLD_, GRAY, PINK, DAY)))]
done(spots=SP, plants=dict(rich=dict(paints=PAINTS)))      # no aircraft: only his photos show them
