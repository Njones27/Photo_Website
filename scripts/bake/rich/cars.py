"""Cars for the streets of rich places. car(paint) is a saloon car, front to the north: near the camera a smooth body with drawn windows, lamps, seams and wheels, further off a plain one."""
from meshes import *
from scipy.interpolate import PchipInterpolator

TAU = 2 * math.pi
#         along   half width  hood or window line  roof  half width of the roof
SHAPE = [(-2.40, .70, .74, .74, .58), (-2.36, .77, .90, .91, .62), (-2.20, .835, .995, 1.005, .66), (-1.80, .875, 1.01, 1.06, .66), (-1.20, .905, 1.00, 1.33, .59), (-.60, .92, .975, 1.445, .60), (.05, .925, .95, 1.44, .61), (.55, .92, .935, 1.29, .62), (1.05, .915, .915, .955, .68), (1.65, .895, .84, .865, .62), (2.05, .85, .765, .785, .58), (2.28, .75, .66, .67, .52), (2.40, .58, .55, .55, .46)]
_y = [s[0] for s in SHAPE]; WIDE, BELT, ROOF, TOP = (PchipInterpolator(_y, [s[k] for s in SHAPE]) for k in (1, 2, 3, 4)); AXLES = (-1.40, 1.42); R, ARCH = .335, .395


def low(y):
    """The lower edge of the body, with the arches over the wheels."""
    d = min(abs(y - a) for a in AXLES); return max(.20 + max(0, abs(y) - 1.95) * .22, .33 + math.sqrt(ARCH ** 2 - d * d) if d < ARCH else 0)


def side(y, v):
    """A point of the greenhouse: v 0 at the window line, 1 at the edge of the roof."""
    w, b, t, g = (float(f(y)) for f in (WIDE, BELT, ROOF, TOP)); t = max(t, b + .004); a = .93 * w; return a + (g - a) * (v * .80 + v * v * .20), b + (t - .05 * min(1, (t - b) * 4) - b) * v


def section(y):
    w, b, t, g = (float(f(y)) for f in (WIDE, BELT, ROOF, TOP)); t = max(t, b + .004); lo = low(y); up = lambda z, k: max(min(z, b * (0, .5, .80, .90, .95, .985)[k]), lo + .012 * k); s = [side(y, v) for v in (0, .5, 1)]
    return [(w * .93, lo), (w * .985, up(.30, 1)), (w, up(.50, 2)), (w * .992, up(.62, 3)), (w * .972, up(max(.70, b - .12), 4)), (w * .955, up(max(.72, b - .03), 5)), *s, (g * .86, t - .010 * min(1, (t - b) * 4)), (g * .45, t + .012), (0, t + .018)]


def skin(m, rows, Y, mat, flip=False):
    """A smooth sheet over rows of points, the same count in each."""
    P = np.array([[(x, y, z) for x, z in r] for y, r in zip(Y, rows)]); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = np.cross(du, dv); l = np.linalg.norm(N, axis=2, keepdims=True); N = N / np.maximum(l, 1e-9); a, b = P.shape[:2]
    for s in (1, -1):
        Q = P * (s, 1, 1); M = N * (s, 1, 1); F = []
        for i in range(a - 1):
            for j in range(b - 1): k = i * b + j; F += [(k, k + b, k + b + 1), (k, k + b + 1, k + 1)] if s > 0 else [(k, k + b + 1, k + b), (k, k + 1, k + b + 1)]
        c = Q.reshape(-1, 3)[list(F[len(F) // 2])]; n = M.reshape(-1, 3)[F[len(F) // 2][0]]
        if np.dot(np.cross(c[1] - c[0], c[2] - c[0]), n) < 0: F = [(p, r, q) for p, q, r in F]
        if n @ np.array([s, 0, .4]) < 0: M = -M; F = [(p, r, q) for p, q, r in F]
        m.add([tuple(p) for p in Q.reshape(-1, 3)], [tuple(p) for p in M.reshape(-1, 3)], F, mat)


def pane(m, Y, lows, highs, out, mat, n=4):
    """Glass or trim that lies on the greenhouse. lows and highs: where it starts and ends at each Y, 0 to 1 up the side."""
    rows = []
    for y, a, b in zip(Y, lows, highs): r = [side(y, a + (b - a) * k / n) for k in range(n + 1)]; rows.append([(x + out, z + out * .35) for x, z in r])
    skin(m, rows, Y, mat)


def shield(m, y0, y1, w0, w1, out, mat, front):
    """The windshield or the rear window, over the middle of the car."""
    Y = np.linspace(y0, y1, 10); n = 6; rows = []
    for k, y in enumerate(Y):
        t = k / 9; w = w0 + (w1 - w0) * t; sec = section(y); xs = [p[0] for p in sec[6:]][::-1]; zs = [p[1] for p in sec[6:]][::-1]; rows.append([(w * j / n, float(np.interp(w * j / n, xs, zs)) + out) for j in range(n, -1, -1)])
    skin(m, rows, Y, mat)


def wheel(m, x, y, s, fine):
    n = 18 if fine else 8; o = lambda r, k, d: (x + s * d, y + r * math.cos(TAU * k / n), .33 + r * math.sin(TAU * k / n)); disc = lambda r, d, mat, c=None: [m.face([o(r, k, d) for k in range(n)][::s], mat)]
    for (r0, d0), (r1, d1) in zip([(R * .93, -.11), (R, -.08), (R, .08), (R * .93, .11), (R * .70, .105)][:5 if fine else 3], [(R, -.08), (R, .08), (R * .93, .11), (R * .70, .105)][:4 if fine else 2]):
        for k in range(n):
            q = [o(r0, k, d0), o(r0, k + 1, d0), o(r1, k + 1, d1), o(r1, k, d1)]; ns = [(s * (d0 + d1) * 2, math.cos(TAU * j / n), math.sin(TAU * j / n)) for j in (k, k + 1, k + 1, k)]; c = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.add(q, ns, [(0, 1, 2), (0, 2, 3)] if np.dot(c, ns[0]) > 0 else [(0, 2, 1), (0, 3, 2)], DARK)
    if not fine: m.face([o(R, k, .08) for k in range(n)][::s], DARK); m.face([o(R * .62, k, .085) for k in range(n)][::s], BRIGHT); return
    m.face([o(R * .70, k, .03) for k in range(n)][::s], DARK)
    for k in range(n): m.face([o(R * .70, k, .105), o(R * .70, k + 1, .105), o(R * .62, k + 1, .085), o(R * .62, k, .085)][::s], BRIGHT)
    for k in range(5):
        a = TAU * k / 5 + .3; u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); p = lambda r, w, d: (x + s * d, y + u[0] * r + v[0] * w, .33 + u[1] * r + v[1] * w); m.face([p(.02, -.045, .09), p(R * .66, -.030, .088), p(R * .66, .030, .088), p(.02, .045, .09)][::s], BRIGHT)
    m.face([(x + s * .098, y + .055 * math.cos(TAU * k / 8), .33 + .055 * math.sin(TAU * k / 8)) for k in range(8)][::s], BRIGHT)


def strip(m, pts, w, mat, out=.011):
    """A thin line on the side of the body, such as the edge of a door. pts: (y, height)."""
    f = lambda y, z: float(np.interp(z, [q[1] for q in section(y)[:7]], [q[0] for q in section(y)[:7]]))
    pts = [(a + (c - a) * k / 4, b + (d - b) * k / 4) for (a, b), (c, d) in zip(pts, pts[1:]) for k in range(4)] + [pts[-1]]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        l = math.hypot(c - a, d - b); e, g = -(d - b) / l * w, (c - a) / l * w
        for s in (1, -1): m.face([(s * (f(y, z) + out), y, z) for y, z in ((a - e, b - g), (c - e, d - g), (c + e, d + g), (a + e, b + g))][::s if (c - a) + (d - b) > 0 else -s], mat)


def on_nose(m, x0, x1, z0, z1, end, mat, out=.012, n=3, slant=0.):
    """A patch on the front (end 1) or the back (end -1): lamps, grille, plate."""
    Y = np.linspace(2.40 * end, 1.2 * end, 120)
    def at(x, z):
        for y in Y:
            s = section(y); top = float(np.interp(abs(x), [p[0] for p in s[5:]][::-1], [p[1] for p in s[5:]][::-1])) if abs(x) < s[5][0] else -1
            if abs(x) <= float(np.interp(z, [p[1] for p in s[:6]], [p[0] for p in s[:6]])) and z <= max(top, s[5][1]): return (x + out * .5 * np.sign(x), y + out * end, z)
        return (x, Y[-1], z)
    g = [[at(x0 + (x1 - x0) * j / n, z0 + (z1 - z0) * i / 2 + slant * j / n) for j in range(n + 1)] for i in range(3)]
    for s in (1, -1) if x0 > 0 else (1,):
        for i in range(2):
            for j in range(n):
                q = [(s * p[0], p[1], p[2]) for p in (g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])]; c = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.face(q if c[1] * end > 0 else q[::-1], mat)


def car(paint=WHITE, fine=True, lit=False):
    """lit: its headlights are on after dark."""
    m = Mesh(); ring = [a + ARCH * math.cos(t) for a in AXLES for t in np.linspace(0, math.pi, 9 if fine else 5)]
    Y = sorted(set(np.round([s[0] for s in SHAPE] + ring + ([-2.38, -2.30, -2.0, -1.5, -.9, -.3, .3, .8, 1.25, 1.9, 2.18, 2.35] if fine else []), 3))); Y = [y for k, y in enumerate(Y) if k == 0 or y - Y[k - 1] > .015]; rows = [section(y) for y in Y]
    if not fine: rows = [[r[k] for k in (0, 2, 5, 6, 8, 11)] for r in rows]
    skin(m, rows, Y, paint)
    for end, y in ((1, Y[-1]), (-1, Y[0])):          # closes the front and the back
        r = section(y); p = [(x, y, z) for x, z in r] + [(-x, y, z) for x, z in r[::-1][1:]]; c = (0, y, .45); [m.face([c, a, b] if np.cross(np.subtract(a, c), np.subtract(b, c))[1] * end > 0 else [c, b, a], paint) for a, b in zip(p, p[1:] + p[:1])]
    for x in (-.80, .80):
        for y in AXLES: wheel(m, x, y, 1 if x > 0 else -1, fine)
    for s in (1, -1):                                # the dark space around the wheels, and the floor
        for a in AXLES:
            n = 8 if fine else 4; q = [(a + ARCH * math.cos(math.pi * k / n), .33 + ARCH * math.sin(math.pi * k / n)) for k in range(n + 1)]; x1 = s * (float(WIDE(a)) * .955); x0 = s * .60
            for (b, c), (d, e) in zip(q, q[1:]): m.face([(x1, b, c), (x1, d, e), (x0, d, e), (x0, b, c)][::s], DARK)
            m.face([(x0, b, c) for b, c in q][::s], DARK)
    m.face([(-.80, -2.1, .24), (-.80, 2.1, .24), (.80, 2.1, .24), (.80, -2.1, .24)], DARK)
    trim, o = DARK, (.006, .012); Yf = np.linspace(.02, .86, 8); Yr = np.linspace(-1.42, -.09, 10); top = lambda y: float(np.clip(min((1.02 - y) / .62, (y + 1.62) / .55), 0, 1)) * .93
    if fine: pane(m, np.linspace(-1.52, .93, 20), [.02] * 20, [max(top(y) + .05, .03) for y in np.linspace(-1.52, .93, 20)], o[0], trim)
    for Yk in (Yf, Yr) if fine else (np.linspace(-1.4, .84, 6),): pane(m, Yk, [.07] * len(Yk), [max(top(y), .08) for y in Yk], o[1], GLASS, 3 if fine else 1)
    if fine: shield(m, 1.10, .40, .68, .56, .012, trim, True); shield(m, -1.86, -1.14, .62, .53, .012, trim, False)
    shield(m, 1.06, .44, .645, .535, .024 if fine else .045, GLASS, True); shield(m, -1.81, -1.18, .585, .505, .024 if fine else .045, GLASS, False)
    on_nose(m, .40, .74, .56, .655, 1, BRIGHT if fine or not lit else LAMP, slant=.012); on_nose(m, .40, .745, .66, .80, -1, RED, .02, n=6)
    if not fine: return m
    on_nose(m, .47, .70, .575, .645, 1, LAMP if lit else WHITE, .018, slant=.010); on_nose(m, -.36, .36, .50, .635, 1, DARK, n=4); on_nose(m, -.60, .60, .27, .40, 1, DARK, n=6); on_nose(m, -.155, .155, .43, .53, 1, WHITE, .020, n=1); on_nose(m, -.155, .155, .60, .72, -1, WHITE, .016, n=1); on_nose(m, -.66, .66, .24, .36, -1, DARK, n=6)
    for z in (.535, .568, .60): on_nose(m, -.34, .34, z, z + .012, 1, BRIGHT, .018, n=4)
    strip(m, [(.98, .34), (1.0, .60), (.96, .88)], .005, DARK); strip(m, [(-.06, .26), (-.06, .60), (-.06, .93)], .005, DARK); strip(m, [(-.98, .34), (-1.02, .62), (-1.26, .80), (-1.30, .94)], .005, DARK); strip(m, [(.92, .27), (-.92, .27)], .012, DARK)
    for y in (.10, -.90): strip(m, [(y + .10, .845), (y - .10, .85)], .014, BRIGHT, .018)
    for s in (1, -1):                                # mirrors
        b = bmesh_ball(); P = [(s * (1.00 + p[0] * .10), .80 + p[1] * .075 - max(p[1], 0) * 0, .985 + p[2] * .065) for p in b[0]]; m.add(P, [(s * p[0], p[1], p[2]) for p in b[0]], [f[::s] for f in b[1]], paint)
        m.face([(s * (1.00 + a), .727, .985 + c) for a, c in ((-.075, -.045), (.075, -.045), (.075, .045), (-.075, .045))][::s], GLASS); m.face([(s * .86, .83, .93), (s * .95, .82, .955), (s * .95, .78, .975), (s * .86, .77, .955)][::s], DARK)
    return m


def bmesh_ball(n=8, k=5):
    P = [(math.sin(math.pi * i / k) * math.cos(TAU * j / n), math.sin(math.pi * i / k) * math.sin(TAU * j / n), math.cos(math.pi * i / k)) for i in range(k + 1) for j in range(n)]
    return P, [f for i in range(k) for j in range(n) for a, b, c, d in [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)] for f in ((a, d, c), (a, c, b))]


#          along   half width  hood or window line  roof  half width of the roof: the square saloon car of around 1990
SQUARE = [(-2.30, .775, .985, 1.015, .70), (-2.20, .825, 1.00, 1.035, .70), (-1.78, .860, 1.005, 1.085, .66), (-1.72, .862, 1.004, 1.115, .64), (-1.10, .875, .990, 1.385, .58), (-.95, .876, .987, 1.408, .58), (-.40, .878, .975, 1.415, .585), (.20, .878, .955, 1.392, .59), (.36, .877, .950, 1.355, .59), (1.04, .868, .925, .985, .66), (1.12, .866, .922, .955, .66), (1.75, .850, .845, .880, .64), (2.15, .815, .765, .795, .62), (2.30, .770, .725, .745, .58)]


def square_section(y):
    w, b, t, g = (float(f(y)) for f in (WIDE, BELT, ROOF, TOP)); t = max(t, b + .004); lo = low(y); up = lambda z, k: max(min(z, b * (0, .45, .62, .78, .92, .985)[k]), lo + .010 * k); s = [side(y, v) for v in (0, .5, 1)]
    return [(w * .965, lo), (w * .992, up(.36, 1)), (w, up(.52, 2)), (w * .998, up(.70, 3)), (w * .984, up(b - .10, 4)), (w * .950, up(b - .012, 5)), *s, (g * .88, t - .008 * min(1, (t - b) * 4)), (g * .45, t + .010), (0, t + .015)]


def square_car(paint, lit=True, glint=None, lens=RED):
    """A square four door saloon car of around 1990: upright glass with a thin bright line, black strips, square lamps, wheels of crossed spokes. glint: a pale paint for the street lights that lie on its sides at night. lens: the paint of the tail lamps, with a RED band that burns."""
    global WIDE, BELT, ROOF, TOP, AXLES, ARCH, section
    was = WIDE, BELT, ROOF, TOP, AXLES, ARCH, section; ys = [s[0] for s in SQUARE]; WIDE, BELT, ROOF, TOP = (PchipInterpolator(ys, [s[k] for s in SQUARE]) for k in (1, 2, 3, 4)); AXLES, ARCH, section = (-1.20, 1.55), .385, square_section
    try: return _square(paint, lit, glint, lens)
    finally: WIDE, BELT, ROOF, TOP, AXLES, ARCH, section = was


def _square(paint, lit, glint, lens):
    m = Mesh(); ring = [a + ARCH * math.cos(t) for a in AXLES for t in np.linspace(0, math.pi, 13)]; Y = sorted(set(np.round([s[0] for s in SQUARE] + ring + [-2.27, -2.0, -1.4, -1.25, -.75, -.6, .0, .5, .7, .9, 1.3, 2.0, 2.25], 3))); Y = [y for k, y in enumerate(Y) if k == 0 or y - Y[k - 1] > .015]
    skin(m, [section(y) for y in Y], Y, paint)
    for end, y in ((1, Y[-1]), (-1, Y[0])):
        r = section(y); p = [(x, y, z) for x, z in r] + [(-x, y, z) for x, z in r[::-1][1:]]; c = (0, y, .5); [m.face([c, a, b] if np.cross(np.subtract(a, c), np.subtract(b, c))[1] * end > 0 else [c, b, a], paint) for a, b in zip(p, p[1:] + p[:1])]
    for s in (1, -1):
        for a in AXLES:                              # dark wheel wells, with the lip of the arch
            q = [(a + ARCH * math.cos(math.pi * k / 12), .33 + ARCH * math.sin(math.pi * k / 12)) for k in range(13)]; x1 = s * float(WIDE(a)) * .985; x0 = s * .55
            for (b, c), (d, e) in zip(q, q[1:]): m.face([(x1, b, c), (x1, d, e), (x0, d, e), (x0, b, c)][::s], BLACK)
            m.face([(x0, b, c) for b, c in q][::s], BLACK)
        for y in AXLES: cross_wheel(m, s * .765, y, s)
    m.face([(-.78, -2.1, .22), (-.78, 2.1, .22), (.78, 2.1, .22), (.78, -2.1, .22)], BLACK)

    # the glass: one dark sheet, the bright line around it, then the panes
    edge = PchipInterpolator([-1.19, -1.13, -1.0, -.82, -.4, .1, .30, .45, .80], [1.03, 1.15, 1.26, 1.325, 1.342, 1.325, 1.285, 1.195, .955])
    def up(y, more=0.): b, t = float(BELT(y)), float(ROOF(y)); h = t - .05 * min(1, (t - b) * 4) - b; return float(np.clip((float(edge(y)) + more - b) / max(h, .02), .03, .985))
    Yo = np.linspace(-1.19, .80, 34); pane(m, Yo, [.005] * 34, [up(y, .020) for y in Yo], .005, BRIGHT, 5); pane(m, Yo[1:-1], [.045] * 32, [max(up(y, .006), .05) for y in Yo[1:-1]], .009, BLACK, 5)
    for a, b, n in ((-1.15, -.80, 9), (-.765, -.225, 10), (-.115, .745, 16)): Yk = np.linspace(a, b, n); pane(m, Yk, [.075] * n, [max(up(y, -.022), .08) for y in Yk], .014, DARK, 4)
    shield(m, 1.075, .355, .70, .565, .008, BLACK, True); shield(m, -1.735, -1.075, .665, .545, .008, BLACK, False); shield(m, 1.03, .40, .665, .535, .018, GLASS, True); shield(m, -1.69, -1.12, .63, .515, .018, GLASS, False)

    if glint is not None:                            # long thin lights, pointed at both ends, broken by the doors
        f = lambda y, z_: float(np.interp(z_, [q[1] for q in section(y)[:7]], [q[0] for q in section(y)[:7]])) + .007
        for a, b, z0, z1, w in ((-2.05, -1.62, .905, .895, .004), (-1.42, -1.10, .775, .770, .007), (-.74, -.10, .775, .765, .0075), (-.60, -.28, .728, .724, .005), (.10, .60, .762, .757, .009), (.42, .94, .735, .727, .006), (1.08, 1.42, .755, .752, .006), (1.75, 2.12, .700, .665, .005), (-.90, -.45, .690, .688, .003), (.20, .52, .690, .688, .003)):
            t = np.linspace(0, 1, 9); ys, zs, h = a + (b - a) * t, z0 + (z1 - z0) * t, 1.5 * w * np.sin(math.pi * np.clip(t, .02, .98)) ** .6
            for s in (1, -1):
                for k in range(8): m.face([(s * f(ys[j], zs[j] + e * h[j]), ys[j], zs[j] + e * h[j]) for j, e in ((k, -1), (k + 1, -1), (k + 1, 1), (k, 1))][::s], glint)

    # bumpers, black strips and sills
    for e in (1, -1):
        plan = [(.872, 1.975), (.866, 2.13), (.835, 2.27), (.74, 2.355), (.40, 2.395), (0, 2.405)] if e > 0 else [(.884, 1.625), (.878, 2.05), (.845, 2.25), (.75, 2.335), (.40, 2.365), (0, 2.37)]; plan = [(x, y * e) for x, y in plan]; plan += [(-x, y) for x, y in plan[::-1][1:]]
        n = [np.array((b[1] - a[1], a[0] - b[0])) * -e for a, b in zip(plan, plan[1:])]; n = [v / np.linalg.norm(v) for v in n]; n = [v if v @ np.array(((a[0] + b[0]) / 2, e * .6)) > 0 else -v for v, a, b in zip(n, plan, plan[1:])]; N = [n[0]] + [(u + v) / np.linalg.norm(u + v) for u, v in zip(n, n[1:])] + [n[-1]]
        def band(z0, z1, o0, o1, mat, tilt=0.):
            for k in range(len(plan) - 1):
                P = [(plan[j][0] + N[j][0] * o, plan[j][1] + N[j][1] * o, z) for j, o, z in ((k, o0, z0), (k + 1, o0, z0), (k + 1, o1, z1), (k, o1, z1))]; M = [(N[j][0] * math.cos(tilt), N[j][1] * math.cos(tilt), math.sin(tilt)) for j in (k, k + 1, k + 1, k)]; c = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); m.add(P, M, [(0, 1, 2), (0, 2, 3)] if np.dot(c, M[0]) > 0 else [(0, 2, 1), (0, 3, 2)], mat)
        band(.19, .345, -.045, -.012, BLACK, -.2); band(.345, .47, .0, .012, paint, -.1); band(.47, .545, .024, .024, BLACK); band(.545, .60, .012, .002, paint, .3); band(.60, .612, .002, -.10, paint, 1.4)
    strip(m, [(1.13, .505), (-.79, .505)], .022, BLACK, .016)
    strip(m, [(1.13, .285), (-.79, .285)], .055, BLACK, .008)
    for a in ([(1.02, .34), (1.03, .62), (1.00, .90)], [(.02, .34), (.02, .62), (-.04, .955)], [(-.80, .50), (-.86, .66), (-1.02, .80), (-1.10, .94)]): strip(m, a, .004, BLACK, .006)
    for y in (.11, -.85): strip(m, [(y + .105, .825), (y - .105, .832)], .016, BLACK, .016)

    def flat(x0, x1, z0, z1, y, mat):                # a patch on the upright nose or tail, on both sides
        for s in (1, -1): q = [(s * x0, y, z0), (s * x1, y, z0), (s * x1, y, z1), (s * x0, y, z1)]; m.face(q if (s * y < 0) else q[::-1], mat)
    flat(.02, .735, .575, .712, 2.312, BLACK);
    for z in (.605, .64, .675): flat(.02, .27, z, z + .010, 2.320, BRIGHT)
    for x in (.36, .60):
        for s in (1, -1): q = [(s * x + .062 * math.cos(TAU * k / 14), 2.326, .643 + .062 * math.sin(TAU * k / 14)) for k in range(14)]; m.face(q[::-1], LAMP if lit else WHITE)
    strip(m, [(2.295, .648), (2.225, .648)], .055, LAMP if lit else WHITE, .008)
    flat(.36, .765, .66, .90, -2.312, lens); flat(.40, .73, .70, .755, -2.316, RED); strip(m, [(-2.18, .727), (-2.29, .727)], .027, RED, .012); flat(.0, .34, .64, .92, -2.306, BLACK); flat(.0, .16, .69, .81, -2.314, WHITE); strip(m, [(-2.17, .78), (-2.295, .78)], .115, lens, .008)
    for s in (1, -1):                                # mirrors
        b = bmesh_ball(10, 6); f = lambda v, k: math.copysign(abs(v) ** k, v); P = [(s * (.945 + f(p[0], .7) * .085), .70 + f(p[1], .7) * .062, 1.00 + f(p[2], .7) * .062) for p in b[0]]; m.add(P, [(s * p[0], p[1], p[2]) for p in b[0]], [q[::s] for q in b[1]], paint)
    return m


def cross_wheel(m, x, y, s):
    n = 28; o = lambda r, k, d: (x + s * d, y + r * math.cos(TAU * k / n), .33 + r * math.sin(TAU * k / n)); r = .33
    prof = [(r * .94, -.10), (r, -.075), (r, .075), (r * .955, .102), (r * .70, .108)]
    for (r0, d0), (r1, d1) in zip(prof, prof[1:]):
        for k in range(n):
            q = [o(r0, k, d0), o(r0, k + 1, d0), o(r1, k + 1, d1), o(r1, k, d1)]; flat_ = r1 < r * .9; ns = [(s, 0, 0) if flat_ else (s * (d0 + d1) * 2, math.cos(TAU * j / n), math.sin(TAU * j / n)) for j in (k, k + 1, k + 1, k)]; c = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.add(q, ns, [(0, 1, 2), (0, 2, 3)] if np.dot(c, ns[0]) > 0 else [(0, 2, 1), (0, 3, 2)], BLACK)
    R0 = r * .70; m.face([o(R0, k, .03) for k in range(n)][::s], BLACK)
    for a, b, d0, d1 in ((R0, R0 * .90, .112, .100), (R0 * .40, R0 * .30, .094, .094)):
        for k in range(n): m.face([o(a, k, d0), o(a, k + 1, d0), o(b, k + 1, d1), o(b, k, d1)][::s], BRIGHT)
    m.face([o(R0 * .20, k, .102) for k in range(n)][::s], BRIGHT)
    for k in range(10):
        for t in (-1, 1):
            a0 = TAU * k / 10; a1 = a0 + t * TAU / 10 * .95; p, q = (np.array((math.cos(a) * q_, math.sin(a) * q_)) for a, q_ in ((a0, R0 * .26), (a1, R0 * .93))); u = (q - p) / np.linalg.norm(q - p); v = np.array((-u[1], u[0])) * .0085; m.face([(x + s * d, y + c[0], .33 + c[1]) for c, d in ((p - v, .094), (q - v, .100), (q + v, .100), (p + v, .094))][::s], BRIGHT)
