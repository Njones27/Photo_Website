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
    n = 32 if fine else 20; prof = [(.0, -w / 2 + .03), (r * .55, -w / 2 + .03), (r * .6, -w / 2), (r * .92, -w / 2), (r, -w / 2 + .05), (r, w / 2 - .05), (r * .92, w / 2), (r * .6, w / 2), (r * .55, w / 2 - .03), (0, w / 2 - .03)]
    for i, (p, q) in enumerate(zip(prof, prof[1:])): grid(m, [[(x + h, Y(s) + a * math.cos(t), r + a * math.sin(t)) for t in np.linspace(0, math.tau, n + 1)] for a, h in (p, q)], OLIVE if i in (0, 8) else RUBBER)
    if not fine or r < .3: return
    for sgn in (-1, 1):                                   # the hub with its cap and bolts, and the grooves around the tire
        e = x + sgn * (w / 2 - .03); c = lambda a, d: (e + sgn * d, Y(s) + a[0], r + a[1]); ring = lambda q, k=18: [(q * math.cos(t), q * math.sin(t)) for t in np.arange(k) * math.tau / k]
        for q0, q1, d0, d1, mat in ((.075, .075, 0, .05, STEEL), (.075, 0, .05, .055, STEEL), (.155, .150, .0, .012, OLIVE_DARK), (.150, .135, .012, .012, OLIVE_DARK), (.135, .130, .012, 0, OLIVE_DARK)): grid(m, [[c((q * math.cos(t), q * math.sin(t)), d) for t in np.linspace(0, math.tau, 19)] for q, d in ((q0, d0), (q1, d1))], mat)
        for a in ring(.108, 8): f = [c((a[0] + b[0], a[1] + b[1]), .014) for b in ring(.013, 6)]; m.face(f if sgn > 0 else f[::-1], STEEL)
    for q in (-.055, 0, .055): grid(m, [[(x + h, Y(s) + (r + .002) * math.cos(t), r + (r + .002) * math.sin(t)) for t in np.linspace(0, math.tau, n + 1)] for h in (q - .006, q + .006)], BLACK)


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


def inside(m, fine):
    """What shows through the open doors: floor, two armored seats, the panel with its screens, the console, and rows of webbing seats in the cabin."""
    b = lambda x0, x1, s0, s1, z0, z1, mat: m.box(x0, x1, Y(s1), Y(s0), z0, z1, mat, bottom=True)
    b(-.80, .80, 1.5, 3.1, .64, .70, DARK_METAL); b(-.98, .98, 3.1, 7.7, .62, .70, DARK_METAL); b(-1.0, 1.0, 7.66, 7.7, .7, 2.3, WEBBING); b(-.80, .80, 1.50, 1.72, .95, 1.50, BLACK); b(-.90, .90, 1.42, 1.86, 1.50, 1.55, BLACK); b(-.20, .20, 1.7, 2.95, .70, 1.06, DARK); b(-.24, .24, 2.55, 3.2, 2.26, 2.36, DARK)
    for x in (-.60, -.30, .06, .36): b(x, x + .24, 1.715, 1.725, 1.16, 1.42, BLUE); b(x - .015, x + .255, 1.712, 1.722, 1.145, 1.435, STEEL)
    for x in (-1, 1):
        c = x * .55; b(c - .25, c + .25, 2.42, 2.92, 1.02, 1.14, WEBBING); b(c - .25, c + .25, 2.88, 3.00, 1.05, 1.95, WEBBING); b(c - .14, c + .14, 2.88, 2.98, 1.98, 2.20, BLACK); b(c - .29, c + .29, 3.00, 3.05, .85, 2.02, BLACK); b(c - .20, c + .20, 2.45, 2.95, .70, .98, DARK_METAL)
        for e in (-1, 1): b(c + e * .30 - .02, c + e * .30 + .02, 2.55, 3.03, 1.0, 1.72 if e == x else 1.4, BLACK)
        tube(m, (c, Y(2.28), .70), (c, Y(2.36), 1.22), .035, .03, BLACK); tube(m, (c, Y(2.36), 1.22), (c + .02, Y(2.38), 1.36), .05, .045, BLACK)
        if fine:
            for e in (-.09, .09): tube(m, (c + e, Y(2.86), 1.90), (c + e * .4, Y(2.80), 1.28), .035, .035, FAINT)
            for k in range(7): b(x * (.04 + .02 * k) - .008, x * (.04 + .02 * k) + .008, 1.9 + .13 * k, 1.93 + .13 * k, 1.06, 1.085, (FAINT, RED, STEEL)[k % 3])
    rows = ((4.42, 1), (5.62, -1), (6.10, 1), (7.45, -1))
    for s, d in rows:
        for x in (-.78, -.26, .26, .78): b(x - .23, x + .23, min(s, s + d * .42), max(s, s + d * .42), 1.08, 1.13, WEBBING); b(x - .23, x + .23, s - .02, s + .02, 1.12, 2.0, DARK_METAL if d > 0 else WEBBING)
        for x in (-1.02, -.52, 0, .52, 1.02): tube(m, (x, Y(s), .70), (x, Y(s), 2.36), .028, .028, STEEL)
        if fine:
            for x in (-.78, -.26, .26, .78):
                for e in (-.10, .10): tube(m, (x + e, Y(s + d * .03), 1.95), (x + e * .3, Y(s + d * .10), 1.16), .04, .04, FAINT)
    if fine: tube(m, (.62, Y(3.2), .95), (.62, Y(3.2), 1.40), .13, .13, RED); tube(m, (.62, Y(3.2), 1.40), (.62, Y(3.2), 1.50), .05, .05, STEEL)


def pilot_door(m, x, fine):
    """The door of a pilot, swung out and forward on its hinges."""
    s0, base = 1.74, 1.10; D = shapely.Polygon([(1.74, .76), (3.10, .76), (3.10, 2.44), (2.46, 2.44), (1.84, 1.62)]).buffer(-.06).buffer(.06, quad_segs=4); W = shapely.Polygon([(1.98, 1.60), (2.55, 2.34), (3.00, 2.34), (3.00, 1.50), (2.06, 1.50)]).buffer(-.05).buffer(.05, quad_segs=4)
    a = math.radians(76); f = np.array((math.sin(a) * x, -math.cos(a), 0)); n = np.array((math.cos(a) * x, math.sin(a), 0)); at = lambda s, z, d=0.: np.array((x * base, Y(s0), 0)) + f * (s - s0) + np.array((0, 0, z)) + n * (d - .20 * max(0, z - 1.45) ** 2)
    def lay(g, d, mat, way):
        for t in triangles(g): p = [tuple(at(*q, d)) for q in t]; u = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])); m.face(p if u @ n * way > 0 else p[::-1], mat)
    lay(D.difference(W), .03, OLIVE, 1); lay(D.difference(W), -.03, OLIVE_DARK, -1)
    for g in (D, W):
        q = list(g.exterior.coords)
        for p, r in zip(q, q[1:]): e = [tuple(at(*p, .03)), tuple(at(*r, .03)), tuple(at(*r, -.03)), tuple(at(*p, -.03))]; m.face(e, OLIVE_DARK); m.face(e[::-1], OLIVE_DARK)
    lay(W.buffer(.03).difference(W), .034, BLACK, 1); lay(W.buffer(.03).difference(W), -.034, BLACK, -1)
    if fine: lay(shapely.box(2.76, 1.20, 2.98, 1.30), .034, BLACK, 1); tube(m, tuple(at(2.78, 1.25, .05)), tuple(at(2.94, 1.25, .05)), .022, .022, STEEL); lay(shapely.box(2.0, .92, 2.7, 1.25).buffer(.04), -.036, BLACK, -1); tube(m, tuple(at(2.2, 1.40, -.07)), tuple(at(2.8, 1.40, -.07)), .03, .03, STEEL); [lay(shapely.Point(q).buffer(.009, quad_segs=2), .035, OLIVE_DARK, 1) for q in shapely.get_coordinates(shapely.segmentize(D.buffer(-.045).exterior, .06))]


def louvers(m, x, lean):
    """The slats over the exhaust that hide its heat, along the outer side of the engine, and bands around it."""
    for k in range(9):
        t = math.radians(22 + k * 15.5); r = .455; a = lambda s_, q: (x * (lean(s_)[0] + (r + q) * math.sin(t)), Y(s_), lean(s_)[1] + (r + q) * math.cos(t)); tube(m, a(7.20, -.022), a(8.02, -.062), .030, .030, OLIVE_DARK)
    for s_, r in ((5.45, .409), (7.12, .428), (8.08, .352)): grid(m, [[(x * lean(u)[0] + r * math.sin(t), Y(u), lean(u)[1] + r * math.cos(t)) for t in np.linspace(0, math.tau, 23)] for u in (s_, s_ + .025)], OLIVE_DARK)


def blackhawk(fine=True, number="675", flying=False, open_=True, rotors=True):
    m = Mesh(); body = Skin(BODY, Y); deck = Skin(DECK, Y)
    box, P = shapely.box, shapely.Polygon; step = .15 if fine else .3; soft = lambda pts, r=.07: P(pts).buffer(-r).buffer(r, quad_segs=4)
    way = soft([(1.74, .76), (3.10, .76), (3.10, 2.44), (2.46, 2.44), (1.84, 1.62)], .06); pilot = way if open_ else soft([(1.92, 1.60), (2.55, 2.42), (3.02, 2.42), (3.02, 1.50), (2.05, 1.50)]); gun = soft([(3.36, 1.48), (3.98, 1.48), (3.98, 2.30), (3.36, 2.30)]); panes = [soft([(a, 1.45), (a + .72, 1.45), (a + .72, 2.20), (a, 2.20)], .12) for a in ((6.0, 6.84) if open_ else (5.18, 6.02))]
    openings = [pilot, gun, *panes, *([soft([(4.22, .74), (5.72, .74), (5.72, 2.34), (4.22, 2.34)], .05)] if open_ else [])]; holes = shapely.union_all([body.around(g, x) for g in openings for x in (-1, 1)])
    s = np.concatenate([[0, .02, .06, .12, .2, .32, .48, .7, .95, 1.2, 1.45, 1.62], np.linspace(1.8, 3.4, 11), np.linspace(3.7, 14.7, 34)]) if fine else np.concatenate([[0, .02, .06, .12, .2, .32, .48, .7, .95, 1.2, 1.45, 1.62, 1.9, 2.3, 2.7, 3.1, 3.6], np.linspace(4.4, 14.7, 13)])
    body.draw(m, s, 48 if fine else 44, OLIVE, holes=holes); body.draw(m, np.linspace(1.5, 8.2, 14 if fine else 8), 40 if fine else 24, WEBBING, holes=holes, off=-.05, inside=True); [body.rim(m, g, x, .05, OLIVE_DARK) for g in openings for x in (-1, 1)]
    deck.draw(m, np.linspace(2.75, 9.6, 30 if fine else 14), 32 if fine else 18, OLIVE, half=True); inside(m, fine)
    # ---- glass. The side is drawn on (metres from the nose, height), the front on (metres to the right, metres from the nose)
    screens = [soft([(-.98, 1.74), (-.30, 1.62), (-.28, 2.50), (-.80, 2.52)]), soft([(.30, 1.62), (.98, 1.74), (.80, 2.52), (.28, 2.50)]), soft([(-.23, 1.62), (.23, 1.62), (.21, 2.50), (-.21, 2.50)], .04)]
    for g in screens:
        if fine: body.top(m, g.buffer(.035), OLIVE, .010, step); 
        body.top(m, g, COCKPIT, .016, step)
    for x in (-1, 1):
        chin = soft([(.62, 1.52), (1.30, 1.60), (1.42, 1.50), (1.36, 1.05), (1.05, .86), (.74, 1.05)], .12)
        for g in (chin, gun, *panes, *([] if open_ else [pilot])):
            body.side(m, g.buffer(.045).difference(g), OLIVE_DARK, x, .014, step)
        body.side(m, chin, COCKPIT, x, .012 if fine else .022, step)
        if open_:
            pilot_door(m, x, fine)
            if fine: body.side(m, box(4.22, .70, 5.72, .76), STEEL, x, .02, step)
        if fine:
            dark = lambda g, off=.008, cell=.3: body.side(m, g, OLIVE_DARK, x, off, cell); a0 = 5.78 if open_ else 4.18; r = np.random.default_rng(5 + x)
            gaps = [soft([(1.72, .74), (3.12, .74), (3.12, 2.46), (2.44, 2.46), (1.82, 1.62)], .06), soft([(3.26, 1.36), (4.10, 1.36), (4.10, 2.38), (3.26, 2.38)], .03), soft([(a0, .64), (a0 + 1.86, .64), (a0 + 1.86, 2.38), (a0, 2.38)], .05), soft([(8.6, 1.35), (9.3, 1.35), (9.3, 2.0), (8.6, 2.0)], .04)]
            hatches = [box(.50, .92, .60, 1.02), box(3.32, .74, 3.92, 1.20), box(8.0, .95, 8.42, 1.35), box(9.55, 1.35, 9.95, 1.62), box(10.35, 1.40, 10.75, 1.58), box(11.6, 1.45, 11.9, 1.75), box(12.3, 1.5, 12.5, 1.7)]
            for g in gaps + [h.buffer(-.02).buffer(.02) for h in hatches]: dark(g.boundary.buffer(.008))                                                                         # the gaps around doors and covers
            for h in hatches[1:]:                                                                                                                                        # each cover has its fasteners
                if flying: continue
                (a, b, c, d) = h.buffer(-.022).bounds; [body.rivets(m, p, q, x, OLIVE_DARK, .11, .008, .009) for p, q in (((a, b), (c, b)), ((a, d), (c, d)), ((a, b), (a, d)), ((c, b), (c, d)))]
            ribs = [1.60, 3.19, 4.14, 7.72, 8.15, 8.52, 9.40, 10.0, 10.85, 11.5, 12.15, 12.7]                                                                                    # seams of the skin, with a row of rivets at each side
            for a in ribs:
                w, lo, mid, hi, p = (float(v[0]) for v in body.at(a)); lo, hi = lo + .16 * (mid - lo), mid + .82 * (hi - mid); dark(box(a - .004, lo, a + .004, hi), .006, .2)
                for e in () if flying else (-.03, .03): body.rivets(m, (a + e, lo), (a + e, hi), x, OLIVE_DARK)
            for u, v, h, k in ((8.6, 12.7, 1.30, 1.58), (8.6, 12.7, 2.10, 1.92), (4.2, 8.5, .62, .66), (1.6, 3.2, .66, .62), (3.2, 8.5, 2.41, 2.39), (.7, 1.6, 1.68, 1.82)): flying or body.rivets(m, (u, h), (v, k), x, OLIVE_DARK); dark(shapely.LineString([(u, h - .028), (v, k - .028)]).buffer(.0035), .006, .25)
            for u, h in ((3.02, 1.30), (4.02, 1.30), (a0 + (.10 if open_ else 1.74), 1.22)):                                                                                       # handles, sunk into a dark dish
                if open_ and u < 3.1: continue
                dark(box(u - .10, h - .045, u + .06, h + .045).buffer(.015), .010, .2); p, n_ = body.side_at(u - .08, h, x); q, _ = body.side_at(u + .04, h, x); tube(m, tuple(p + n_ * .025), tuple(q + n_ * .025), .022, .022, STEEL)
            for u, h in ((3.55, .92), (3.62, 1.28), (8.25, 1.55)): dark(box(u - .09, h - .05, u + .09, h + .05).buffer(.02), .010, .2)                                               # toe holds
            for t, u, h, tall in (("NO STEP", 3.72, 1.24, .035), ("RESCUE", 3.60, 2.345, .040), ("PUSH", 8.95, 1.40, .035), ("DANGER", 13.6, 1.72, .055), ("NO HAND HOLD", 5.0, 2.40, .032), ("GROUND HERE", 8.2, .86, .030), ("FUEL JP-8", 8.22, 1.17, .045), ("EXTERNAL POWER", 3.62, .99, .028)):     # small stencils
                for q in words(t, tall): body.side(m, shapely.affinity.translate(shapely.affinity.scale(q, -x, 1, origin=(0, 0)), u, h), FAINT, x, .014, .25)
            for t in words("UNITED STATES ARMY", .20): body.side(m, shapely.affinity.translate(shapely.affinity.scale(t, -x, 1, origin=(0, 0)), 10.35, 1.66), FAINT, x, .016, .2)
            for k in range(46):                                                                                                                                         # soot behind the exhaust and oil that ran back from the seams, thin at both ends
                u = 8.5 + abs(r.normal(0, 1.1)); h = 2.24 - .06 * (u - 8.5) - abs(r.normal(0, .16)); l = r.uniform(.35, 1.5); w = r.uniform(.004, .013); dark(P([(u, h), (u + l * .3, h + w), (u + l, h - .05 * l), (u + l * .3, h - w)]), .005, .5)
            for k in range(26): u = r.choice(ribs[1:]) + .01; h = r.uniform(.72, 1.5); l = r.uniform(.12, .5); w = r.uniform(.003, .007); w_, lo, *_ = (float(v[0]) for v in body.at(u + l)); h > lo + .2 and dark(P([(u, h - w), (u + l, h - .02), (u, h + w)]), .005, .5)
            tube(m, (x * 1.20, Y(6.0), 2.42), (x * 1.19, Y(8.2), 2.40), .03, .03, OLIVE_DARK)                                                                                       # the rail the cabin door slides on
            for a in (4.6, 5.3): tube(m, (x * 1.14, Y(a), 2.47), (x * 1.24, Y(a), 2.47), .02, .02, OLIVE_DARK)
        # ---- engine, exhaust and its dark intake
        n = 22 if fine else 10; ex, ez = .96, 2.74; prof = [(4.98, .30), (4.94, .345), (5.0, .375), (5.35, .40), (6.2, .42), (6.9, .43), (7.5, .40), (8.2, .33), (8.75, .24)]
        lean = lambda s_: (ex + max(0, s_ - 6.6) * .05, ez + max(0, s_ - 6.6) * .015)
        grid(m, [[(x * lean(q)[0] + r * math.sin(t), Y(q), lean(q)[1] + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)] for q, r in prof], OLIVE)
        fine and louvers(m, x, lean); disc = lambda q, r, mat, back=False: m.face([(x * lean(q)[0] + r * math.sin(t), Y(q), lean(q)[1] + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)[:-1]][::(1 if back else -1)], mat)
        disc(5.06, .31, BLACK); disc(8.74, .22, BLACK, True)
        if fine: grid(m, [[(x * ex + r * math.sin(t), Y(q), ez + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)] for q, r in ((5.05, .15), (4.90, .11), (4.84, .0))], OLIVE_DARK)
        engine_words(m, x, lean, ez)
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
    for q in words(number, .24): body.top(m, shapely.affinity.translate(shapely.affinity.scale(q, -1, 1, origin=(0, 0)), 0, .30), WHITE, .02 if fine else .055, .06)                                # the number on the nose
    if fine:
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
