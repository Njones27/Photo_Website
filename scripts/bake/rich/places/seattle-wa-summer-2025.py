"""Seattle in the summer of 2025, from the Needle, over Westlake Avenue and at the Spheres: PLACE=seattle-wa-summer-2025 python3 places/seattle-wa-summer-2025.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.seattle_city import *

R = random.Random(4); MID = shapely.Point(300, 290); big = ("primary", "secondary", "tertiary")
roads = [a for a in load("segment") if a["subtype"] == "road" and a["class"] in big and a["g"].geom_type == "LineString" and a["g"].distance(MID) < 420]; tram = [a["g"] for a in load("segment") if a["subtype"] == "rail" and a["class"] == "tram" and a["g"].geom_type == "LineString" and a["g"].distance(MID) < 420]
westlake = [a["g"] for a in roads if name(a) == "Westlake Avenue"]
WIDE = lambda a: 15 if a["class"] == "primary" or name(a) == "Westlake Avenue" else 12


def way(g, s, e=0.):
    """A point s along a line and e to its right, and which way the line runs there."""
    p, q = g.interpolate(max(0, s - .6)), g.interpolate(min(g.length, s + .6)); w = math.atan2(q.x - p.x, q.y - p.y); p = g.interpolate(s); return p.x + e * math.cos(w), p.y - e * math.sin(w), w


def stripe(m, x, y, w, long, wide, mat, up=.045):
    c, s = math.cos(w), math.sin(w); P = [(x + a * wide / 2 * c + b * long / 2 * s, y - a * wide / 2 * s + b * long / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m.face([(*p, z(*p) + up) for p in P], mat)


def paving():
    """What is set into the streets and painted on them: rails, crossings, lanes, and the yellow hatched island."""
    m = Mesh(); near_ = lambda x, y: math.hypot(x - 300, y - 290) < 330
    for g in tram:
        for s in np.arange(1.5, g.length, 3):
            x, y, w = way(g, s)
            if not near_(x, y): continue
            stripe(m, x, y, w, 3.05, 2.5, PALE, .03)
            for e in (-.72, .72): X, Y, _ = way(g, s, e); stripe(m, X, Y, w, 3.05, .11, BRIGHT, .055); stripe(m, *way(g, s, e * .86)[:2], w, 3.05, .07, DARK, .05)
    for a in load("infrastructure"):
        if a["class"] != "crossing" or not near_(*pt(a)): continue
        c = a["g"].centroid; at = min(roads, key=lambda r: r["g"].distance(c), default=None)
        if at is None or at["g"].distance(c) > 5: continue
        g = at["g"]; s = g.project(c)
        if min(s, g.length - s) < .8: s = min(max(s, 1.), g.length - 1.)
        for e in np.arange(-WIDE(at) / 2 + .7, WIDE(at) / 2, 1.35): x, y, w = way(g, s, e); stripe(m, x, y, w, 3.0, .62, WHITE)
    for a in roads:
        g = a["g"]
        for s in np.arange(9, g.length - 9, 7.5):
            for e in (-WIDE(a) / 4, WIDE(a) / 4): x, y, w = way(g, s, e); near_(x, y) and stripe(m, x, y, w, 2.6, .13, WHITE)
        if name(a) == "Westlake Avenue":
            for s in np.arange(9, g.length - 9, 3):
                for e in (-.17, .17): x, y, w = way(g, s, e); stripe(m, x, y, w, 3.05, .11, GOLD)
    for k in range(13):                                                       # the island where Westlake Avenue cuts across the grid
        x, y = 321.5 - k * .27, 212 + k * 2.6; stripe(m, x, y, math.radians(48), 3.6 * (1 - k / 15) + .6, .22, GOLD)
    world("street-paint", m, reach=.1, n=4)


def wires():
    """Poles, arms and the wire the streetcar draws its power from."""
    m = Mesh()
    for g in tram:
        P = []
        for s in np.arange(4, g.length, 32):
            x, y, w = way(g, s)
            if math.hypot(x - 300, y - 290) > 300: P = []; continue
            X, Y, _ = way(g, s, 4.6); h = z(x, y); m.lathe([(.13, z(X, Y)), (.09, h + 7.3)], 7, DARK_METAL, X, Y); S.bar(m, (X, Y, h + 6.4), (x, y, h + 6.2), .07, DARK_METAL); S.bar(m, (X, Y, h + 7.2), (x, y, h + 6.25), .025, DARK); P.append((x, y, h + 5.85))
            if len(P) > 1: S.bar(m, P[-2], P[-1], .03, DARK)
    world("wires", m, reach=2, n=10)


tower_and_spheres(); lake_union(); cascades(); street_life(reach=330, benches=False); paving(); wires()
line = max(tram, key=lambda g: -min(g.distance(shapely.Point(320, 235)), 99) * 1e3 + g.length); cars = []
for P_ in ((322, 214), (300, 350)):
    s = line.project(shapely.Point(P_)); x, y, w = way(line, s); cars.append((x, y, math.degrees(w), 1, .06))
many("streetcar", cars, S.streetcar(), S.streetcar(False), reach=4, n=24)
corners = {}
for a in load("infrastructure"):
    if a["class"] == "traffic_signals" and a["g"].distance(MID) < 300: c = a["g"].centroid; corners.setdefault((round(c.x / 14), round(c.y / 14)), (c.x, c.y))
lights = []
for x, y in corners.values():
    r = min(roads, key=lambda q: q["g"].distance(shapely.Point(x, y))); g = r["g"]; X, Y, w = way(g, g.project(shapely.Point(x, y)), -WIDE(r) / 2 - .8); lights.append((X, Y, math.degrees(w), 1, 0))
many("signal", lights, S.signal(), n=16, reach=2)
GROVE = []
for g in westlake:
    for s in np.arange(5, g.length - 4, 9.5):
        for e in (-11, 11):
            x, y, _ = way(g, s, e)
            if 262 < y < 640: GROVE.append((x, y, R.uniform(8.5, 12.5), R.uniform(6.5, 8.5)))
for x, y, h, w in ((233, 340, 8, 5), (229.5, 333, 7, 6), (243, 337, 6, 5), (252.5, 334, 8, 6.5), (257, 341.5, 10, 7), (233, 350, 8, 6)): GROVE.append((x, y, h, w))
many("red-chair", [(244.6, 341.2, 205, 1, 0), (246.3, 340.0, 235, 1, 0), (241.0, 344.6, 190, 1, 0)], S.red_chair(), n=24, reach=1)
DAY = dict(dome=1, sky=dict(air=[1, 1.02, 1.05], hazeKm=30, windows=.02), light=dict(sun=[3.6, 3.2, 2.7], sky=[.62, .74, .98]))
done(stand={"seattle-2025-streets": dict(mood=DAY, pitch=11), "seattle-2025-lake-union": dict(hfov=44), "seattle-2025-avenue": dict(x=341, y=48, z=round(z(341, 48) + 62, 1), yaw=351.5, pitch=-10, hfov=46, mood=DAY)}, plants={"grove": [[round(x, 1), round(y, 1), round(h, 1), round(w, 1), round(z(x, y), 2)] for x, y, h, w in GROVE], "rich": {"paints": [[.50, .022, .022, .6], [.22, .50, .62, .6]]}})
