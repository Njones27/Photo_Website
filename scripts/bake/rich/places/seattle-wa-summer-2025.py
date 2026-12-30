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


tower_and_spheres(); lake_union(); cascades(mat=PAINT(9), folds=.02); street_life(reach=330, verge=STREETS, benches=False); paving(); wires()
line = max(tram, key=lambda g: -min(g.distance(shapely.Point(320, 235)), 99) * 1e3 + g.length); cars = []
for P_ in ((322, 214), (300, 350)):
    s = line.project(shapely.Point(P_)); x, y, w = way(line, s); cars.append((x, y, math.degrees(w), 1, .06))
many("streetcar", cars, S.streetcar(), S.streetcar(False), reach=4, n=24)
corners = {}
for a in load("infrastructure"):
    if a["class"] == "traffic_signals" and a["g"].distance(MID) < 300: c = a["g"].centroid; corners.setdefault((round(c.x / 14), round(c.y / 14)), (c.x, c.y))
lights = []
for x, y in corners.values():
    r = min(roads, key=lambda q: q["g"].distance(shapely.Point(x, y))); g = r["g"]; s0 = g.project(shapely.Point(x, y)); X, Y, w = min((way(g, min(max(s0 + d, 0), g.length), e * (WIDE(r) / 2 + .8)) for d in (0, 4, -4, 8, -8, 12, -12, 16, -16) for e in (-1, 1)), key=lambda q: (STREETS.contains(shapely.Point(q[:2])), math.hypot(q[0] - x, q[1] - y))); lights.append((X, Y, math.degrees(w), 1, 0))
many("signal", lights, S.signal(), n=16, reach=2)
GROVE = []
for g in westlake:
    for s in np.arange(5, g.length - 4, 9.5):
        for e in (-11, 11):
            x, y, _ = way(g, s, e)
            if 262 < y < 640: GROVE.append((x, y, R.uniform(8.5, 12.5), R.uniform(6.5, 8.5)))
for x, y, h, w in ((233, 340, 8, 5), (229.5, 333, 7, 6), (243, 337, 6, 5), (252.5, 334, 8, 6.5), (257, 341.5, 10, 7), (233, 350, 8, 6)): GROVE.append((x, y, h, w))
many("red-chair", [(244.6, 341.2, 205, 1, 0), (246.3, 340.0, 235, 1, 0), (241.0, 344.6, 190, 1, 0)], S.red_chair(), n=24, reach=1)

def suburbs():
    """Blocks of houses under trees that thin out over the land to the north, past the last surveyed houses."""
    from io import BytesIO; from PIL import Image; import data
    from places.seattle_night import land
    A = np.asarray(Image.open(data.S + "far.webp").convert("RGB"), float); n = A.shape[0]; px = lambda x, y: A[int(np.clip((.5 - y / 30000) * n, 0, n - 1)), int(np.clip((x / 30000 + .5) * n, 0, n - 1))]; r = random.Random(3); spots = []
    for y in np.arange(3300, 9400, 118):
        for x in np.arange(-5200, 6200, 118):
            X, Y = x + r.uniform(-50, 50), y + r.uniform(-50, 50); d = math.hypot(X + 545, Y - 690); w = (math.degrees(math.atan2(X + 545, Y - 690)) + 180) % 360 - 180
            if max(abs(X), Y) < 3990 or not -40 < w < 62 or r.random() > math.exp(-max(0, d - 3600) / 2600): continue
            c = [px(X + a, Y + b) for a in (-60, 60) for b in (-60, 60)]
            if any(q[2] > q[1] * 1.04 and q.sum() < 210 or q.sum() < 90 for q in c): continue                          # lakes and the ship canal
            spots.append((d, [round(X, 1), round(Y, 1), r.choice((0, 90, 180, 270)), round(r.uniform(.9, 1.2), 2), round(land(X, Y) - 1, 1)]))
    spots = [q for _, q in sorted(spots)][:760]

    def tile(k, fine):
        r = random.Random(k); m = Mesh(); H = [(-42, -34), (-14, -36), (16, -33), (43, -35), (-40, 12), (-12, 14), (18, 10), (44, 13)]
        for i, (x, y) in enumerate(H if fine else H[::2]):
            w, d, h = r.uniform(5, 7), r.uniform(5, 8), r.uniform(5.5, 8); x += r.uniform(-4, 4); y += r.uniform(-4, 4); m.prism([(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)], -4, h, HOUSE[i % 3]); m.prism([(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)], h, h + 2.8, ROOF, scale=.35)
        for i in range(17 if fine else 9):
            x, y, a, h = r.uniform(-58, 58), r.uniform(-58, 58), r.uniform(4, 7.5), r.uniform(9, 17); t = r.uniform(0, 6); q = [(a * r.uniform(.7, 1.15) * math.cos(t + TAU * j / 6), a * r.uniform(.7, 1.15) * math.sin(t + TAU * j / 6)) for j in range(6)]; rows = [[(x + u * s, y + v * s, h * f) for u, v in q] for s, f in ((.45, .08), (1, .42), (.72, .80), (.12, 1))]
            P_ = [p for R_ in rows for p in R_]; c_ = np.array((x, y, h * .45)); N_ = [tuple((np.array(p) - c_) / np.linalg.norm(np.array(p) - c_)) for p in P_]; m.add(P_, N_, [t_ for j in range(3) for i_ in range(6) for t_ in ((j * 6 + i_, j * 6 + (i_ + 1) % 6, j * 6 + 6 + (i_ + 1) % 6), (j * 6 + i_, j * 6 + 6 + (i_ + 1) % 6, j * 6 + 6 + i_))], LEAF[i % 3])
        return m
    for k in range(3): OUT.append(dict(file=finish(tile(k, True), f"suburb-{k}", ground=0, reach=6, n=12), lite=finish(tile(k, False), f"suburb-{k}-lite", ground=0, reach=6, n=8), at=spots[k::3], level=True))
    print("suburbs", len(spots))


def leafy_streets(count=15000):
    """More trees between the houses of Queen Anne, Eastlake and the shores of the lake, where the survey left them out. Written for pack.py with the old ones, a phone's share first."""
    import data, struct; from shapely.strtree import STRtree
    t = P["trees"]; b = open(data.S + "place.bin", "rb").read(); n = t["count"]; old = np.frombuffer(b, np.dtype([("x", "<i2"), ("y", "<i2"), ("z", "<u2"), ("h", "u1"), ("w", "u1"), ("k", "u1", 2)]), n, len(b) - n * 10); ox, oy = t["origin"]; GROVE_ = GROVE
    solid = [g for g in (shapely.Polygon(p) for _, p in blocks() if len(p) > 2) if g.is_valid]; S1 = STRtree(solid); road = [a["g"] for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString" and a["class"] not in ("footway", "path", "cycleway", "steps", "pedestrian")]; S2 = STRtree(road); r = np.random.default_rng(5)
    Q = np.column_stack([r.uniform(-2300, 2300, count * 9), r.uniform(900, 3950, count * 9)]); X, Y = Q.T; ok = ~((X > -420) & (X < 900) & (Y < 1750)); Q = Q[ok]; G = shapely.points(Q); free = np.ones(len(G), bool); near_house = np.zeros(len(G), bool)
    free[S1.query(G, "dwithin", 2.2)[0]] = False; near_house[S1.query(G, "dwithin", 24)[0]] = True; free[S2.query(G, "dwithin", 4.5)[0]] = False; Q = Q[free & near_house]; Q = np.array([q for q in Q if not wet_at(*q)])[:count]; H_ = dem(Q[:, 0], Q[:, 1]); Q, H_ = Q[H_ > t["z0"] + .4], H_[H_ > t["z0"] + .4]
    new = np.zeros(len(Q), old.dtype); new["x"], new["y"] = np.round((Q[:, 0] - ox) * 4), np.round((Q[:, 1] - oy) * 4); new["z"] = np.round((H_ - t["z0"]) * 32); new["h"] = np.round(r.uniform(7, 15, len(Q)) * 4); new["w"] = np.round(r.uniform(6, 10.5, len(Q)) * 8); green = old[(old["k"][:, 1] >> 5) < 5]; new["k"] = green["k"][r.integers(0, len(green), len(Q))]
    first = b"".join(struct.pack("<hhHBBBB", round((x - ox) * 4), round((y - oy) * 4), round((h0 - t["z0"]) * 32), round(h * 4), round(w * 8), (k * 7) & 31, (2 if k % 3 else 4) << 5 | 24) for k, (x, y, h, w, h0) in enumerate((x, y, h, w, z(x, y)) for x, y, h, w in GROVE_))
    a, c = old[:17500].copy(), new[:8000]; mix = np.concatenate([a, c, old[17500:], new[8000:]]); mix[:25500] = mix[:25500][np.argsort(np.r_[np.arange(len(a)) / len(a), np.arange(len(c)) / len(c)], kind="stable")]; open(WORK + "/trees.bin", "wb").write(first + mix.tobytes()); json.dump(t["palette"], open(WORK + "/palette.json", "w")); print("trees", len(old), "+", len(new))


HOUSE, ROOF, LEAF = (PAINT(2), PAINT(3), PAINT(4)), PAINT(5), (PAINT(6), PAINT(7), PAINT(8)); HILL = [[.50, .47, .42, 0], [.34, .33, .31, 0], [.36, .20, .15, 0], [.16, .155, .15, 0], [.050, .085, .034, 0], [.075, .110, .042, 0], [.036, .066, .036, 0], [.030, .055, .110, 0]]
suburbs(); leafy_streets()
EVENING = dict(sky=dict(air=[1, 1, 1], photo=[.42, .50, .68], land=[.42, .50, .68], leaf=[.42, .52, .52], windows=.05, water=[.44, .50, .60], bank=[.02, .15, .40], deep=[.012, .075, .19], deep2=[.02, .11, .27], shallow=[.05, .16, .28]))
DAY = dict(dome=1, sky=dict(air=[1, 1.02, 1.05], hazeKm=30, windows=.02), light=dict(sun=[3.6, 3.2, 2.7], sky=[.62, .74, .98]))
done(stand={"seattle-2025-streets": dict(mood=DAY, pitch=11), "seattle-2025-lake-union": dict(hfov=44, mood=EVENING, mirrorBelow=[40, 150]), "seattle-2025-avenue": dict(x=341, y=48, z=round(z(341, 48) + 62, 1), yaw=351.5, pitch=-10, hfov=46, mood=DAY)}, plants={"grove": [[round(x, 1), round(y, 1), round(h, 1), round(w, 1), round(z(x, y), 2)] for x, y, h, w in GROVE], "rich": {"paints": [[.50, .022, .022, .6], [.22, .50, .62, .6]] + HILL}})
