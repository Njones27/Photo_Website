"""What stands at Cape Canaveral: launch towers, the Vehicle Assembly Building, rockets, a crane, the fishing pier and the surf. Sizes are the published ones, looks come from Nathan's photos."""
from places.airshow import *
from aircraft import Plane

# colors of this place, after those of the air shows
VW, VG, TANK, INK, STEELY, CRANE, SEA = (PAINT(k) for k in range(7, 14))
ROCK, LATTICE, DUSKY = YELLOW, TEAL, SHADE      # nothing here is yellow, teal or an awning. Both towers show us their shaded side under a blue sky, so their gray and black are mixed warm
PAINTS = [[.36, .31, .24, .02] if k == 2 else [.47, .31, .175, .03] if k == 3 else [.062, .040, .022, .04] if k == 6 else c for k, c in enumerate(PAINTS)] + [[.56, .565, .56, .12], [.125, .130, .138, .15], [.50, .17, .045, .05], [.040, .034, .026, .06], [.36, .30, .23, .05], [.045, .11, .25, .1], [.17, .13, .14, .8]]


def lattice(m, c, w, z0, z1, n, r, mat, w1=None, x=True, girt=True, sides=4):
    """A square tower of steel: four legs, n floors of girders and crossed braces. c: its middle, w: its width, w1: the width on top."""
    w1 = w if w1 is None else w1; q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; at = lambda k, t: (c[0] + q[k % 4][0] * (w + (w1 - w) * t) / 2, c[1] + q[k % 4][1] * (w + (w1 - w) * t) / 2, z0 + (z1 - z0) * t)
    for k in range(4): bar(m, at(k, 0), at(k, 1), r * 2, mat)
    for j in range(n):
        a, b = j / n, (j + 1) / n
        for k in range(sides):
            if x: bar(m, at(k, a), at(k + 1, b), r, mat); bar(m, at(k + 1, a), at(k, b), r, mat)
            if girt: bar(m, at(k, b), at(k + 1, b), r * 1.3, mat)


def boom(m, a, b, w, n, r, mat, mat2=None, w1=None):
    """A lattice arm between two points."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, (0, 0, 1)); s = np.array((1., 0, 0)) if np.linalg.norm(s) < .05 else s / np.linalg.norm(s); t = np.cross(s, d); w1 = w if w1 is None else w1
    P_ = lambda k, u: a + (b - a) * u + (s * (1 if k in (0, 3) else -1) + t * (1 if k < 2 else -1)) * (w + (w1 - w) * u) / 2
    for j in range(n):
        u, v = j / n, (j + 1) / n; q = mat2 if mat2 is not None and v > .84 else mat
        for k in range(4): bar(m, P_(k, u), P_(k, v), r * 1.5, q); bar(m, P_(k, u), P_((k + 1) % 4, v), r, q)


def vab(fine=True):
    """The Vehicle Assembly Building, 160 m high: two doors for rockets in each long side, the flag and the badge in the south, the low bay in front. Its middle is that of the high part, north is north."""
    m = Mesh(); X, Y0, Y1, H = 79., -62., 67., 158.5                                    # half its width, south and north end
    def wall(a, b, z0, z1, n, out, ribs=True):
        """Panels with grooves between them, slightly uneven in tone."""
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / n; o = np.array(out, float)
        for k in range(n):
            p, q = a + d * (k + .02), a + d * (k + .98); u = o * (.35 if k % 2 else .0)
            m.face([(*(p + u), z0), (*(q + u), z0), (*(q + u), z1), (*(p + u), z1)], VW)
            if ribs: e, f = a + d * (k + .98), a + d * (k + 1.02); m.face([(*e, z0), (*f, z0), (*f, z1), (*e, z1)], STEELY)
            if k % 2:
                for w_, s in ((p, 1), (q, -1)): g = [(*w_, z0), (*(w_ + u), z0), (*(w_ + u), z1), (*w_, z1)]; both(m, g, VW)
    def door(cy, s):
        """An upright T of gray leaves that slide past each other, on the east (1) or west (-1) side."""
        x = s * (X + .6); lo, hi, w0, w1 = 34.7, 139., 23.2, 11.6
        P_ = lambda y0, y1, z0, z1, e, mat: both(m, [(x + s * e, y0, z0), (x + s * e, y1, z0), (x + s * e, y1, z1), (x + s * e, y0, z1)], mat)
        P_(cy - w0, cy + w0, 0, lo, 0, VG); P_(cy - w1, cy + w1, lo, hi, 0, VG)
        for k in range(8 if fine else 4): h = lo + (hi - lo) * k / (8 if fine else 4); P_(cy - w1, cy + w1, h, h + .9, .5, STEELY); m.box(min(x, x + s), max(x, x + s), cy - w1, cy + w1, h + .9, h + 1.3, INK, bottom=True)
        for k in range(5 if fine else 3): y = cy - w0 + 2 * w0 * k / (4 if fine else 2); P_(y - .5, y + .5, 0, lo, .5, STEELY)
        for y in (cy - w1 - 1.2, cy + w1 + 1.2): m.box(min(x, x + s * 1.2), max(x, x + s * 1.2), y - .8, y + .8, lo, hi + 1, VW)
        m.box(min(x, x + s * 1.6), max(x, x + s * 1.6), cy - w0 - 1, cy + w0 + 1, lo - .6, lo + 1.2, VW, bottom=True)
        if fine:
            for k in range(1, 26): h = lo + (hi - lo) * k / 26; P_(cy - w1, cy + w1, h, h + .16, .25, INK)
    n = 24 if fine else 10
    wall((X, Y0), (X, Y1), 0, H, n, (1, 0)); wall((-X, Y1), (-X, Y0), 0, H, n, (-1, 0)); wall((X, Y1), (-X, Y1), 0, H, n + 4, (0, 1)); wall((-X, Y0), (X, Y0), 0, H, n + 4, (0, -1))
    for cy in (-31., 33.): door(cy, 1); door(cy, -1)
    m.box(-X, X, Y0, Y1, H - .4, H, PALE); [m.box(x0, x1, y0, y1, H, H + 1.6, VW) for x0, x1, y0, y1 in ((-X, X, Y0, Y0 + 1), (-X, X, Y1 - 1, Y1), (-X, -X + 1, Y0, Y1), (X - 1, X, Y0, Y1))]
    for x, y, w, d, h in ((-30, -20, 14, 9, 5), (30, 25, 14, 9, 5), (0, 5, 22, 12, 7), (45, -35, 6, 6, 4), (-50, 40, 7, 7, 4)): m.box(x - w, x + w, y - d, y + d, H, H + h, VW)
    if fine: lattice(m, (0, 5), 5, H + 7, H + 17, 3, .16, STEELY)
    # the south side: the flag, 64 by 34 m, hung upright, and the round badge
    y = Y0 - .7; x0, w, h0, tall = -59., 33., 62., 63.
    P_ = lambda a, b, c, d, e, mat: m.face([(a, y - e, c), (b, y - e, c), (b, y - e, d), (a, y - e, d)], mat)
    for k in range(13): P_(x0 + w * k / 13, x0 + w * (k + 1) / 13, h0, h0 + tall, 0, RED if k % 2 == 0 else WHITE)
    P_(x0, x0 + w * 7 / 13, h0 + tall * .6, h0 + tall, .1, BLUE)
    for j in range(9 if fine else 0):
        for k in range(6 if j % 2 == 0 else 5): disc(m, (x0 + 1.6 + (k + (.5 if j % 2 else 0)) * 2.85, y - .2, h0 + tall * .625 + j * 2.7), (0, -1, 0), .72, WHITE, 5)
    disc(m, (36, y, 104), (0, -1, 0), 17, BLUE, 40 if fine else 18)
    try:
        import shapely.affinity; g = letters("NASA", 9.5); v = np.array(g.v); c = (v[:, :3].min(0) + v[:, :3].max(0)) / 2; s = 26 / np.ptp(v[:, 0]); L = Mesh(); L.i = list(g.i); L.v = [(-(a[0] - c[0]) * s + 36, y - .5 - (a[1] - c[1]) * .2, (a[2] - c[2]) * s + 104, -a[3], -a[4], a[5], WHITE) for a in g.v]; o = len(m.v); m.v += L.v; m.i += [k + o for k in L.i]
    except Exception as e: print("no letters", e)
    # the low bay in the south, with its own doors
    lx, ly, lh = 67., -145., 64.; wall((lx, ly), (lx, Y0), 0, lh, 14 if fine else 6, (1, 0)); wall((-lx, Y0), (-lx, ly), 0, lh, 14 if fine else 6, (-1, 0)); wall((-lx, ly), (lx, ly), 0, lh, 20 if fine else 8, (0, -1)); m.box(-lx, lx, ly, Y0, lh - .4, lh + .2, PALE)
    for h in (17, 34, 50): m.box(lx, lx + .7, ly + 3, Y0 - 3, h, h + 2.2, VG, bottom=True); m.box(-lx + 3, lx - 3, ly - .7, ly, h, h + 2.2, VG, bottom=True)
    return m


def control_center(fine=True):
    """The Launch Control Center: four floors on stilts of concrete, with the long tilted windows that look at the pads."""
    m = Mesh(); m.box(-57, 57, -24, 20, 0, 5, VG); m.box(-59, 59, -26, 22, 5, 20, VW, bottom=True)
    for k in range(4): x = -44 + k * 29.3; m.box(x - 12.5, x + 12.5, 22, 27, 13, 24, VW, bottom=True); m.face([(x + 11.5, 27.3, 14.5), (x - 11.5, 27.3, 14.5), (x - 11.5, 25.6, 23), (x + 11.5, 25.6, 23)], GLASS)
    m.box(-55, 55, -20, 22, 20, 24, VW)
    for k in range(22 if fine else 8): x = -57 + 114 * (k + .5) / (22 if fine else 8); m.box(x - .5, x + .5, -26.6, -26, 5, 20, STEELY)
    return m


def pad_tower(fine=True):
    """The fixed service structure of pad 39A as it is today: black cladding between dark steel, the white mast against lightning, the hoist and the white arm to the crew capsule. Heights from the top of the pad."""
    m = Mesh(); H = 78.; w = 12.4; n = 13; lattice(m, (0, 0), w, 0, H, n, .30 if fine else .4, DUSKY)
    for j in range(1, n + 1):
        h = H * j / n; m.box(-w / 2 - 1.2, w / 2 + 1.2, -w / 2 - 1.2, w / 2 + 1.2, h - .22, h, DUSKY, bottom=True)
        if fine:
            q = [(-w / 2 - 1.2, -w / 2 - 1.2), (w / 2 + 1.2, -w / 2 - 1.2), (w / 2 + 1.2, w / 2 + 1.2), (-w / 2 - 1.2, w / 2 + 1.2)]
            for k in range(4): bar(m, (*q[k], h + 1.1), (*q[(k + 1) % 4], h + 1.1), .10, LATTICE); [bar(m, (*(np.array(q[k]) * (1 - t) + np.array(q[(k + 1) % 4]) * t), h), (*(np.array(q[k]) * (1 - t) + np.array(q[(k + 1) % 4]) * t), h + 1.1), .08, LATTICE) for t in (0, .25, .5, .75)]
    m.box(-3.2, 3.2, -3.2, 3.2, 0, H + 3, DUSKY)                                           # the lifts
    for k, (h0, h1) in enumerate(((6, 24), (30, 48), (54, 72))): s = 1 if k % 2 else -1; m.face([(s * w / 2, -s * w / 2, h0), (s * w / 2, s * w / 2, h0), (s * w / 2, s * w / 2, h1), (s * w / 2, -s * w / 2, h1)], DUSKY); m.box(-w / 2, w / 2, -w / 2 - .2, -w / 2, h0 + 4, h1 - 6, DUSKY, bottom=True)
    m.box(-w / 2 - 6, w / 2 + 1, -4, 4, H - 15, H - 9, DUSKY, bottom=True); lattice(m, (-w / 2 - 4, 0), 6, H - 22, H - 15, 2, .2, DUSKY); m.box(-w / 2 - 8, -w / 2 - 6, -5, 5, H - 15.4, H - 9.5, LATTICE, bottom=True)
    lattice(m, (0, 0), 7, H, H + 7, 2, .22, DUSKY); m.box(-4, 4, -4, 4, H + 7, H + 7.5, LATTICE, bottom=True); m.lathe([(.95, H + 7), (.85, H + 12), (.62, H + 33), (0, H + 33.2)], 14, VW)
    m.box(4, 26, 5.4, 8.2, 60, 63.4, VW, bottom=True); m.box(26, 30, 4.4, 9.2, 59.4, 64, VW, bottom=True)                   # the arm to the capsule and its white room
    if fine:
        for x in np.arange(5, 26, 2.6): bar(m, (x, 5.3, 60), (x + 1.3, 5.3, 63.4), .14, LATTICE); bar(m, (x + 1.3, 5.3, 63.4), (x + 2.6, 5.3, 60), .14, LATTICE)
    for s in (-1, 1): bar(m, (s * 6, -6, 26), (s * 16, -22, 0), .8, DUSKY); bar(m, (s * 6, 6, 26), (s * 16, 22, 0), .8, DUSKY)
    return m


def water_tower(fine=True):
    """The white tank of 1.1 million litres that quiets a launch."""
    m = Mesh(); n = 28 if fine else 14; H = 76.; r = 7.6; prof = [(.2, H - 8.0), (3.0, H - 7.4), (5.6, H - 5.4), (7.2, H - 2.4), (r, 0 + H), (7.3, H + 2.6), (5.8, H + 4.8), (3.4, H + 6.4), (.6, H + 7.0), (0, H + 7.02)]
    m.lathe(prof, n, VW); m.lathe([(1.7, 0), (1.7, H - 7)], n, VW); m.lathe([(r + .1, H - .8), (r + 1.0, H - .8), (r + 1.0, H - .6), (r + .1, H - .6)], n, VW); tube(m, (0, 0, H + 7), (0, 0, H + 11), .2, .1, STEELY)
    for k in range(6):
        a = TAU * k / 6; b = TAU * (k + 1) / 6; P_ = lambda a, t: ((12.5 - 5.3 * t) * math.cos(a), (12.5 - 5.3 * t) * math.sin(a), (H - 1) * t); tube(m, P_(a, 0), P_(a, 1), 1.0, .9, VW)
        for t in (.25, .5, .75): tube(m, P_(a, t), P_(b, t), .34, .34, VW)
        for t in (0, .25, .5, .75) if fine else (): bar(m, P_(a, t), P_(b, t + .25), .10, VW); bar(m, P_(b, t), P_(a, t + .25), .10, VW)
    return m


def starship_tower(fine=True):
    """The launch and catch tower for Starship, 146 m of steel, with its two arms, the arm that fuels the ship and the launch mount."""
    m = Mesh(); H = 141.; w = 12.; n = 23; lattice(m, (0, 0), w, 0, H, n, .34 if fine else .46, LATTICE); m.box(-6.8, 6.8, -6.8, 6.8, H, H + 1, LATTICE, bottom=True); lattice(m, (2, 0), 6, H + 1, H + 6, 1, .3, LATTICE); bar(m, (-7, 0, H + 6.5), (12, 0, H + 6.5), 1.1, LATTICE)
    for k in range(4 if fine else 2): h = 18 + k * 32; m.box(-6.9, 6.9, -6.9, 6.9, h, h + .5, DUSKY, bottom=True)
    for s in (-1, 1): bar(m, (s * 3.4, -7.2, 2), (s * 3.4, -7.2, H - 4), .7, DUSKY)
    z0 = 78.                                                                                # the arms, half way up, and the carriage they ride on
    m.box(-8, 8, -9.6, -6.4, z0 - 5, z0 + 6, DUSKY, bottom=True)
    for s in (-1, 1): boom(m, (s * 6.6, -9, z0 + 1), (s * 8.4, -30, z0 + 1), 3.4, 7, .28, LATTICE); m.box(min(s * 5.6, s * 7), max(s * 5.6, s * 7), -30, -12, z0 + 2.6, z0 + 3.2, DUSKY, bottom=True)
    boom(m, (-5, -7, 34), (-15, -17, 34), 4.2, 4, .3, LATTICE); m.box(-19, -13, -22, -15, 31, 38, LATTICE, bottom=True)
    for k in range(6): a = TAU * k / 6; tube(m, (9 * math.cos(a), -26 + 9 * math.sin(a), 0), (6.6 * math.cos(a), -26 + 6.6 * math.sin(a), 15), 1.1, 1.0, LATTICE)
    m.lathe([(4.8, 14.5), (8.4, 14.5), (8.8, 18.5), (4.8, 18.5)], 24, LATTICE, 0, -26)
    for y in (10, 16): m.box(-16, 16, y, y + 4, 0, 5, VW)
    return m


def crane(fine=True, tall=118., mat=None, tip=RED):
    """A crawler crane with a blue lattice boom, a red head and its back mast."""
    mat = CRANE if mat is None else mat; m = Mesh(); m.box(-5, -3, -6, 6, 0, 2, INK); m.box(3, 5, -6, 6, 0, 2, INK); m.box(-3.4, 3.4, -9, 5, 2, 5.2, mat, bottom=True); m.box(-4.4, 4.4, -13, -9, 2.4, 6.5, INK, bottom=True); m.box(2, 4.4, 3, 6, 3, 6, GLASS)
    top = (0, 26., tall); boom(m, (0, 4, 4), top, 3.0, 26 if fine else 12, .17 if fine else .3, mat, tip); boom(m, (0, -3, 5), (0, -26, 38), 2.0, 9 if fine else 5, .15 if fine else .3, mat); boom(m, top, (0, 41, tall + 8), 2.2, 5, .16 if fine else .3, tip, w1=.6)
    for s in (-1, 1): bar(m, (s * 1.1, -26, 38), (s * 1.1, 26, tall), .12, INK); bar(m, (s * 1.1, -26, 38), (s * 2, -11, 6), .14, INK)
    bar(m, (0, 40.5, tall + 7.5), (0, 40.5, 42), .16, INK); m.box(-1, 1, 39.8, 41.2, 38, 42, RED, bottom=True); return m


def falcon9(fine=True):
    """A Falcon 9 with its fairing: 70 m long, nose to the north, the burnt lower stage, black legs and band. The middle lies half way."""
    m = Mesh(); n = 28 if fine else 14; r = 1.83; V = [(0, .7, INK), (0, r * .96, INK), (1.6, r, INK), (3, r, STEELY), (13, r, VW), (24, r, VW), (40.8, r, VW), (40.85, r, INK), (47.4, r, INK), (47.45, r, VW), (56.6, r, VW), (57.6, 2.6, VW), (63.5, 2.6, VW), (66.2, 2.25, VW), (68.4, 1.45, VW), (69.7, .55, VW), (70., .02, None)]
    ring = lambda y, q: [(q * math.cos(t), y - 35, q * math.sin(t)) for t in np.linspace(0, TAU, n + 1)]
    for (y0, a, mat), (y1, b, _) in zip(V, V[1:]):
        A, B_ = ring(y0, a), ring(y1, b)
        for k in range(n):
            t0, t1 = TAU * k / n, TAU * (k + 1) / n; s = (a - b) / max(.01, y1 - y0) if y1 - y0 > .06 else 0; N = [(math.cos(t), s, math.sin(t)) for t in (t0, t1)]; N = [tuple(np.array(v) / np.linalg.norm(v)) for v in N]
            m.add([A[k], A[k + 1], B_[k + 1], B_[k]], [N[0], N[1], N[1], N[0]], [(0, 2, 1), (0, 3, 2)], mat)
    for k in range(4):
        t = TAU * (k + .5) / 4; c, s = math.cos(t), math.sin(t); m.face([((r + .12) * c - s * 1.0, -34, (r + .12) * s + c * 1.0), ((r + .12) * c + s * 1.0, -34, (r + .12) * s - c * 1.0), ((r + .3) * c, -24.5, (r + .3) * s)], INK); m.face([((r + .12) * c + s * 1.0, -34, (r + .12) * s - c * 1.0), ((r + .12) * c - s * 1.0, -34, (r + .12) * s + c * 1.0), ((r + .3) * c, -24.5, (r + .3) * s)], INK)
        u = t + .78; c, s = math.cos(u), math.sin(u); bar(m, ((r + .1) * c, 5.0, (r + .1) * s), ((r + .1) * c, 6.6, (r + .1) * s), .8, STEELY)
    return m


def stack(fine=True):
    """The orange tank and the two white boosters of a space shuttle, 56 m high, as they stand at the visitor complex."""
    m = Mesh(); n = 36 if fine else 18; lift = 7.; m.lathe([(0, lift + .2), (2.4, lift + .6), (3.7, lift + 2.2), (4.2, lift + 4.4), (4.2, lift + 29), (4.12, lift + 29.3), (4.12, lift + 33), (4.2, lift + 33.3), (4.15, lift + 36), (3.8, lift + 39.2), (3.0, lift + 42.6), (1.9, lift + 45), (.8, lift + 46.4), (.12, lift + 47.4), (0, lift + 47.5)], n, TANK)
    for k in range(20 if fine else 0): t = TAU * k / 20; bar(m, (4.18 * math.cos(t), 4.18 * math.sin(t), lift + 29.2), (4.10 * math.cos(t), 4.10 * math.sin(t), lift + 33.2), .16, TANK)
    bar(m, (.6, 4.2, lift + 4), (.6, 4.2, lift + 37), .42, TANK); bar(m, (-1, 4.15, lift + 4), (-1, 4.15, lift + 36), .22, TANK)
    for s in (-1, 1):
        x = s * 6.25; z0 = lift - 4.4; m.lathe([(2.1, z0 - 1.2), (2.7, z0 + 1.6), (1.9, z0 + 1.7)], n, INK, x, 0); m.lathe([(1.95, z0 + 1.6), (1.87, z0 + 2.2), (1.87, z0 + 37.6), (1.80, z0 + 39), (1.2, z0 + 42.4), (.5, z0 + 44.8), (0, z0 + 45.4)], n, VW, x, 0)
        for h in (3.4, 5, 13.5, 24, 34.5): m.lathe([(1.88, z0 + h), (1.96, z0 + h + .05), (1.96, z0 + h + .34), (1.88, z0 + h + .4)], n, STEELY if h != 34.5 else INK, x, 0)
        for h in (12, 38): bar(m, (s * 4.0, 0, z0 + h), (s * 4.6, 0, z0 + h), .7, STEELY)
        for k in range(8): a = TAU * k / 8; bar(m, (x + 2.2 * math.cos(a), 2.2 * math.sin(a), 0), (x + 1.8 * math.cos(a), 1.8 * math.sin(a), z0 + 2.4), .3, STEELY)
    m.box(-11, 11, -4, 4, 0, .8, PALE); return m


def rocket(kind, fine=True):
    """The rockets of the garden, upright."""
    m = Mesh(); n = 20 if fine else 10
    if kind == "redstone": m.lathe([(1.0, 1.2), (.89, 2.2), (.89, 17)], n, WHITE); m.lathe([(.90, 11.5), (.90, 13.5)], n, INK); m.lathe([(.94, 17), (.94, 17.6), (.42, 20.0), (.36, 20.4)], n, INK); tube(m, (0, 0, 20.4), (0, 0, 24.2), .16, .12, RED); r = .89
    elif kind == "atlas": m.lathe([(2.0, 1), (1.6, 3), (1.52, 5), (1.52, 18), (.92, 23.0)], n, BRIGHT); m.lathe([(.95, 23), (.95, 23.6), (.42, 25.8)], n, INK); tube(m, (0, 0, 25.8), (0, 0, 29), .16, .12, RED); r = 1.5
    elif kind == "titan": m.lathe([(1.5, 1), (1.52, 2), (1.52, 27)], n, BRIGHT); m.lathe([(1.53, 14), (1.53, 15)], n, INK); m.lathe([(1.53, 27), (1.2, 29.6), (.7, 32), (.5, 33)], n, WHITE); r = 1.5
    else: m.lathe([(1.22, 1), (1.22, 12), (.8, 17), (.42, 18), (.42, 23), (.6, 23.4), (.6, 25.6), (0, 27.4)], n, WHITE); m.lathe([(1.23, 4), (1.23, 9)], n, BLUE); r = 1.2
    for k in range(4): t = TAU * (k + .5) / 4; c, s = math.cos(t), math.sin(t); both(m, [(r * c, r * s, 1), ((r + 1.0) * c, (r + 1.0) * s, .8), ((r + 1.0) * c, (r + 1.0) * s, 2.2), (r * c, r * s, 4)], INK if kind == "redstone" else STEELY)
    m.lathe([(2.6, 0), (2.6, .9), (0, .95)], n, PALE); return m


def saturn(fine=True):
    """The Saturn IB on its side, 68 m long, nose to the north."""
    m = Mesh(); n = 32 if fine else 14
    def body(V, cx=0, cz=4.6, k_=n):
        for (y0, a, mat), (y1, b, _) in zip(V, V[1:]):
            for k in range(k_): t0, t1 = TAU * k / k_, TAU * (k + 1) / k_; P_ = lambda y, q, t: (cx + q * math.cos(t), y, cz + q * math.sin(t)); m.add([P_(y0, a, t0), P_(y0, a, t1), P_(y1, b, t1), P_(y1, b, t0)], [(math.cos(t), 0, math.sin(t)) for t in (t0, t1, t1, t0)], [(0, 2, 1), (0, 3, 2)], mat)
    for k in range(8): t = TAU * k / 8; body([(-31, .9, WHITE if k % 2 else INK), (-16, .9, WHITE), (-10.4, .9, None)], 2.35 * math.cos(t), 4.6 + 2.35 * math.sin(t), 12 if fine else 6)
    body([(-34, 3.2, WHITE), (-30.6, 3.25, INK), (-29.6, 3.25, WHITE), (-29.5, 1.4, WHITE), (-10.4, 1.4, None)]); body([(-10.5, 3.25, WHITE), (-9, 3.3, INK), (-6, 3.3, WHITE), (6, 3.3, WHITE), (7.5, 3.3, INK), (8.4, 3.3, WHITE), (17.0, 1.95, BRIGHT), (24.6, 1.95, WHITE), (27.6, .5, WHITE), (28, .34, WHITE), (33.6, .3, WHITE), (34, .01, None)])
    for k in range(8): t = TAU * (k + .5) / 8; c, s = math.cos(t), math.sin(t); both(m, [(3.1 * c, -31, 4.6 + 3.1 * s), (5.6 * c, -33.6, 4.6 + 5.6 * s), (5.6 * c, -32, 4.6 + 5.6 * s), (3.1 * c, -26, 4.6 + 3.1 * s)], WHITE)
    for k in range(8): t = TAU * k / 8; q = 2.1 if k % 2 else .9; tube(m, (q * math.cos(t), -34, 4.6 + q * math.sin(t)), (q * math.cos(t), -36, 4.6 + q * math.sin(t)), .4, .75, STEELY)
    for y in (-24, -6, 12): m.box(-2.4, 2.4, y - .5, y + .5, 0, 2.2 if y < 10 else 3.0, STEELY)
    return m


def hercules(fine=True):
    """A dark gray C-130 with its gunship look: 29.8 m long, 40.4 m across, four engines and a tall fin."""
    p = Plane(29.8, fine); G = VG; n = 28 if fine else 14
    p.hull([(0, 0, -.55, .05, .05, .05, 2), (.5, 0, -.5, .72, .62, .62, 2), (1.6, 0, -.38, 1.30, 1.10, 1.12, 2.1), (2.6, 0, -.1, 1.72, 1.62, 1.55, 2.2), (4.2, 0, .05, 2.05, 2.10, 1.95, 2.3), (6, 0, .1, 2.15, 2.18, 2.05, 2.4), (18.6, 0, .1, 2.15, 2.18, 2.05, 2.4), (22, 0, .5, 1.95, 1.80, 1.50, 2.3), (26, 0, 1.15, 1.25, 1.10, .85, 2.1), (29.4, 0, 1.6, .45, .45, .30, 2), (29.8, 0, 1.62, .06, .06, .06, 2)], G, n, 34 if fine else 13)
    if fine: p.hull([(1.95, 0, .72, .9, .30, .30, 2.6), (2.35, 0, .95, 1.36, .42, .36, 2.8), (2.95, 0, 1.25, 1.62, .42, .30, 2.8), (3.3, 0, 1.45, 1.5, .30, .2, 2.4)], INK, 20, 8)
    p.right(); p.blade([(1.2, 2.05, 9.6, 14.5), (6.2, 2.1, 9.7, 14.4), (20.0, 2.35, 11.0, 13.4), (20.2, 2.36, 11.4, 13.1)], (.17, .16, .12, .08), G)
    for x in (4.95, 10.2):
        h = 1.62; p.hull([(6.9, x, h, .10, .10, .10, 2), (7.2, x, h, .42, .42, .42, 2), (8.0, x, h - .05, .58, .55, .75, 2.2), (10.5, x, h, .60, .55, .78, 2.2), (13.5, x, h + .1, .42, .40, .45, 2), (14.6, x, h + .2, .2, .2, .2, 2)], G, 16 if fine else 8, 14 if fine else 6)
    p.hull([(8.4, 8.3 if False else 7.6, 1.1, .05, .05, .05, 2), (9.6, 7.6, 1.0, .42, .42, .42, 2), (14, 7.6, 1.0, .42, .42, .42, 2), (16, 7.6, 1.1, .05, .05, .05, 2)], G, 12 if fine else 7, 10 if fine else 4)
    p.hull([(9.6, 2.1, -1.4, .1, .1, .1, 2), (10.8, 2.25, -1.35, .55, .75, .75, 2.4), (15.6, 2.25, -1.35, .55, .75, .75, 2.4), (17.4, 2.1, -1.3, .1, .1, .1, 2)], G, 14 if fine else 7, 10 if fine else 4)
    p.blade([(.3, 2.15, 24.6, 29.2), (7.9, 2.15, 26.0, 28.4), (8.1, 2.15, 26.4, 28.1)], (.11, .10, .07), G); p.both()
    m = p.m; top = 9.0; y = lambda s: 29.8 / 2 - s
    for s in (-1, 1): e = s * .22; f = [(e, y(22.2), 2.2), (e, y(28.6), 2.3), (e * .4, y(29.6), top), (e * .4, y(26.6), top)]; m.face(f if s < 0 else f[::-1], G); g = [(0, y(21.0), 2.1), (e, y(22.2), 2.2), (e * .4, y(26.6), top), (0, y(26.2), top)]; m.face(g if s < 0 else g[::-1], G); h = [(e, y(28.6), 2.3), (0, y(29.5), 2.3), (0, y(29.9), top), (e * .4, y(29.6), top)]; m.face(h if s < 0 else h[::-1], G)
    m.face([(-.1, y(26.2), top), (-.1, y(29.8), top), (.1, y(29.8), top), (.1, y(26.2), top)], G)
    for s_, z_ in ((8.2, -.6), (19.5, -.5), (20.6, -.4)): bar(m, (-1.9, y(s_), z_), (-3.6, y(s_) + .2, z_ - .3), .22, INK)      # the guns look out on the left
    return m


def breaker(m, line, away, r, tall=1.0, deep=5.5, fine=True, level=0.):
    """A wave that breaks along a line. away: the way it runs, toward the beach. Its back is smooth water, from the crest down lies white water that comes and goes along the wave, and a thin apron of foam runs ahead."""
    L = line.length; n = int(L / (.45 if fine else 1.2)); a = np.array(away, float); q = [r.uniform(0, 6) for _ in range(8)]; w = lambda t, k, f: math.sin(t * f + q[k])
    BACK = [(-deep, 0.), (-deep * .74, .10), (-deep * .5, .32), (-deep * .28, .64), (-deep * .12, .88), (0, 1.0)]; C, K = [], []
    for k in range(n + 1):
        t = L * k / n; p = line.interpolate(t); o = np.array((p.x, p.y)); env = max(0, math.sin(math.pi * k / n)) ** .95 * (.74 + .16 * w(t, 0, .19) + .10 * w(t, 1, .47)); wob = .6 * w(t, 2, .11) + .22 * w(t, 3, .53) + .10 * w(t, 4, 1.9)
        up = level + .02; h = tall * env; rough = .12 * w(t, 5, 1.3) + .08 * w(t, 6, 2.9) + r.uniform(-.03, .03); foam = max(.22, min(1., .45 + .75 * w(t, 7, .13) + .25 * w(t, 1, .41))) * min(1, env * 2)
        P_ = lambda d, z_: (*(o + a * (d + wob)), up + z_); B_ = [P_(d * (.6 + .4 * env), h * z_) for d, z_ in BACK]
        front = [P_(.0, h), P_(.16 + .05 * rough, h * .90), P_(.30, h * .62), P_(.42, h * .30), P_(.62, h * .08), P_(1.0, .0)]
        lip = -deep * .22 * foam * (.7 + 2 * abs(rough)); white = [P_(lip, h * (.74 + .26 * (1 - foam)) + .03), P_(0, h + .05 + .10 * foam * h), P_(.26 + .5 * foam * (.8 + rough), h * (.80 + rough)), P_((.5 + 1.0 * foam) * (1 + rough), h * (.42 + rough) * foam + .03), P_((.9 + 1.9 * foam) * (1 + 1.6 * rough), .05), P_((1.0 + 2.6 * foam) * (1 + 2.2 * rough), .012)]
        C.append((B_ + front[1:], white, foam))
    def skin(R, mat):
        G = np.array(R); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(dv, du); N *= np.sign(N[..., 2:3].mean() or 1); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; up_ = N[..., 2].mean() > 0
        for i in range(len(G) - 1):
            for j in range(G.shape[1] - 1):
                f = [G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]]; g = [N[i, j], N[i, j + 1], N[i + 1, j + 1], N[i + 1, j]]; c = np.cross(f[1] - f[0], f[2] - f[0]); flip = np.dot(c, g[0]) < 0; m.add([tuple(v) for v in f], [tuple(v) for v in g], [(0, 2, 1), (0, 3, 2)] if flip else [(0, 1, 2), (0, 2, 3)], mat)
    skin([c[0] for c in C], SEA); run = []
    for c in C + [(0, 0, 0)]:
        if c[2] > .04: run.append(c[1])
        else:
            if len(run) > 3: skin(run, CLOTH)
            run = []


def lace(m, line, away, r, wide, lift, z_, thick=.45):
    """Foam that the last wave left: a thin wandering net of white on wet sand or on the water."""
    L = line.length; a = np.array(away, float); u = np.array((-a[1], a[0]))
    for _ in range(int(L * wide * thick)):
        p = line.interpolate(r.uniform(0, L)); q = np.array((p.x, p.y)) + a * wide * r.random() ** 1.6; g = r.uniform(0, TAU); l = r.uniform(.5, 2.4); w = r.uniform(.008, .028); d = u * math.cos(g) + a * math.sin(g) * .35; pts = [q + d * l * k / 4 + a * (.16 * l * math.sin(k * 1.6 + g * 3) + r.uniform(-.04, .04)) for k in range(5)]
        for b, c in zip(pts, pts[1:]): e = np.array((-(c - b)[1], (c - b)[0])); e = e / (np.linalg.norm(e) or 1) * w; f = [(*(b - e), z_(*b) + lift), (*(c - e), z_(*c) + lift), (*(c + e), z_(*c) + lift), (*(b + e), z_(*b) + lift)]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], CLOTH)
