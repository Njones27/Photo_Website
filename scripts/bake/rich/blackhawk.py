"""A UH-60M Black Hawk from its published size (15.3 m of body, rotor of 16.4 m, 3.76 m to the rotor head) and Nathan's photos of 675 and 644
on the field. Nose to the north, wheels at height 0, the main rotor over the middle. OLIVE and the paints come from meshes.py."""
import math
import numpy as np, shapely
from uk_paints import *
from landmarks import tube
from fighter import curve
from decals import Skin, words, bar

MAST = 5.3                                   # metres from the nose to the rotor
Y = lambda s: MAST - s
#        s    half width, belly, widest at, top, how square
BODY = [(.00, .03, 1.31, 1.35, 1.39, 2.0), (.06, .24, 1.17, 1.35, 1.52, 2.1), (.20, .50, .96, 1.35, 1.66, 2.2), (.45, .73, .80, 1.34, 1.79, 2.3), (.85, .89, .67, 1.32, 1.88, 2.5), (1.35, 1.03, .55, 1.30, 1.97, 2.7), (1.62, 1.07, .51, 1.31, 2.02, 2.8), (2.0, 1.11, .48, 1.33, 2.24, 3.0),
        (2.6, 1.15, .46, 1.36, 2.57, 3.3), (3.0, 1.17, .45, 1.38, 2.62, 3.5), (4.0, 1.18, .45, 1.42, 2.56, 4.0), (5.5, 1.18, .45, 1.45, 2.50, 4.2), (7.2, 1.18, .46, 1.46, 2.48, 4.2), (8.0, 1.12, .54, 1.50, 2.44, 3.8), (8.8, .92, .73, 1.57, 2.36, 3.2),
        (10., .63, .98, 1.62, 2.24, 2.6), (11.5, .45, 1.19, 1.66, 2.12, 2.3), (13., .34, 1.33, 1.68, 2.03, 2.1), (14.2, .24, 1.46, 1.71, 1.97, 2.0), (14.7, .06, 1.66, 1.76, 1.86, 2.0)]
DECK = [(2.75, .05, 2.40, 2.45, 2.58, 2.0), (3.0, .36, 2.40, 2.45, 2.72, 2.2), (3.5, .54, 2.40, 2.45, 2.90, 2.5), (4.2, .62, 2.35, 2.45, 3.02, 2.6), (5.3, .64, 2.35, 2.45, 3.06, 2.6), (6.6, .60, 2.3, 2.42, 3.00, 2.5), (7.8, .48, 2.2, 2.38, 2.90, 2.4), (8.8, .30, 2.1, 2.3, 2.70, 2.2), (9.6, .06, 2.1, 2.2, 2.34, 2.0)]


def foil(m, a, b, c, d, thick, mat, n=2, prof=((0, .0), (.03, .42), (.12, .8), (.33, 1.), (.65, .72), (1, .06)), tip=True):
    """A blade or fin. a, b: front and back of its root, c, d: front and back of its tip. thick: metres, at the root and at the tip."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d)); up = np.cross(b - a, c - a); up /= np.linalg.norm(up); rows = []
    for t in np.linspace(0, 1, n):
        f, e = a + (c - a) * t, b + (d - b) * t; h = (thick[0] + (thick[1] - thick[0]) * t) / 2; rows.append([f + (e - f) * u + up * h * k for u, k in prof] + [f + (e - f) * u - up * h * k for u, k in prof[::-1]])
    grid(m, rows, mat); tip and m.face([tuple(p) for p in rows[-1]], mat); tip and m.face([tuple(p) for p in rows[-1][::-1]], mat)


def grid(m, rows, mat):
    P = np.array(rows, float); mid = P.mean((0, 1)); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
    if (N * (P - P.mean(1, keepdims=True))).sum() < 0: N = -N
    n, k = P.shape[:2]; F = []
    for i in range(n - 1):
        for j in range(k - 1):
            a, b, c, d = i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j; q = np.cross(P[i, j + 1] - P[i, j], P[i + 1, j + 1] - P[i, j]); F += [(a, b, c), (a, c, d)] if q @ N[i, j] > 0 else [(a, c, b), (a, d, c)]
    m.add([tuple(p) for p in P.reshape(-1, 3)], [tuple(p) for p in N.reshape(-1, 3)], F, mat)


def wheel(m, x, s, r, w, fine):
    n = 20 if fine else 10; prof = [(.0, -w / 2 + .03), (r * .55, -w / 2 + .03), (r * .6, -w / 2), (r * .92, -w / 2), (r, -w / 2 + .05), (r, w / 2 - .05), (r * .92, w / 2), (r * .6, w / 2), (r * .55, w / 2 - .03), (0, w / 2 - .03)]
    for i, (p, q) in enumerate(zip(prof, prof[1:])): grid(m, [[(x + h, Y(s) + a * math.cos(t), r + a * math.sin(t)) for t in np.linspace(0, math.tau, n + 1)] for a, h in (p, q)], OLIVE if i in (0, 8) else RUBBER)


def rotor(m, fine, turn=.55, flying=False):
    z = 3.50; o = np.array((0, 0, z)); ax = lambda t: np.array((math.sin(t), math.cos(t), 0)); n = 12 if fine else 6
    m.lathe([(.20, 2.95), (.20, 3.02), (.145, 3.06), (.145, 3.34), (.19, 3.36), (.19, 3.45)], n * 2, STEEL if fine else OLIVE); m.lathe([(.30, 3.10), (.34, 3.13), (.34, 3.19), (.30, 3.22)], n * 2, DARK); m.lathe([(.30, 3.44), (.36, 3.48), (.36, 3.60), (.20, 3.68), (.12, 3.76), (0, 3.77)], n * 2, DARK)
    for k in range(4):
        t = turn + k * math.pi / 2; d = ax(t); e = np.array((d[1], -d[0], 0)); lift = (lambda r: .055 * r - .0012 * r * r) if flying else (lambda r: .035 * r - .0082 * r * r); p = lambda r, c=0., h=0.: o + d * r + e * c + np.array((0, 0, .05 + lift(r) + h))
        tube(m, tuple(p(.2)), tuple(p(.72)), .22, .20, DARK); tube(m, tuple(p(.70)), tuple(p(1.28)), .14, .15, DARK)
        if fine:
            for c in (-.17, .17): tube(m, tuple(p(.42, c, .05)), tuple(p(.95, c * .8, .04)), .055, .05, DARK_METAL)
            tube(m, tuple(o + d * .34 + e * .30 + np.array((0, 0, -.30))), tuple(p(.62, .26)), .045, .045, STEEL); tube(m, tuple(p(.62, .26)), tuple(p(.70, .05)), .07, .07, DARK)            # pitch link and horn
            q = t + math.pi / 4; f = ax(q); tube(m, tuple(o + f * .15 + np.array((0, 0, .20))), tuple(o + f * .58 + np.array((0, 0, .20))), .09, .05, DARK); m.lathe([(.0, z + .14), (.085, z + .14), (.085, z + .26), (.0, z + .26)], 8, DARK, *(o + f * .60)[:2])          # the weights that take the shake out of the head
            Q = [p(.55, .1, .10), p(.62, .16, .22), p(.80, .13, .24), p(.95, .05, .12)]; [tube(m, tuple(a), tuple(b), .02, .02, DARK) for a, b in zip(Q, Q[1:])]
        R = [1.22, 1.6, 2.3, 3.2, 4.1, 5.0, 5.9, 6.8, 7.72, 8.0, 8.18] if fine else [1.25, 2.4, 4.4, 6.4, 7.75, 8.18]; rows = []
        for r in R:
            back = .0 if r < 7.7 else (r - 7.72) * .52; ch = .30 if r < 1.4 else .53 if r < 7.9 else .47 if r < 8.1 else .30; tw = math.radians(9 - 11 * (r - 1.2) / 7) * .8; f, b = p(r, .15 - back), p(r, .15 - back - ch); f[2] += math.sin(tw) * ch * .3; b[2] -= math.sin(tw) * ch * .7
            up = np.array((0, 0, 1.)); pr = ((0, 0), (.02, .45), (.10, .85), (.30, 1), (.65, .66), (1, .05)) if fine else ((0, 0), (.1, 1), (1, .05)); th = .030 if r > 1.4 else .05; rows.append([f + (b - f) * u + up * th * v for u, v in pr] + [f + (b - f) * u - up * th * v for u, v in pr[::-1]])
        grid(m, rows, BLADE); m.face([tuple(q) for q in rows[-1]], BLADE)


def tail_rotor(m, fine):
    c = np.array((.34, Y(15.33), 3.66)); lean = math.radians(20); out = np.array((math.cos(lean), 0, math.sin(lean))); u = np.array((0, 1., 0)); v = np.cross(out, u); tube(m, tuple(c - out * .35), tuple(c + out * .16), .20, .16, OLIVE); tube(m, tuple(c + out * .1), tuple(c + out * .24), .26, .22, DARK)
    for k in range(4):
        t = .5 + k * math.pi / 2; d = u * math.cos(t) + v * math.sin(t); e = np.cross(out, d); p = c + out * (.14 if k % 2 else .20); foil(m, p + d * .22 + e * .10, p + d * .22 - e * .10, p + d * 1.675 + e * .10, p + d * 1.675 - e * .14, (.05, .025), BLADE, 2 if not fine else 4)


def blackhawk(fine=True, number="675", flying=False, open_=True, rotors=True):
    m = Mesh(); body = Skin(BODY, Y); deck = Skin(DECK, Y)
    s = np.concatenate([[0, .02, .06, .12, .2, .32, .48, .7, .95, 1.2, 1.45, 1.62], np.linspace(1.8, 14.7, 28)]) if fine else np.array([0, .1, .4, .9, 1.5, 1.8, 2.3, 2.7, 3.4, 5, 7.2, 8.2, 9.2, 10.5, 12.5, 14.2, 14.7])
    body.draw(m, s, 36 if fine else 18, OLIVE); deck.draw(m, np.linspace(2.75, 9.6, 20 if fine else 8), 24 if fine else 12, OLIVE, half=True)
    box, P = shapely.box, shapely.Polygon; step = .30 if fine else .6; soft = lambda pts, r=.07: P(pts).buffer(-r).buffer(r, quad_segs=4)
    # ---- glass. The side is drawn on (metres from the nose, height), the front on (metres to the right, metres from the nose)
    screens = [soft([(-.98, 1.74), (-.30, 1.62), (-.28, 2.50), (-.80, 2.52)]), soft([(.30, 1.62), (.98, 1.74), (.80, 2.52), (.28, 2.50)]), soft([(-.23, 1.62), (.23, 1.62), (.21, 2.50), (-.21, 2.50)], .04)]
    for g in screens:
        if fine: body.top(m, g.buffer(.035), OLIVE, .010, step); 
        body.top(m, g, COCKPIT, .016, step)
    for x in (-1, 1):
        chin = soft([(.62, 1.52), (1.30, 1.60), (1.42, 1.50), (1.36, 1.05), (1.05, .86), (.74, 1.05)], .12); door = soft([(1.92, 1.60), (2.55, 2.42), (3.02, 2.42), (3.02, 1.50), (2.05, 1.50)])
        gunner = soft([(3.36, 1.48), (3.98, 1.48), (3.98, 2.30), (3.36, 2.30)]); cabin = [soft([(a, 1.45), (a + .72, 1.45), (a + .72, 2.20), (a, 2.20)], .12) for a in (5.18, 6.02)]
        if open_: hole = soft([(4.22, .72), (5.72, .72), (5.72, 2.34), (4.22, 2.34)], .05); cabin = [soft([(a, 1.45), (a + .72, 1.45), (a + .72, 2.20), (a, 2.20)], .12) for a in (6.0, 6.84)]
        for g in (chin, door, gunner, *cabin):
            if fine: body.side(m, g.buffer(.04).difference(g), OLIVE_DARK, x, .012, step)
            body.side(m, g, COCKPIT, x, .012, step)
        if open_:
            body.side(m, hole, BLACK, x, .008, step)
            if fine:                          # the back of the cabin seats, just inside the open door
                for a in np.arange(4.34, 5.6, .46): body.side(m, soft([(a, .95), (a + .38, .95), (a + .38, 1.95), (a, 1.95)], .06), WEBBING, x, .011, step)
                body.side(m, box(4.22, .70, 5.72, .76), STEEL, x, .02, step)
        if fine:
            for g in (soft([(1.72, .74), (3.12, .74), (3.12, 2.48), (2.42, 2.48), (1.80, 1.62)], .06), soft([(3.26, 1.36), (4.10, 1.36), (4.10, 2.38), (3.26, 2.38)], .03), soft([(4.18 + 1.6 * open_, .64), (5.98 + 1.9 * open_ * .9, .64), (5.98 + 1.9 * open_ * .9, 2.38), (4.18 + 1.6 * open_, 2.38)], .05), soft([(8.6, 1.35), (9.3, 1.35), (9.3, 2.0), (8.6, 2.0)], .04)): body.side(m, g.boundary.buffer(.010), OLIVE_DARK, x, .006, .3)      # the gaps around doors
            for a, b, c, d in ((9.6, 1.55, 9.9, 1.75), (10.4, 1.50, 10.55, 1.62)): body.side(m, box(a, b, c, d), OLIVE_DARK, x, .006, .3)
            for a in np.arange(3.2, 12.8, .8): body.side(m, box(a, .9, a + .006, 2.1), OLIVE_DARK, x, .004, .5)
            t = words("UNITED STATES ARMY", .20); [body.side(m, shapely.affinity.translate(shapely.affinity.scale(q, -x, 1, origin=(0, 0)), 10.35, 1.62), FAINT, x, .016, .2) for q in t]
            tube(m, (x * 1.20, Y(6.0), 2.42), (x * 1.19, Y(8.2), 2.40), .03, .03, OLIVE_DARK)                                                                                       # the rail the cabin door slides on
        # ---- engine, exhaust and its dark intake
        n = 22 if fine else 10; ex, ez = .96, 2.74; prof = [(4.98, .30), (4.94, .345), (5.0, .375), (5.35, .40), (6.2, .42), (6.9, .43), (7.5, .40), (8.2, .33), (8.75, .24)]
        lean = lambda s_: (ex + max(0, s_ - 6.6) * .05, ez + max(0, s_ - 6.6) * .015)
        grid(m, [[(x * lean(q)[0] + r * math.sin(t), Y(q), lean(q)[1] + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)] for q, r in prof], OLIVE)
        disc = lambda q, r, mat, back=False: m.face([(x * lean(q)[0] + r * math.sin(t), Y(q), lean(q)[1] + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)[:-1]][::(1 if back else -1)], mat)
        disc(5.06, .31, BLACK); disc(8.74, .22, BLACK, True)
        if fine: grid(m, [[(x * ex + r * math.sin(t), Y(q), ez + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)] for q, r in ((5.05, .15), (4.90, .11), (4.84, .0))], OLIVE_DARK)
        if fine and x < 0 or fine: engine_words(m, x, lean, ez)
        m.prism([(p[0], p[1]) for p in ((x * .5, Y(8.0)), (x * .95, Y(8.0)), (x * .95, Y(5.2)), (x * .5, Y(5.2)))][:: (1 if x < 0 else -1)][::-1], 2.38, 2.72, OLIVE)
        foil(m, (x * .46, Y(8.0), 2.72), (x * .46, Y(9.2), 2.60), (x * .92, Y(8.55), 3.10), (x * .92, Y(9.25), 3.10), (.10, .05), OLIVE)
        # ---- wheels, the arm that holds each, and the step with its light
        g = -.28 if flying else 0; w = .33; tube(m, (x * 1.12, Y(4.0), 1.50), (x * 1.36, Y(4.12), .40 + g), .17, .13, OLIVE); tube(m, (x * 1.10, Y(3.05), .78), (x * 1.30, Y(4.05), .38 + g), .13, .13, OLIVE); tube(m, (x * 1.20, Y(4.12), w + g), (x * 1.50, Y(4.12), w + g), .07, .07, STEEL)
        at = len(m.v); wheel(m, x * 1.50, 4.12, w, .24, fine); m.v[at:] = [(*p[:2], p[2] + g, *p[3:]) for p in m.v[at:]]
        ring = [(x * a, Y(b)) for a, b in ((1.05, 3.40), (1.05, 2.70), (1.50, 2.78), (1.56, 3.34))]; ring = ring if x < 0 else ring[::-1]; ring = ring if shapely.Polygon(ring).exterior.is_ccw else ring[::-1]; m.prism(ring, .80, 1.06, OLIVE, bottom=True); m.dome(.05, 1.06, .07, 6, RED if x < 0 else COPPER, x * 1.48, Y(3.0), 2)
        # ---- tail plane
        foil(m, (x * .12, Y(14.05), 1.86), (x * .12, Y(15.15), 1.80), (x * 2.19, Y(14.30), 1.86), (x * 2.19, Y(15.15), 1.82), (.16, .10), OLIVE, 3)
        if fine:
            tube(m, (x * .55, Y(2.55), 2.60), (x * .55, Y(2.05), 2.72), .03, .02, OLIVE_DARK)                                                                                       # pitot tubes
            for a, b in (((.62, 1.60, 2.06), (.36, 2.12, 2.36)), ((.36, 2.12, 2.36), (.44, 2.38, 2.50))): tube(m, (x * a[0], Y(a[1]) + .02, a[2] + .02), (x * b[0], Y(b[1]) + .05, b[2] + .04), .022, .022, BLACK)     # wipers
            for q in ((.52, .33), (.86, .62)): body.top(m, shapely.Point(x * .34, q[0]).buffer(.055), LAMP_OFF, .02, .3)
            tube(m, (x * .30, Y(9.4), 2.3), (x * .9, Y(10.2), 3.05), .012, .008, BLACK); tube(m, (x * .62, Y(3.3), 2.70), (x * .80, Y(3.7), 3.0), .012, .008, BLACK)
    if fine:
        for q in words(number, .24): body.top(m, shapely.affinity.translate(shapely.affinity.scale(q, 1, -1, origin=(0, 0)), 0, .72), WHITE, .024, .12)                                # the number on the nose
        body.top(m, box(-.20, 1.28, .20, 1.36), BLACK, .012, .3)
        for q in (box(-.99, 1.56, .99, 1.585),): body.top(m, q, OLIVE_DARK, .014, .1)
        tube(m, (0, Y(1.52), 2.02), (0, Y(1.20), 2.62), .035, .015, OLIVE_DARK); tube(m, (0, Y(3.05), 2.70), (0, Y(2.72), 3.12), .035, .015, OLIVE_DARK)                             # wire cutters
    # ---- fin and tail wheel
    foil(m, (0, Y(12.75), 1.92), (0, Y(14.55), 1.92), (0, Y(14.72), 3.72), (0, Y(15.62), 3.78), (.36, .24), OLIVE, 6 if fine else 3); m.dome(.17, 3.72, .26, 10, OLIVE, 0, Y(15.30), 4); m.dome(.05, 3.98, .10, 6, RED, 0, Y(15.3), 2)
    g = -.16 if flying else 0; tube(m, (0, Y(12.7), 1.45), (0, Y(13.05), .30 + g), .12, .09, OLIVE); tube(m, (0, Y(12.05), 1.28), (0, Y(13.0), .36 + g), .08, .08, OLIVE); at = len(m.v); wheel(m, 0, 13.08, .20, .15, fine); m.v[at:] = [(*p[:2], p[2] + g, *p[3:]) for p in m.v[at:]]
    if rotors: rotor(m, fine, flying=flying); tail_rotor(m, fine)
    return m


def engine_words(m, x, lean, ez):
    """The word Kentucky and a running horse, painted along the engine."""
    horse = shapely.Polygon([(0, .06), (.05, .13), (.12, .15), (.16, .22), (.21, .25), (.20, .20), (.26, .17), (.25, .14), (.19, .14), (.17, .09), (.24, .03), (.21, .02), (.13, .06), (.07, .06), (.02, 0), (.0, .01), (.04, .07)]); shapes = [*words("Kentucky", .24, italic=True), shapely.affinity.translate(shapely.affinity.scale(horse, 1.3, 1, origin=(0, 0)), .68, .02)]
    for g in shapes:
        for t in triangles(g):
            f = []
            for u, v in t: q = 6.25 - x * u * -1 if x < 0 else 6.25 - u; q = 6.25 + (u if x < 0 else -u); a = math.asin(max(-.95, min(.95, (v - .02) / .42))); r = .446; f.append((x * (lean(q)[0] + r * math.cos(a)), Y(q), lean(q)[1] + r * math.sin(a)))
            n = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); m.face(f if n[0] * x > 0 else f[::-1], FAINT)


from decals import triangles      # noqa: used above
