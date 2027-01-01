"""Downtown Indianapolis at Christmas, for both stories: Monument Circle with its monument strung with lights, the Hilbert Circle Theatre, the cathedral, the Salesforce Tower, Market Street and the Statehouse.
Sizes come from OpenStreetMap, public dimensions and Nathan's own photos."""
from places.city import *

C = np.array((852.1, 58.0)); G = 217.7; V_, A_, W_, R_, GR, NBLUE, MAG, ORG, FIL, SIGN = range(40, 50)      # the glowing materials
OLD = PAINT(13)      # bronze that has turned green
PANE, CHARCOAL, WINE, SILVER_ = (PAINT(k) for k in (14, 15, 16, 17))      # a dark window that shines, and three car paints
DIM[:] = [PANE, PANE, PANE, GLASS]
polar = lambda r, t, c=C: (c[0] + r * math.sin(t), c[1] + r * math.cos(t))                                   # t: heading, 0 is north
square = lambda w, c=(0, 0), d=None: [(c[0] - w / 2, c[1] - (d or w) / 2), (c[0] + w / 2, c[1] - (d or w) / 2), (c[0] + w / 2, c[1] + (d or w) / 2), (c[0] - w / 2, c[1] + (d or w) / 2)]
STRINGS, LAMPS = [], []
warm = lambda x, y, up=4.3, k=1., reach=24: LAMPS.append([round(x, 1), round(y, 1), up, round(6 * k, 2), round(3.5 * k, 2), round(1.55 * k, 2), reach])


def string(a, b, sag=0., gap=.3, colors="y", size=1.): STRINGS.append([*(round(float(v), 2) for v in (*a, *b)), sag, gap, colors, size])


def moved(m, first, turn=0., at=(0, 0, 0), size=1.):
    c, s = math.cos(turn), math.sin(turn); m.v[first:] = [((p[0] * c - p[1] * s) * size + at[0], (p[0] * s + p[1] * c) * size + at[1], p[2] * size + at[2], p[3] * c - p[4] * s, p[3] * s + p[4] * c, *p[5:]) for p in m.v[first:]]


def molding(m, w, z0, steps, mat, d=None):
    """Bands of stone around a square shaft: steps are (how far out, how high)."""
    for e, h in steps: m.prism(square(w + 2 * e, d=(d or w) + 2 * e), z0, z0 + h, mat, bottom=True); z0 += h
    return z0


# ---------------------------------------------------------------- the monument
def victory(m, z0, mat=OLD):
    """The bronze figure on top, 9 m, with a torch in her raised hand and a sword."""
    P = dict(foot=(0, 0, .2, 1.0), hem=(0, .05, 1.4, .95), knee=(0, .08, 2.6, .62), hip=(0, 0, 3.9, .56), waist=(0, -.02, 4.8, .40), chest=(0, .03, 5.7, .52), neck=(0, .02, 6.4, .20), head=(.02, .04, 7.0, .30), top=(.02, .02, 7.35, .22),
             sl=(-.62, .02, 5.95, .24), el=(-1.15, .10, 5.0, .17), hl=(-1.3, .5, 4.2, .13), sr=(.62, .02, 6.0, .24), er=(1.15, .05, 7.0, .17), hr=(1.35, .05, 8.1, .13))
    o = body(P, [("foot", "hem"), ("hem", "knee"), ("knee", "hip"), ("hip", "waist"), ("waist", "chest"), ("chest", "neck"), ("neck", "head"), ("head", "top"), ("chest", "sl"), ("sl", "el"), ("el", "hl"), ("chest", "sr"), ("sr", "er"), ("er", "hr")], 2, .8)
    k = len(m.v); from_blender(m, o, mat); bpy.data.objects.remove(o); tube(m, (1.35, .05, 8.0), (1.45, .05, 9.2), .12, .16, mat); m.dome(.26, 9.2, .5, 8, FIL, 1.45, .05, 3); tube(m, (-1.3, .5, 4.4), (-1.75, .55, .9), .10, .05, mat); m.lathe([(1.25, 0), (1.25, .25), (1.0, .4)], 16, mat); moved(m, k, math.pi, (0, 0, z0), .92)


def prow(m, z0, r, size, mat=OLD):
    """Ship's prows on the four sides of a bronze band, with anchors and swags between them."""
    for k in range(4):
        n = len(m.v); s = size; Y = [0, .5, 1.1, 1.7]; W = [.75, .62, .36, .04]; Z = [(0, 1.5), (.05, 1.62), (.25, 1.85), (.75, 2.35)]
        for (y0, w0, (a0, b0)), (y1, w1, (a1, b1)) in zip(list(zip(Y, W, Z)), list(zip(Y, W, Z))[1:]):
            for q in (1, -1): f = [(q * w0 * .45, y0, a0), (q * w1 * .45, y1, a1), (q * w1, y1, b1), (q * w0, y0, b0)]; m.face(f if q > 0 else f[::-1], mat)
            m.face([(-w0, y0, b0), (w0, y0, b0), (w1, y1, b1), (-w1, y1, b1)], mat); m.face([(w0 * .45, y0, a0), (-w0 * .45, y0, a0), (-w1 * .45, y1, a1), (w1 * .45, y1, a1)], mat)
        tube(m, (0, 1.5, 2.1), (0, 2.1, 3.1), .20, .10, mat); m.dome(.24, 3.0, .35, 6, mat, 0, 2.15, 2)
        for q in (-1, 1):
            tube(m, (q * 1.25, .16, .15), (q * 1.25, .16, 1.75), .13, .13, mat); tube(m, (q * .85, .16, 1.5), (q * 1.65, .16, 1.5), .10, .10, mat)
            for a, b in zip([math.pi * (1 + j / 6) for j in range(6)], [math.pi * (1 + (j + 1) / 6) for j in range(6)]): tube(m, (q * 1.25 + .5 * math.cos(a), .16, .65 + .5 * math.sin(a)), (q * 1.25 + .5 * math.cos(b), .16, .65 + .5 * math.sin(b)), .14, .14, mat)
            tube(m, (q * 1.9, .1, .3), (q * 2.35, .7, 2.1), .16, .06, mat); tube(m, (q * 2.35, .7, 2.1), (q * 2.6, .9, 2.5), .06, .16, mat)
        half_ring(m, (0, .12, 1.7), np.array((1., 0, 0)), 2.4, .16, 10, mat, .5); moved(m, n, 0, (0, 0, 0), s); moved(m, n, 0, (0, r, 0)); moved(m, n, -k * math.pi / 2, (0, 0, z0))


def eagle(m, z0, y, size, turn, mat=OLD):
    n = len(m.v); P = dict(tail=(0, .1, 0, .22), belly=(0, .3, .7, .34), breast=(0, .42, 1.2, .32), head=(0, .55, 1.75, .17), beak=(0, .82, 1.7, .05)); o = body(P, [("tail", "belly"), ("belly", "breast"), ("breast", "head"), ("head", "beak")], 1, .9); from_blender(m, o, mat); bpy.data.objects.remove(o)
    for q in (-1, 1):
        for j in range(6): a = .35 + j * .17; tip = (q * 2.5 * math.cos(a * .9), .1, 1.0 + 1.5 * math.sin(a * 1.5) - j * .1); b = (q * .25, .22, 1.35 - j * .12); w = .16; f = [(b[0], b[1], b[2] - w), (tip[0], tip[1], tip[2] - w), (tip[0], tip[1], tip[2] + w), (b[0], b[1], b[2] + w)]; m.face(f, mat); m.face(f[::-1], mat)
    moved(m, n, 0, (0, 0, 0), size); moved(m, n, 0, (0, y, 0)); moved(m, n, -turn, (0, 0, z0))


def group(m, side, fine):
    """The stone figures on the east and west side: soldiers around a flag on a bed of rock."""
    n = len(m.v); r = random.Random(3 + side); b = dict(legs=520, shirt=560, vest=420, head=520, hands=260, hair=160, eyes=0, boots=200, belt=60, gear=160, hat=200, gun=160, rounds=0, towel=120, rest=40); b = b if fine else {k: v * .35 for k, v in b.items()}
    for x, y, h, w in ((-3, .3, 1.2, 2.2), (0, 0, 1.9, 2.4), (3, .4, 1.1, 2.1), (-1.6, 1.2, .8, 1.6), (1.7, 1.3, .7, 1.7)): m.prism([(x + w * r.uniform(.8, 1.1) * math.cos(a), y + w * .7 * r.uniform(.8, 1.1) * math.sin(a)) for a in np.linspace(0, TAU, 8)[:-1]], 0, h, STONE, scale=.72)
    for i, (x, y, h, t, size) in enumerate(((-3.3, .5, 1.1, .5, 1.75), (-1.5, 1.2, .75, .15, 1.7), (.1, .1, 1.85, 0, 1.95), (1.7, 1.2, .65, -.2, 1.7), (3.3, .5, 1.05, -.6, 1.75), (-.9, -.5, 2.0, .3, 1.8), (1.2, -.5, 2.0, -.3, 1.8))): stand(m, "infantry", (i + side) % 3, STONE, b, size, x, y, t, h)
    tube(m, (-.4, -.4, 1.8), (.9, .2, 8.4), .16, .10, STONE); P = [[(.9 - 1.0 * v - u * 1.9 + .2 * math.sin(u * 7), .2 + .35 * math.sin(u * 6 + v * 2), 8.2 - 3.6 * v - u * .9) for u in np.linspace(0, 1, 7)] for v in np.linspace(0, 1, 5)]; loft(m, P, STONE); loft(m, P, STONE, True)
    return n


def soldiers(fine=True):
    """Soldiers' and Sailors' Monument, 86.7 m, its middle at 0, its foot at the level of the street."""
    m = Mesh(); N = 26 if fine else 8; lime, trim = STONE, WARM; T = 5.2                                      # T: the terrace the shaft stands on
    m.prism(circle(40, 15.2), -1, T, lime); m.prism(circle(40, 15.5), T - .5, T - .2, trim, bottom=True)
    for s in (-1, 1):                                                                                        # broad stairs to the north and south, between cheeks of stone
        for k in range(N): z1 = T * (1 - k / N); a, b = 13.0 + 15.6 * k / N, 13.0 + 15.6 * (k + 1) / N; m.box(-10.4, 10.4, *sorted((s * a, s * b)), max(-1, z1 - 1.2), z1, lime)
        for q in (-1, 1):
            m.box(*sorted((q * 10.4, q * 12.6)), *sorted((s * 12, s * 21)), -1, T, lime); m.box(*sorted((q * 10.3, q * 12.7)), *sorted((s * 12, s * 21.1)), T, T + .35, trim, bottom=True)
            m.box(*sorted((q * 10.4, q * 12.6)), *sorted((s * 21, s * 29.4)), -1, 2.6, lime); m.box(*sorted((q * 10.3, q * 12.7)), *sorted((s * 21, s * 29.5)), 2.6, 2.9, trim, bottom=True)
    for s in (-1, 1):                                                                                        # the cascades to the east and west, basins one over the other
        for r, h in ((28.4, .9), (24.6, 2.2), (20.4, 3.6)):
            R = [(s * (6 + (r - 6) * math.cos(t)), (r - 8.5) * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 21)]
            for (x0, y0), (x1, y1) in zip(R, R[1:]):
                I0, I1 = (s * (6 + (abs(x0) - 6) * .955), y0 * .955), (s * (6 + (abs(x1) - 6) * .955), y1 * .955); f = [(x0, y0), (x1, y1), I1, I0]; f = f if s > 0 else f[::-1]
                m.prism(f, -1, h, lime); w = [(*I0, h - .25), (*I1, h - .25), (s * 6, 0, h - .25)]; m.face(w if s > 0 else w[::-1], HONED)
    molding(m, 14.2, T, ((0, .5), (-.35, .5), (-.7, .45)), lime); z = T + 1.45                               # the die with its inscriptions
    m.prism(square(12.7), z, 16.2, lime, scale=.955)
    if True:
        for k in range(4):
            n = len(m.v); y = 6.3
            for q in (-1, 1): m.box(*sorted((q * 4.5, q * 5.8)), 5.7, y + .28, z, 15.6, lime); m.box(*sorted((q * 4.35, q * 5.95)), 5.7, y + .45, 15.0, 15.6, trim, bottom=True)
            if k % 2 == 0:                                                                                   # bronze door under a stone lintel, and the panel with its lines
                m.box(-1.25, 1.25, 5.8, y + .06, z, z + 3.6, BLACK); m.box(-1.75, -1.25, 5.8, y + .30, z, z + 3.9, trim); m.box(1.25, 1.75, 5.8, y + .30, z, z + 3.9, trim); m.box(-2.05, 2.05, 5.8, y + .5, z + 3.9, z + 4.5, trim, bottom=True)
                m.box(-3.0, 3.0, 5.8, y + .10, 11.4 - .2, 14.9, trim); fine and [m.box(-2.4 + .25 * (j % 3), 2.4 - .25 * (j % 3), 5.8, y + .125, 14.4 - j * .36, 14.4 - j * .36 + .13, WEATHERED) for j in range(9)]
            moved(m, n, -k * math.pi / 2)
        for s in (-1, 1): n = group(m, (s + 1) // 2, fine); moved(m, n, -s * math.pi / 2, (s * 8.6, 0, T + .9))
        for x, y, t, k in ((-6.9, 6.9, math.pi / 4, 0), (6.9, 6.9, -math.pi / 4, 1), (-6.9, -6.9, 3 * math.pi / 4, 2), (6.9, -6.9, -3 * math.pi / 4, 0)):                                   # a sentinel at every corner
            m.box(x - 1.0, x + 1.0, y - 1.0, y + 1.0, T, T + 2.2, lime); stand(m, "infantry", k, lime, {k_: v * (1 if fine else .35) for k_, v in dict(legs=600, shirt=650, vest=500, head=700, hands=300, hair=200, eyes=0, boots=250, belt=80, gear=250, hat=250, gun=250, rounds=0, towel=200, rest=60).items()}, 1.75, x, y, t, T + 2.2)
    z = molding(m, 12.1, 16.2, ((.15, .4), (.45, .35), (.95, .5), (1.25, .45), (.7, .4)), trim)
    if fine:
        for k in range(4):                                                                                   # blocks under the cornice
            n = len(m.v); [m.box(-6.6 + j * .82, -6.6 + j * .82 + .42, 6.4, 7.0, 16.95, 17.42, trim, bottom=True) for j in range(17)]; moved(m, n, -k * math.pi / 2)
    m.prism(square(10.6), z, z + 1.2, lime, scale=.9); z += 1.2; prow(m, z - .2, 4.55, 1.5); m.prism(square(9.3), z, z + .8, OLD); m.prism(square(9.1), z + 2.3, z + 2.9, OLD, bottom=True); m.prism(square(8.9), z, 27.6, lime, scale=.93)
    if fine: [eagle(m, 23.3, 5.05, 1.35, k * math.pi / 2) for k in range(4)]
    z = molding(m, 8.3, 27.6, ((.2, .35), (.55, .4), (.25, .3)), trim); m.prism(square(8.2), z, z + 3.2, lime, scale=.95); prow(m, z + .4, 3.85, 1.35); m.prism(square(8.5), z + 2.6, z + 3.3, OLD, bottom=True)
    z += 3.2; w0, w1, z1 = 7.35, 5.5, 66.2; n = 5
    for k in range(n): a, b = z + (z1 - z) * k / n, z + (z1 - z) * (k + 1) / n; m.prism(square(w0 + (w1 - w0) * k / n), a, b, lime, scale=(w0 + (w1 - w0) * (k + 1) / n) / (w0 + (w1 - w0) * k / n))
    if fine:
        for k in range(4):                                                                                   # slits of light up the stair
            for h in np.arange(z + 4, z1 - 3, 5.6): y = (w0 + (w1 - w0) * (h - z) / (z1 - z)) / 2 + .02; f = [(.32, y, h), (-.32, y, h), (-.32, y - .02, h + 1.3), (.32, y - .02, h + 1.3)]; n = len(m.v); m.face(f, DARK); moved(m, n, -k * math.pi / 2)
    y = w1 + .35; m.prism(square(y), 58.4, 60.0, OLD, bottom=True); molding(m, y, 60.0, ((.12, .25),), OLD)                       # the band with the years of the war
    for k in range(4): n = len(m.v); t = letters("1865" if k % 2 else "1861", .95); o = len(m.v); m.i += [i + o for i in t.i]; m.v += [(x, y_ + y / 2 + .02, h + 59.2, nx, ny, nz, GOLD) for x, y_, h, nx, ny, nz, q in t.v]; moved(m, n, -k * math.pi / 2)
    z = molding(m, 5.6, z1, ((.15, .4), (.5, 1.7), (.75, .3), (1.05, .45)), trim); BAL = z                       # frieze and balcony
    if fine:
        for k in range(4): n = len(m.v); [m.box(-3.0 + j * .5, -3.0 + j * .5 + .3, 3.2, 3.42 + .1 * (j % 3), 67.0, 68.1 - .15 * (j % 2), lime) for j in range(12)]; [m.box(-3.75 + j * .34, -3.75 + j * .34 + .14, 3.62, 3.76, z, z + .95, trim) for j in range(23)]; m.box(-3.85, 3.85, 3.55, 3.82, z + .95, z + 1.15, trim, bottom=True); moved(m, n, -k * math.pi / 2)
    m.prism(square(4.9), z, z + 3.4, lime)
    for k in range(4):
        n = len(m.v)
        for x in (-1.25, 0, 1.25): m.face([(x + .4, 2.47, z + .8), (x - .4, 2.47, z + .8), (x - .4, 2.47, z + 2.8), (x + .4, 2.47, z + 2.8)], FIL)
        moved(m, n, -k * math.pi / 2)
    z = molding(m, 4.9, z + 3.4, ((.25, .3), (.5, .3), (-.2, .5)), trim); m.lathe([(2.1, z), (1.9, z + 1.6), (2.05, z + 1.8), (1.4, z + 2.3)], 16, lime); z += 2.3; victory(m, z); print("top", round(z + 8.8, 1)); return m, BAL


def candelabrum(fine=True):
    """One of the bronze candelabra beside the stairs, 13 m, with two crowns of lights."""
    m = Mesh(); n = 14 if fine else 7; m.prism(square(3.0), 0, .9, STONE); m.prism(square(2.5), .9, 2.5, STONE, scale=.92); m.prism(square(2.7), 2.5, 2.8, WARM, bottom=True)
    m.lathe([(1.0, 2.8), (.85, 3.3), (.45, 3.8), (.55, 4.2), (.34, 4.6), (.26, 8.0), (.42, 8.2), (.62, 8.5), (.30, 8.9), (.24, 10.4), (.7, 10.8), (.95, 11.3), (.5, 11.5), (.2, 11.8), (.10, 13.0), (.24, 13.3), (.0, 13.7)], n, OLD)
    for h, r, count in ((8.3, 1.35, 6), (10.6, 1.0, 4)):
        for k in range(count):
            a = TAU * k / count + .3; c, s = math.cos(a), math.sin(a); tube(m, (.3 * c, .3 * s, h), (r * .75 * c, r * .75 * s, h + .55), .10, .08, OLD); tube(m, (r * .75 * c, r * .75 * s, h + .55), (r * c, r * s, h + .1), .08, .06, OLD)
            m.dome(.17, h - .22, .30, 8, W_, r * c, r * s, 3); m.lathe([(.02, h - .55), (.17, h - .22)], 8, W_, r * c, r * s)
        if fine: [tube(m, (r * .8 * math.cos(a), r * .8 * math.sin(a), h + .5), (r * .8 * math.cos(b), r * .8 * math.sin(b), h + .5), .07, .07, OLD) for a, b in zip(np.linspace(0, TAU, 17), np.linspace(0, TAU, 17)[1:])]
    for k in range(4): a = TAU * k / 4 + .78; tube(m, (.9 * math.cos(a), .9 * math.sin(a), 2.8), (.32 * math.cos(a), .32 * math.sin(a), 5.0), .30, .12, OLD)
    return m


def twin_lamp(fine=True):
    """The street lamp of downtown: a dark fluted post with two globes."""
    m = Mesh(); n = 10 if fine else 5; m.lathe([(.24, 0), (.24, .3), (.16, .5), (.12, 1.0), (.075, 1.15), (.055, 3.7), (.10, 3.8), (.04, 4.3), (.0, 4.45)], n, DARK)
    for s in (-1, 1): tube(m, (0, 0, 3.5), (s * .48, 0, 3.72), .06, .05, DARK); m.lathe([(.05, 3.70), (.12, 3.80)], n, DARK, s * .5); m.lathe([(.12, 3.80), (.21, 4.0), (.22, 4.15), (.13, 4.38), (.0, 4.42)], n, FIL, s * .5); m.lathe([(.14, 4.38), (.05, 4.52), (0, 4.62)], n, DARK, s * .5)
    return m


def bare_tree(m, at, h, seed, bulbs=None, gap=.25, depth=4, mat=BRONZE, spread_=.62, size=.6, wrap=1):
    """A tree without leaves, drawn branch by branch, and strings of bulbs wound along it."""
    r = random.Random(seed)
    def grow(p, d, l, w, k):
        q = p + d * l; limb(m, p, q, w * .5, w * .34, mat, 6 if k < 3 else 4)
        if bulbs and k < depth:
            for j in range(wrap if k < 2 else 1): o = np.array((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * (w * .6 + .02); string(p + o, q + o * .7, 0, gap, bulbs, size)
        if k >= depth: return
        for j in range(r.choice((2, 3)) if k else 4):
            a = r.random() * TAU; e = spread_ * r.uniform(.6, 1.2) * (1. if j or k == 0 else .35); side = np.cross(d, (math.cos(a), math.sin(a), .3)); side /= np.linalg.norm(side); v = d * math.cos(e) + side * math.sin(e) + np.array((0, 0, .12)); v /= np.linalg.norm(v); grow(q, v, l * r.uniform(.62, .82), w * .62, k + 1)
    grow(np.array(at, float), np.array((r.uniform(-.05, .05), r.uniform(-.05, .05), 1.)), h * .27, h * .042, 0)


def arc_wall(P):
    """A wall along a bent line, walked with the outside on the right: at(s, z, out), its length."""
    P = [np.array(p, float) for p in P]; L = np.concatenate([[0], np.cumsum([np.hypot(*(b - a)) for a, b in zip(P, P[1:])])]); S = [shapely.LineString(P).interpolate(s) for s in np.linspace(0, L[-1], 60)]
    def at(s, h, e=0.):
        s = min(max(s, 0), L[-1]); f = lambda t: np.array([np.interp(t, L, [p[k] for p in P]) for k in (0, 1)]); p = f(s); a, b = f(max(0, s - 1.2)), f(min(L[-1], s + 1.2)); d = (b - a) / np.hypot(*(b - a)); q = p + np.array((d[1], -d[0])) * e; return (float(q[0]), float(q[1]), h)
    return at, float(L[-1])


def bent(m, at, s0, s1, z0, z1, e, mat, back=None, n=None, top=True, z2=None, z3=None):
    """A box on the bent wall, from s0 to s1, standing e out of it. back: where it starts. z2, z3: its heights at s1, for sloping ones."""
    n = n or max(1, round((s1 - s0) / 1.1)); back = 0. if back is None else back; z2, z3 = z0 if z2 is None else z2, z1 if z3 is None else z3; S = [s0 + (s1 - s0) * k / n for k in range(n + 1)]; lo = lambda k: z0 + (z2 - z0) * k / n; hi = lambda k: z1 + (z3 - z1) * k / n
    for k in range(n):
        a, b = S[k], S[k + 1]; m.face([at(a, lo(k), e), at(b, lo(k + 1), e), at(b, hi(k + 1), e), at(a, hi(k), e)], mat)
        if top: m.face([at(a, hi(k), e), at(b, hi(k + 1), e), at(b, hi(k + 1), back), at(a, hi(k), back)], mat); m.face([at(a, lo(k), back), at(b, lo(k + 1), back), at(b, lo(k + 1), e), at(a, lo(k), e)], mat)
    if top: m.face([at(s0, z0, back), at(s0, z0, e), at(s0, z1, e), at(s0, z1, back)], mat); m.face([at(s1, z2, e), at(s1, z2, back), at(s1, z3, back), at(s1, z3, e)], mat)


# ---------------------------------------------------------------- the Hilbert Circle Theatre
FRONT = [(913.0, 13.2), (910.1, 9.4), (909.2, 8.3), (906.9, 5.6), (904.2, 2.8), (900.7, -.3), (899.2, -1.5)]
BODY = [(950.5, -13), (950.9, .9), (929.6, 1.4), (913.7, 14.3), *FRONT, (916.5, -33), (916.1, -45.8), (949.5, -46.7)]


def theatre(g0, fine=True):
    """The Hilbert Circle Theatre of 1916: a bent front of white terracotta under a lit cornice, with its marquee of bulbs, green doors and poster cases. In the metres of the place."""
    m = Mesh(); at, L = arc_wall(FRONT); T, TR, SH = MARBLE, WARM, .02; H = 12.0; B = lambda *a, **k: bent(m, at, *a, **k); c0, c1 = 4.9, L - 4.9; GREEN = PAINT(0); mid = (c0 + c1) / 2
    b_ = lambda s0, s1, z0, z1, e, mat, **k: bent(m, at, s0, s1, g0 + z0, g0 + z1, e, mat, **{q: (g0 + v if q in ("z2", "z3") else v) for q, v in k.items()})
    ring = outline(shapely.Polygon(BODY), 0, .1); front = shapely.LineString(FRONT).buffer(.25)
    for a, b in zip(ring, ring[1:]):
        if not front.contains(shapely.LineString([a, b])): m.face([(*a, g0 - 2), (*b, g0 - 2), (*b, g0 + H - .6), (*a, g0 + H - .6)], BRICK)
    lid(m, ring, g0 + H - .6, ASPHALT); m.box(921, 947, -40, -6, g0 + H - .6, g0 + H + 6, BRICK, ASPHALT)
    # the wall itself, open where the windows and the mural are
    for s0, s1, z0, z1 in ((0, L, 4.6, 5.6), (0, .75, 5.6, 9.6), (4.15, c0, 5.6, 9.6), (c1, L - 4.15, 5.6, 9.6), (L - .75, L, 5.6, 9.6), (0, L, 9.6, H), (c0, c1, 5.6, 9.6)): b_(s0, s1, z0, z1, 0, T, top=False)
    for w0, w1 in ((.75, 4.15), (L - 4.15, L - .75)):                                                        # the two tall windows with their wreaths
        b_(w0, w1, 5.6, 9.6, -.45, NBLUE if False else GLASS, top=False); b_(w0 + .2, w1 - .2, 5.8, 7.0, -.42, SIGN, top=False)
        for s in (w0, w1): d = .12; b_(s - d, s + d, 5.6, 9.6, .10, T, back=-.45)
        for j in (1, 2): s = w0 + (w1 - w0) * j / 3; b_(s - .05, s + .05, 5.6, 9.6, -.3, DARK_METAL, back=-.45)
        b_(w0, w1, 8.4, 8.52, -.3, DARK_METAL, back=-.45); b_(w0 - .2, w1 + .2, 5.35, 5.6, .28, TR); s = (w0 + w1) / 2
        if fine:
            for j in range(16):
                a, b = TAU * j / 16, TAU * (j + 1) / 16; tube(m, at(s + .62 * math.cos(a), g0 + 7.4 + .62 * math.sin(a), -.18), at(s + .62 * math.cos(b), g0 + 7.4 + .62 * math.sin(b), -.18), .26, .26, HEDGE)
                p = at(s + .62 * math.cos(a), g0 + 7.4 + .62 * math.sin(a), 0.); string(p, p, 0, 1, "y", .22)
    for s in (0.35, 4.5, L - 4.5, L - .35): b_(s - .35, s + .35, 0, 11.0, .22, T); b_(s - .45, s + .45, 10.6, 11.0, .34, TR); b_(s - .45, s + .45, 0, .8, .32, WARM)                          # flat pillars
    if fine:                                                                                                 # carved frieze over the wings, medallions, and the frame of the mural
        for s0, s1 in ((.8, 4.1), (L - 4.1, L - .8)):
            b_(s0, s1, 10.0, 10.12, .14, TR); r = random.Random(int(s0 * 9)); [b_(s, s + r.uniform(.12, .22), 10.2 + r.uniform(0, .35), 10.75 + r.uniform(0, .45), r.uniform(.06, .16), T) for s in np.arange(s0, s1 - .2, .17)]
        for s in (c0 + .6, c1 - .6): p = [at(s + .42 * math.cos(a), g0 + 10.4 + .62 * math.sin(a), .14) for a in np.linspace(0, TAU, 15)[:-1]]; m.face(p, TR); [tube(m, a, b, .1, .1, T) for a, b in zip(p, p[1:] + p[:1])]
    u0, u1 = c0 + 1.5, c1 - 1.5; F = .06                                                                     # the mural: dancers in a park, in flat greens and cream
    b_(u0 - .25, u1 + .25, 6.0, 10.35, F, TR); b_(u0, u1, 6.2, 10.15, F + .04, PAINT(1), top=False); w = u1 - u0; X = lambda t: u0 + w * t
    b_(X(.62), X(1.), 6.2, 10.15, F + .06, PAINT(2), top=False); b_(X(0), X(1.), 6.2, 6.95, F + .07, PAINT(3), top=False)
    for t, h, k in ((.06, 1.5, .10), (.17, 1.1, .12), (.30, .8, .1), (.40, 1.0, .08)): m.face([at(X(t - k / 2), g0 + 6.9, F + .08), at(X(t + k / 2), g0 + 6.9, F + .08), at(X(t), g0 + 6.9 + h, F + .08)], PAINT(2))
    for t, h, lean, mat in ((.52, 6.5, .02, 4), (.60, 6.45, -.03, 1), (.70, 6.6, .04, 4), (.79, 6.55, .0, 1), (.86, 6.5, -.02, 4)):
        q = lambda s, y: at(X(t + s), g0 + h + y, F + .10); m.face([q(-.035, .45), q(.035, .45), q(.018 + lean, 1.15), q(-.018 + lean, 1.15)], PAINT(mat)); m.face([q(-.02, 0), q(-.008, 0), q(.0, .5), q(-.016, .5)], PAINT(4)); m.face([q(.006, 0), q(.02, 0), q(.018, .5), q(.0, .5)], PAINT(4)); m.face([q(lean + .014 * math.cos(a), 1.32 + .13 * math.sin(a)) for a in np.linspace(0, TAU, 9)[:-1]], PAINT(4))
        m.face([q(.01 + lean, 1.10), q(.055 + lean, 1.42), q(.050 + lean, 1.48), q(lean, 1.18)], PAINT(4))
    # cornice with bulbs under it, following the pediment over the middle
    p0, p1, RISE = c0 - .9, c1 + .9, 3.3; b_(0, L, H - .55, H - .2, .30, T); b_(0, L, H - .2, H + .25, .95, TR); b_(0, L, H + .25, H + .5, 1.12, T)
    for s0, s1, za, zb in ((p0, mid, 0, RISE), (mid, p1, RISE, 0)): b_(s0, s1, H + .5 + za, H + .85 + za, .55, T, z2=H + .5 + zb, z3=H + .85 + zb); b_(s0, s1, H + .85 + za, H + 1.15 + za, 1.12, TR, z2=H + .85 + zb, z3=H + 1.15 + zb)
    n = 12
    for k in range(n):
        s0, s1 = p0 + (p1 - p0) * k / n, p0 + (p1 - p0) * (k + 1) / n; h = lambda s: H + .5 + RISE * (1 - abs(s - mid) / (mid - p0)); m.face([at(s0, g0 + H + .5, .1), at(s1, g0 + H + .5, .1), at(s1, g0 + h(s1), .1), at(s0, g0 + h(s0), .1)], T); m.face([at(s1, g0 + H + .5, -.3), at(s0, g0 + H + .5, -.3), at(s0, g0 + h(s0), -.3), at(s1, g0 + h(s1), -.3)], T)
    if fine:
        r = random.Random(4); [b_(s, s + .2, H + .7, H + .7 + max(.2, (RISE - 1.3) * (1 - abs(s - mid) / (mid - p0 - 1.2)) * r.uniform(.6, 1)), r.uniform(.16, .3), T) for s in np.arange(p0 + 1.8, p1 - 1.9, .27)]
        for k in range(int(L / .42)): s = (k + .5) * L / int(L / .42); b_(s - .09, s + .09, H - .42, H - .2, .82, T, n=1)
        for k in range(int(L / .85)):                                                                        # palmettes along the edge
            s = (k + .5) * L / int(L / .85)
            if p0 < s < p1: hh = H + 1.15 + RISE * (1 - abs(s - mid) / (mid - p0))
            else: hh = H + .5
            m.face([at(s - .13, g0 + hh, 1.05), at(s + .13, g0 + hh, 1.05), at(s + .17, g0 + hh + .25, 1.05), at(s, g0 + hh + .45, 1.05), at(s - .17, g0 + hh + .25, 1.05)], T); m.face([at(s + .13, g0 + hh, 1.0), at(s - .13, g0 + hh, 1.0), at(s, g0 + hh + .45, 1.0)], T)
    P = [at(s, g0 + H - .28, .62) for s in np.linspace(.2, L - .2, 14)]; [string(a, b, 0, .36, "y", .75) for a, b in zip(P, P[1:])]
    for a, b in ((p0, mid), (mid, p1)): Q = [at(s, g0 + H + .74 + RISE * (1 - abs(s - mid) / (mid - p0)), .85) for s in np.linspace(a, b, 5)]; [string(u, v, 0, .36, "y", .75) for u, v in zip(Q, Q[1:])]
    b_(.1, L - .1, H - .235, H - .205, .5, FIL, back=.32); [LAMPS.append([*(round(v, 1) for v in at(s, 0, 1.6)[:2]), 4, 3.4, 2.6, 1.7, 9]) for s in (3, mid, L - 3)]
    # the ground floor: green doors, poster cases, shop windows
    b_(0, L, 3.9, 4.6, .12, TR); b_(0, L, 0, 3.9, -.9, SIGN, top=False); b_(0, L, 3.0, 3.12, -.55, GREEN, back=-.9)
    for s in np.arange(.8, L - .7, 1.02): b_(s - .07, s + .07, 0, 3.9, -.55, GREEN, back=-.9); b_(s + .07, s + .95, 0, .75, -.62, GREEN, back=-.9); b_(s + .47, s + .55, .75, 3.0, -.62, GREEN, back=-.9)
    for s, col in ((.9, 5), (4.6, 6), (5.6, 7), (L - 5.6, 5), (L - 4.7, 6), (L - 2.4, 5)):                                                 # poster cases with their lit posters
        ww = 1.5 if s > L - 3 else .52; b_(s - ww - .12, s + ww + .12, .5, 3.5, .30, GREEN, back=-.9); b_(s - ww, s + ww, .9, 3.0, .32, PAINT(col), top=False); b_(s - ww * .7, s + ww * .7, 2.3, 2.6, .335, SIGN, top=False); b_(s - ww * .5, s + ww * .5, 1.2, 1.9, .335, PAINT(4), top=False); b_(s - ww - .2, s + ww + .2, 3.5, 3.75, .42, GREEN, back=-.9); b_(s - ww - .2, s + ww + .2, 0, .5, .38, WARM, back=-.9)
        LAMPS.append([*(round(v, 1) for v in at(s, 0, 1.2)[:2]), 2.4, 1.6, 1.0, .5, 7])
    # the marquee, hung from the wall on rods
    a0, a1, E_, Z = 3.4, L - 4.4, 5.6, 4.75; b_(a0, a1, Z + .12, Z + .95, E_, GREEN, back=E_ - .22); b_(a0, a1, Z, Z + .12, E_ + .08, GREEN, back=0); b_(a0, a1, Z + .8, Z + .86, E_ - .2, DARK_METAL, back=0)
    for s in (a0, a1): m.face([at(s, g0 + Z, 0), at(s, g0 + Z, E_), at(s, g0 + Z + .95, E_), at(s, g0 + Z + .95, 0)][::1 if s == a0 else -1], GREEN); m.face([at(s, g0 + Z, 0), at(s, g0 + Z, E_), at(s, g0 + Z + .95, E_), at(s, g0 + Z + .95, 0)][::-1 if s == a0 else 1], GREEN)
    if fine:
        for s in np.arange(a0 + .15, a1, .52):                                                               # scallops along its edge
            m.face([at(s + .22 * math.cos(a), g0 + Z + .95 + .3 * math.sin(a), E_) for a in np.linspace(math.pi, 0, 7)], GREEN); m.face([at(s + .22 * math.cos(a), g0 + Z + .95 + .3 * math.sin(a), E_ - .04) for a in np.linspace(0, math.pi, 7)], GREEN)
        for e in np.arange(.3, E_, .52): [m.face([at(s, g0 + Z + .95 + .3 * math.sin(a), e + .22 * math.cos(a)) for a in np.linspace(*(t if s == a0 else t[::-1]), 7)], GREEN) for s in (a0, a1) for t in ((0, math.pi), (math.pi, 0))]
    for s in np.linspace(a0 + .1, a1 - .1, 8): string(at(s, g0 + Z - .06, .5), at(s, g0 + Z - .06, E_ - .1), 0, .21, "y", 1.5)
    Q = [at(s, g0 + Z - .06, E_ - .05) for s in np.linspace(a0 + .1, a1 - .1, 8)]; [string(u, v, 0, .21, "y", 1.5) for u, v in zip(Q, Q[1:])]
    for s in (a0 + 1.4, a1 - 1.4): tube(m, at(s, g0 + Z + .9, E_ - .4), at(s, g0 + 8.9, .1), .07, .07, DARK_METAL); m.dome(.22, g0 + 8.75, .3, 8, DARK_METAL, *at(s, 0, .12)[:2], 3)
    for s in (a0 + 2, mid, a1 - 2): LAMPS.append([*(round(v, 1) for v in at(s, 0, 3.2)[:2]), 4.4, 4.0, 2.8, 1.6, 17])
    q0, q1 = a0 + 2.0, a1 - 1.2; qm = q0 + (q1 - q0) * .62; b_(q0, qm, Z - 1.25, Z - .08, E_ - .1, PAINT(5), back=E_ - .13); b_(qm, q1, Z - 1.25, Z - .08, E_ - .1, WHITE, back=E_ - .13)                             # the banner under it
    def words(text, tall, s, h, e, mat, deep=.02):
        t = letters(text, tall, deep); o = len(m.v); m.i += [i + o for i in t.i]; p = lambda x, e_: at(s - x, 0, e_)[:2]; m.v += [(*p(x, e + y), h + g0 + zz, *(np.array(at(s, 0, 1)[:2]) - at(s, 0, 0)[:2]) * ny, nz, mat) for x, y, zz, nx, ny, nz, _ in t.v]
    words("YULETIDE CELEBRATION", .30, (q0 + qm) / 2, Z - .83, E_ - .07, WHITE); words("INDIANAPOLIS SYMPHONY ORCHESTRA", .11, (q0 + qm) / 2, Z - 1.08, E_ - .07, WHITE)
    words("HILBERT CIRCLE THEATRE", .34, mid, Z + .32, E_ + .03, FIL); return m


# ---------------------------------------------------------------- the Statehouse
def statehouse(g0, fine=True):
    """The east front and the dome of the Indiana Statehouse of 1888. In the metres of the place."""
    m = Mesh(); L_, T, D = STONE, WARM, SLATE; yc = 67.9; X = 502.6; g = g0
    def pane(y, z0, z1, w, x, arch=False, lit=None):                                                         # a window in a wall that looks east
        mat = lit or GLASS; e = .10; q = lambda y_, z_, d=0.: (x + d, y_, z_); m.face([q(y - w / 2, z0, .02), q(y + w / 2, z0, .02), q(y + w / 2, z1, .02), q(y - w / 2, z1, .02)], mat)
        for s in (-1, 1): m.box(x, x + .22, *sorted((y + s * w / 2, y + s * (w / 2 + .24))), z0 - .1, z1 + (0 if arch else .1), T)
        m.box(x, x + .34, y - w / 2 - .35, y + w / 2 + .35, z0 - .35, z0 - .05, T, bottom=True)
        if arch:
            A = [(y + w / 2 * math.cos(a), z1 + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]; m.face([q(*p, .02) for p in A], mat)
            for p, r in zip(A, A[1:]): o = lambda v: (y + (v[0] - y) * 1.25, z1 + (v[1] - z1) * 1.25); f = [q(*p, .2), q(*o(p), .2), q(*o(r), .2), q(*r, .2)]; m.face(f, T)
        else: m.box(x, x + .42, y - w / 2 - .4, y + w / 2 + .4, z1 + .1, z1 + .5, T, bottom=True)
        if fine: m.box(x, x + .08, y - .05, y + .05, z0, z1, DARK_METAL); m.box(x, x + .08, y - w / 2, y + w / 2, (z0 + z1) / 2 - .05, (z0 + z1) / 2 + .05, DARK_METAL)
    def front(y0, y1, x, h, cols):                                                                           # one part of the front: ground floor of heavy blocks, two floors, cornice
        m.box(x - 3, x, y0, y1, g - 2, g + h, L_)
        for k in range(8 if fine else 0): m.box(x, x + .10, y0 - .05, y1 + .05, g + .5 + k * .62, g + .98 + k * .62, L_, bottom=True)
        for z0, z1, e in ((5.4, 5.8, .30), (12.3, 12.6, .22), (h - 2.6, h - 2.2, .20), (h - 1.5, h - 1.1, .55), (h - 1.1, h - .7, .95)): m.box(x - 1, x + e, y0 - e * .8, y1 + e * .8, g + z0, g + z1, T, bottom=True)
        if fine: [m.box(x, x + .55, y, y + .3, g + h - 1.85, g + h - 1.5, T, bottom=True) for y in np.arange(y0, y1, .8)]
        for y in cols: pane(y, g + 1.7, g + 4.4, 1.3, x); pane(y, g + 7.2, g + 10.0, 1.5, x, True); pane(y, g + 13.7, g + 16.3, 1.4, x)
    front(2.5, 55.6, X - 8, 20, [8 + 5.2 * k for k in range(9)]); front(80.2, 145, X - 8, 20, [85 + 5.4 * k for k in range(11)]); front(9, 26, X - 4, 21.4, [12.2, 17.5, 22.8]); front(120, 137, X - 4, 21.4, [123.2, 128.5, 133.8]); front(51.4, 57.6, X - 1.5, 22.2, [54.5]); front(78.2, 84.4, X - 1.5, 22.2, [81.3])
    for y0, y1 in ((9, 26), (120, 137)): m.hip(X - 22, X - 3.6, y0 - .4, y1 + .4, g + 21.2, g + 27, D, flat=.3)
    m.box(417, X - 9, 4, 143, g - 2, g + 19.2, L_, SLATE); m.gable(430, X - 9, 57, 79, g + 19.2, g + 26, "x", L_, D); m.box(X - 6, X - 2.6, 57.4, 78.4, g - 2, g + 21, L_)
    # the portico: a ground floor with doors, six great columns, arched windows behind them, and the pediment
    m.box(X - 3, X + .8, 57.4, 78.4, g - 2, g + 6.0, L_); m.box(X - 3, X + 1.2, 57.0, 78.8, g + 5.6, g + 6.2, T, bottom=True)
    for k in range(7 if fine else 0): m.box(X + .8, X + .9, 57.4, 78.4, g + .6 + k * .7, g + 1.12 + k * .7, L_, bottom=True)
    for y in (61.6, 67.9, 74.2):
        m.box(X + .7, X + .95, y - 1.0, y + 1.0, g, g + 3.7, BLACK); m.box(X + .7, X + 1.25, y - 1.45, y + 1.45, g + 3.7, g + 4.2, T, bottom=True); pane(y, g + 7.2, g + 10.4, 2.2, X - 2.6, True, FIL); pane(y, g + 14.0, g + 16.6, 1.9, X - 2.6, False, SIGN)
        m.box(X - 2.6, X - 1.3, y - 1.6, y + 1.6, g + 6.6, g + 7.0, T, bottom=True)
        for q in np.linspace(-1.5, 1.5, 9 if fine else 3): m.box(X - 1.45, X - 1.35, y + q - .05, y + q + .05, g + 7.0, g + 8.0, DARK_METAL)
        m.box(X - 1.5, X - 1.3, y - 1.6, y + 1.6, g + 8.0, g + 8.12, DARK_METAL)
    for y in (58.4, 60.0, 65.0, 70.8, 75.8, 77.4):
        m.box(X - .9, X + .9, y - .72, y + .72, g + 6.2, g + 7.3, T); fluted(m, X, y, .66, g + 7.3, g + 18.8, L_, 16 if fine else 7, 3 if fine else 1, 1.25)
        if fine: m.lathe([(.60, g + 17.3), (.80, g + 17.9), (.74, g + 18.0), (.95, g + 18.6)], 14, T, X, y)
    m.box(X - 3, X + .9, 57.2, 78.6, g + 18.8, g + 20.3, L_, bottom=True); m.box(X - 3, X + 1.5, 56.6, 79.2, g + 20.9, g + 21.4, T, bottom=True); m.box(X - 3, X + 1.1, 57.0, 78.8, g + 20.3, g + 20.9, T, bottom=True)
    if fine: [m.box(X + 1.0, X + 1.4, y, y + .3, g + 20.5, g + 20.9, T, bottom=True) for y in np.arange(57, 78.6, .75)]
    a, b, h = 56.6, 79.2, 4.6; m.face([(X + .7, a + 1, g + 21.4), (X + .7, b - 1, g + 21.4), (X + .7, yc, g + 21.4 + h - .35)], L_)
    for y0, y1, z0, z1 in ((a, yc, 0, h), (yc, b, h, 0)):
        f = lambda x, e: [(x, y0, g + 21.4 + z0 + e), (x, y1, g + 21.4 + z1 + e)]; p, q = f(X + 1.6, 0), f(X + 1.6, .55); m.face([p[0], p[1], q[1], q[0]], T); m.face([q[0], q[1], *f(X - 14, .55)[::-1]], D); m.face([f(X + .7, 0)[0], f(X + .7, 0)[1], p[1], p[0]][::-1], T)
    if fine:
        r = random.Random(8)
        for y in np.arange(a + 3, b - 3, .42): t = (h - 1.6) * (1 - abs(y - yc) / (yc - a - 2.2)); t > .3 and m.box(X + .7, X + r.uniform(.8, 1.05), y, y + r.uniform(.22, .36), g + 21.7, g + 21.7 + t * r.uniform(.55, 1), T)
    # steps, and the statue of a governor in front
    m.steps(X + .8, X + 7, 58, 78, g - .4, g + .1, "E", 4, L_); m.box(X + 12, X + 15, yc - 1.5, yc + 1.5, g - 1, g + 2.6, L_); m.box(X + 11.4, X + 15.6, yc - 2.1, yc + 2.1, g - 1, g + .6, L_)
    if fine: stand(m, "infantry", 1, BRONZE, dict(legs=500, shirt=500, vest=400, head=500, hands=200, hair=150, eyes=0, boots=150, belt=50, gear=0, hat=0, gun=0, rounds=0, towel=0, rest=20), 1.6, X + 13.5, yc, -math.pi / 2, g + 2.6)
    # the dome: a square block, the drum with its lit arched windows, a ring of small windows, ribs of copper and the lantern
    x, y = 458.2, 69.2; n = 48 if fine else 20; ring = lambda *P, mat=L_, k=n: m.lathe([(r, g + h_) for r, h_ in P], k, mat, x, y)
    m.box(x - 15, x + 15, y - 15, y + 15, g + 18, g + 28.5, L_, D); m.box(x - 15.5, x + 15.5, y - 15.5, y + 15.5, g + 28, g + 28.8, T, D, bottom=True); ring((13.2, 28.6), (13.2, 31.2), (12.6, 31.2), (12.6, 33.4), (11.4, 33.4), (11.4, 44.8), (12.2, 44.8), (12.2, 45.6), (12.9, 45.9), (12.9, 46.5), (11.9, 46.5), (11.9, 49.4), (12.4, 49.6), (12.4, 50.1), (11.2, 50.2))
    for k in range(12):
        t = TAU * k / 12; c, s = math.cos(t), math.sin(t); q = lambda u, z_, r: (x + c * r - s * u, y + s * r + c * u, g + z_)
        A = [(1.35 * math.cos(a), 40.9 + 1.35 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]; m.face([q(-1.35, 35.2, 11.46), q(1.35, 35.2, 11.46), *(q(u, z_, 11.46) for u, z_ in A)], FIL)
        for p, r in zip(A, A[1:]): o = lambda v: (v[0] * 1.28, 40.9 + (v[1] - 40.9) * 1.28); m.face([q(*p, 11.75), q(*o(p), 11.75), q(*o(r), 11.75), q(*r, 11.75)], T)
        if fine: [m.face([q(u - .05, 35.2, 11.5), q(u + .05, 35.2, 11.5), q(u + .05, 41.8, 11.5), q(u - .05, 41.8, 11.5)], DARK_METAL) for u in (-.45, .45)]; m.face([q(-1.35, 38.6, 11.5), q(1.35, 38.6, 11.5), q(1.35, 38.75, 11.5), q(-1.35, 38.75, 11.5)], DARK_METAL)
        m.face([q(-.7, 47.2, 11.95), q(.7, 47.2, 11.95), q(.7, 48.7, 11.95), q(-.7, 48.7, 11.95)], DARK)
        for d in (-.12, .12): t2 = t + TAU / 24 + d; m.lathe([(.62, g + 33.4), (.62, g + 34.2), (.42, g + 34.4), (.36, g + 43.4), (.62, g + 44.2), (.62, g + 44.8)], 10 if fine else 5, T, x + 11.75 * math.cos(t2), y + 11.75 * math.sin(t2))
    f = m.dome(11.3, g + 50.1, 11.4, n, PAINT(8), x, y, 14 if fine else 7, 3.0)
    for k in range(24 if fine else 12):
        t = TAU * k / (24 if fine else 12); c, s = math.cos(t), math.sin(t); P = [(x + (r + .16) * c, y + (r + .16) * s, h_ + .06) for r, h_ in (f(v) for v in np.linspace(0, 1, 9))]; [tube(m, u, v, .34, .30, PAINT(9)) for u, v in zip(P, P[1:])]
    ring((3.7, 60.9), (3.7, 61.7), (3.3, 61.9), (2.0, 61.9), (2.0, 66.6), (3.0, 66.8), (3.0, 67.3), (2.6, 67.5), k=24); m.dome(2.6, g + 67.5, 2.6, 24, PAINT(8), x, y, 6); ring((.5, 70), (.35, 71.5), (0, 72.2), k=10, mat=GOLD)
    for k in range(12): t = TAU * k / 12; m.column(x + 2.75 * math.cos(t), y + 2.75 * math.sin(t), .24, g + 61.9, g + 66.6, T, 8, False)
    ring((2.05, 62.2), (2.05, 66.4), k=16, mat=SIGN); tube(m, (x, y, g + 72), (x, y, g + 79.5), .16, .08, STEEL)
    for k in range(7):
        for j in range(6): w = lambda u, v: (x + .1 + u * .3 * .4, y + .1 + u * .42, g + 79.3 - v * .27 - .12 * math.sin(u * 1.1)); mat = BLUE if k < 4 and j < 3 else RED if k % 2 == 0 else WHITE; q = [w(j, k), w(j, k + 1), w(j + 1, k + 1), w(j + 1, k)]; m.face(q, mat); m.face(q[::-1], mat)
    return m


# ---------------------------------------------------------------- towers, the cathedral, signs
def salesforce(g0, fine=True):
    """The tallest building of the state, 214 m to the roof: bands of pink granite and glass in a zigzag, steps at the corners, two masts."""
    m = Mesh(); r = random.Random(12); x0, x1, y0, y1 = 905.2, 962.2, 159.6, 196.4; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; F = 4.1; floors = 48; PINK = PAINT(10)
    def plan(step):
        a, b = (x1 - x0) / 2, (y1 - y0) / 2; P = []
        def side(L, teeth, amp): return [(-L + 2 * L * k / (teeth * 2), amp if k % 2 else 0.) for k in range(teeth * 2 + 1)] if fine else [(-L, 0), (L, 0)]
        for k, (hx, hy) in enumerate(((a, b), (b, a), (a, b), (b, a))):
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]; e = 3 + step * 3.4; L = hx - e; pts = [(u, -hy - v) for u, v in side(L, 4 if k % 2 == 0 else 3, 1.7)]; pts += [(hx - e + e * .5, -hy + e * .0 + .01), (hx - e * .5, -hy + e * .5)]
            P += [(cx + u * c - v * s, cy + u * s + v * c) for u, v in pts]
        return P
    z_ = g0; m.prism(square(1, (cx, cy)), 0, .1, PINK)
    for i in range(floors):
        step = 0 if i < 34 else 1 if i < 40 else 2 if i < 45 else 3; R = plan(step); a, b = g0 + 8 + i * F, g0 + 8 + (i + 1) * F; run = 0
        for k in range(len(R)):
            p, q = np.array(R[k]), np.array(R[(k + 1) % len(R)])
            if np.hypot(*(q - p)) < .05: continue
            m.face([(*p, a), (*q, a), (*q, a + F * .44), (*p, a + F * .44)], PINK)
            run = r.randint(2, 7) if run <= 0 and r.random() < (.24 if i > 40 else .012) else run - 1; m.face([(*p, a + F * .44), (*q, a + F * .44), (*q, b), (*p, b)], (AM := (A_ if i > 40 else r.choice((FIL, SIGN)))) if run > 0 else r.choice(DIM))
        if i in (33, 39, 44, 47) : lid(m, [*R, R[0]], b, PINK)
    R = plan(0); [m.face([(*p, g0 - 2), (*q, g0 - 2), (*q, g0 + 8), (*p, g0 + 8)], PINK) for p, q in zip(R, R[1:] + R[:1])]; t = g0 + 8 + floors * F
    for k in range(4): e = 17 - k * 3.6; m.box(cx - e, cx + e, cy - 9 + k * 1.5, cy + 9 - k * 1.5, t + k * 2.2, t + (k + 1) * 2.2, PINK)
    for s in (-1, 1): tube(m, (cx + s * 7, cy, t + 8), (cx + s * 7, cy, t + 30), .9, .25, WHITE); m.dome(.5, t + 30, .6, 6, R_, cx + s * 7, cy, 2); m.dome(.4, t + 19, .6, 6, R_, cx + s * 7 + .5, cy, 2)
    for turn, (px, py) in ((0, (cx, y1 + .3)), (math.pi, (cx, y0 - .3)), (math.pi / 2, (x0 - .3, cy))): n = len(m.v); q = letters("salesforce", 3.6, .4); m.i += [i + n for i in q.i]; m.v += [(*p[:6], W_) for p in q.v]; moved(m, n, turn, (px, py, t + 1.2))
    return m


def cathedral(g0, fine=True):
    """Christ Church Cathedral of 1859: rough limestone, a tower with a broach spire, a nave under slate, gabled doors. In the metres of the place."""
    m = Mesh(); L_, T, D = PAINT(11), WARM, SLATE; x, y, w = 872.6, 140.0, 6.4; g = g0
    m.prism(square(w + 1.0, (x, y)), g - 2, g + 1.6, L_); m.prism(square(w, (x, y)), g + 1.6, g + 21, L_)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for h, e in ((8, 1.05), (14, .75), (19.5, .45)): m.box(*sorted((x + sx * (w / 2 - .2), x + sx * (w / 2 + e))), *sorted((y + sy * (w / 2 - 1.1), y + sy * (w / 2 + .12))), g - 1, g + h, T if h < 9 else L_); m.box(*sorted((x + sx * (w / 2 - 1.1), x + sx * (w / 2 + .12))), *sorted((y + sy * (w / 2 - .2), y + sy * (w / 2 + e))), g - 1, g + h, L_)
    def lancet(m, u, z0, z1, wd, d, mat, sill=True):                                                         # pointed window on the north side of a drawing around 0
        A = [(u - wd / 2, z0), (u + wd / 2, z0), (u + wd / 2, z1), (u + wd * .28, z1 + wd * .62), (u, z1 + wd * .95), (u - wd * .28, z1 + wd * .62), (u - wd / 2, z1)]; m.face([(a, d + .03, b) for a, b in A][::-1], mat); o = [(u + (a - u) * 1.42, b if b == z0 else z0 + (b - z0) * 1.06) for a, b in A]
        for k in range(1, 6): m.face([(A[k][0], d + .16, A[k][1]), (A[k + 1][0], d + .16, A[k + 1][1]), (o[k + 1][0], d + .16, o[k + 1][1]), (o[k][0], d + .16, o[k][1])], T)
        if sill: m.box(u - wd * .8, u + wd * .8, d, d + .25, z0 - .25, z0, T, bottom=True)
    for k in range(4):
        n = len(m.v); h = w / 2; lancet(m, -1.05, g + 14, g + 17.2, 1.15, h, BLACK); lancet(m, 1.05, g + 14, g + 17.2, 1.15, h, BLACK); lancet(m, 0, g + 7.4, g + 9.4, .8, h, NBLUE if False else SIGN); m.box(-h - .15, h + .15, h - .3, h + .22, g + 12.4, g + 12.8, T, bottom=True); m.box(-h - .15, h + .15, h - .3, h + .3, g + 20.4, g + 21, T, bottom=True)
        if fine: [m.box(-h + .25 + j * .62, -h + .55 + j * .62, h, h + .24, g + 19.8, g + 20.4, T, bottom=True) for j in range(10)]
        m.face([(h, h, g + 21), (-h, h, g + 21), (0, h, g + 25.4)], L_); [lancet(m, u, g + 21.4, g + 22.6 + (.7 if u == 0 else 0), .55, h, BLACK, False) for u in (-.95, 0, .95)]
        for s in (-1, 1): f = [(s * h, h, g + 21), (0, h, g + 25.4), (0, 0, g + 25.4)]; m.face(f if s < 0 else f[::-1], D)
        moved(m, n, -k * math.pi / 2, (x, y, 0))
    R = [(x + 2.9 * math.cos(TAU * k / 8 + TAU / 16), y + 2.9 * math.sin(TAU * k / 8 + TAU / 16)) for k in range(8)]; m.prism(R, g + 22.5, g + 41, PAINT(12), scale=.03); m.lathe([(.12, g + 40.6), (.30, g + 41.2), (.08, g + 41.6), (.06, g + 43.4)], 8, GOLD, x, y); tube(m, (x - .7, y, g + 42.6), (x + .7, y, g + 42.6), .10, .10, GOLD)
    if fine: [tube(m, (*R[k], g + 22.5), (x, y, g + 41), .22, .06, T) for k in range(8)]
    # nave and its porch
    a, b, c, d = 875.8, 913.4, 141.0, 156.6; m.box(a, b, c, d, g - 2, g + 8.4, L_); m.gable(a - .3, b + .3, c - .5, d + .5, g + 8.2, g + 17.6, "x", L_, D); m.box(a - .5, a + .2, c - .6, d + .6, g + 8, g + 8.6, T)
    for k in range(6):
        u = a + 4.6 + k * 5.8; n = len(m.v); lancet(m, 0, g + 2.4, g + 5.6, 1.5, 0, SIGN); moved(m, n, math.pi, (u, c, 0))
        for yy, s in ((c, -1), (d, 1)): m.box(u + 2.5, u + 3.3, *sorted((yy, yy + s * 1.1)), g - 1, g + 6.2, L_); m.prism([(u + 2.4, yy + (s - 1) * .7), (u + 3.4, yy + (s - 1) * .7), (u + 3.4, yy + (s + 1) * .7), (u + 2.4, yy + (s + 1) * .7)], g + 6.2, g + 8.6, T, scale=.12)
    m.box(888.4, 894, c - 4.4, c, g - 2, g + 4.2, L_); m.gable(888.0, 894.4, c - 4.8, c + 2, g + 4.0, g + 8.6, "y", L_, D); n = len(m.v); lancet(m, 0, g + .1, g + 2.6, 1.9, 0, BLACK, False); moved(m, n, math.pi, (891.2, c - 4.4, 0)); return m


def sign(text, tall, at, turn, face_=W_, board=BLACK, upright=False, pad=.35, both=True, gap=1.25):
    """A sign that glows: letters on a dark board, along a wall or one under the other. turn: the heading it is read from."""
    m = Mesh(); rows = list(text) if upright else [text]; w = 0
    for k, row in enumerate(rows):
        t = letters(row, tall, .06); V = np.array(t.v); w = max(w, float(V[:, 0].max() - V[:, 0].min()))
        for side in (0, 1) if both else (0,): n = len(m.v); m.i += [i + n for i in t.i]; m.v += [(*p[:6], face_) for p in t.v]; moved(m, n, math.pi * side, (0, (.14 if not side else -.14), -k * tall * gap))
    h = (len(rows) - 1) * tall * gap; m.box(-w / 2 - pad, w / 2 + pad, -.12, .12, -h - pad - tall * .1, tall + pad, board, bottom=True); n = 0; moved(m, n, -math.radians(turn), at); return m


# ---------------------------------------------------------------- everything downtown, for both stories
MARKET = lambda x: 61.5 - (x - 700) * .018          # the middle of Market Street
KNOWN = {"Circle Tower": dict(look="pale", h=48, belts=(1, 2), lit=.03), "IPL": dict(look="pale", h=36, belts=(1, 2, -1), lit=.03), "Columbia Club": dict(look="stone", h=43, belts=(1, 3)), "Chase": dict(look="glass", h=52, lit=.03), "Guaranty": dict(look="stone", h=39, belts=(1, 2)),
    "Emmis": dict(look="modern", h=30), "Lacy": dict(look="stone", h=37), "Monument Circle": dict(look="modern", h=21, lit=.08), "Sheraton": dict(look="modern", h=78, lit=.05), "Market Tower": dict(look="glass", h=128, lit=.04), "Hilton Garden": dict(look="brick", h=52),
    "Illinois Building": dict(look="stone", h=42, belts=(1, 2), lit=.02), "Block Building": dict(look="pale", h=36, belts=(1, 2), lit=.03), "Harrison": dict(look="dark", h=33, lit=.02), "125 West": dict(look="brick", h=16), "ISTA": dict(look="modern", h=34), "Hilton Ind": dict(look="modern", h=70), "Wasson": dict(look="stone", h=34), "Conrad": dict(look="modern", h=96)}
OWN = ("Soldiers", "Circle Theat", "Salesforce Tower", "Christ Church", "Indiana State Capitol", (852, 58), (930, -20), (933, 178), (460, 69), (890, 148))


def downtown(tree_bulbs="y"):
    """Draws everything around Monument Circle and along Market Street up to the Statehouse, and leaves its lamps and strings in LAMPS and STRINGS."""
    B = load("building"); I = load("infrastructure")
    for a in B:
        if a["g"].geom_type == "Polygon" and any(k in name(a) if isinstance(k, str) else a["g"].contains(shapely.Point(k)) for k in OWN): AREAS.append([[round(v, 1) for v in p] for p in a["g"].simplify(.5).exterior.coords]); print("own model for", name(a) or a["g"].centroid.coords[0])
    big, BAL = soldiers(); small, _ = soldiers(False); one("monument-circle", C[0], C[1], G, 0, big, small, longest=12, reach=9, n=20)
    for i in range(52):                                                                                      # the garlands
        t = TAU * i / 52; e = 3.55 / max(abs(math.sin(t)), abs(math.cos(t))); far = 34.; string((*polar(e, t), G + BAL + 1.2), (*polar(far, t), G + 3.4), 3.0, .62, "vvvarvgwavbvawrv", .62)
    many("candelabrum", [(x, y, 0, 1, 0) for x, y in ((840.3, 27.5), (863.9, 27.5), (840.3, 88.6), (863.9, 88.6))], candelabrum(), candelabrum(False))
    for x, y in ((840.3, 27.5), (863.9, 27.5), (840.3, 88.6), (863.9, 88.6)): LAMPS.append([x, y, 4.5, 4.4, 4.7, 6.2, 26])
    for t in range(6): x, y = polar(41, TAU * t / 6); LAMPS.append([round(x, 1), round(y, 1), 4.5, .40, .10, .85, 75])                                     # the violet of the monument lies on everything around
    P = [(*pt(a), 0) for a in I if a["class"] == "street_lamp" and 40 < math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 80]; L = [(x, y, math.degrees(math.atan2(x - C[0], y - C[1])), 1, 0) for x, y, _ in P]
    for s in (-1, 1): L += [(x, MARKET(x) + s * 10.2, 90, 1, 0) for x in [*np.arange(520., 780, 27), *np.arange(935., 1040, 27)] if not 688 < x < 712 and not 536 < x < 548]
    many("twin-lamp", L, twin_lamp(), twin_lamp(False)); [warm(x, y, 4.1, 1.25, 25) for x, y, *_ in L]
    print("lamps", len(L)); g = z(907, 0) - .05; k = dict(longest=0, n=20, reach=6); big = theatre(g); n = len(STRINGS), len(LAMPS); place_block("circle-theatre", big, theatre(g, False), **k); del STRINGS[n[0]:], LAMPS[n[1]:]; print("strings", len(STRINGS))
    g = 216.3; place_block("statehouse", statehouse(g), statehouse(g, False), longest=9, n=20, reach=9); place_block("salesforce-tower", salesforce(z(933, 160)), salesforce(z(933, 160), False), n=8); g = z(880, 140); place_block("cathedral", cathedral(g), cathedral(g, False), longest=6, n=20, reach=7)
    fronts(150, KNOWN, OWN, spots=[(806.9, 3.1), (880, -5.5), (641.7, 55.5), (760, 61)], far=330, lit=.035)
    dark_sky(); paved()
    # signs
    S = [("rocket", sign("ROCKET FIZZ", .5, (921.0, 21.0, g + .0), 300, R_)), ("realtor", sign("REALTOR", 1.25, (577.6, 53.6, 216.6 + 16.6), 90, W_, PAINT(7), upright=True)), ("intercon", sign("INTERCONTINENTAL", .95, (683.8, 50.4, 217 + 32), 90, W_, upright=True, gap=1.2)), ("regions", sign("REGIONS", 1.9, (938, 85.0, 217 + 48), 225, GR, both=False)), ("columbia", sign("COLUMBIA CLUB", .7, (901.5, 118, 218 + 5.4), 215, FIL, both=False))]
    for n, m in S: world("sign-" + n, m, n=6, reach=2)
    # cars at the curb of Market Street, tail lights burning on two that wait at the light
    def red(m): m.v = [(*p[:6], R_) if p[6] == RED and p[1] < -2. else p for p in m.v]; return m
    r = random.Random(9); K = {c: [] for c in (WHITE, CHARCOAL, SILVER_, WINE, DARK)}; tail = [[], []]
    for s in (-1, 1):
        for x in np.arange(522., 779, 6.6):
            if 684 < x < 716 or 535 < x < 550 or r.random() < .12: continue
            at = (x + r.uniform(-.4, .4), MARKET(x) + s * 6.4, 90 if s < 0 else 270, r.uniform(1., 1.06), .06); (tail[r.randrange(2)] if s > 0 and r.random() < .3 else K[r.choice((WHITE, CHARCOAL, CHARCOAL, CHARCOAL, DARK, DARK, SILVER_, WINE))]).append(at)
    for t in np.arange(.15, TAU, .125):                                                                      # and around the Circle
        if min(abs((t - q + math.pi) % TAU - math.pi) for q in (0, math.pi / 2, math.pi, 3 * math.pi / 2)) < .3 or r.random() < .35: continue
        x, y = polar(62.4, t)
        if min(math.hypot(x - 879.6, y + 6.2), math.hypot(x - 806.9, y - 3.1)) < 15: continue                      # never right before the lens
        K[r.choice((CHARCOAL, CHARCOAL, DARK, DARK, SILVER_, WINE))].append((x, y, math.degrees(t) - 90, 1.02, .06))
    for i, (c, at) in enumerate(K.items()): many(f"parked-{i}", at, car(c), car(c, False))
    many("tail-0", tail[0], red(car(CHARCOAL, lit=True)), red(car(CHARCOAL, False, lit=True))); many("tail-1", tail[1], red(car(WINE, lit=True)), red(car(WINE, False, lit=True))); many("waiting", [(560, MARKET(560) + 2.0, 270, 1, .06), (613, MARKET(613) + 2.1, 270, 1.03, .06), (706, MARKET(706) + 2.0, 270, 1, .06)], red(car(DARK, lit=True)), red(car(DARK, False, lit=True)))
    # street trees without leaves, wound with small white lights
    T = [(polar(67.5, t), 5.6) for t in np.arange(.38, TAU, .1963) if min(abs((t - q + math.pi) % TAU - math.pi) for q in (0, math.pi / 2, math.pi, 3 * math.pi / 2)) > .28] + [((x, MARKET(x) + s * 9.6), 6.) for s in (-1, 1) for x in np.arange(533., 780, 27) if not 688 < x < 712 and not 536 < x < 548]
    T = [q for q in T if all(math.dist(q[0], p) > 5 for p in [(880, -5.5), (806.9, 3.1), (641.7, 55.5)]) and all(math.dist(q[0], l[:2]) > 2 for l in L)]; m = Mesh()
    for i, ((x, y), h) in enumerate(T): bare_tree(m, (x, y, z(x, y) - .1), h * (.9 + .02 * (i % 9)), 40 + i, tree_bulbs if min(math.dist((x, y), p) for p in ((880, -5), (806.9, 3), (641, 55))) < 85 else None, .34, 3, size=.30)
    world("street-trees", m, n=4, reach=2); print("trees", len(T), "strings", len(STRINGS))
    # iron grates and dark covers in the brick, bins and bollards
    m = Mesh()
    for (x, y), h in T: m.box(x - .8, x + .8, y - .8, y + .8, z(x, y) - .2, z(x, y) + .035, DARK_METAL)
    for a in I:
        if a["class"] == "bollard" and math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 80: x, y = pt(a); m.lathe([(.14, z(x, y) - .1), (.14, z(x, y) + .85), (.10, z(x, y) + .95), (0, z(x, y) + 1.0)], 8, DARK, x, y)
    for t in (2.25, 3.4, 4.0): x, y = polar(69.5, t); m.lathe([(.32, z(x, y) - .1), (.34, z(x, y) + .9), (.38, z(x, y) + .92), (.30, z(x, y) + 1.05), (.18, z(x, y) + 1.05)], 12, DARK, x, y)
    world("street-iron", m, n=6, reach=2)


def dark_sky():
    """A city's own night: deep blue overhead, and a warm haze of street light low in the sky. Twenty times as bright as it is shown, `air` in the settings takes that back."""
    from PIL import Image
    for n, W_, H_ in (("sky", 2048, 512), ("sky-hd", 4096, 1024)):
        e = (((np.arange(H_)[::-1] + .5) / H_) ** 2 * 90)[:, None, None]; az = (np.arange(W_) / W_ * TAU)[None, :, None]; uneven = 1 + .16 * np.sin(az * 2 + .7) + .10 * np.sin(az * 3 + 2.1) + .06 * np.sin(az * 7)
        a = 20 * (np.array([.0017, .0027, .0088]) + np.array([.0016, .0022, .0050]) * np.exp(-e / 26) + np.array([.034, .0195, .0105]) * np.exp(-e / 7.5) * uneven); a = (a / 6) ** (1 / 2.4) * 255 + np.random.default_rng(3).uniform(-.5, .5, (H_, W_, 1))
        Image.fromarray(np.clip(np.round(a), 0, 255).astype("u1")).save(f"{WORK}/{n}.webp", quality=94, method=6)


def paved():
    """No lawn grows between the bricks: around the Circle and in the streets the kind of the ground is paving."""
    from PIL import Image, ImageDraw
    f = WORK + "/kind.png"; im = Image.open(f).convert("L"); q = P["near"]; k = im.width / q["size_m"]; d = ImageDraw.Draw(im); X = lambda x, y: ((x - q["x"]) * k, (q["y"] - y) * k); d.rectangle([*X(515, 140), *X(904, -90)], fill=6)
    for a in load("land_use"):
        if a.get("class") in ("grass", "flowerbed") and a["g"].geom_type == "Polygon" and math.hypot(a["g"].centroid.x - C[0], a["g"].centroid.y - C[1]) < 60: d.polygon([X(*p) for p in a["g"].exterior.coords], fill=1)
    im.save(f, optimize=True)


def night(more=(), floods=(), foot=(1.5, .34, 2.7)):
    """The part of place.json for the light after dark."""
    ring = [[round(v, 1) for v in polar(r, TAU * k / 48)] for r, K in ((80, range(49)), (47, range(48, -1, -1))) for k in K]; street = [[505, round(MARKET(505) - 13.5, 1)], [1040, round(MARKET(1040) - 13.5, 1)], [1040, round(MARKET(1040) + 13.5, 1)], [505, round(MARKET(505) + 13.5, 1)]]
    F = [[C[0], C[1], 78, 19, *foot, 1.25, 1.15, 1.5], [885, 146, 44, 34, .55, .28, 1.3, .30, .25, .75], [462, 72, 78, 88, 1.05, .92, .70, .75, .72, .66], [933, 178, 190, 48, .16, .06, .24, .06, .04, .045], [908.1, 4.9, 24, 10.6, 1.85, 1.30, .83, 2.5, 1.82, 1.24], *floods]
    plain = lambda v: [plain(q) for q in v] if isinstance(v, list) else v if isinstance(v, str) else round(float(v), 2)
    LAMPS[:] = [[x, y, 3.0, 3.0, 1.72, .76, reach] if up == 4.1 and 780 < x < 920 else [x, y, up, *rgb, reach] for x, y, up, *rgb, reach in LAMPS]   # dim around the Circle: the walls there sink into the dark above the third floor
    return dict(lamps=plain(LAMPS), strings=plain(STRINGS), brick=[ring, street, *more], floods=F)


# Camera ways on foot around the Circle and down Market Street, always looking at something lit.
ALONG = lambda yaw: [846, -9.5, 2.3, yaw, 17, 60]
WEST = [[798, 22, 3, 356, 10, 58], [789, 52, 3.4, 304, 6, 56], [735, round(MARKET(735), 1), 3.6, 274, 7, 50]]
