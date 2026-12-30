"""Lexington after dark, for the city's own story: Broadway and Main with the Hilton and the purple skyway, the colored lines of City Center, the neon blade of Bourbon n' Rye, the walking bridge over the railroad, and Limestone at dusk."""
from kit import *
from places.city import *
from facades import Wall, walls, roof
from uk_paints import *
import turf, engineering
from memorial import memorial_hall

V_, A_, W_, R_, GR, BL, MAG, ORG, FIL, SIGN = range(40, 50); LAMPS, STRINGS = [], []; TAN, AWNING, NAVY, STAINED, BALLAST = range(54, 59); BRUSH = 52
warm = lambda x, y, up=5., k=1., reach=26: LAMPS.append([round(float(x), 1), round(float(y), 1), up, round(5.2 * k, 2), round(3.1 * k, 2), round(1.3 * k, 2), reach])
sodium = lambda x, y, up=8., k=1., reach=30: LAMPS.append([round(float(x), 1), round(float(y), 1), up, round(6. * k, 2), round(2.5 * k, 2), round(.5 * k, 2), reach])
RAINBOW = (V_, BL, GR, A_, ORG, MAG)
FRONTS = {"300 West Vine": dict(look=(DARK_METAL, DARK_METAL, 3.6, .62, .5, 3.6, .12, .3), h=84, lit=.10), "Lexington Financial": dict(look="glass", h=125, lit=.10), "Triangle Center": dict(look="modern", h=22, lit=.10), "Victorian Square": dict(look="brick", h=15, lit=.26, belts=(1, 2)), "Bluegrass Corporate": dict(look="modern", h=66), "21c": dict(look="stone", h=62, lit=.07, belts=(1, 3, -1)), "Residence Inn": dict(look="modern", h=44, lit=.3), "Marriott City": dict(look="modern", h=46, lit=.3), "Bellini": dict(look="dark", h=13.5, lit=.1), "Trust Lounge": dict(look="stone", h=14), "Sunrise": dict(look="brick", h=12), "History Museum": dict(look="stone", h=24)}
OWN = ("Hilton Lex", "Central Bank Center", (471, 1472))
NEON = (501.6, 1515.6)                          # 1.6 m in front of the wall of number 115
unit = lambda a, b: (np.array(b, float) - np.array(a, float)) / math.dist(a, b)


def lamp_post(fine=True):
    """A street lamp of downtown: a dark post with a lantern shaped like an acorn."""
    m = Mesh(); n = 10 if fine else 5; m.lathe([(.22, 0), (.22, .35), (.13, .6), (.08, 1.1), (.055, 3.9), (.11, 4.0), (.14, 4.12)], n, DARK); m.lathe([(.14, 4.12), (.24, 4.3), (.25, 4.5), (.14, 4.85), (0, 4.95)], n, FIL); m.lathe([(.15, 4.84), (.06, 4.98), (0, 5.15)], n, DARK); return m


def cobra(fine=True):
    """A lamp on a wooden pole that also carries the wires, over the street to the north."""
    m = Mesh(); m.lathe([(.17, 0), (.11, 11.)], 8 if fine else 5, BRONZE); m.box(-1.2, 1.2, -.06, .06, 10.1, 10.24, BRONZE, bottom=True); tube(m, (0, 0, 7.6), (0, 2.3, 8.3), .04, .035, STEEL); m.box(-.14, .14, 2.1, 2.8, 8.2, 8.36, STEEL, bottom=True); m.box(-.10, .10, 2.2, 2.72, 8.12, 8.20, A_, bottom=True)
    if fine: m.lathe([(.24, 8.7), (.24, 9.6), (.1, 9.7)], 10, STEEL, .36); [m.lathe([(.05, 10.24), (.07, 10.3), (.03, 10.42)], 6, PALE, x) for x in (-1.1, -.5, .5, 1.1)]
    return m


def signal(arm=9., light=R_, fine=True):
    """A mast with an arm over the street to the east, whose signals are read from the south."""
    m = Mesh(); m.lathe([(.15, 0), (.10, 7.2)], 8, DARK); tube(m, (0, 0, 6.4), (arm, 0, 6.9), .09, .05, DARK)
    for x in (arm * .45, arm * .95):
        z0 = 5.85 + .5 * x / arm; m.box(x - .19, x + .19, -.14, .10, z0, z0 + 1.08, DARK, bottom=True)
        for k in range(3): m.dome(.0, 0, 0, 4, DARK) if False else m.face([(x + .125 * math.cos(t), -.15, z0 + .19 + k * .35 + .125 * math.sin(t)) for t in np.linspace(0, TAU, 11)[:-1]], light if k == (2 if light == R_ else 0) else BLACK)
    return m


def flat(m, a, b, wide, z_, mat, lift=.03):
    """A painted bar on the road."""
    a, b = np.array(a, float), np.array(b, float); d = unit(a, b); o = np.array((-d[1], d[0])) * wide / 2; m.face([(*p, z_(*p) + lift) for p in (a - o, b - o, b + o, a + o)], mat)


def crossing(m, a, b, wide=3.4):
    """A crosswalk from a to b, of broad bars."""
    d = unit(a, b); o = np.array((-d[1], d[0])); n = int(math.dist(a, b) / 1.25)
    for k in range(1, n): c = np.array(a, float) + d * k * 1.25; flat(m, c - o * wide / 2, c + o * wide / 2, .6, z, WARM)


def hilton():
    """The Hilton: a base of tan concrete with dark bands, and one slab of rooms on it."""
    m = Mesh(); ring = outline(shapely.Polygon([(214, 1712), (253, 1674), (296, 1712), (257, 1751)]), 0, .1); a = next(q for q in load("building") if name(q).startswith("Hilton")); ring = outline(a["g"], 0, 1.); z0 = float(np.percentile([z(*p) for p in ring], 30)); r = random.Random(3)
    for w in walls(m, ring, z0):
        if w.L < 4: w.quad(0, w.L, -3, 24, TAN); continue
        holes = [shapely.box(2.2, 4.6 + 4.3 * f, w.L - 2.2, 6.4 + 4.3 * f) for f in range(4)]; w.pierced(holes, -3, 24, TAN); [w.reveal(h, .7, TAN, GLASS) for h in holes]; [w.block(0, w.L, 8.1 + 5. * f, 8.14 + 5. * f, .03, DARK) for f in range(3)]
        for f in range(5):                                                       # joints between the concrete panels, and the frames of the bands of windows
            b, t = (3.9 if f == 0 else 2.1 + 4.3 * f), min(4.6 + 4.3 * f, 24); w.quad(0, w.L, (b + t) / 2 - .022, (b + t) / 2 + .022, DARK, .012)
            for c in np.arange(3., w.L - 1, 3.): w.quad(c - .022, c + .022, b if f else -.5, t, DARK, .012)
            w.block(2.0, w.L - 2.0, t - .16, t, .10, CONCRETE) if f < 4 else None
        for h in holes:
            x0, y0, x1, y1 = h.bounds; n = max(1, round((x1 - x0) / 1.9))
            for k in range(n + 1): c = x0 + (x1 - x0) * k / n; w.block(c - .05, c + .05, y0, y1, -.52, DARK_METAL, -.68)
            for y in (y0 + .05, y0 + .62, y1 - .05): w.block(x0, x1, y - .04, y + .04, -.53, DARK_METAL, -.68)
        for k in range(int(w.L / 9)): c = 6 + k * 9; w.quad(c - 2.2, c + 2.2, .2, 3.3, SIGN if r.random() < .6 else GLASS, .03); [w.block(c + e - .05, c + e + .05, .1, 3.35, .08, DARK_METAL) for e in (-2.2, -.75, .75, 2.2)]; [w.block(c - 2.2, c + 2.2, y, y + .09, .08, DARK_METAL) for y in (.12, 2.3)]; w.block(c - 2.6, c + 2.6, 3.4, 3.7, 1.5, AWNING); w.block(c - 2.6, c + 2.6, 2.95, 3.4, 1.5, AWNING, 1.4)
    roof(m, ring, z0 + 24, ASPHALT); g = shapely.Polygon(ring); c = np.array(g.centroid.coords[0]); u = unit((198, 1704), (275, 1768)); v = np.array((u[1], -u[0])); slab_ = [tuple(c + u * p + v * q + v * 14) for p, q in ((-30, -9), (30, -9), (30, 9), (-30, 9))]; block(m, slab_, z0 + 22, 56, (TAN, TAN, 3.6, .5, .5, 2.95, .2, .6), True, shops=False, lit=.10, first=2, belts=(), seed=5)
    return m, ring, z0


def hyatt():
    """The hall at Triangle Park, and the Hyatt, a dark tower where some rooms are awake."""
    a = [q for q in load("building") if name(q) == "Central Bank Center"]; m = Mesh()
    for q in a:
        if q["g"].geom_type != "Polygon": continue
        ring = outline(q["g"], 0, 1.); z0 = float(np.percentile([z(*p) for p in ring], 30)); block(m, ring, z0, 15 if q["g"].centroid.y < 1800 else 22, "modern", False, shops=False, lit=.07, belts=()); AREAS.append([[round(v, 1) for v in p] for p in ring])
    u = unit((198, 1704), (118, 1632)); v = np.array((u[1], -u[0])); c = np.array((158., 1702.)) + v * 6; ring = [tuple(c + u * p + v * q) for p, q in ((-24, -9), (24, -9), (24, 9), (-24, 9))]; ring = ring if shapely.Polygon(ring).exterior.is_ccw else ring[::-1]; block(m, ring, z(150, 1700), 56, (DARK_BRICK, DARK_BRICK, 3.9, .42, .52, 2.9, .3, .6), True, shops=False, lit=.11, first=9, belts=(), seed=8); return m


def skyway():
    """The covered bridge over Broadway between the Hyatt and Vine Street, lit violet from below."""
    m = Mesh(); a, b = np.array((138., 1688.)), np.array((173., 1648.)); d = unit(a, b); L = math.dist(a, b); o = np.array((-d[1], d[0])); z0 = z(155, 1668) + 6.2; q = lambda s, e, h: (*(a + d * s + o * e), z0 + h)
    for s in (-1, 1):
        e = s * 2.; f = lambda s0, s1, h0, h1, mat, out=0.: (m.face([q(s0, e + s * out, h0), q(s1, e + s * out, h0), q(s1, e + s * out, h1), q(s0, e + s * out, h1)][::-s], mat))
        f(0, L, 0, .55, DARK_METAL); f(0, L, .55, 3.0, GLASS); f(0, L, 3.0, 3.5, DARK_METAL); f(0, L, -.02, .22, V_, .06); f(0, L, .75, .95, V_, .05)
        for k in range(int(L / 2.2)): f(k * 2.2, k * 2.2 + .12, .55, 3.0, DARK_METAL, .04); f(k * 2.2 + .2, k * 2.2 + 2.1, 2.72, 2.9, RAINBOW[k * 6 // int(L / 2.2)], .05)
    m.face([q(0, -2, 0), q(0, 2, 0), q(L, 2, 0), q(L, -2, 0)], V_); m.face([q(0, -2, 3.5), q(L, -2, 3.5), q(L, 2, 3.5), q(0, 2, 3.5)], DARK_METAL); return m


def city_center(fine=True):
    """The offices of City Center: glass floors, a grille along each of them washed in color, a blue corner of upright fins and a white line around the roof."""
    from decals import words
    m = Mesh(); a = next(q for q in load("building") if q["g"].contains(shapely.Point(471, 1472))); ring = [(510., 1478.), (480., 1509.), (438., 1465.), (468., 1434.)]; g = a["g"].minimum_rotated_rectangle; ring = outline(g, 0, .1); z0 = float(np.percentile([z(*p) for p in ring], 30)); H, F = 50., 12; st = H / F; r = random.Random(4); AREAS.append([[round(v, 1) for v in p] for p in outline(a["g"], 0, .5)])
    roof(m, ring, z0 + H, ASPHALT, cap=DARK_METAL)
    for w in walls(m, ring, z0):
        street = w.o @ np.array((.75, -.66)) > .7; main = w.o @ np.array((.66, .75)) > .7; w.quad(0, w.L, -3, 0, DARK)
        for f in range(F):
            b = f * st; w.quad(0, w.L, b, b + .9, BLACK); n = round(w.L / 3.2); at_ = r.randrange(n); lit = [f % 3 != 0 and at_ <= k < at_ + 3 + f % 3 for k in range(n)]
            for k in range(n): s0, s1 = w.L * k / n, w.L * (k + 1) / n; w.quad(s0, s1, b + .9, b + st, GLASS if lit[k] else BLACK, -.02); fine and w.block(s0 - .04, s0 + .04, b + .9, b + st, .06, DARK_METAL)
            if not f: continue
            parts = (5 if street else 4) if street or main else 0
            if parts:
                w.block(0, w.L, b + .05, b + .14, .9, DARK_METAL)
                for k in range(parts):
                    c = RAINBOW[(f * 2 + k) % 6]; s0, s1 = w.L * k / parts, w.L * (k + 1) / parts; N = 11 if fine else 4      # light thrown up the grille: lines that get thinner, and each color runs into the next
                    for j in range(N): q0, q1 = (max(0, s0 + (j * 5 % N - N / 2) * .55) if k else 0), (min(w.L, s1 + (j * 5 % N - N / 2) * .55) if k < parts - 1 else w.L); w.quad(q0, q1, b - .08 + j * 1.12 / N, b - .08 + j * 1.12 / N + (.092 * (1 - j / N) ** .8 + .014) * 11 / N, c, .92)
                    w.quad(s0, s1, b - .42, b - .39, c, .10)
                    for t in np.arange(s0, s1, .8 if fine else 3.2): w.quad(t, t + .05, b, b + 1.0, DARK_METAL, .93)
        if street or main:                                                    # the corner that is washed blue
            n = 11 if main else 9; far = w.L if street else 0
            for k in range(n): s = (w.L - .4 - k * .42) if street else .4 + k * 1.05; w.block(s - .04, s + .04, 1. * st, H, .95, ((BL, V_, BL, ORG, BL, MAG, BL, BL) if main else (BL, BL, V_, BL, W_, BL, V_, BL))[k % 8], .55)
        w.block(-.1, w.L + .1, H - .1, H + .12, 1.0, W_)
        if street:
            w.text("CITY CENTER", w.L * .62, H + .9, 3.0, W_, .3); c = np.array((w.L * .62 + min(q.bounds[0] for q in words("CITY CENTER", 3.0)) - 3.7, H + 1.0))
            for k in range(11): t = math.pi * (k + .5) / 11; w.shape(shapely.Polygon([tuple(c + (math.cos(t + e) * R, math.sin(t + e) * R)) for e, R in ((-.05, 1.), (-.11, 3.4), (.11, 3.4), (.05, 1.))]), ORG, .3)
            y = 7 * st + 1.6; w.text("RUBICON", w.L * .68, y, 1.5, W_, 1.0)
            for k in range(3): t = TAU * k / 3; q = np.array((w.L * .68 - 6.6, y + .75)); w.shape(shapely.LineString([tuple(q + .5 * np.array((math.cos(t + e), math.sin(t + e))) * (1.8 if e else 1.1)) for e in (0, .5, 1.1)]).buffer(.16), GR if k else BL, 1.0)
    return m


def neon(at, turn, z0):
    """The blade sign of Bourbon n' Rye: letters one under the other inside a blue line."""
    m = Mesh(); W, H = .62, 5.55; board = shapely.box(-W, 1.15, W, H).union(shapely.box(-W - .1, H - .5, W + .1, H + .1)).union(shapely.box(-W - .42, 0, W + .42, 1.25)).buffer(-.08).buffer(.08, join_style=3)
    for s in (0, 1):
        first = len(m.v); w = Wall(m, (-5., -.17), (5., -.17), 0.); T = lambda g: shapely.affinity.translate(g, 5., 0)
        w.shape(T(board), BLACK); r = list(shapely.geometry.polygon.orient(board).exterior.coords); [m.face([(p[0], -.17, p[1]), (q[0], -.17, q[1]), (q[0], 0, q[1]), (p[0], 0, p[1])][::-1], NAVY) for p, q in zip(r, r[1:])]
        for e, t in ((.05, .035), (.14, .02)): w.shape(T(board.buffer(-e).difference(board.buffer(-e - t))), BL, .05)
        low = board.intersection(shapely.box(-2, 0, 2, 1.2)).buffer(-.12); w.shape(T(low.difference(low.buffer(-.03))), BL, .05)
        def say(t, x, y, tall, mat=FIL):
            from decals import words
            for g in words(t, tall): c = shapely.union_all(words(t, tall)).centroid.x; g = shapely.affinity.translate(g, 5. + x - c, y); w.shape(g, NAVY, .045); w.shape(g.difference(g.buffer(-.022)), mat, .06)
        for k, c in enumerate("BOURBON"): say(c, 0, H - .78 - k * .485, .40)
        say("ON", 0, 1.42, .24); say("RYE", 0, .36, .55)
        if s: m.v[first:] = [(-x, -y, zz, -nx, -ny, nz, t) for x, y, zz, nx, ny, nz, t in m.v[first:]]
    for h in (1.7, 4.1): m.box(-1.9, -.6, -.05, .05, h, h + .1, NAVY, bottom=True); m.box(-1.9, -.6, -.05, .05, h + .28, h + .34, NAVY, bottom=True)
    t = -math.radians(turn); c, s = math.cos(t), math.sin(t); m.v = [(x * c - y * s + at[0], x * s + y * c + at[1], zz + z0, nx * c - ny * s, nx * s + ny * c, nz, q) for x, y, zz, nx, ny, nz, q in m.v]; return m


# ---------------------------------------------------------------- the railroad
def walking_bridge():
    """The walking bridge over the tracks: a stained beam of concrete, iron rails woven like branches, and posts."""
    m = Mesh(); a, b = np.array((-612., 760.6)), np.array((-668., 774.2)); d = unit(a, b); L = math.dist(a, b); o = np.array((-d[1], d[0])); top = z(-622, 779) + 9.6; q = lambda s, e, h: (*(a + d * s + o * e), top + h); r = random.Random(7)
    for s in (-1, 1):
        f = lambda s0, s1, h0, h1, mat, e=1.9: m.face([q(s0, s * e, h0), q(s1, s * e, h0), q(s1, s * e, h1), q(s0, s * e, h1)][::s], mat)
        f(0, L, -1.35, 0, STAINED); f(0, L, -.05, .10, WEATHERED, 1.98); f(0, L, -1.42, -1.25, DARK_METAL, 1.96)
        for k in range(int(L / 3.6) + 1):
            c = q(k * 3.6, s * 1.8, 0); m.box(c[0] - .1, c[0] + .1, c[1] - .1, c[1] + .1, top, top + (1.75 if k % 2 else 1.35), DARK_METAL)
        for h in (.15, 1.15, 1.22): tube(m, q(0, s * 1.8, h), q(L, s * 1.8, h), .028, .028, DARK_METAL)
        for k in range(int(L / 1.2)):
            s0 = k * 1.2; y0, y1 = r.uniform(.15, 1.15), r.uniform(.15, 1.15); tube(m, q(s0, s * 1.8, y0), q(min(L, s0 + r.uniform(1.6, 3.2)), s * 1.8, y1), .024, .024, DARK_METAL); k % 2 and tube(m, q(s0, s * 1.8, .15), q(min(L, s0 + 1.9), s * 1.8, 1.15), .02, .02, DARK_METAL)
        for k in range(int(L / .5)): tube(m, q(k * .5, s * 1.75, .1), q(k * .5, s * 1.75, 1.18), .006, .006, DARK_METAL)
    m.face([q(0, -1.9, -1.35), q(L, -1.9, -1.35), q(L, 1.9, -1.35), q(0, 1.9, -1.35)][::-1], STAINED); m.face([q(0, -1.9, 0), q(L, -1.9, 0), q(L, 1.9, 0), q(0, 1.9, 0)], PALE)
    for s in (3., L - 4.): c = q(s, 0, 0); m.box(c[0] - 1.8, c[0] + 1.8, c[1] - 1.8, c[1] + 1.8, z(*c[:2]) - 1, top - 1.3, STAINED, bottom=False)
    return m


def tracks(at, reach=170):
    """Rails, ties and the ballast under them."""
    m, stones = Mesh(), Mesh(); here = shapely.Point(at)
    for a in load("segment"):
        if a.get("class") != "standard_gauge": continue
        g = a["g"].intersection(here.buffer(reach))
        for l in getattr(g, "geoms", [g]):
            if l.is_empty or l.geom_type != "LineString" or l.length < 8: continue
            n = max(2, int(l.length / 4)); P_ = [np.array(l.interpolate(l.length * k / n).coords[0]) for k in range(n + 1)]; h = lambda p: z(*p) + .30
            for p, q in zip(P_, P_[1:]):
                d = unit(p, q); o = np.array((-d[1], d[0])); stones.face([(*(p - o * 2.3), h(p) - .5), (*(q - o * 2.3), h(q) - .5), (*(q - o * 1.6), h(q)), (*(p - o * 1.6), h(p))][::-1], BALLAST); stones.face([(*(p + o * 2.3), h(p) - .5), (*(q + o * 2.3), h(q) - .5), (*(q + o * 1.6), h(q)), (*(p + o * 1.6), h(p))], BALLAST); stones.face([(*(p + o * 1.6), h(p)), (*(p - o * 1.6), h(p)), (*(q - o * 1.6), h(q)), (*(q + o * 1.6), h(q))], BALLAST)
                for s in (-.72, .72): tube(m, (*(p + o * s), h(p) + .17), (*(q + o * s), h(q) + .17), .045, .045, STEEL); 
                if here.distance(shapely.Point(p)) < 75:
                    for k in range(7): c = p + (q - p) * (k + .5) / 7; hh = h(c); f = [tuple(c + d * i + o * j) for i, j in ((-.12, -1.3), (.12, -1.3), (.12, 1.3), (-.12, 1.3))]; f = f if shapely.Polygon(f).exterior.is_ccw else f[::-1]; m.prism(f, hh - .1, hh + .09, BRONZE)
    return m, stones


def tuft(m, p, r):
    """Dry grass and weeds, a few stalks that lean apart."""
    h, g = r.uniform(.35, 1.25), z(*p); mat = r.choice((BRUSH, BRUSH, HEDGE))
    for _ in range(26): a = r.random() * TAU; e = r.uniform(.1, .45) * h; q = np.array(p) + np.array((math.cos(a), math.sin(a))) * r.uniform(0, .25); t = q + np.array((math.cos(a), math.sin(a))) * e; o = np.array((-math.sin(a), math.cos(a))) * .022; f = [(*(q - o), g - .05), (*(q + o), g - .05), (*t, g + h * r.uniform(.7, 1.1))]; m.face(f, mat); m.face(f[::-1], mat)


def railside(at):
    """Gravel from the tracks up to where he stood, and the dry brush along it."""
    here = shapely.Point(at); R = shapely.union_all([a["g"].intersection(here.buffer(90)) for a in load("segment") if a.get("class") == "standard_gauge"]); g = R.buffer(6).union(shapely.LineString([at, tuple(shapely.ops.nearest_points(R, here)[0].coords[0])]).buffer(5)); g = max(getattr(g, "geoms", [g]), key=lambda q: q.area).simplify(.6)
    world("gravel", engineering.paved(Mesh(), g, z, .12, BALLAST), n=4, reach=1, longest=6); engineering.bare(g); m = Mesh(); r = random.Random(6); d = unit((-618, 783), (-660, 697)); o = np.array((d[1], -d[0]))
    for k in range(6500):                                                                    # loose stones where he stood, smaller and thinner farther off
        s = 1.2 + 24 * r.random() ** 1.7; p = np.array(at) + d * s + o * r.uniform(-.75, .75) * (s + 2)
        if not g.contains(shapely.Point(p)): continue
        e = r.uniform(.018, .045) * (1 + s * .03); a = r.random() * TAU; h = z(*p) + .12; q = [(p[0] + e * r.uniform(.7, 1.2) * math.cos(a + t), p[1] + e * r.uniform(.7, 1.2) * math.sin(a + t), h - .01) for t in (0, 2.1, 4.2)]; top = (*(p + (r.uniform(-.3, .3) * e, r.uniform(-.3, .3) * e)), h + e * r.uniform(.45, .9)); mat = r.choice((BALLAST, BALLAST, BALLAST, TAN, DARK_METAL))
        for i in range(3): m.face([q[i], q[(i + 1) % 3], top], mat)
    world("stones", m, big=True, n=1, reach=.3); m = Mesh(); r = random.Random(6)
    for k in range(420):
        s = r.uniform(0, 80); d = unit((-634, 723), (-700, 575)); o = np.array((-d[1], d[0])); side_ = r.choice((1, 1, -1)); p = np.array(at) + d * (s + 3) + o * (r.uniform(1.5, 13) if side_ > 0 else -r.uniform(20, 30))
        if R.distance(shapely.Point(p)) > 3.4: tuft(m, p, r)
    world("brush", m, n=4, reach=1)


def pylons():
    """Steel poles with three pairs of arms, and the wires between them."""
    m = Mesh(); T = [(-634, 723), (-700, 575), (-583, 778), (-544, 829)]; top = [z(*p) for p in T]; line = [(1, 0), (0, 2), (2, 3)]
    for (x, y), g in zip(T, top):
        m.lathe([(.42, g - .5), (.16, g + 27)], 10, STEEL, x, y); d = unit((-634, 723), (-700, 575)); o = np.array((-d[1], d[0]))
        for h, w in ((16.5, 2.9), (20., 3.4), (23.5, 2.7)):
            for s in (-1, 1): e = np.array((x, y)) + o * s * w; tube(m, (x, y, g + h), (*e, g + h + .8), .10, .05, STEEL); tube(m, (*e, g + h + .8), (*e, g + h - .7), .06, .04, PALE)
    for i, j in line:
        d = unit((-634, 723), (-700, 575)); o = np.array((-d[1], d[0]))
        for h, w in ((15.8, 2.9), (19.3, 3.4), (22.8, 2.7)):
            for s in (-1, 1): wire(m, (*(np.array(T[i]) + o * s * w), top[i] + h), (*(np.array(T[j]) + o * s * w), top[j] + h), 2.6)
    return m


def wire(m, a, b, sag=1., r=.014, n=8):
    a, b = np.array(a, float), np.array(b, float); at = lambda t: tuple(a + (b - a) * t - np.array((0, 0, sag * 4 * t * (1 - t)))); [tube(m, at(k / n), at((k + 1) / n), r, r, BLACK) for k in range(n)]


# ---------------------------------------------------------------- the avenue
def avenue():
    """Poles with wires and lamps along Upper and Limestone, looking south, and the fire station."""
    W = [a for a in load("segment") if name(a) in ("South Limestone", "South Upper Street") and a["g"].distance(shapely.Point(-330, 660)) < 260]; line = shapely.LineString([(-325, 739), (-334, 696), (-336, 663), (-350, 600), (-385, 505), (-420, 410), (-455, 320)]); real = shapely.union_all([a["g"] for a in W]); L, m = [], Mesh(); prev = {}
    for k, s in enumerate(np.arange(26, line.length, 34)):
        p = np.array(line.interpolate(s).coords[0]); q = np.array(real.interpolate(real.project(shapely.Point(p))).coords[0]) if real.geom_type == "LineString" else np.array(shapely.ops.nearest_points(real, shapely.Point(p))[0].coords[0]); p = q if math.dist(p, q) < 25 else p; d = unit(p, line.interpolate(s + 4).coords[0]); o = np.array((d[1], -d[0]))
        for side_ in (-1, 1):
            if side_ < 0 and k % 2: continue
            e = p + o * side_ * -9.2; turn = math.degrees(math.atan2(*(p - e))); L.append((round(float(e[0]), 1), round(float(e[1]), 1), turn, 1, 0)); c = p + (e - p) * .7; sodium(*c, k=.22); g = z(*e)
            if side_ in prev:
                for h, w in ((10.42, -1.), (10.42, 0.), (10.42, 1.), (8.6, 0.), (7.9, .1), (7.3, 0.)): wire(m, (*(prev[side_][0] + o * 0 + d * 0 + np.array((w * .8, 0))), prev[side_][1] + h), (*(e + np.array((w * .8, 0))), g + h), 1.1 if h < 9 else .8, .018)
            prev[side_] = (e, g)
        if k % 2 == 0 and k: wire(m, (*(p + o * 9.2), z(*p) + 9.6), (*(p - o * 9.2), z(*p) + 9.6), .6, .016)
    many("wood-pole", L, cobra(), cobra(False)); world("street-wires", m, n=2, reach=1); return line


def fire_station():
    a = next(q for q in load("building") if name(q).startswith("Fire Station")); m = Mesh(); ring = outline(a["g"], 0, .6); z0 = float(np.percentile([z(*p) for p in ring], 30)); AREAS.append([[round(v, 1) for v in p] for p in ring])
    for w in walls(m, ring, z0):
        holes = []
        if w.L > 6:
            n = max(1, round(w.L / 5.4))
            for k in range(n): c = (k + .5) * w.L / n; g = shapely.box(c - 1.8, 0, c + 1.8, 3.6); holes.append(g); w.reveal(g, .3, UK_BRICK, SIGN); [w.quad(c - 1.8, c + 1.8, h, h + .06, WHITE, -.26) for h in (.9, 1.8, 2.7)]
        w.pierced(holes, -2, 5.2, UK_BRICK); w.block(0, w.L, 3.9, 4.15, .06, PALE); w.block(0, w.L, 4.9, 5.25, .12, PALE)
    roof(m, ring, z0 + 5.2, ASPHALT); return m


def lexington():
    """Everything of the story but the tower of Memorial Hall. Returns what goes to done()."""
    SPOTS[:] = [(s["x"], s["y"]) for s in CFG["spots"]]; P_ = [np.array(s) for s in SPOTS]; m, ring, g = hilton(); AREAS.append([[round(v, 1) for v in p] for p in ring]); K = dict(longest=0, n=12, reach=6)
    place_block("hilton", m, None, **K); place_block("hyatt", hyatt(), None, **K); world("skyway", skyway(), n=4, reach=2); place_block("city-center", city_center(), city_center(False), n=6, reach=3); fronts(105, FRONTS, OWN, spots=[tuple(p) for p in P_[:3]], far=260, lit=.08)
    world("neon", neon(NEON, 139, z(502, 1515) + 4.6), n=6, reach=2)
    world("hilton-sign", blade("Hilton", (263., 1753.6), 50, z(263, 1754) + 4.4), n=4, reach=1)
    m = Mesh()
    for a, b in (((270, 1753), (288, 1767)), ((255, 1771), (270, 1753)), ((272, 1784), (288, 1767)), ((255, 1771), (272, 1784)), ((497, 1500), (512, 1513))): crossing(m, a, b)
    world("crosswalks", m, n=1, reach=1, longest=2)
    many("signal-red", [(284.6, 1759.6, 230, 1, 0), (209, 1693, 230, 1, 0), (260, 1777, 320, 1, 0)], signal(), signal(9, R_, False), n=6, reach=1); many("signal-green", [(134, 1623, 230, 1, 0)], signal(9, GR), signal(9, GR, False), n=6, reach=1)
    # lamps along the streets around the three stops
    L = []
    for a, b, gap in (((275, 1768), (118, 1632), 27), ((275, 1768), (447, 1572), 27), ((447, 1572), (560, 1445), 24), ((198, 1704), (280, 1610), 30), ((275, 1768), (213, 1838), 27), ((275, 1768), (339, 1826), 27), ((517, 1494), (455, 1435), 24)):
        d = unit(a, b); o = np.array((-d[1], d[0]))
        for s in np.arange(15, math.dist(a, b), gap):
            for side_ in (-1, 1): p = np.array(a) + d * s + o * side_ * 9.4; L.append((round(p[0], 1), round(p[1], 1), 0, 1, 0))
    solid = shapely.union_all([q["g"] for q in load("building") if q["g"].distance(shapely.Point(380, 1600)) < 400]); L = [p for p in L if solid.distance(shapely.Point(p[:2])) > .8 and all(math.dist(p[:2], c) > 3.2 for c in P_)]; many("lantern", L, lamp_post(), lamp_post(False), few=30); [warm(p[0], p[1], 4.5, .62, 24) for p in L]; LAMPS.append([155, 1668, 6, 3.4, .7, 6.2, 34]); LAMPS.append([519, 1462, 9, 1.6, 1.3, 3.4, 40]); LAMPS.append([506, 1517, 5, .5, 1.1, 2.6, 13]); LAMPS.append([266, 1761, 5, 2.6, 1.9, 1.0, 22])
    # traffic: the red sedan that crosses, cars with their lights on, tail lights going up the hill
    def tail(m): m.v = [(*p[:6], R_) if p[6] == RED and p[1] < -2.2 else p for p in m.v]; return m
    def drive(a, b, side_, gap, seed, start=8):
        d = unit(a, b); o = np.array((d[1], -d[0])); h = math.degrees(math.atan2(*d)); r = random.Random(seed); return [(*(np.array(a) + d * (s + r.uniform(-2, 2)) + o * side_), h % 360, 1, .06) for s in np.arange(start, math.dist(a, b), gap)]
    warm(266.5, 1758.5, 5.2, 1.9, 17); up, down = (198, 1704), (-60, 1472)
    A = drive((268, 1762), (198, 1704), 2., 9, 1, 14) + drive(up, down, 2., 9, 2) + drive(up, down, 5.2, 11, 3); B = drive(down, up, 2., 13, 4) + drive(down, up, 5.2, 17, 5); C_ = drive((447, 1572), (285, 1757), 4.6, 21, 6) + drive((275, 1768), (213, 1838), 4., 14, 7)
    # The dark red saloon car of his photo, driving to the right. A computer shows it just past the photo's right edge, a phone, where the photo is as wide as the screen, right where it was.
    f, r = (np.array((math.sin(math.radians(a)), math.cos(math.radians(a)))) for a in (230, 320)); red = P_[0] + f * 8.6 + r * 6.6; full, plain = tail(square_car(PAINT(12), glint=PAINT(9), lens=PAINT(11))), tail(square_car(PAINT(12), glint=PAINT(9), lens=PAINT(11))); plain.v = [(x, y - 5.6, *q) for x, y, *q in plain.v]
    many("red-sedan", [(red[0], red[1], 319, 1, .02)], full, plain, reach=5); C_ = [p for p in C_ if math.dist(p[:2], red) > 20]
    many("going", [p for p in A if math.dist(p[:2], (281, 1770)) > 9][::2], tail(car(DARK)), tail(car(DARK, False)), few=8); many("going-b", [p for p in A if math.dist(p[:2], (281, 1770)) > 9][1::2], tail(car(WHITE)), tail(car(WHITE, False)), few=8); many("coming", B[::2] + C_[::2], car(BRIGHT, True, True), car(BRIGHT, False, True), few=8); many("coming-b", B[1::2] + C_[1::2], car(DARK, True, True), car(DARK, False, True), few=8)
    # the railroad
    world("walking-bridge", walking_bridge(), n=12, reach=3); m, st = tracks(P_[3]); world("rails", m, n=6, reach=1); world("ballast", st, n=4, reach=1); railside(P_[3]); AREAS.append([[-630, 753], [-608, 753], [-608, 776], [-630, 776]]); AREAS.append([[-672, 764], [-648, 764], [-648, 784], [-672, 784]]); world("pylons", pylons(), n=2, reach=1); near_ = Mesh(); r = random.Random(2)
    for a in load("building"):
        q = a["g"]
        for s, reach_ in ((P_[3], 130), (P_[4], 170)):
            if q.geom_type == "Polygon" and 52 < q.area < 420 and q.distance(shapely.Point(-622, 779)) > 24 and q.distance(shapely.Point(-660, 774)) > 14 and q.distance(shapely.Point(s)) < reach_ and not name(a): R = [tuple(p[:2]) for p in q.simplify(1.).exterior.coords[:-1]]; [turf.house(near_, p, float(np.percentile([z(*v) for v in p], 35)), r, q.distance(shapely.Point(s)) < 70, brick=0. if s is P_[3] else .5) for p in turf.parts(R)]; AREAS.append([[round(v, 1) for v in p[:2]] for p in q.exterior.coords]); break
    world("old-houses", near_, n=8, reach=4); sodium(-655, 742, 9, .5); sodium(-600, 735, 9, .5)
    memorial_hall(globals(), LAMPS)
    line = avenue(); d2 = lambda s, side_: (lambda p, q: np.array(p) + np.array((unit(p, q)[1], -unit(p, q)[0])) * side_)(line.interpolate(s).coords[0], line.interpolate(s + 3).coords[0]); m = Mesh()
    for s in range(6, 190, 3): [flat(m, d2(s, e), d2(s + 3.02, e), .11, z, 51) for e in (-.14, .14)]
    world("yellow-lines", m, n=1, reach=1, longest=2); world("fire-station", fire_station(), n=10, reach=4); d = lambda s, side_: (lambda p, q: (*(np.array(p) + np.array((unit(p, q)[1], -unit(p, q)[0])) * side_), math.degrees(math.atan2(*unit(p, q)))))(line.interpolate(s).coords[0], line.interpolate(s + 3).coords[0])
    many("south", [(*d(s, 2.4)[:2], d(s, 2.4)[2], 1, .06) for s in (120, 131, 175, 214, 260)], tail(car(DARK)), tail(car(DARK, False))); many("north", [(*d(s, -2.4)[:2], d(s, -2.4)[2] + 180, 1, .06) for s in (104, 150, 196, 240)], car(BRIGHT, True, True), car(BRIGHT, False, True))
    # trees and thicket along the cutting, taller on the right as he saw it
    rail = shapely.union_all([a["g"] for a in load("segment") if a.get("class") == "standard_gauge"]); solid = shapely.union_all([a["g"] for a in load("building") if a["g"].distance(shapely.Point(P_[3])) < 260]); T = []; r = random.Random(12); d = unit((-634, 723), (-700, 575)); o = np.array((d[1], -d[0]))
    for k in range(170):
        s_, right = r.uniform(22, 210), r.random() < .6; q = P_[3] + d * s_ + o * (r.uniform(9, 34) if right else -r.uniform(17, 40)); t = shapely.Point(q)
        if rail.distance(t) > 6.5 and solid.distance(t) > 4 and all(math.dist(q, b[:2]) > 4.2 for b in T): h = r.uniform(6, 13) if right else r.uniform(5, 11); T.append((float(q[0]), float(q[1]), h, h * r.uniform(.7, .95)))
    av = [a["g"] for a in load("segment") if a["g"].distance(shapely.Point(-335, 670)) < 200 and a.get("class") != "standard_gauge"]; av = shapely.union_all(av)
    for s in np.arange(16, 230, 4.6):      # the dark trees on both sides of the avenue
        for side_ in (-1, 1):
            q = d2(s, side_ * r.uniform(12.5, 23)); t = shapely.Point(q); h = r.uniform(7, 12.5)
            if av.distance(t) > 5.4 and math.dist(q, P_[4]) > 13 and all(math.dist(q, b[:2]) > 4.2 for b in T): T.append((float(q[0]), float(q[1]), h, h * r.uniform(.75, 1.)))
    for x, y, h in ((-296.5, 463.5, 15), (-287.5, 446.5, 16.5), (-284., 441., 14), (-303., 470., 13)): T.append((x, y, h, h * .8))      # and the two that frame the tower
    print("trees at the tracks and the avenue", len(T))
    return dict(grove=[[round(x, 2), round(y, 2), round(h, 1), round(w, 1), round(float(z(x, y)), 2)] for x, y, h, w in T], clear=[[[-266, 476], [-286, 478], [-322, 456], [-300, 428], [-268, 456], [-266, 476]]], rich=dict(paints=LEX_PAINTS, lamps=[[float(v) for v in p] for p in LAMPS], strings=[], floods=[[-311.6, 441.7, 52, 36, .035, .011, .002, 1.7, .56, .06]]))


def blade(text, at, turn, z0):
    """A dark blade sign with letters one under the other, read from both sides."""
    m = Mesh(); from decals import words; H = len(text) * .62 + .3; m.box(-.42, .42, -.08, .08, 0, H, BLACK, bottom=True)
    for s in (0, 1):
        first = len(m.v); w = Wall(m, (-5., -.08), (5., -.08), 0.)
        for k, c in enumerate(text): G = words(c, .46); x = shapely.union_all(G).centroid.x; [w.shape(shapely.affinity.translate(g, 5. - x, H - .66 - k * .62), W_, .02) for g in G]
        if s: m.v[first:] = [(-x, -y, zz, -nx, -ny, nz, t) for x, y, zz, nx, ny, nz, t in m.v[first:]]
    t = -math.radians(turn); c, s = math.cos(t), math.sin(t); m.v = [(x * c - y * s + at[0], x * s + y * c + at[1], zz + z0, nx * c - ny * s, nx * s + ny * c, nz, q) for x, y, zz, nx, ny, nz, q in m.v]; return m


LEX_PAINTS = [*turf.FIELD_PAINTS]; LEX_PAINTS[12] = [.165, .006, .010, 1]; LEX_PAINTS[1] = [.40, .22, .03, .1]; LEX_PAINTS[4] = [.135, .118, .100, .1, 3]; LEX_PAINTS[13] = [.030, .013, .009, 0, 1]; LEX_PAINTS[5] = [.02, .085, .045, .3]; LEX_PAINTS[6] = [.02, .06, .15, .5]; LEX_PAINTS[7] = [.125, .100, .080, .1, 3]; LEX_PAINTS[2] = [.115, .098, .040, .02]; LEX_PAINTS[8] = [.215, .195, .172, .05, 42]
