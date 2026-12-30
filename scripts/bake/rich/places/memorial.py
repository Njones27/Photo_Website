"""Memorial Hall of the University of Kentucky after his photo: a hall of brick with a pale cornice, and the tower with clocks, louvers, a glazed lantern and a small dome, lit in amber."""
from kit import *
from places.city import block, place_block, soften
from facades import Wall, walls, arched
from uk_paints import UK_BRICK, FRAME

HALL = [(-323.2, 444.6), (-292.0, 406.5), (-279.9, 416.3), (-312.7, 453.4)]


def cornice(m, ring, z0, tall, out, mat=WARM, teeth=True):
    """Steps of stone around a ring, wider toward the top, with small blocks under the widest."""
    for k, (a, b, o) in enumerate(((0, .30, .25), (.30, .62, .45), (.62, 1., 1.))):
        for w in walls(m, ring, z0): e = out * o; w.block(-e, w.L + e, a * tall, b * tall, e, mat, 0)
    if teeth:
        for w in walls(m, ring, z0):
            n = int(w.L / .62)
            for i in range(n): s = (i + .5) * w.L / n; w.block(s - .11, s + .11, .40 * tall, .62 * tall, out * .82, mat, out * .4)


def ringed(r, n, turn=0.): return [(r * math.cos(turn + TAU * k / n), r * math.sin(turn + TAU * k / n)) for k in range(n)]


def urn(m, x, y, z0, s=1., mat=WARM): m.lathe([(.26 * s, z0), (.26 * s, z0 + .25 * s), (.10 * s, z0 + .40 * s), (.30 * s, z0 + .75 * s), (.30 * s, z0 + .95 * s), (.08 * s, z0 + 1.15 * s), (.12 * s, z0 + 1.35 * s), (0, z0 + 1.75 * s)], 10, mat, x, y)


def tower(fine=True):
    """The tower around its own middle, its sides toward the four walls of the hall, from the ground up."""
    m = Mesh(); sq = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]; T = lambda z0: walls(m, sq(3.9), z0)
    for w in T(0):                                                          # brick, with a clock on each side
        w.quad(0, w.L, 0, 21.4, UK_BRICK); c = np.array((w.L / 2, 18.0)); disc = lambda r, n=40: shapely.Polygon([tuple(c + r * np.array((math.cos(t), math.sin(t)))) for t in np.linspace(0, TAU, n, endpoint=False)])
        w.shape(disc(1.75).difference(disc(1.32)), WARM, .16); w.reveal(disc(1.75), .16, WARM, None, .16); w.shape(disc(1.32), GLASS, .06); w.shape(disc(1.22).difference(disc(1.12)), WARM, .09); w.shape(disc(.62), HONED, .08)
        for k in range(12): t = TAU * k / 12; u = np.array((math.cos(t), math.sin(t))); w.shape(shapely.LineString([tuple(c + u * .74), tuple(c + u * 1.06)]).buffer(.07, cap_style=2), WARM, .10)
        for t, l in ((2.45, .95), (-1.45, .62)): u = np.array((math.cos(t), math.sin(t))); w.shape(shapely.LineString([tuple(c - u * .15), tuple(c + u * l)]).buffer(.05), DARK, .13)
        for t in range(4): u = np.array((math.cos(t * TAU / 4), math.sin(t * TAU / 4))); q = c + u * 1.62; w.shape(shapely.box(q[0] - .24, q[1] - .30, q[0] + .24, q[1] + .30), WARM, .24)
    cornice(m, sq(3.9), 21.4, 1.35, 1.05); lid(m, sq(4.9), 22.75, WARM); [urn(m, x * 4.35, y * 4.35, 22.75, 1.15) for x in (-1, 1) for y in (-1, 1)]
    H = 3.05; m.prism(sq(H + .25), 22.75, 23.6, WARM)
    for w in walls(m, sq(H), 23.6):                                         # columns beside an arch with louvers, a pediment over each side
        g = arched(w.L / 2, .5, 2.0, 3.1, 1.0, 14); w.reveal(g, .45, WARM, DARK); w.pierced([g], 0, 6.2, WARM); w.ring(g, .22, .10, WARM, .5); [w.block(w.L / 2 - .98, w.L / 2 + .98, .62 + k * .30, .70 + k * .30, -.12, WEATHERED, -.4) for k in range(12)]
        w.shape(shapely.box(w.L / 2 - .2, 4.45, w.L / 2 + .2, 5.05), WARM, .2)
        for s in (.42, 1.5, w.L - 1.5, w.L - .42): x, y, _ = w.at(s, 0, .16); m.lathe([(.34, 23.6), (.34, 23.85), (.27, 23.95), (.24, 29.0), (.33, 29.25), (.38, 29.45), (.38, 29.6)], 12 if fine else 6, WARM, x, y)
        P_ = shapely.Polygon([(-.55, 7.2), (w.L + .55, 7.2), (w.L / 2, 9.0)]); w.shape(P_, WARM, .10)
        for a, b in (((-.75, 7.15), (w.L / 2, 9.15)), ((w.L / 2, 9.15), (w.L + .75, 7.15))):
            u, v = np.array(a), np.array(b); f = [w.at(*u, .75), w.at(*v, .75), w.at(v[0], v[1] + .32, .75), w.at(u[0], u[1] + .32, .75)]; m.face(f, WARM); m.face([w.at(u[0], u[1] + .32, .75), w.at(v[0], v[1] + .32, .75), w.at(v[0], v[1] + .32, -2.), w.at(u[0], u[1] + .32, -2.)], WARM); m.face([w.at(*u, 0), w.at(*v, 0), w.at(*v, .75), w.at(*u, .75)], WARM)
    cornice(m, sq(H), 29.6, 1.2, .8); lid(m, sq(H + .7), 30.8, WARM); [urn(m, x * 3.5, y * 3.5, 30.8, 1.) for x in (-1, 1) for y in (-1, 1)]
    r8 = ringed(2.25, 8, math.pi / 8); m.prism(ringed(2.5, 8, math.pi / 8), 30.8, 33.2, WARM)
    for w in walls(m, r8, 33.2):                                            # eight sides with tall windows, blue from within
        g = arched(w.L / 2, .35, .98, 2.4, .49, 12); w.pierced([g], 0, 4.2, WARM); w.reveal(g, .22, WARM, 45); [w.shape(shapely.box(w.L / 2 - .5 + .25 * k - .018, .35, w.L / 2 - .5 + .25 * k + .018, 3.3).intersection(g), WARM, -.18) for k in (1, 2, 3)]; [w.shape(shapely.box(w.L / 2 - .5, .35 + .42 * k - .018, w.L / 2 + .5, .35 + .42 * k + .018).intersection(g), WARM, -.18) for k in range(1, 7)]
        w.block(-.10, .16, 0, 4.2, .14, WARM); w.block(w.L - .16, w.L + .10, 0, 4.2, .14, WARM)
    cornice(m, r8, 37.4, .85, .5); lid(m, ringed(2.7, 8, math.pi / 8), 38.25, WARM); [urn(m, x, y, 38.25, .72) for x, y in ringed(2.4, 8, math.pi / 8)]
    n = 24 if fine else 12; m.lathe([(1.7, 38.25), (1.7, 39.2), (1.55, 39.3)], n, WARM); m.lathe([(.98, 39.3), (.98, 42.3)], n, DARK)
    for x, y in ringed(1.32, 8, .39): m.lathe([(.21, 39.3), (.17, 39.5), (.15, 42.0), (.22, 42.3)], 8, WARM, x, y)
    m.lathe([(1.45, 42.3), (1.5, 42.7), (1.75, 42.85), (1.8, 43.15), (1.45, 43.2)], n, WARM); m.dome(1.42, 43.2, 1.25, n, DARK_METAL, 0, 0, 6); m.lathe([(.22, 44.4), (.14, 44.8), (.26, 45.0), (.10, 45.3), (.03, 45.7), (0, 47.4)], 8, DARK_METAL); return m


def memorial_hall(kit, lamps):
    """Puts the hall and its tower where they stand."""
    a = next(q for q in load("building") if name(q) == "Memorial Hall"); AREAS.append([[round(v, 1) for v in p] for p in outline(a["g"], 0, .4)]); z0 = float(np.percentile([z(*p) for p in a["g"].exterior.coords], 30)); m = Mesh(); ring = outline(shapely.Polygon(HALL), 0, .1)
    for w in walls(m, ring, z0):
        n = max(1, round(w.L / 5.2)); holes = []
        for k in range(n): g = arched((k + .5) * w.L / n, 2.6, 2.3, 3.6, 1.15, 16); holes.append(g); w.reveal(g, .3, WARM, SIGN_ if k % 3 == 1 else GLASS); w.ring(g, .26, .08, WARM, 2.6); [w.shape(shapely.box((k + .5) * w.L / n + d - .03, 2.6, (k + .5) * w.L / n + d + .03, 7.6).intersection(g), WARM, -.25) for d in (-.58, 0, .58)]; [w.shape(shapely.box((k + .5) * w.L / n - 1.2, h, (k + .5) * w.L / n + 1.2, h + .06).intersection(g), WARM, -.25) for h in (3.5, 4.4, 5.3, 6.2)]
        w.pierced(holes, -2, 10.6, UK_BRICK); w.block(0, w.L, -2, 1.1, .12, PALE)
    cornice(m, ring, z0 + 10.6, 1.3, .8); g = shapely.Polygon(ring); u = np.array(HALL[1]) - np.array(HALL[0]); u /= np.hypot(*u); c = np.array(g.centroid.coords[0]); R = [np.array(p) for p in ring]; L = math.dist(HALL[0], HALL[1]) / 2; v = np.array((-u[1], u[0])); hw = math.dist(HALL[1], HALL[2]) / 2 + .6; zr = z0 + 11.9
    for s in (1, -1): f = [(*(c - u * L + v * hw * s), zr), (*(c + u * L + v * hw * s), zr), (*(c + u * L), zr + 4.2), (*(c - u * L), zr + 4.2)]; q = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); m.face(f if q[2] > 0 else f[::-1], SLATE)
    for s in (1, -1): f = [(*(c + u * L * s - v * hw), zr), (*(c + u * L * s + v * hw), zr), (*(c + u * L * s), zr + 4.2)]; q = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); m.face(f if q[:2] @ u * s > 0 else f[::-1], WARM)
    place_block("memorial-hall", m, None, longest=0, n=16, reach=5); t = c - u * (L - 9.5); turn = 90 - math.degrees(math.atan2(u[1], u[0])); one("memorial-tower", float(t[0]), float(t[1]), z0, turn, tower(), tower(False), n=20, reach=4, longest=2.5); return t


SIGN_ = 49
