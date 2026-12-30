"""What stands and lies on the ramp of an air show once the aircraft are gone: painted lines, sealed joints and patches on the concrete, crash trucks, tugs, light towers, bleachers, long marquees and cones."""
from places.airshow import *
from cars import car
SEAL, PATCH, LINE, LIME, STEELY, TIRE, SOFT = (PAINT(k) for k in range(7, 14))
PAINTS = PAINTS + [[.026, .026, .028, .25], [.105, .104, .100, .0], [.62, .40, .035, .1], [.50, .62, .045, .55], [.36, .37, .38, .45], [.012, .012, .013, .1], [.050, .052, .062, 0]]


def tyre(m, x, y, r, w, s, fine=True):
    """A truck wheel: rounded tire, deep rim, hub and nuts. s: the side it faces."""
    n = 22 if fine else 10; prof = [(r * .62, w * .30), (r * .78, w * .5), (r * .94, w * .5), (r, w * .36), (r, -w * .5)] if fine else [(r * .9, w * .5), (r, w * .3), (r, -w * .5)]; P_ = lambda q, k: (x + s * q[1], y + q[0] * math.cos(TAU * k / n), r + q[0] * math.sin(TAU * k / n))
    for a, b in zip(prof, prof[1:]):
        for k in range(n):
            f = [P_(a, k), P_(a, k + 1), P_(b, k + 1), P_(b, k)]; c = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); o = np.mean(f, 0) - (x, y, r); o[0] *= 3; m.face(f if np.dot(c, o) > 0 else f[::-1], TIRE)
    if not fine: disc(m, (x + s * w * .5, y, r), (s, 0, 0), r * .6, STEELY, 10); return
    for q0, q1, mat in (((r * .62, w * .30), (r * .54, w * .10), STEELY), ((r * .54, w * .10), (r * .30, w * .16), STEELY), ((r * .30, w * .16), (r * .22, w * .42), STEELY)):
        for k in range(n):
            f = [P_(q0, k), P_(q0, k + 1), P_(q1, k + 1), P_(q1, k)]; c = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); m.face(f if c[0] * s > 0 else f[::-1], mat)
    disc(m, (x + s * w * .42, y, r), (s, 0, 0), r * .22, STEELY, 14)
    for k in range(8): t = TAU * k / 8; disc(m, (x + s * w * .17, y + r * .42 * math.cos(t), r + r * .42 * math.sin(t)), (s, 0, 0), r * .045, DARK_METAL, 6)


def shell(m, ring, z0, z1, mat, lean=0., cut=.12):
    """A body panel box whose upright corners and top edge are rounded a little. ring: x0, x1, y0, y1. lean: how far the front leans back at the top."""
    x0, x1, y0, y1 = ring; c = cut; R = lambda q, h: [(x + (0), y - (lean * (h - z0) / (z1 - z0) if y > (y0 + y1) / 2 else 0), h) for x, y in ((x0 + c + q, y0 + q), (x1 - c - q, y0 + q), (x1 - q, y0 + c + q), (x1 - q, y1 - c - q), (x1 - c - q, y1 - q), (x0 + c + q, y1 - q), (x0 + q, y1 - c - q), (x0 + q, y0 + c + q))]
    L = [R(0, z0), R(0, z1 - c), R(c * .35, z1 - c * .3), R(c, z1)]
    for a, b in zip(L, L[1:]):
        for k in range(8): j = (k + 1) % 8; m.face([a[k], a[j], b[j], b[k]], mat)
    m.face(L[-1], mat); return lambda y, h: y - lean * (h - z0) / (z1 - z0)


def plate(m, s, x, y0, y1, h0, h1, mat, out=.012): f = [(x + s * out, y0, h0), (x + s * out, y1, h0), (x + s * out, y1, h1), (x + s * out, y0, h1)]; m.face(f if s > 0 else f[::-1], mat)


def crash_truck(fine=True, paint=None):
    """The fire truck of an airfield: a wide cab of glass, lockers with roller doors, a turret on the roof and one on the bumper, three axles."""
    p = LIME if paint is None else paint; m = Mesh(); W_ = 1.5; m.box(-1.25, 1.25, -4.9, 4.6, .62, 1.0, DARK_METAL, bottom=True); shell(m, (-W_, W_, -5.0, 1.55), 1.02, 3.15, p); shell(m, (-W_, W_, 1.75, 5.0), .72, 3.30, p, .42, .16); m.box(-1.3, 1.3, 1.5, 1.8, 1.0, 3.0, DARK, bottom=True)
    lean = lambda y, h: y - .42 * (h - .72) / 2.58
    f = [(-1.27, 1.72, 5.02), (1.27, 1.72, 5.02), (1.27, 2.92, 5.02), (-1.27, 2.92, 5.02)]; q = [(x, lean(y, h), h) for x, h, y in f]; m.face(q[::-1], DARK); q = [(x * .97, lean(y, h) + .012, h + (.03 if h < 2 else -.03)) for x, h, y in f]
    for a, b in ((0, .495), (.505, 1)): u = lambda t, v: tuple(np.array(q[0]) * (1 - t) * (1 - v) + np.array(q[1]) * t * (1 - v) + np.array(q[2]) * t * v + np.array(q[3]) * (1 - t) * v); m.face([u(a, 0), u(a, 1), u(b, 1), u(b, 0)], GLASS)
    m.box(-1.42, 1.42, 4.95, 5.22, .55, 1.12, WHITE, bottom=True); m.box(-1.15, 1.15, 5.2, 5.24, .68, .92, DARK)
    for s in (-1, 1):
        for a, b, lo in ((2.0, 3.25, 1.15), (3.33, 4.42, 1.62)): plate(m, s, s * W_, a, b, lo + .5, 2.86, DARK, .008); plate(m, s, s * W_, a + .05, b - .05, lo + .55, 2.81, GLASS, .016)
        plate(m, s, s * W_, 2.0, 3.25, .92, .945, DARK); plate(m, s, s * W_, 1.98, 2.0, .92, 2.9, DARK); plate(m, s, s * W_, 3.27, 3.29, .92, 2.9, DARK); plate(m, s, s * W_, 2.12, 2.34, 1.42, 1.48, BRIGHT, .03)
        for k, (a, b) in enumerate(((-4.75, -3.5), (-3.38, -2.1), (-1.98, -.72), (-.6, .4), (.52, 1.42))):
            plate(m, s, s * W_, a, b, 1.55, 2.85, STEELY, .010)
            if fine:
                for h in np.arange(1.62, 2.82, .085): plate(m, s, s * W_, a + .02, b - .02, h, h + .014, DARK_METAL, .016)
                plate(m, s, s * W_, a + .15, b - .15, 1.565, 1.60, BRIGHT, .035)
        plate(m, s, s * W_, -4.95, 4.95, 1.20, 1.38, WHITE, .014); plate(m, s, s * W_, -4.95, 4.95, 1.255, 1.325, RED, .018)
        for y in (-3.9, -2.45, 3.75):
            arch = [(y + .74 * math.cos(t), .66 + .74 * math.sin(t)) for t in np.linspace(0, math.pi, 11)]; m.face([(s * (W_ + .006), a, b) for a, b in (arch if s > 0 else arch[::-1])], DARK); tyre(m, s * 1.31, y, .64, .52, s, fine)
        for x, h, r in ((1.12, .86, .13), (.78, .86, .13)): disc(m, (s * x, 5.235, h), (0, 1, 0), r, BRIGHT, 14); disc(m, (s * x, 5.24, h), (0, 1, 0), r * .75, LAMP, 14)
        m.box(*sorted((s * 1.54, s * 1.86)), 4.25, 4.33, 2.0, 2.65, DARK, bottom=True); bar(m, (s * 1.45, 4.3, 2.5), (s * 1.6, 4.3, 2.5), .05, DARK)
        plate(m, s, s * W_, -1.95, -.75, .60, 1.12, DARK_METAL, .0)
    shell(m, (-1.15, 1.15, 3.75, 4.15), 3.30, 3.48, RED, 0, .05); m.box(-.28, .28, 3.74, 4.16, 3.31, 3.49, WHITE)
    m.lathe([(.32, 3.30), (.32, 3.42), (.16, 3.44), (.16, 3.75), (0, 3.78)], 12, STEELY, .55, 3.0); bar(m, (.55, 2.9, 3.68), (.55, 4.55, 3.86), .15, STEELY); bar(m, (.55, 4.5, 3.855), (.55, 4.85, 3.89), .22, DARK_METAL); bar(m, (0, 5.2, .95), (0, 5.75, 1.05), .13, DARK_METAL)
    for x in (-1.2, 1.2): bar(m, (x, -4.8, 3.42), (x, 1.3, 3.42), .05, BRIGHT); [bar(m, (x, y, 3.12), (x, y, 3.42), .04, BRIGHT) for y in np.arange(-4.8, 1.4, 1.22)]
    if fine:
        for k in range(9): bar(m, (-.9, -4.6 + .55 * k, 3.3), (-.35, -4.6 + .55 * k, 3.3), .035, BRIGHT)
        for x in (-.9, -.35): bar(m, (x, -4.7, 3.3), (x, 0, 3.3), .05, BRIGHT)
    m.face([(-1.3, -5.01, 1.2), (-1.3, -5.01, 1.9), (1.3, -5.01, 1.9), (1.3, -5.01, 1.2)], RED); m.face([(-1.3, -5.012, 2.1), (-1.3, -5.012, 2.95), (1.3, -5.012, 2.95), (1.3, -5.012, 2.1)], STEELY); return m


def tug(paint=WHITE, fine=True):
    """A low tractor that tows aircraft."""
    m = Mesh(); shell(m, (-.95, .95, -1.7, 1.75), .38, 1.02, paint, .10, .09); m.box(-.7, .7, -1.05, -.15, 1.0, 1.3, DARK, bottom=True); m.box(-.7, .7, -1.2, -1.0, 1.0, 1.65, DARK, bottom=True); m.box(-.85, .85, 1.7, 1.86, .3, .72, DARK_METAL, bottom=True); m.box(-.12, .12, -2.0, -1.68, .42, .56, DARK_METAL, bottom=True); bar(m, (.35, .15, 1.0), (.35, -.12, 1.42), .04, DARK); disc(m, (.35, -.14, 1.44), (0, -.8, .6), .19, DARK, 14)
    for s in (-1, 1):
        plate(m, s, s * .95, -1.6, 1.6, .66, .74, YELLOW)
        for y in (-1.15, 1.15): tyre(m, s * .86, y, .40, .30, s, fine)
        disc(m, (s * .66, 1.78, .84), (0, 1, 0), .10, BRIGHT, 12); disc(m, (s * .66, 1.785, .84), (0, 1, 0), .075, LAMP, 12)
    for x in (-.8, .8): bar(m, (x, -1.1, 1.0), (x, -1.1, 1.95), .045, DARK_METAL); bar(m, (x, .35, 1.0), (x, .2, 1.95), .045, DARK_METAL)
    m.box(-.9, .9, -1.2, .4, 1.94, 2.0, paint, bottom=True); m.lathe([(.07, 2.0), (.07, 2.13), (0, 2.15)], 10, ORANGE, 0, -.4); return m


def unit(paint=YELLOW, fine=True):
    """A ground power unit on its cart: louvers, a panel, a cable on hooks and a tow bar."""
    m = Mesh(); shell(m, (-.72, .72, -1.3, 1.2), .52, 1.75, paint, 0, .07); m.box(-.6, .6, -1.35, 1.25, .38, .54, DARK_METAL, bottom=True); bar(m, (0, 1.2, .44), (0, 2.2, .3), .07, DARK_METAL); m.lathe([(.06, 1.75), (.06, 2.0), (0, 2.0)], 8, DARK_METAL, .4, -.8)
    for s in (-1, 1):
        for y in (-.9, .85): tyre(m, s * .66, y, .27, .2, s, fine)
        plate(m, s, s * .72, -1.1, -.2, .75, 1.5, DARK)
        for h in np.arange(.78, 1.48, .09) if fine else (): plate(m, s, s * .72, -1.08, -.22, h, h + .045, paint, .03)
        plate(m, s, s * .72, .05, .95, 1.05, 1.5, DARK_METAL)
        if fine:
            for k in range(4): disc(m, (s * .74, .18 + k * .19, 1.32), (s, 0, 0), .06, WHITE, 10)
            for k in range(5): bar(m, (s * .76, .1 + k * .02, .98 - .03 * k), (s * .78, .9 - k * .02, .98 - .03 * k), .03, TIRE)
    return m


def light_tower(fine=True):
    m = Mesh(); shell(m, (-.6, .6, -1.0, .9), .45, 1.4, WHITE, 0, .06); bar(m, (0, .9, .5), (0, 1.9, .4), .07, DARK_METAL)
    for s in (-1, 1): tyre(m, s * .72, -.1, .32, .2, s, fine); bar(m, (s * .5, -.7, .5), (s * 1.5, -.9, .06), .06, STEELY); plate(m, s, s * .6, -.8, .1, .7, 1.2, DARK)
    for a, b, w in ((1.3, 4.2, .15), (4.0, 6.4, .11), (6.2, 8.3, .08)): bar(m, (0, -.4, a), (0, -.4, b), w, STEELY)
    bar(m, (-.8, -.4, 8.3), (.8, -.4, 8.3), .07, STEELY)
    for x in (-.65, .65):
        for h in (8.05, 8.55): m.box(x - .27, x + .27, -.38, -.18, h - .18, h + .18, DARK_METAL, bottom=True); m.face([(x + .23, -.175, h - .14), (x - .23, -.175, h - .14), (x - .23, -.175, h + .14), (x + .23, -.175, h + .14)], WHITE)
    return m


def bleacher(rows=8, long=9.2, fine=True):
    """Aluminum stands, seats toward the north: benches, footboards, frames and a rail at the back."""
    m = Mesh(); y = lambda k: -.66 * k; h = lambda k: .42 + .24 * k; L = long / 2
    for k in range(rows):
        m.box(-L, L, y(k) - .13, y(k) + .13, h(k) - .04, h(k), STEELY, bottom=True); m.box(-L, L, y(k) - .52, y(k) - .22, h(k) - .22, h(k) - .18, STEELY, bottom=True) if k else None
        if fine: m.face([(L, y(k) + .132, h(k) - .04), (-L, y(k) + .132, h(k) - .04), (-L, y(k) + .132, h(k)), (L, y(k) + .132, h(k))], BRIGHT)
    for x in np.linspace(-L + .3, L - .3, 6 if fine else 3):
        bar(m, (x, .1, .3), (x, y(rows - 1) - .2, h(rows - 1) - .05), .06, STEELY); bar(m, (x, .1, .03), (x, y(rows - 1) - .2, .03), .06, STEELY)
        for k in range(0, rows, 2 if fine else 4): bar(m, (x, y(k), .03), (x, y(k), h(k) - .05), .045, STEELY)
        bar(m, (x, y(rows - 1) - .25, 0), (x, y(rows - 1) - .25, h(rows - 1) + 1.05), .05, STEELY)
    for t in (.35, .7, 1.05): bar(m, (-L, y(rows - 1) - .25, h(rows - 1) + t), (L, y(rows - 1) - .25, h(rows - 1) + t), .04, STEELY)
    for x in (-L, L):
        for t in (.5, .95): bar(m, (x, y(1), h(1) + t), (x, y(rows - 1) - .25, h(rows - 1) + t), .04, STEELY)
    return m


def marquee(bays=4, w=9., fine=True, trim=None):
    """A long white tent of a hospitality area: a ridge roof that hangs between its frames, a scalloped edge, clear walls with frames, and guy ropes."""
    m = Mesh(); d = 4.6; L = bays * d; h = 2.7; top = 4.7; n = 6 if fine else 2; sag = lambda t: .13 * math.sin(math.pi * t)
    for b in range(bays):
        y0 = -L / 2 + b * d
        for s in (-1, 1):
            G = [[(s * w / 2 * (1 - u), y0 + d * t, h + (top - h) * (u ** .92) - sag(t) * (1 - .3 * u) - .10 * math.sin(math.pi * u)) for u in np.linspace(0, 1, n + 1)] for t in np.linspace(0, 1, n + 1)]
            loft(m, G, WHITE, flip=s > 0); loft(m, G, WHITE, flip=s < 0)
            e = [(y0 + d * t, h - .01 - sag(t)) for t in np.linspace(0, 1, 2 * n + 1)]
            for k, (p, q) in enumerate(zip(e, e[1:])): lo = .30 if k % 2 else .24; both(m, [(s * w / 2, p[0], p[1] - lo), (s * w / 2, q[0], q[1] - lo), (s * w / 2, q[0], q[1]), (s * w / 2, p[0], p[1])], trim or WHITE)
            tube(m, (s * w / 2, y0, 0), (s * w / 2, y0, h), .055, .055, STEELY); both(m, [(s * w / 2, y0 + .12, .05), (s * w / 2, y0 + d - .12, .05), (s * w / 2, y0 + d - .12, .75), (s * w / 2, y0 + .12, .75)], WHITE); both(m, [(s * w / 2, y0 + .12, .8), (s * w / 2, y0 + d - .12, .8), (s * w / 2, y0 + d - .12, 2.35), (s * w / 2, y0 + .12, 2.35)], GLASS)
            if fine: bar(m, (s * w / 2, y0, h), (s * (w / 2 + 1.5), y0, .02), .02, WHITE); [bar(m, (s * (w / 2 + .01), y0 + d * t, .8), (s * (w / 2 + .01), y0 + d * t, 2.35), .05, WHITE) for t in (.25, .5, .75)]
    for s in (-1, 1):
        y = s * L / 2; tube(m, (0, y, 0), (0, y, top), .055, .055, STEELY); both(m, [(-w / 2, y, h), (w / 2, y, h), (0, y, top)], WHITE); both(m, [(-w / 2, y, 0), (-w * .16, y, 0), (-w * .16, y, h), (-w / 2, y, h)], WHITE); both(m, [(w * .16, y, 0), (w / 2, y, 0), (w / 2, y, h), (w * .16, y, h)], WHITE); both(m, [(-w * .16, y + s * -.3, 0), (w * .16, y + s * -.3, 0), (w * .16, y + s * -.3, h), (-w * .16, y + s * -.3, h)], DARK)
    return m


def cone(fine=True):
    m = Mesh(); m.box(-.19, .19, -.19, .19, 0, .035, TIRE); m.lathe([(.14, .035), (.105, .24)], 14 if fine else 7, ORANGE); m.lathe([(.105, .24), (.082, .40)], 14 if fine else 7, WHITE); m.lathe([(.082, .40), (.066, .50)], 14 if fine else 7, ORANGE); m.lathe([(.066, .50), (.055, .57)], 14 if fine else 7, WHITE); m.lathe([(.055, .57), (.028, .72), (0, .725)], 14 if fine else 7, ORANGE); return m


def bin_(): m = Mesh(); m.lathe([(.27, 0), (.31, .8), (.33, .8), (.33, .86), (.12, 1.0), (0, 1.0)], 14, BLUE); return m


def van(paint=WHITE, stripe=RED, fine=True):
    """An ambulance or a crew van."""
    m = Mesh(); shell(m, (-1.08, 1.08, -3.2, .9), .55, 2.85, paint, 0, .09); shell(m, (-.98, .98, .8, 3.1), .45, 1.32, paint, .06, .12); shell(m, (-.98, .98, .7, 2.05), 1.3, 2.15, paint, .62, .12); m.box(-.95, .95, 3.0, 3.18, .35, .7, DARK, bottom=True)
    l = lambda h: 2.055 - .62 * (h - 1.3) / .85; m.face([(.86, l(1.36) + .01, 1.36), (-.86, l(1.36) + .01, 1.36), (-.80, l(2.05) + .01, 2.05), (.80, l(2.05) + .01, 2.05)], GLASS)
    for s in (-1, 1):
        q = [(s * .992, .85, 1.38), (s * .992, 1.92, 1.38), (s * .992, 1.45, 2.03), (s * .992, .85, 2.03)]; m.face(q if s > 0 else q[::-1], GLASS); plate(m, s, s * 1.08, -3.1, .8, 1.35, 1.62, stripe); plate(m, s, s * 1.08, -1.9, -.7, 1.8, 2.45, GLASS); plate(m, s, s * 1.08, .15, .165, .7, 2.6, DARK); plate(m, s, s * .98, .85, .865, .6, 1.3, DARK)
        for y in (-2.0, 2.15): arch = [(y + .47 * math.cos(t), .4 + .47 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]; m.face([(s * (1.086 if y < 0 else .986), a, b) for a, b in (arch if s > 0 else arch[::-1])], DARK); tyre(m, s * (1.0 if y < 0 else .90), y, .39, .28, s, fine)
        disc(m, (s * .74, 3.10, .95), (0, 1, 0), .13, WHITE, 12); m.box(*sorted((s * .99, s * 1.22)), 1.75, 1.82, 1.35, 1.65, DARK, bottom=True)
    for x in (-.7, 0, .7): m.box(x - .2, x + .2, .72, .92, 2.62, 2.78, RED if x else WHITE, bottom=True)
    return m


NAMES = dict(crash=crash_truck, tug=tug, unit=unit, light=light_tower, bleacher=bleacher, marquee=marquee, cone=cone, van=van)


def markings(ramp, at, wide=90, deep=130, seams=7.6, free=()):
    """The painted lines, sealed joints, cracks, patches and tie-downs on the concrete, drawn as thin sheets."""
    r = random.Random(5); on = ramp.buffer(-1.2); m = Mesh(); L_ = lambda *p: shapely.LineString([at(*q) for q in p])
    def lay(g, lift, mat, cell=6.): g = g.intersection(on); g.is_empty or drape(m, g, lift, mat, cell)
    def worn(line, w, mat, lift, gap=.12):                       # a line of old paint, with flakes gone
        s = 0
        while s < line.length: e = s + r.uniform(1.5, 7); q = shapely.ops.substring(line, s, min(e, line.length)); lay(q.buffer(w / 2 * r.uniform(.88, 1.05), cap_style="flat"), lift, mat); s = e + r.choice((0, 0, .03, gap))
    c = np.array(at(35, 0)); R_ = max(wide, deep) * .62
    for k, base in enumerate(c):                                 # joints where the shader draws the slabs, sealed with tar
        for j in np.arange(math.floor((base - R_) / seams), (base + R_) / seams):
            v = j * seams; line = shapely.LineString([(v, c[1] - R_), (v, c[1] + R_)] if k == 0 else [(c[0] - R_, v), (c[0] + R_, v)])
            for s in np.arange(0, line.length, seams):
                if r.random() < .72: q = shapely.ops.substring(line, s, s + seams); lay(q.buffer(r.uniform(.018, .034), cap_style="flat"), .012, SEAL, 9.)
    for _ in range(46):                                          # cracks, filled with tar
        a, b = r.uniform(-8, 70), r.uniform(-60, 60); t = r.random() * TAU; P_ = [at(a, b)]
        for _ in range(r.randint(4, 11)): t += r.gauss(0, .55); P_.append((P_[-1][0] + .75 * math.cos(t), P_[-1][1] + .75 * math.sin(t)))
        lay(shapely.LineString(P_).buffer(r.uniform(.014, .03)), .016, SEAL)
    for _ in range(9):                                           # slabs cut out and filled again
        i, j = (np.floor(np.array(at(r.uniform(6, 80), r.uniform(-60, 60))) / seams)) * seams; w, h = r.choice(((seams, seams), (seams, 1.9), (1.4, seams), (2.6, 2.2))); lay(shapely.box(i + .05, j + .05, i + w - .05, j + h - .05), .008, PATCH, 9.)
    curve = lambda a0, b0, a1, b1: shapely.LineString([at(a0 + (a1 - a0) * t, b0 + (b1 - b0) * (3 * t * t - 2 * t ** 3)) for t in np.linspace(0, 1, 24)])
    for g in (L_((58, -wide), (58, wide)), curve(58, -46, 24, -34), curve(58, -14, 24, -4), curve(58, 18, 24, 28), curve(58, 48, 24, 58)): worn(g, .34, SEAL, .018, 0); worn(g, .15, LINE, .026)      # taxi lines: yellow, edged with black
    for b in (-34, -4, 28, 58): worn(L_((24, b - 1.6), (24, b + 1.6)), .15, LINE, .026); worn(L_((44, b - 11), (18, b - 11)), .10, WHITE, .024); worn(L_((44, b + 11), (18, b + 11)), .10, WHITE, .024)
    worn(L_((13.2, -wide), (13.2, wide)), .10, WHITE, .024); worn(L_((13.45, -wide), (13.45, wide)), .16, RED, .024); worn(L_((13.7, -wide), (13.7, wide)), .10, WHITE, .024)      # nobody crosses this line
    for a in np.arange(20, 56, 9.1):
        for b in np.arange(-60, 61, 9.1): q = shapely.Point(at(a, b)); lay(q.buffer(.20, 6), .014, SEAL); lay(q.buffer(.055, 5), .022, STEELY)
    world("ramp-paint", m, reach=.2, n=4)


def cast(shade, m, places, lift=.03):
    """The shadow a drawing throws on the ground where it stands, as thin sheets in the mesh `shade`."""
    V = np.array(m.v)[:, :3]; T_ = np.array(m.i).reshape(-1, 3)
    for x, y, w, *_ in places:
        t = math.radians(w); f, r = np.array((math.sin(t), math.cos(t))), np.array((math.cos(t), -math.sin(t))); S_ = V[:, :1] * r + V[:, 1:2] * f - np.outer(np.maximum(V[:, 2], 0), SUN[:2]) / SUN[2]; tri = [shapely.Polygon(S_[q]) for q in T_]; shape = shapely.union_all([q.buffer(.03) for q in tri if q.area > 1e-3]).simplify(.06).buffer(0); drape(shade, shapely.affinity.translate(shape, x, y), lift, SOFT, 9.)


def fill(at, yaw, wide=80, back=-30, ok=lambda x, y: True, free=(), stands=(), tents=(), trucks=None):
    """Vehicles and stands on a ramp, with their shadows. free: (ahead, right, metres) places to keep open."""
    clear = lambda a, b, r=0: all(math.hypot(a - p, b - q) > d + r for p, q, d in free) and ok(*at(a, b)); shade = Mesh(); k = dict(reach=3, n=28)
    def put(name, L, big, small, r=0, **k_): S = [(*at(a, b), yaw + w, 1, 0) for a, b, w in L if clear(a, b, r)]; S and cast(shade, small, S); many(name, S, big, small, **(k | k_))
    put("crash-truck", trucks or [(63, -27, 80), (72, 12, 96), (47, 39, -64)], crash_truck(), crash_truck(False), 2); put("rescue-van", [(66, 31, 84), (49, -47, 62)], van(), van(fine=False), 2); put("tug", [(38, 45, -40), (40, -52, 100)], tug(), tug(fine=False), 1); put("tug-yellow", [(82, -8, -80)], tug(YELLOW), tug(YELLOW, False), 1)
    put("power-unit", [(36, 49, -52), (75, -38, 70)], unit(), unit(fine=False), 1); put("light-tower", [(17, -31, 180), (17, 38, 180), (17, 66, 180), (17, -64, 180)], light_tower(), light_tower(False), 1); put("cone", [(16.0, b, 0) for b in np.arange(-wide + 6, wide - 6, 9.2)], cone(), cone(False), reach=.6, n=16)
    put("bleacher", stands, bleacher(), bleacher(fine=False), 3); put("marquee", tents, marquee(), marquee(fine=False), 3); put("bin", [(-3.5, b, 0) for b in np.arange(-wide + 8, wide, 17)], bin_(), bin_(), reach=1, n=12)
    plain = Mesh(); both(plain, [(-.22, -.2, .45), (.22, -.2, .45), (.22, .2, .45), (-.22, .2, .45)], WHITE); both(plain, [(-.22, -.22, .62), (.22, -.22, .62), (.22, -.30, .86), (-.22, -.30, .86)], WHITE); [bar(plain, (x, .24, 0), (x, -.30, .88), .03, WHITE) for x in (-.23, .23)]
    for o in OUT:                                                # the chairs, tents and booths of showground()
        n = o["file"].split("/")[-1]; q = plain if n.startswith("chair") else tent(3.6, 3.6, WHITE, False) if n.startswith("stall") else booth() if n.startswith("booth") else cart() if n.startswith("cart") else speaker() if n.startswith("speaker") else None
        if q and not (n.startswith("chair") and o.get("hd")): cast(shade, q, o["at"], .034)
    world("cast-shadows", shade, reach=.2, n=4)
