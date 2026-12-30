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

# what flies: fixed places on the map where several fly together, places from the camera for one alone
def over(k, *rows):
    """[leg, metres ahead of the spot k, to the right, up, bank], as places on the map."""
    (x, y), w = SHOW[k][2], math.radians(SHOW[k][3]); return [[g, round(x + a * math.sin(w) + r * math.cos(w), 1), round(y + a * math.cos(w) - r * math.sin(w), 1), round(4 + u, 1), b, 1] for g, a, r, u, b in rows]
AB = dict(flame=[8, .62, .10, 4], glow=1.6, fire=1, pipes=[0])
F = [f35(over(0, [-.6, 420, -330, 60, 0], [-.25, 210, -130, 62, -24], [0, 130, -22, 60, -46], [.14, 128, 34, 84, -40], [.4, 210, 160, 210, -30], [.62, 330, 300, 420, -20]), trails=dict(vapor=1.2)),
     f35(over(1, [.44, 330, -330, 46, 0], [.66, 120, -96, 36, -26], [.82, 78, -20, 30, -44], [1.0, 92, 26, 36, -44], [1.22, 230, 230, 80, -26])),
     *(fly(n, over(2, *([g, a + da, r + dr, u + du, b] for g, a, r, u, b in ([1.28, 1050, -760, 235, 0], [1.68, 560, -120, 178, 0], [2.0, 480, 0, 170, 0], [2.42, 520, 640, 170, 0]))), slow=1) for n, da, dr, du in (("b1", 60, 0, 34), ("b52", 0, -92, -6), ("b2", 0, 92, 4))),
     f35(over(3, [2.36, 360, -330, 50, 0], [2.62, 160, -100, 46, -30], [2.80, 104, -26, 46, -50], [3.0, 124, 40, 72, -46], [3.22, 240, 200, 210, -30]), trails=AB),
     fly("af1", over(4, [3.10, 700, -760, 105, 0], [3.44, 330, -190, 72, 0], [3.60, 262, -20, 68, 0], [3.74, 330, 190, 72, 0], [3.92, 640, 760, 100, 0]), slow=1),
     *(j | dict(path=over(4, [3.50, 800, -900, 120, 0], [3.80, 350, -130, 84, 0], [4.0, 320, -5, 80, 0], [4.24, 350, 260, 84, 0], [4.46, 640, 900, 120, 0])) for j in (fly("af1new", [], slow=1), f22() | dict(group=[[34, 8, 14], [-36, -10, -14], [-52, -32, -20], [54, -18, 10]], burn=0)))]
DAY = {}      # colors of the light in his photos: clear blue, an orange evening, warm gray clouds, and mauve clouds with the sun behind them
GOLD_ = dict(sky=dict(low=[1.0, .60, .34], hazeKm=9, air=[1.75, .98, .55]), light=dict(sun=[2.6, 1.35, .7], sky=[.46, .34, .30]), dome=1)
GRAY = dict(sky=dict(low=[.66, .62, .57], hazeKm=9, air=[1.12, 1.03, .92]), light=dict(sun=[.8, .72, .62], sky=[.44, .43, .42]), dome=1); PINK = dict(sky=dict(low=[.80, .64, .60], hazeKm=8, air=[1.05, .92, .90]), light=dict(sun=[1.8, 1.2, .95], sky=[.38, .34, .40]), dome=2)
SP = [{**{k: v for k, v in s.items() if k != "sky"}, "z": round(z(s["x"], s["y"]) + 1.7, 2), "estimated": ["yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(mood=q) if q else {})} for k, (s, q) in enumerate(zip(P["spots"], (DAY, GOLD_, GRAY, PINK, DAY)))]
done(flights=F, files=skins() + ["f22.webp"], spots=SP, plants=dict(rich=dict(paints=PAINTS), clear=[]))
