"""The club sports field where a Black Hawk lands for UK Engineering Takes Flight: the helicopter on the grass and in the air, the white fence and the houses behind the trees, and the softball stadium beside it."""
from turf import *
from blackhawk import blackhawk

LAND_PAINTS = [*RICH_PAINTS[:9], *FIELD_PAINTS[9:]]; LZ = (433., -1753.); NOSE = 196.                       # where it stands, and where its nose points


def picket(m, a, b, z):
    """A fence of white vinyl boards."""
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); d = (b - a) / L; o = np.array((-d[1], d[0])); n = max(1, round(L / 2.4))
    for k in range(n):
        p, q = a + d * L * k / n, a + d * L * (k + 1) / n; g, e = z(*p), z(*q); m.prism([tuple(p + d * i + o * j) for i, j in ((-.065, -.065), (.065, -.065), (.065, .065), (-.065, .065))], g - .2, g + 1.72, WHITE); m.prism([tuple(p + d * i + o * j) for i, j in ((-.09, -.09), (.09, -.09), (.09, .09), (-.09, .09))], g + 1.72, g + 1.80, WHITE)
        for r in (.12, 1.36): rail_(m, p, q, g + r, e + r, .05, .16)
        N = 14
        for i in range(N):
            c = p + (q - p) * (i + .5) / N; h = g + (e - g) * (i + .5) / N; w = d * .075; f = [(*(c - w), h + .1), (*(c + w), h + .1), (*(c + w), h + 1.42), (*(c - w), h + 1.42)]; m.face(f, WHITE); m.face(f[::-1], WHITE)


def rail_(m, p, q, g, e, half, tall):
    d = (q - p) / np.hypot(*(q - p)); o = np.array((-d[1], d[0])) * half
    for s in (1, -1): f = [(*(p - o * s), g), (*(q - o * s), e), (*(q - o * s), e + tall), (*(p - o * s), g + tall)]; m.face(f if s > 0 else f[::-1], WHITE)
    m.face([(*(p - o), g + tall), (*(q - o), e + tall), (*(q + o), e + tall), (*(p + o), g + tall)], WHITE)


def ballpark(kit):
    """John Cropp Stadium: the outfield wall, the stand, the dugouts, the scoreboard and the masts."""
    z, load, name = (kit[n] for n in ("z", "load", "name")); m = Mesh(); W = [(329.6, -1708.6), (336.6, -1717.4), (344.3, -1731.5), (345.7, -1749.5), (343.8, -1762.2), (339.3, -1771.4), (330.7, -1785.3), (314.8, -1795.6), (297.0, -1801.5)]
    for a, b in zip(W, W[1:]):
        a, b = np.array(a), np.array(b); d = (b - a) / np.hypot(*(b - a)); o = np.array((d[1], -d[0])); n = max(1, round(np.hypot(*(b - a)) / 3))
        for k in range(n):
            p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; g, e = z(*p), z(*q)
            for s, mat in ((.05, PAD), (-.05, DARK)): f = [(*(p + o * s), g - .2), (*(q + o * s), e - .2), (*(q + o * s), e + 1.9), (*(p + o * s), g + 1.9)]; m.face(f, mat); m.face(f[::-1], mat)
            tube(m, (*p, g), (*p, g + 3.1), .06, .06, DARK)
    c = np.array((262., -1740.)); g = z(268, -1740); back = np.array((-.86, -.12)); back /= np.hypot(*back)        # rows of blue seats behind home plate
    for k in range(9):
        r = 12 + k * .95; R0 = [tuple(np.array((279., -1738.)) + np.array((math.cos(t), math.sin(t))) * r) for t in np.radians(np.linspace(118, 262, 12))]; R1 = [tuple(np.array((279., -1738.)) + np.array((math.cos(t), math.sin(t))) * (r + .95)) for t in np.radians(np.linspace(118, 262, 12))]
        for i in range(11): h = g + .6 + k * .42; m.face([(*R0[i], h), (*R1[i], h), (*R1[i + 1], h), (*R0[i + 1], h)][::-1], PALE); f = [(*R0[i], h - .42), (*R0[i + 1], h - .42), (*R0[i + 1], h), (*R0[i], h)]; m.face(f[::-1], PALE); f = [(*(np.array(R0[i]) * .5 + np.array(R1[i]) * .5), h), (*(np.array(R0[i + 1]) * .5 + np.array(R1[i + 1]) * .5), h), (*(np.array(R0[i + 1]) * .4 + np.array(R1[i + 1]) * .6), h + .5), (*(np.array(R0[i]) * .4 + np.array(R1[i]) * .6), h + .5)]; m.face(f, PAD); m.face(f[::-1], PAD)
    x, y = 340, -1702; h = z(x, y); m.prism([(x - 5, y - 4.4), (x - 4.6, y - 4.7), (x + 4.6, y + 3.9), (x + 4.2, y + 4.2)], h + 3, h + 9, PAD, bottom=True); [m.box(x + s * 3 - .2, x + s * 3 + .2, y + s * 2.7 - .2, y + s * 2.7 + .2, h, h + 3.2, DARK_METAL) for s in (-1, 1)]
    return m


def tree_wall(seed=6):
    """The edge of the field as in the photos: shrubs in front, then oaks and maples in every color of October, and tall pines behind. (x, y, height, width, form, color, light) for woods.grow."""
    r = random.Random(seed); out = []; edge = shapely.LineString([(398, -1676), (417, -1684), (459, -1698), (491, -1709), (489, -1770), (486, -1830), (482, -1900), (470, -1925), (430, -1932), (372, -1926)])
    def row(off, gap, make):
        s = r.uniform(0, gap)
        while s < edge.length: p, q = (np.array(edge.interpolate(min(edge.length, s + e)).coords[0]) for e in (0, .5)); d = (q - p) / max(np.hypot(*(q - p)), 1e-6); o = np.array((-d[1], d[0])); p = p + o * (off + r.uniform(-1.6, 1.6)); out.append((float(p[0]), float(p[1]), *make())); s += gap * r.uniform(.7, 1.3)
    def leaf(lo, hi): h = r.uniform(lo, hi); return h, h * r.uniform(.66, .92), 0 if r.random() < .7 else 1, r.choice(("gold", "amber", "rust", "olive", "moss", "moss", "olive", "olive", "moss", "gold", "amber", "olive", "moss", "red")), r.randrange(10, 26)
    def pine(): h = r.uniform(15, 21); return h, h * r.uniform(.38, .5), r.choice((2, 3, 3)), "pine", r.randrange(6, 18)
    row(1, 2.6, lambda: (r.uniform(1.6, 3.2), r.uniform(2.4, 3.8), 6, r.choice(("moss", "olive", "gold", "moss", "olive", "moss", "red")), r.randrange(10, 26))); row(5, 5.2, lambda: leaf(7, 11)); row(10, 5.0, lambda: leaf(10, 15)); row(15, 6.5, lambda: pine() if r.random() < .45 else leaf(13, 17)); row(21, 6.0, lambda: pine() if r.random() < .7 else leaf(14, 18)); row(28, 7, lambda: leaf(13, 18)); return out


def field(kit):
    """The place without the helicopter: the grass, the trees around it and the ballpark behind."""
    import woods
    K = kit; world, z = K["world"], K["z"]; world("ballpark", ballpark(K), n=10, reach=4); inner = [(388, -1722), (416, -1690), (459, -1703), (485, -1714), (482, -1829), (476, -1905), (430, -1922), (384, -1915)]
    K["many"]("mast", [(x, y, w, 1.1, 0) for x, y, w in ((350, -1722, 250), (346, -1786, 290), (300, -1812, 340), (300, -1712, 200), (262, -1765, 60))], mast(True, False), mast(False, False), n=12, reach=2)
    for a in K["load"]("building"):      # the houses stand behind the trees and never show
        q = a["g"]
        if q.geom_type == "Polygon" and q.centroid.x > 380 and q.area < 700 and math.hypot(q.centroid.x - LZ[0], q.centroid.y - LZ[1]) < 330: K["AREAS"].append([[round(p[0], 1), round(p[1], 1)] for p in q.exterior.coords])
    woods.grow(clear=[inner], extra=tree_wall()); woods.save(); return dict(rich=dict(paints=LAND_PAINTS), clear=[[[float(x), float(y)] for x, y in inner]])


def landing(kit, number):
    K = kit; world, many, z, load, name, one = (K[n] for n in ("world", "many", "z", "load", "name", "one")); r = random.Random(4); g = z(*LZ)
    one("blackhawk-" + number, *LZ, g + .02, NOSE, blackhawk(True, number), blackhawk(False, number), n=32, reach=5)
    up = dict(file=K["finish"](blackhawk(True, number, flying=True, open_=False), "blackhawk-air-" + number, n=16, reach=3), lite=K["finish"](blackhawk(False, number, flying=True, open_=False), "blackhawk-air-lite-" + number, n=12, reach=3), slow=1.2, far=4, rotor=[0, 0, 3.3, 8.6, 11])
    m = Mesh(); L = [(417.4, -1687.7), (459.4, -1702.1), (489.5, -1712.5), (483.0, -1829.6), (479.3, -1914.3)]
    for a, b in zip(L, L[1:]): picket(m, a, b, z)
    world("white-fence", m, n=8, reach=2); world("ballpark", ballpark(K), n=10, reach=4)
    many("mast", [(x, y, w, 1.1, 0) for x, y, w in ((350, -1722, 250), (346, -1786, 290), (300, -1812, 340), (300, -1712, 200), (262, -1765, 60))], mast(True, False), mast(False, False), n=12, reach=2); near_, far_, big = Mesh(), Mesh(), Mesh()
    many("cone", [(LZ[0] + 17 * math.cos(t), LZ[1] + 17 * math.sin(t), 0, 1.4, 0) for t in np.linspace(0, TAU, 9)[:-1]], cone(), n=8, reach=1)
    for a in load("building"):
        q = a["g"]; n = name(a); d = math.hypot(q.centroid.x - LZ[0], q.centroid.y - LZ[1])
        if q.geom_type != "Polygon" or q.area < 40 or d > 330: continue
        R = [(p[0], p[1]) for p in q.simplify(1.).exterior.coords[:-1]]; low = float(np.percentile([z(*p) for p in R], 35))
        if n == "Hitting Pavilion": shed(big, R, low, 8.2, 2.6, mat=SIDING)
        elif n == "UK Athletics Soccer/Softball Offices": q_ = brick_hall(R, low, 8, 2, None); big.i += [i + len(big.v) for i in q_.i]; big.v += q_.v
        elif "Stadium" in n or "Complex" in n: lowrise(big, R, low, 5.2, 1)
        elif q.centroid.x > 380 and q.area < 700: [house(near_ if d < 130 else far_, p, low, r, d < 130, brick=.7) for p in parts(R)]
        else: continue
        K["AREAS"].append([[round(p[0], 1), round(p[1], 1)] for p in q.exterior.coords])
    world("park-halls", big, n=8, reach=6, longest=14); world("houses-near", near_, n=12, reach=4); world("houses-far", far_, n=6, reach=6)
    return dict(up=up, ground=g, plants=dict(rich=dict(paints=LAND_PAINTS), clear=[[[round(x, 1), round(y, 1)] for x, y in s.exterior.coords[:-1]] for s in (shapely.Polygon([(388, -1722), (455, -1728), (458, -1850), (384, -1850)]),)]))
