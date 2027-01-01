"""What the Seattle stories share: the landmarks that can be seen from more than one of their photo spots. Drawn in seattle_models.py."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import seattle_models as S

NEEDLE, WATER = (-549, 834), 5.25                                             # where it stands; Lake Union above the sea
LAKE = 4.6


STREETS = shapely.union_all([a["g"].buffer(5.6, cap_style="flat") for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString" and a["class"] in ("primary", "secondary", "tertiary", "residential", "unclassified")]); shapely.prepare(STREETS)      # no lamp stands in these


def tower_and_spheres():
    one("needle", *NEEDLE, z(*NEEDLE), 0, S.needle(), S.needle(False), longest=12, reach=16, n=32); GONE.append([*NEEDLE, 27])
    one("spheres", 190.2, 296, round(z(205, 311), 2) - .5, -52, S.spheres(), S.spheres(False), reach=8, n=24); AREAS.append([[227, 308.5], [180, 258.5], [150, 286.8], [197, 337]])      # the row runs along Lenora Street, not across it


def lake_union():
    """The park on the south shore, its museum, the old ships at the wharf, and the boats that gather on the lake."""
    one("armory", 403.5, 1622.5, z(403, 1600), 0, S.armory(), S.armory(False), longest=14, reach=9); AREAS.append([[375, 1586], [432, 1586], [432, 1660], [375, 1660]])
    for x in (373, 386, 399.5, 410.5, 421): GONE.append([x, 1687, 17])        # the ships are drawn, not blocks
    h = LAKE + .1; ships = [("steamer", 372.6, 1686), ("tug", 387, 1687), ("lightship", 400.5, 1687.5), ("fireboat", 412.3, 1688)]
    for name_, x, y in ships: OUT.append(dict(file=finish(getattr(S, name_)(), name_, reach=6, n=24), lite=finish(getattr(S, name_)(False), name_ + "-lite", reach=6, n=16), x=x, y=y, z=h, yaw=0))
    wharf(h); far_shore()
    OUT.append(dict(file=finish(S.pontoon(), "pontoon", reach=3, n=24), lite=finish(S.pontoon(False), "pontoon-lite", reach=3, n=16), x=313.4, y=1670.2, z=h, yaw=-14))
    r = random.Random(11); spots = []                                          # at anchor, thickest around the barge, with an open lane in front of the picture
    while len(spots) < 120:
        a, d = r.uniform(0, TAU), 130 + 520 * r.random() ** .8; x, y = 395 + d * math.sin(a) * .8, 2560 + d * math.cos(a)
        if y < 1850 or not wet_at(x, y) or any(math.hypot(x - q[0], y - q[1]) < 26 for q in spots) or abs(x - 372) < 34 and y < 2440: continue
        spots.append((x, y, r.uniform(-40, 40) + 180, r.uniform(.8, 1.35)))
    put = lambda L: [(x, y, w, k, h - z(x, y)) for x, y, w, k in L]
    for i, (name_, share) in enumerate((("yacht", spots[:70]), ("sailboat", spots[70:]))): many(name_, put(share), getattr(S, name_)(), getattr(S, name_)(False), n=16, reach=4)
    OUT.append(dict(file=finish(S.barge(), "barge", reach=5, n=16), lite=finish(S.barge(False), "barge-lite", reach=5, n=12), x=BARGE[0], y=BARGE[1], z=h, yaw=80))


BARGE = (410, 2560)
_lake = max((Polygon(q["ring"]).buffer(0) for q in P["pools"]), key=lambda g: g.area); shapely.prepare(_lake)
wet_at = lambda x, y: _lake.contains(shapely.Point(x, y))


def wharf(h):
    """The Historic Ships Wharf: planks on piles between the ships, with rails, lamps and bollards; and the stone edge of the park."""
    m = Mesh(); top = h + 1.5
    for x0, x1, y0, y1 in ((364, 366.8, 1655, 1706), (379.2, 381.4, 1658, 1690), (393.0, 394.8, 1658, 1690), (405.6, 407.2, 1658, 1690), (364, 428, 1655, 1661)):
        across = x1 - x0 < y1 - y0; n = int((y1 - y0) / .9) if across else int((x1 - x0) / .9)
        for i in range(n): m.box(*((x0, x1, y0 + .9 * i, y0 + .9 * i + .85) if across else (x0 + .9 * i, x0 + .9 * i + .85, y0, y1)), top - .12, top + .01 * (i % 3), WARM if i % 4 else WEATHERED)
        m.box(x0 + .1, x1 - .1, y0, y1, top - .6, top - .13, WEATHERED)
        for i in range(int(max(y1 - y0, x1 - x0) / 6) + 1):
            for e in (0, 1): px, py = ((x0, x1)[e], y0 + 6 * i) if across else (x0 + 6 * i, (y0, y1)[e]); m.lathe([(.2, h - 2), (.2, top + .5), (0, top + .55)], 7, WEATHERED, px, min(py, y1))
    for (x0, y0, z0), (x1, y1) in (((371.2, 1671, h + 2.0), (366.4, 1664)), ((370.2, 1680, h + 1.3), (366.4, 1688)), ((370.6, 1694, h + 1.6), (366.4, 1701)), ((388.6, 1674, h + 1.7), (393.4, 1668)), ((384, 1698, h + 2), (380.6, 1689))):   # mooring lines, a little slack
        P = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (top + .4 - z0) * t - 1.0 * t * (1 - t)) for t in np.linspace(0, 1, 7)]; [S.bar(m, a, b, .07, WARM) for a, b in zip(P, P[1:])]
    world("wharf", m, reach=3, n=20); m = Mesh(); edge = shore(); tops = np.convolve(np.pad([z(*p) for p in edge], 4, mode='edge'), np.ones(9) / 9, 'valid') + .10
    for (x0, y0), (x1, y1), top in zip(edge, edge[1:], tops):
        if math.hypot(x1 - x0, y1 - y0) > 14: continue
        rail(m, (x0, y0), (x1, y1), h - 1.5, top, .9, PALE)
    if m.v: world("shore", m, reach=3, n=16)


def cascades(at=(-535, 854), mat=SLATE, folds=.10):
    """The Cascade Range on the eastern and northern horizon, as from the Needle."""
    r = random.Random(8); w = [(r.uniform(.05, .11), r.uniform(0, 6)) for _ in range(3)] + [(r.uniform(.4, .8), r.uniform(0, 6)) for _ in range(3)] + [(r.uniform(1.6, 3.2), r.uniform(0, 6)) for _ in range(3)]
    f = lambda a: 330 + sum(k * math.sin(a * q + p) for k, (q, p) in zip((60, 45, 30, 34, 26, 20, 16, 12, 9), w)) + 210 * math.exp(-((a - 19) / 2.6) ** 2)      # Mount Baker or Glacier Peak stands out
    m = S.ridge(at, -14, 100, 14200, f, mat=mat, folds=folds); OUT.append(dict(file=finish(m, "cascades", reach=.1, n=2), x=0, y=0, z=0, yaw=0))


def far_shore():
    """What a summer night shows across the lake: the gas plant in its park, and street lamps and porches climbing the hills."""
    one("gasworks", 575, 3632, z(575, 3632) + 1, 20, S.gasworks(), S.gasworks(False), reach=6, n=12)
    r = random.Random(5); far = []; near = []
    while len(far) < 900:
        a, d = math.radians(r.uniform(-62, 72)), 900 + 3600 * r.random() ** .7; x, y = 335 + d * math.sin(a), 1655 + d * math.cos(a)
        if not (-3900 < x < 3900 and y < 3950) or wet_at(x, y): continue
        x = round(x / 82) * 82 + r.uniform(-7, 7) if r.random() < .7 else x                                # most of them stand along the streets
        if wet_at(x, y): continue
        far.append((x, y, z(x, y) + r.choice((6, 8, 9, 14)), (.30 + d / 5200) * r.choice((.6, .8, 1.15))))
    mast = [(x, y, z(x, y) + h, .9) for x, y, h in ((-1055, 1650, 178), (-1075, 1655, 120), (-1090, 1640, 165), (1360, 1300, 60), (1210, 3300, 45))]
    OUT.append(dict(file=finish(S.lights(far + mast), "hill-lights", reach=.1, n=4), lite=finish(S.lights(far[::3] + mast), "hill-lights-lite", reach=.1, n=4), x=0, y=0, z=0, yaw=0))


def shore():
    """Where the park meets the lake, from west to east."""
    out = []
    for x in np.arange(240, 364, 4.):
        y = next((y for y in np.arange(1600, 1760, .5) if wet_at(x, y)), None)
        if y: out.append((float(x), float(y) - 1.2))
    return out
