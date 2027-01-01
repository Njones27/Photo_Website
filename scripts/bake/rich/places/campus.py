"""The University of Kentucky campus of Rocco's graduation, after Nathan's photos: Memorial Hall with its clock tower, the William T. Young Library, the bronze Wildcat, Maxwell Place, the stone wall of the student center.
Every building is drawn in its own metres, u to the right along its front and v into it, and set() puts it on the map (middle at 38.033, -84.503)."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from facades import *
from places.city import soften, limb

# paints of this place, in the numbers the engineering corner does not use
PLAZA, SANDSTONE, LIME_A, LIME_B, LIME_C, SHINGLE, SLAT_ = range(50, 57); DARK_BRONZE = 59
CAMPUS_PAINTS = {PLAZA: [.44, .33, .27, .15, 22], SANDSTONE: [.45, .355, .235, .08, 3], LIME_A: [.60, .555, .47, .04], LIME_B: [.62, .58, .50, .10], LIME_C: [.52, .475, .395, .04], SHINGLE: [.17, .125, .095, .05], SLAT_: [.62, .54, .42, .2], DARK_BRONZE: [.074, .054, .046, .82]}


# --- drawing tools -------------------------------------------------------------------------------------------------------------------------------------------------
def settle(m, at, u, first=0):
    """From the building's own metres to the map. at: where the middle of its front stands, u: a point to the right of it along the front."""
    d = np.subtract(u, at); d = d / np.linalg.norm(d); e = np.array([-d[1], d[0]])
    m.v[first:] = [(float(at[0] + x * d[0] + y * e[0]), float(at[1] + x * d[1] + y * e[1]), z, float(nx * d[0] + ny * e[0]), float(nx * d[1] + ny * e[1]), *r) for x, y, z, nx, ny, *r in m.v[first:]]; return m


def shifted(ring, by):
    """A convex or square-cornered ring moved outward by `by`, corner for corner."""
    n = len(ring); out = []
    for k in range(n):
        a, b, c = (np.array(ring[(k + j) % n], float) for j in (-1, 0, 1)); p, q = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b); n1, n2 = np.array([p[1], -p[0]]), np.array([q[1], -q[0]]); s = n1 + n2; out.append(tuple(b + s * by * 2 / (s @ s)))
    return out


def sweep(m, ring, prof, mat, open_=False):
    """A moulding around a counterclockwise ring: prof goes up as (how far out, height)."""
    R = [shifted(ring, o) for o, _ in prof]; n = len(ring)
    for (a, (_, h0)), (b, (_, h1)) in zip(zip(R, prof), list(zip(R, prof))[1:]):
        for k in range(n - (1 if open_ else 0)): j = (k + 1) % n; m.face([(*a[k], h0), (*a[j], h0), (*b[j], h1), (*b[k], h1)], mat)


def blocks(m, ring, z0, z1, wide, gap, out, back, mat, inset=.1):
    """Small blocks in a row under a cornice."""
    for a, b in zip(ring, [*ring[1:], ring[0]]):
        w = Wall(m, a, b, 0.); n = max(1, round((w.L - inset * 2) / gap))
        for k in range(n + 1): s = inset + (w.L - inset * 2) * k / n; w.block(s - wide / 2, s + wide / 2, z0, z1, out, mat, back)


def toward(m, pts, way, mat):
    """A flat face that looks `way`, whatever the order of its corners."""
    n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])); m.face(pts if n @ np.array(way, float) > 0 else pts[::-1], mat)


CORNICE = lambda z, s=1.: [(0, z), (.05 * s, z), (.05 * s, z + .30 * s), (.10 * s, z + .34 * s), (.10 * s, z + .62 * s), (.16 * s, z + .66 * s), (.22 * s, z + .72 * s), (.22 * s, z + .86 * s), (.62 * s, z + .90 * s), (.62 * s, z + 1.04 * s), (.72 * s, z + 1.12 * s), (.76 * s, z + 1.22 * s), (0, z + 1.30 * s)]


def corinthian(m, x, y, r, z0, z1, mat, fine=True, base=True):
    """A Corinthian column: a smooth shaft that swells a little, two rows of leaves and curls under the corners of its top."""
    n = 24 if fine else 10; cap = r * 2.3; zt = z1 - cap; f = z0
    if base: e = r * 1.36; m.box(x - e, x + e, y - e, y + e, z0, z0 + r * .28, mat); f = z0 + r * .28; m.lathe([(r * 1.32, f), (r * 1.36, f + r * .10), (r * 1.30, f + r * .22), (r * 1.14, f + r * .27), (r * 1.10, f + r * .36), (r * 1.20, f + r * .44), (r * 1.16, f + r * .54), (r, f + r * .58)], n, mat, x, y); f += r * .58
    m.lathe([(r * (1 - .16 * (t ** 1.8)), f + (zt - f) * t) for t in np.linspace(0, 1, 6 if fine else 3)], n, mat, x, y); q = r * .84
    m.lathe([(q, zt), (q * 1.12, zt + r * .06), (q * 1.0, zt + r * .13), (q * .96, zt + cap * .35), (q * 1.04, zt + cap * .7), (q * 1.22, zt + cap * .88)], n, mat, x, y); e = r * 1.28; t0 = z1 - cap * .13
    ring = []                                                                     # the top plate, hollow along its sides
    for k in range(4):
        a, b = (np.array(((-1, -1), (1, -1), (1, 1), (-1, 1))[j % 4], float) * e for j in (k, k + 1)); ring += [a * .97 + b * .03, *([(a + b) / 2 * .80 + (b - a) * s for s in (-.22, 0, .22)] if fine else []), a * .03 + b * .97]
    ring = [(x + p[0], y + p[1]) for p in ring]
    for a, b in zip(ring, [*ring[1:], ring[0]]): m.face([(*a, t0), (*b, t0), (*b, z1), (*a, z1)], mat)
    lid(m, ring + ring[:1], z1, mat); m.face([(*p, t0) for p in ring[::-1]], mat) if not fine else [m.face([(*b, t0), (*a, t0), (x, y, t0)], mat) for a, b in zip(ring, [*ring[1:], ring[0]])]
    if not fine:
        for k in range(8): a = TAU * k / 8; c, s = math.cos(a), math.sin(a); p = lambda o, h, w: (x + c * o - s * w, y + s * o + c * w, zt + h); m.face([p(q, r * .15, -.18 * r), p(q, r * .15, .18 * r), p(q * 1.32, cap * .62, .12 * r), p(q * 1.32, cap * .62, -.12 * r)], mat)
        return
    for row, (tall, out, wide, turn, lo) in enumerate(((.42, .34, .37, 0, .06), (.68, .40, .33, .5, .10))):              # leaves that lean out and roll over
        for k in range(8):
            a = TAU * (k + turn) / 8; c, s = math.cos(a), math.sin(a); L = []
            for t, o, w in ((0, .02, .95), (.35, .05, 1.), (.68, .12, 1.0), (.90, .24, .80), (1., .36, .50), (.93, .44, .30)): L.append((q + o * out * r * 2.1, zt + cap * (lo + (tall - lo) * t), w * wide * r))
            for (o0, h0, w0), (o1, h1, w1) in zip(L, L[1:]):
                for g in (-1, 1): p = lambda o, h, w, mid: (x + c * (o + (.09 * r if mid else 0)) - s * w * g, y + s * (o + (.09 * r if mid else 0)) + c * w * g, h); f4 = [p(o0, h0, 0, 1), p(o0, h0, w0, 0), p(o1, h1, w1, 0), p(o1, h1, 0, 1)]; m.face(f4 if g > 0 else f4[::-1], mat)
    for k in range(4):                                                            # a curl under each corner, and a flower in the middle of each side
        a = TAU * (k + .5) / 4; c, s = math.cos(a), math.sin(a); o, h = q + r * .56, z1 - cap * .24; pts = [(o + math.cos(t) * u, h + math.sin(t) * u) for t, u in zip(np.linspace(-2.2, 4.4, 9), np.linspace(.26, .05, 9) * r)]; pts = [(q * 1.02, zt + cap * .48), (q * 1.2, zt + cap * .62)] + pts
        for (o0, h0), (o1, h1) in zip(pts, pts[1:]): tube(m, (x + c * o0, y + s * o0, h0), (x + c * o1, y + s * o1, h1), .17 * r, .13 * r, mat)
        a = TAU * k / 4; m.box(x + math.cos(a) * e * .82 - .11 * r, x + math.cos(a) * e * .82 + .11 * r, y + math.sin(a) * e * .82 - .11 * r, y + math.sin(a) * e * .82 + .11 * r, t0 - .06 * r, z1, mat, bottom=True)


def urn(m, x, y, z, h, mat, n=10):
    m.lathe([(h * .16, z), (h * .16, z + h * .08), (h * .07, z + h * .14), (h * .10, z + h * .20), (h * .27, z + h * .40), (h * .26, z + h * .52), (h * .12, z + h * .60), (h * .13, z + h * .65), (h * .06, z + h * .72), (h * .05, z + h * .92), (0, z + h)], n, mat, x, y)


def disc(w, s, z, r, mat, out, r0=0., n=36):
    g = shapely.Point(s, z).buffer(r, quad_segs=n // 4); w.shape(g.difference(shapely.Point(s, z).buffer(r0, quad_segs=n // 4)) if r0 else g, mat, out)


def clock(w, s, z, r, fine=True, at=(7, 39)):
    """A clock face with a stone ring, four keystones, bars for the hours and two hands."""
    n = 40 if fine else 20; hole = shapely.Point(s, z).buffer(r, quad_segs=n // 4); w.reveal(shapely.Point(s, z).buffer(r * .80, quad_segs=n // 4), .16, WHITE, None, .14); w.ring(shapely.Point(s, z).buffer(r * .80, quad_segs=n // 4), r * .20, .14, WHITE, base=-99); disc(w, s, z, r * .82, WHITE, .02, 0, n)
    for k in range(4): a = TAU * k / 4; c, d = s + math.sin(a) * r * 1.0, z + math.cos(a) * r * 1.0; w.block(c - r * .10, c + r * .10, d - r * .13, d + r * .13, .22, WHITE)
    bar_ = lambda a, r0, r1, w0, w1, o: w.shape(shapely.Polygon([(s + math.sin(a) * r0 + math.cos(a) * w0, z + math.cos(a) * r0 - math.sin(a) * w0), (s + math.sin(a) * r1 + math.cos(a) * w1, z + math.cos(a) * r1 - math.sin(a) * w1), (s + math.sin(a) * r1 - math.cos(a) * w1, z + math.cos(a) * r1 + math.sin(a) * w1), (s + math.sin(a) * r0 - math.cos(a) * w0, z + math.cos(a) * r0 + math.sin(a) * w0)]), DARK, o)
    for k in range(12): bar_(TAU * k / 12, r * .53, r * .72, r * .028, r * .045 if k % 3 else r * .065, .035)
    disc(w, s, z, r * .765, DARK, .03, r * .75, n); H, M = at; bar_(TAU * ((H % 12) + M / 60) / 12, -r * .12, r * .42, r * .035, r * .022, .06); bar_(TAU * M / 60, -r * .14, r * .66, r * .028, r * .014, .075); disc(w, s, z, r * .05, DARK, .09, 0, 12)


def gable(m, u0, u1, v0, v1, z, rise, mat, over=.62, slope=PALE):
    """A pediment front at v0 whose roof runs back to v1: the raised rim, and the two slopes."""
    c, h = (u0 + u1) / 2, (u1 - u0) / 2; k = rise / h; t = .42; e = v0 - over
    toward(m, [(u0, v0, z), (u1, v0, z), (c, v0, z + rise)], (0, -1, 0), WHITE)
    for s in (-1, 1):
        a, b = (c + s * (h + over), z - .08), (c, z + rise + over * k - .08); q = lambda p, d, y: (p[0], y, p[1] + d); nrm = (s * k, 0, 1)
        toward(m, [q(a, 0, e), q(b, 0, e), q(b, t, e), q(a, t * .55, e)], (0, -1, 0), WHITE); toward(m, [q(a, 0, v0 + .02), q(b, 0, v0 + .02), q(b, 0, e), q(a, 0, e)], (0, 0, -1), WHITE); toward(m, [q(a, t * .55, e), q(b, t, e), q(b, t, v1), q(a, t * .55, v1)], nrm, slope); toward(m, [q(a, 0, v1), q(a, 0, e), q(a, t * .55, e), q(a, t * .55, v1)], (s, 0, 0), WHITE)
        for i in range(11): p = (i + .6) / 11; u, zz = a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p; m.box(u - .11, u + .11, e + .08, v0, zz - .22, zz + .02, WHITE, bottom=True)


# --- Memorial Hall -------------------------------------------------------------------------------------------------------------------------------------------------
HALL_AT, HALL_U = (-311.15, 441.05), (-319., 434.6)
HALL = [(-305.8, 445.4), (-312.6, 453.4), (-323.2, 444.6), (-316.3, 437.2), (-319.0, 434.6), (-296.1, 409.6), (-295.1, 410.2), (-291.9, 406.5), (-279.8, 416.3), (-283.4, 420.4), (-281.3, 422.5), (-303.3, 447.5)]
TOWER_V = 7.6                                                                      # the middle of the tower behind the front


def memorial_hall(fine=True):
    """Brick with a white Corinthian porch. Heights are above the forecourt."""
    m = Mesh(); F, E, W_ = 1.5, 11.6, 10.15; body = [(-W_, 0), (W_, 0), (W_, 33.3), (-W_, 33.3)]; low = -4.
    for i, w in enumerate(walls(m, body, 0.)):
        holes = []
        if i == 0:                                                                 # the front behind the columns
            c = w.L / 2; holes.append(w.window(c, F, 2.1, 3.5, WHITE, WHITE, .30, (1, 1), sill=None)); d = shapely.box(c - 1.05, F, c + 1.05, F + 3.5)
            w.block(c - 1.42, c - 1.05, F, F + 4.0, .20, WHITE); w.block(c + 1.05, c + 1.42, F, F + 4.0, .20, WHITE); w.block(c - 1.55, c + 1.55, F + 4.0, F + 4.55, .26, WHITE); w.block(c - 1.72, c + 1.72, F + 4.55, F + 4.72, .42, WHITE)
            if fine:
                for s in (-1, 1):                                                  # a swan's neck on both sides of an urn
                    g = shapely.Polygon([(c + s * 1.65, F + 4.72), (c + s * 1.65, F + 4.9), (c + s * 1.2, F + 5.35), (c + s * .8, F + 5.62), (c + s * .48, F + 5.62), (c + s * .40, F + 5.40), (c + s * .56, F + 5.26), (c + s * .72, F + 5.30), (c + s * .8, F + 5.12), (c + s * .45, F + 4.72)]); w.shape(g, WHITE, .30); w.reveal(shapely.geometry.polygon.orient(g, -1), .30, WHITE, None, .30)
                    for z_ in (.35, 2.3): w.shape(shapely.box(c + s * .52 - .36, F + z_, c + s * .52 + .36, F + z_ + (1.6 if z_ < 1 else .95)).difference(shapely.box(c + s * .52 - .30, F + z_ + .06, c + s * .52 + .30, F + z_ + (1.54 if z_ < 1 else .89))), PALE, -.24)
                    q = w.at(c + s * 2.75, F + 2.9, .32); m.lathe([(0, q[2] - .12), (.10, q[2]), (.17, q[2] + .46), (.21, q[2] + .48), (.10, q[2] + .62), (.03, q[2] + .74), (0, q[2] + .78)], 6, DARK, q[0], q[1]); w.block(c + s * 2.75 - .03, c + s * 2.75 + .03, F + 3.0, F + 3.1, .32, DARK); m.lathe([(.12, q[2] + .06), (.155, q[2] + .42)], 6, LAMP, q[0], q[1])
                    holes.append(w.window(c + s * 5.4, F + .35, 1.35, 2.3, WHITE, GLASS, .22, (3, 4), sill=PALE))
                q = w.at(c, 0, .24); urn(m, q[0], q[1], F + 4.85, 1.05, WHITE); w.block(c - .17, c + .17, F + 4.72, F + 4.86, .34, WHITE); w.block(c - 3.95, c - 3.35, F + 1.35, F + 2.2, .05, BRONZE); w.quad(c - .02, c + .02, F, F + 3.4, DARK, -.235)
            w.pierced(holes, low, E - 1., UK_BRICK)
            for s in (-6.4, 6.4): w.block(c + s - .42, c + s + .42, F, E - 1.9, .12, WHITE); w.block(c + s - .55, c + s + .55, E - 2.7, E - 1.9, .20, WHITE)
        else:
            n = 6 if i in (1, 3) else 3; bay = w.L / n
            for k in range(n):
                s = (k + .5) * bay; g = arched(s, 3.4, 2.1, 3.5, 1.05, 14 if fine else 8); holes.append(g); w.reveal(g, .26, WHITE, GLASS); w.ring(g, .26, .08, WHITE, base=3.4); w.block(s - 1.35, s + 1.35, 3.18, 3.4, .16, PALE); w.block(s - .16, s + .16, 7.85, 8.45, .16, WHITE)
                if fine:
                    inner = g.buffer(-.07); w.shape(g.difference(inner), WHITE, -.2)
                    for t in (-.35, .35): w.shape(shapely.box(s + t - .025, 3.4, s + t + .025, 6.9), WHITE, -.21)
                    for t in range(1, 6): w.shape(shapely.box(s - 1., 3.4 + t * .6 - .025, s + 1., 3.4 + t * .6 + .025), WHITE, -.21)
                    for a in (.2, .4, .6, .8): t = math.pi * a; w.shape(shapely.LineString([(s, 6.9), (s + math.cos(t) * 1.02, 6.9 + math.sin(t) * 1.02)]).buffer(.025, cap_style=2), WHITE, -.21)
                    disc(w, s, 6.9, .42, WHITE, -.205, .37, 24)
                holes.append(w.window(s, .5, 1.5, 1.5, WHITE, GLASS, .2, (2, 2), sill=PALE))
            w.pierced(holes, low, E - 1., UK_BRICK); w.block(0, w.L, 2.45, 2.75, .08, PALE)
        w.block(0, w.L, low, .45, .12, PALE)
    sweep(m, body, CORNICE(E - 1.3), WHITE); blocks(m, body, E - .60, E - .42, .14, .52 if fine else 1.6, .56, .1, WHITE)
    r = shifted(body, .7); y0, y1 = r[0][1], r[2][1]; x = r[1][0]; ridge = 14.6; f = m.face; a, b = (0, 9., ridge), (0, y1 - 9., ridge)                     # a hipped roof of slate
    f([(-x, y0, E), (x, y0, E), a], SLATE); f([(x, y0, E), (x, y1, E), b, a], SLATE); f([(x, y1, E), (-x, y1, E), b], SLATE); f([(-x, y1, E), (-x, y0, E), a, b], SLATE)
    apse = [(-8., 33.3), (8., 33.3), (8., 38.6), (-8., 38.6)]
    for i, w in enumerate(walls(m, apse, 0.)):
        if i: w.quad(0, w.L, low, 8.3, UK_BRICK); w.block(0, w.L, 2.45, 2.75, .08, PALE)
    sweep(m, apse, CORNICE(8., .8), WHITE); lid(m, shifted(apse, .5) + shifted(apse, .5)[:1], 9.0, SLATE)
    # the porch
    P, V = 6.9, -9.6; top = E - 1.9
    n = 7
    for k in range(n): h = F * (1 - k / n); m.box(-P - .15, P + .15, V - .75 - .42 * k, V + .4 if k else 0., -1.5 if k else -1.5, h, WARM)
    for s in (-1, 1): m.box(s * (P + .55) - .4, s * (P + .55) + .4, V - .75 - .42 * n - .1, 0, -1.5, F * .52, WARM); m.box(s * (P + .55) - .4, s * (P + .55) + .4, V - .75, 0, F * .52, F, WARM)
    C = [(-6.35 + 2.54 * k, V) for k in range(6)] + [(s * 6.35, v) for s in (-1, 1) for v in (V + 3.1, V + 6.2)]
    for x_, y_ in C: corinthian(m, x_, y_, .47, F, top, WHITE, fine)
    beam = [(-P, V - .5), (P, V - .5), (P, 0), (-P, 0)]; inner = [(-P + 1.05, V + .5), (P - 1.05, V + .5), (P - 1.05, 0), (-P + 1.05, 0)]
    for a_, b_ in zip([*beam, beam[0]][:4], [*beam, beam[0]][1:]): a_[1] == 0 == b_[1] or m.face([(*a_, top), (*b_, top), (*b_, top + .62), (*a_, top + .62)], WHITE)
    for k in range(4): j = (k + 1) % 4; m.face([(*inner[k], top), (*inner[j], top), (*beam[j], top), (*beam[k], top)], WHITE); k == 2 or m.face([(*inner[j], top), (*inner[k], top), (*inner[k], top + .75), (*inner[j], top + .75)], WHITE)
    m.face([(*p, top + .75) for p in inner[::-1]], WHITE); m.box(-P + 1., P - 1., -.12, .02, top - .1, top + .76, WHITE, bottom=True)
    if fine:
        for u in np.arange(-P + 3.1, P - 1.2, 2.54): m.box(u - .14, u + .14, V + .5, 0, top + .5, top + .74, WHITE, bottom=True)
    sweep(m, beam, [(.0, top + .0), (.05, top + .30), (.05, top + .32), (.09, top + .60), (.14, top + .62), (.14, top + .70), (.04, top + .72), (.04, top + 1.32), (.10, top + 1.36), (.16, top + 1.42), (.16, top + 1.58), (.60, top + 1.60), (.60, top + 1.76), (.70, top + 1.82), (.74, top + 1.92), (0, top + 1.95)], WHITE); f3 = [(-P, V - .5), (P, V - .5), (P, 0), (-P, 0)]; blocks(m, f3, top + 1.42, top + 1.60, .14, .56 if fine else 1.4, .56, .1, WHITE)
    if fine: blocks(m, f3, top + 1.34, top + 1.43, .07, .16, .20, .1, WHITE)
    w = Wall(m, (-P, V - .5), (P, V - .5), 0.); w.text("MEMORIAL HALL", P, top + .86, .34, DARK_METAL, .10, spread=1.25, deep=.05)
    gable(m, -P, P, V - .5, 2., E + .05, 3.2, WHITE, .70, SLATE)
    if fine:                                                                       # the wreath and garlands in the pediment
        c = (P, E + 1.45); disc(w, *c, .52, WHITE, .10, .36, 24); disc(w, *c, .60, WHITE, .06, .50, 24); disc(w, *c, .30, GLASS, .04, 0, 20); w.reveal(shapely.geometry.polygon.orient(shapely.Point(*c).buffer(.60), -1), .1, WHITE, None, .06)
        for s in (-1, 1):
            for k in range(2):
                a_, r_ = P + s * (1.15 + .95 * k), .42
                for j in range(9): t0_, t1_ = (math.pi * (j + q) / 9 for q in (0, 1)); p = lambda t: w.at(a_ + r_ * math.cos(t), E + 1.5 - r_ * .8 * math.sin(t), .07); tube(m, p(t0_), p(t1_), .11, .11, WHITE)
            for q in (.70, 1.62, 2.5): w.block(P + s * q - .07, P + s * q + .07, E + (1.05 if q < 2 else 1.0), E + 1.62, .11, WHITE)
        w.block(P - .1, P + .1, E + 2.0, E + 2.25, .13, WHITE)
        for s in (-1, 1): m.lathe([(.07, E + .4), (.05, E + .9), (.20, E + 1.0), (.24, E + 1.15), (.20, E + 1.32), (.06, E + 1.42), (0, E + 1.5)], 8, DARK, s * (P + .35), V - .3)
    return m


def clock_tower(fine=True):
    """The tower on its roof: brick with four clocks, a belfry with louvres, a lantern of eight windows, a ring of columns and a small dome. Its middle stands at 0, 0."""
    m = Mesh(); q = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]; n8 = lambda r, k0=.5: [(r * math.cos(TAU * (k + k0) / 8), r * math.sin(TAU * (k + k0) / 8)) for k in range(8)]
    H = 4.0; sweep(m, q(H + .28), [(0, 11.5), (0, 16.2), (-.28, 16.4)], UK_BRICK if fine else UK_BRICK); sweep(m, q(H + .30), [(0, 15.6), (.06, 15.7), (.06, 16.2), (-.3, 16.5)], WARM)
    for w in walls(m, q(H), 0.): w.quad(0, w.L, 16.4, 25.0, UK_BRICK); clock(w, H, 21.8, 1.75, fine)
    sweep(m, q(H), CORNICE(24.7, 1.15), WHITE); blocks(m, q(H), 25.42, 25.62, .20, .62 if fine else 1.4, .62, .1, WHITE); z = 26.2; lid(m, [*shifted(q(H), .2), shifted(q(H), .2)[0]], z, SLATE)
    for x, y in q(H + .15): urn(m, x, y, z - .02, 1.5, WHITE, 10 if fine else 6)
    B = 3.05; sweep(m, q(B + .12), [(0, z - .1), (0, z + .9), (-.12, z + 1.)], WHITE); top = z + 6.0                          # the belfry
    for w in walls(m, q(B), 0.):
        g = arched(B, z + 1.1, 1.75, 2.5, .875, 14 if fine else 8); w.pierced([g], z + .8, top - .2, WHITE); w.reveal(g, .35, WHITE, DARK); w.ring(g, .20, .08, WHITE, base=z + 1.1); w.block(B - .13, B + .13, z + 4.4, z + 4.95, .16, WHITE)
        for k in range(11 if fine else 0):
            u, h = B - .875, z + 1.2 + k * .29; half = .86 if h < z + 3.6 else math.sqrt(max(.01, .875 ** 2 - (h - z - 3.6) ** 2)); m.face([w.at(B - half, h, -.08), w.at(B + half, h, -.08), w.at(B + half, h + .2, -.3), w.at(B - half, h + .2, -.3)], WHITE)
        for s in (.42, 1.62, 2 * B - 1.62, 2 * B - .42):                             # columns set in pairs into the wall
            p = w.at(s, 0, .10); nn = 12 if fine else 6; m.lathe([(.27, z + 1.), (.27, z + 1.12), (.22, z + 1.2), (.195, top - .95), (.24, top - .85)], nn, WHITE, p[0], p[1]); w.block(s - .27, s + .27, top - .85, top - .70, .36, WHITE)
    sweep(m, q(B + .30), [(-.3, top - .70), (0, top - .70), (.04, top - .35), (.10, top - .30), (.10, top - .05), (.48, top), (.52, top + .16), (0, top + .22)], WHITE); blocks(m, q(B + .30), top - .20, top - .04, .13, .40 if fine else 1.2, .40, .05, WHITE); lid(m, [*q(B + .7), q(B + .7)[0]], top + .2, SLATE)
    for w in walls(m, q(B + .30), 0.):                                              # a low gable on every side
        L = w.L; r = 1.35; o = .42; f = m.face; c = L / 2; f([w.at(.55, top + .2, .02), w.at(L - .55, top + .2, .02), w.at(c, top + .2 + r, .02)], WHITE)
        for s in (-1, 1): a, b = (c + s * (c - .1), top + .18), (c, top + .2 + r); g4 = [w.at(a[0], a[1], o), w.at(b[0], b[1], o), w.at(b[0], b[1] + .26, o), w.at(a[0], a[1] + .18, o)]; f(g4 if s < 0 else g4[::-1], WHITE); g4 = [w.at(a[0], a[1] + .18, o), w.at(b[0], b[1] + .26, o), w.at(b[0], b[1] + .26, -2.), w.at(a[0], a[1] + .18, -2.)]; f(g4 if s < 0 else g4[::-1], SLATE); g4 = [w.at(a[0], a[1], 0), w.at(b[0], b[1], 0), w.at(b[0], b[1], o), w.at(a[0], a[1], o)]; f(g4 if s < 0 else g4[::-1], WHITE)
    for x, y in q(B + .42): m.lathe([(.24, top + .2), (.24, top + .5), (.12, top + .62), (.20, top + .82), (.13, top + .98), (.02, top + 2.0), (0, top + 2.05)], 8 if fine else 5, WHITE, x, y)
    z = top + .2; R = 2.35; O = n8(R); sweep(m, O, [(.10, z), (.10, z + 1.0), (0, z + 1.1)], WHITE); top = z + 5.2                                       # the lantern
    for w in walls(m, O, 0.):
        c = w.L / 2; g = arched(c, z + 1.35, .92, 1.75, .46, 12 if fine else 6); w.pierced([g], z + 1., top - .6, WHITE); w.reveal(g, .16, WHITE, GLASS); w.ring(g, .10, .05, WHITE, base=z + 1.35)
        if fine: [w.shape(shapely.box(c + t - .02, z + 1.35, c + t + .02, z + 3.45), WHITE, -.12) for t in (-.16, .16)]; [w.shape(shapely.box(c - .46, z + 1.35 + k * .35 - .02, c + .46, z + 1.35 + k * .35 + .02), WHITE, -.12) for k in range(1, 6)]
        w.block(-.06, .24, z + 1., top - .75, .14, WHITE); w.block(w.L - .24, w.L + .06, z + 1., top - .75, .14, WHITE)
    sweep(m, O, [(.05, top - .75), (.16, top - .72), (.16, top - .35), (.24, top - .30), (.50, top - .14), (.54, top), (0, top + .06)], WHITE); lid(m, [*shifted(O, .4), shifted(O, .4)[0]], top + .04, SLATE)
    for x, y in n8(R + .42): urn(m, x, y, top, .8, WHITE, 8 if fine else 5)
    z = top; nn = 24 if fine else 12; m.lathe([(1.62, z), (1.62, z + .5), (1.5, z + .62)], nn, WHITE); m.lathe([(1.02, z + .6), (1.02, z + 3.0)], nn, DARK if fine else WHITE); t = z + 3.                      # a ring of columns under the dome
    for k in range(8): a = TAU * (k + .5) / 8; m.lathe([(.21, z + .6), (.17, z + .75), (.15, t - .2), (.21, t - .1), (.21, t)], 10 if fine else 5, WHITE, 1.32 * math.cos(a), 1.32 * math.sin(a))
    m.lathe([(1.2, t), (1.52, t), (1.54, t + .3), (1.62, t + .36), (1.95, t + .5), (2.0, t + .68), (1.6, t + .78)], nn, WHITE); m.dome(1.55, t + .74, 1.45, nn, SLATE, 0, 0, 8 if fine else 4); e = t + 2.15
    m.lathe([(.26, e), (.30, e + .14), (.12, e + .28), (.24, e + .5), (.20, e + .66), (.06, e + .8), (.035, e + 2.3), (0, e + 2.4)], 10 if fine else 6, DARK); return m


def hall_whole(fine=True):
    m = memorial_hall(fine); n = len(m.v); t = clock_tower(fine); m.i += [i + n for i in t.i]; m.v += [(x, y + TOWER_V, *r) for x, y, *r in t.v]; return m



# --- the William T. Young Library ----------------------------------------------------------------------------------------------------------------------------------
LIB_AT, LIB_U = (80., 22.6), (67.6, 11.2)
LIB = [(-17.2, 0), (17.2, 0), (17.2, 9.6), (26.8, 9.6), (26.8, 12), (36.6, 21.6), (39, 21.6), (39, 31.7), (48.3, 31.7), (48.3, 65.3), (39, 65.3), (39, 75.2), (36.7, 75.2), (26.9, 85.3), (26.9, 87.5), (17, 87.5), (17, 96.7), (-17, 96.7), (-17, 87.5), (-26.9, 87.5), (-26.9, 85.3), (-36.7, 75.2), (-39, 75.2), (-39, 65.3), (-48.3, 65.3), (-48.3, 31.7), (-39, 31.7), (-39, 21.6), (-36.6, 21.6), (-26.8, 12), (-26.8, 9.6), (-17.2, 9.6)]
STONE_ = WARM


def library(fine=True):
    """Red brick with bands of limestone, a glass front behind white trees of steel, and a drum with a cone of lead."""
    m = Mesh(); A, T = 9.4, 28.2; low = -6.
    for i, w in enumerate(walls(m, LIB, 0.)):
        L = w.L; c = L / 2
        if i == 0 or (abs(L - 34) < .7 and i > 3):                                 # the middle of the front and of the back
            holes = []
            for k in range(6):
                s = 3.4 + (L - 6.8) * k / 5; g = arched(s, .1, 3.5, 4.4, 1.75, 16 if fine else 8); holes.append(g); w.reveal(g, .9, UK_BRICK, GLASS); w.ring(g, .34, .06, STONE_, base=4.2)
                if fine: [w.shape(shapely.box(s + t - .05, .1, s + t + .05, 6.1), DARK_METAL, -.85) for t in (-.85, 0, .85)]; [w.shape(shapely.box(s - 1.75, h - .06, s + 1.75, h + .06), DARK_METAL, -.85) for h in (2.6, 4.4)]
            w.pierced(holes, low, A - .8, UK_BRICK); w.block(0, L, 6.9, 7.2, .10, STONE_); w.block(-.1, L + .1, A - .8, A, .35, STONE_); holes = []; s0, s1 = 3.2, L - 3.2; n = 5; bay = (s1 - s0) / n
            for k in range(n):
                s = s0 + (k + .5) * bay
                for z_, h_, r_ in ((A + 1.0, 6.4, 0), (A + 9.6, 4.6, 2.2)):
                    g = arched(s, z_, 4.4, h_, r_, 18 if fine else 9); holes.append(g); w.reveal(g, .55, STONE_, GLASS)
                    if fine:
                        for t in range(1, 5): w.shape(shapely.box(s - 2.2 + t * .88 - .04, z_, s - 2.2 + t * .88 + .04, z_ + h_ + r_).intersection(g), WHITE, -.48)
                        for t in range(1, int(h_ / 1.1) + 2): w.shape(shapely.box(s - 2.2, z_ + t * 1.1 - .04, s + 2.2, z_ + t * 1.1 + .04).intersection(g), WHITE, -.48)
                w.block(s - 2.3, s + 2.3, A + 8.1, A + 9.2, .12, UK_BRICK)
            w.pierced(holes, A, T, STONE_, s0, s1); w.quad(0, s0, A, T + 1.2, UK_BRICK); w.quad(s1, L, A, T + 1.2, UK_BRICK)
            for s in (0.02, s1 - .02): w.block(s, s + s0, T - 2.2, T - 1.3, .10, STONE_)
            for k in range(n + 1): s = s0 + k * bay; w.block(s - .28, s + .28, A, A + 14.6, .32, STONE_)
            w.block(s0, s1, A + 7.6, A + 8.0, .16, STONE_)
            if i == 0:                                                              # white trees of steel that hold the roof
                for k in range(n + 1):
                    s = s0 + k * bay; foot = w.at(s, A + 12.6, .9); limb(m, w.at(s, A, .9), foot, .17, .15, WHITE, 10 if fine else 6)
                    for d_ in (-1, 1): limb(m, foot, w.at(s + d_ * bay * .48, T + .1, 3.0), .13, .08, WHITE, 8 if fine else 5); limb(m, foot, w.at(s + d_ * bay * .30, T + .1, .2), .11, .07, WHITE, 6 if fine else 4)
                q = [w.at(-.5, 0, 4.2)[:2], w.at(L + .5, 0, 4.2)[:2], w.at(L + .5, 0, -8)[:2], w.at(-.5, 0, -8)[:2]]; m.prism([tuple(p) for p in q], T + .1, T + .75, WHITE, SLATE, bottom=True)
                for k in range(13 if fine else 0): s = L * (k + .5) / 13; w.block(s - .08, s + .08, T - .25, T + .12, 4.1, WHITE)
            else: w.block(-.1, L + .1, T, T + 1.2, .3, STONE_)
            continue
        H = 26.4 if L > 9 or i in (2, 30) else 27.6
        if L < 3: w.quad(0, L, low, H, UK_BRICK); w.block(0, L, H - 3.4, H - 2.5, .14, STONE_); w.block(0, L, H, H + .5, .2, STONE_); continue
        st = 4.6; holes = []; slot = 9.2 < L < 11 and i in (6, 26, 10, 22)             # stairs behind tall strips of glass
        if slot:
            for s in (L * .3, L * .7):
                g = shapely.box(s - 1.2, 1., s + 1.2, H - 4.2); holes.append(g); w.reveal(g, .3, STONE_, GLASS); w.ring(g, .3, .10, STONE_)
                if fine: [w.shape(shapely.box(s - 1.2, 1 + t * 1.45 - .04, s + 1.2, 1 + t * 1.45 + .04), WHITE, -.25) for t in range(1, 15)]; w.shape(shapely.box(s - .04, 1, s + .04, H - 4.2), WHITE, -.25)
        else:
            n = max(1, round(L / 4.9)); bay = L / n
            for f in range(5):
                for k in range(n):
                    for d_ in (-.95, .95):
                        s, z_ = (k + .5) * bay + d_, .9 + f * st + (0 if f < 4 else 2.0)
                        if z_ + 2.9 > H - .4: continue
                        if fine: holes.append(w.window(s, z_, 1.25, 2.55 if f < 4 else 1.7, STONE_ if f == 3 else DARK_METAL, GLASS, .2, (1, 3), sill=STONE_, wide=.07)); w.block(s - .72, s + .72, z_ + (2.55 if f < 4 else 1.7), z_ + (2.9 if f < 4 else 2.0), .06, STONE_)
                        else: w.quad(s - .62, s + .62, z_, z_ + 2.4, GLASS, .03)
            if fine:
                for k in range(n + 1): s = min(max(k * bay, .3), L - .3); w.block(s - .3, s + .3, low, H - 3.4, .14, UK_BRICK)
        w.pierced(holes, low, H, UK_BRICK); w.block(0, L, H - 3.4, H - 2.5, .22, STONE_); w.block(0, L, 5., 5.35, .16, STONE_); w.block(0, L, low, .4, .18, STONE_); w.block(-.15, L + .15, H, H + .55, .35, STONE_)
    lid(m, [*shifted(LIB, -.1), shifted(LIB, -.1)[0]], 26.2, WEATHERED); [m.box(x - a, x + a, y - b, y + b, 26., 26. + h, WEATHERED) for x, y, a, b, h in ((-30, 34, 4, 3, 2.6), (30, 34, 4, 3, 2.6), (-34, 58, 5, 4, 3), (34, 58, 5, 4, 3), (0, 82, 7, 3, 2.5))]
    n = 48 if fine else 24; c = (0, 48.3); R = 12.8                                    # the drum
    m.lathe([(R + 1.4, 26), (R + 1.4, 30.2), (R + 1.7, 30.4), (R + 1.7, 31), (R, 31.1), (R, 43.6), (R + .3, 43.7), (R + .3, 44.4), (R + 1., 44.8), (R + 1.1, 45.5), (R + .8, 45.6)], n, WHITE, *c); r = lambda a, q: (c[0] + q * math.cos(a), c[1] + q * math.sin(a))
    for k in range(24):
        a = TAU * k / 24; d = .055; x0, x1 = r(a - d, R + .06), r(a + d, R + .06)
        for z0, z1 in ((33, 37.4), (38.4, 42.2)): toward(m, [(*x0, z0), (*x1, z0), (*x1, z1), (*x0, z1)], (math.cos(a), math.sin(a), 0), GLASS); fine and [toward(m, [(*r(a - d, R + .09), h), (*r(a + d, R + .09), h), (*r(a + d, R + .09), h + .1), (*r(a - d, R + .09), h + .1)], (math.cos(a), math.sin(a), 0), WHITE) for h in np.arange(z0 + 1.2, z1, 1.25)]
        if fine: p, q = r(a + TAU / 48, R + .1), r(a + TAU / 48, R + .1); limb(m, (*p, 31), (*p, 43.6), .22, .22, WHITE, 6)
    m.lathe([(R + .8, 45.6), (R * .62, 48.3), (3.2, 50.6), (2.7, 50.7)], n, SLATE, *c)
    for k in range(24 if fine else 0): a = TAU * k / 24; limb(m, (*r(a, R + .7), 45.68), (*r(a, 3.2), 50.66), .09, .07, SLATE, 4)
    m.lathe([(2.6, 50.6), (2.6, 51.4), (2.35, 51.5), (2.35, 55.2), (2.8, 55.4), (2.8, 55.8), (0, 57.4)], 16, STEEL, *c)
    for k in range(12): a = TAU * k / 12; toward(m, [(*r(a - .16, 2.42), 51.9), (*r(a + .16, 2.42), 51.9), (*r(a + .16, 2.42), 54.9), (*r(a - .16, 2.42), 54.9)], (math.cos(a), math.sin(a), 0), GLASS)
    limb(m, (*c, 57.2), (*c, 61), .06, .02, DARK, 5); return m


# --- the bronze Wildcat ----------------------------------------------------------------------------------------------------------------------------------------------
def carve(field, lo, hi, step, tris, mat, m, turn=.9):
    """A body from a distance field (negative inside): cut into triangles, thinned out with Blender, with normals that keep the small relief."""
    from skimage.measure import marching_cubes
    ax = [np.arange(a, b, step) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype("f4"); V, F, _, _ = marching_cubes(field(X), 0, spacing=(step,) * 3); V = V + np.array(lo)
    me = bpy.data.meshes.new("carved"); me.from_pydata(V.tolist(), [], F[:, ::-1].tolist()); o = bpy.data.objects.new("carved", me); bpy.context.collection.objects.link(o); d = o.modifiers.new("fewer", "DECIMATE"); d.ratio = min(1, tris / len(F)); q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    c = np.mean([np.array(v.co) for v in q.vertices], 0); vol = sum(np.dot(q.vertices[p.vertices[0]].co, np.cross(q.vertices[p.vertices[1]].co, q.vertices[p.vertices[2]].co)) for p in q.polygons)
    if vol < 0: me.flip_normals()
    from_blender(m, o, mat, turn); bpy.data.objects.remove(o); return m


def noise3(p, seed=0):
    """Smooth random values between -1 and 1."""
    r = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype("f4"); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): out = out + r[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + c) % 32] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return out


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def bone(X, a, b, r0, r1): a, b = np.array(a, "f4"), np.array(b, "f4"); d = b - a; t = np.clip((X - a) @ d / (d @ d), 0, 1); return np.linalg.norm(X - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def egg(X, c, r, axes=None):
    q = X - np.array(c, "f4"); q = q if axes is None else q @ np.array(axes, "f4").T; r = np.array(r, "f4"); k = np.linalg.norm(q / r, axis=-1); return (k - 1) * k / np.maximum(np.linalg.norm(q / r ** 2, axis=-1), 1e-6) * 1.


def locks(q, seed, long=7., wide=26.):
    """Fur as a sculptor cuts it: short locks that lie over each other like shingles, each ending in a small step, with fine strands along them. q runs along the hair."""
    row = noise3(q * np.array([1.3, wide * .5, wide * .5], "f4"), seed); t = q[..., 0] * long + row * 1.7 + noise3(q * np.array([3, wide, wide], "f4"), seed + 1) * .8; saw = t - np.floor(t)
    return (saw ** 1.6 - .4) * .0175 * (.55 + .45 * noise3(q * 4, seed + 2)) + noise3(q * np.array([12, 74, 74], "f4"), seed + 3) * .0062


def wildcat(fine=True):
    """The cat strides up a fallen trunk and looks out to the side. x runs toward its head, the visitor stands at -y."""
    f = np.array([.30, -.95, -.05]); f /= np.linalg.norm(f); s = np.cross((0, 0, 1.), f); s /= np.linalg.norm(s); u = np.cross(f, s); H = np.array([1.16, -.10, 2.30]); at = lambda a, b, c: H + f * a + s * b + u * c
    def cat(X):
        d = egg(X, (-.02, 0, 1.68), (.72, .30, .335)); K = lambda b, k: smin(d, b, k)
        d = K(egg(X, (-.60, 0, 1.52), (.42, .30, .37)), .16); d = K(egg(X, (.62, 0, 1.76), (.40, .31, .42)), .16); d = K(bone(X, (.72, 0, 1.86), (1.08, -.05, 2.20), .31, .205), .14); d = K(egg(X, (.88, -.02, 1.66), (.22, .22, .30)), .12)
        d = K(bone(X, (-.92, .02, 1.50), (-1.20, .04, 1.28), .10, .085), .08); d = K(bone(X, (-1.20, .04, 1.28), (-1.52, .06, 1.20), .085, .095), .05)              # the short tail
        for y, P in ((-.17, [(-.66, 1.42, .25), (-.50, 1.02, .185), (-.78, .70, .098), (-.90, .22, .080), (-.80, .09, .088), (-.68, .075, .080)]), (.17, [(-.52, 1.40, .24), (-.22, 1.08, .175), (-.40, .86, .10), (-.18, .66, .082), (-.06, .66, .085)])):
            for (x0, z0, r0), (x1, z1, r1) in zip(P, P[1:]): d = K(bone(X, (x0, y, z0), (x1, y, z1), r0, r1), .05)
        for y, P in ((-.19, [(.66, 1.66, .23), (.60, 1.30, .155), (.72, 1.02, .115), (.80, .90, .100), (.93, .86, .098)]), (.18, [(.74, 1.66, .22), (.86, 1.34, .145), (1.02, 1.12, .105), (1.16, 1.02, .095)])):
            for (x0, z0, r0), (x1, z1, r1) in zip(P, P[1:]): d = K(bone(X, (x0, y, z0), (x1, y, z1), r0, r1), .05)
        for x, y, z_ in ((.98, -.19, .85), (1.20, .18, 1.0), (-.64, -.17, .07), (-.02, .17, .65)):                                                                     # toes
            for t in (-.066, -.022, .022, .066): d = K(egg(X, (x + .02 - abs(t) * .25, y + t, z_), (.062, .027, .050)), .012)
        q = X @ np.array([[1, 0, .35], [0, 1, 0], [-.35, 0, 1]], "f4"); return d + locks(q, 1) * np.clip((X[..., 2] - .10) / .5, .25, 1) + noise3(X * 5, 3) * .006
    A = [f, s, u]
    def head(X):
        e = lambda a, b, c, r: egg(X, at(a, b, c), r, A); line = lambda p, q, r0, r1: bone(X, at(*p), at(*q), r0, r1); d = e(0, 0, .04, (.19, .222, .182)); K = lambda b, k: smin(d, b, k); L = (X - at(0, 0, 0)) @ np.array(A, "f4").T; b_ = np.abs(L[..., 1])
        d = K(bone(X, (.80, 0, 1.92), (1.10, -.06, 2.20), .30, .21), .10); d = K(line((.11, 0, .095), (.205, 0, .000), .080, .048), .06); d = K(e(.135, 0, -.115, (.082, .080, .050)), .04)
        for g in (-1, 1):
            d = K(e(.165, g * .052, -.060, (.072, .068, .050)), .025); d = K(e(.03, g * .155, -.055, (.115, .095, .140)), .07)
            for (b0, c0), (b1, c1), w in (((.19, -.06), (.265, -.200), .065), ((.20, .02), (.272, -.09), .055), ((.16, -.14), (.225, -.300), .070), ((.11, -.17), (.150, -.310), .065)): d = K(line((-.01, g * b0, c0), (-.005, g * b1, c1), w, .014), .05)   # the ruff that hangs from the cheeks
            d = K(e(.120, g * .085, .100, (.075, .075, .040)), .05); hole = e(.215, g * .094, .046, (.055, .047, .031)); d = -smin(-d, hole, .010); d = K(np.linalg.norm(X - at(.165, g * .090, .046), axis=-1) - .0400, .001)
            rim = [(math.cos(TAU * k / 12), math.sin(TAU * k / 12)) for k in range(13)]
            for (c0, s0), (c1, s1) in zip(rim, rim[1:]): lid_ = lambda c_, s_: (.196 - .034 * max(-c_, 0) ** 2 - .006 * abs(s_), g * (.090 - .046 * c_), .046 + (.034 if s_ > 0 else .027) * s_ - .006 * c_); d = K(line(lid_(c0, s0), lid_(c1, s1), .0062, .0062), .004)      # the rim of the eye, an almond that rises to the outside
            ear = np.maximum(line((-.03, g * .135, .130), (-.055, g * .200, .305), .110, .018), -line((.046, g * .142, .165), (-.010, g * .196, .280), .070, .010)); d = K(ear, .025); d = K(line((-.055, g * .200, .29), (-.064, g * .214, .375), .018, .007), .012)
        d = K(e(.236, 0, -.012, (.024, .038, .022)), .008); dent = lambda q, w: np.exp(-(q / w) ** 2); front = np.clip((L[..., 0] - .10) / .04, 0, 1)
        d = d + front * (.009 * dent(L[..., 2] + .088 + .42 * b_, .0085) * (b_ < .095) + .010 * dent(b_, .006) * (L[..., 2] < -.030) * (L[..., 2] > -.092) + .012 * dent(np.hypot(b_ - .020, L[..., 2] + .018), .008) + .0028 * np.sin(L[..., 2] * 330 + b_ * 60) * dent(b_ - .070, .030) * dent(L[..., 2] + .060, .028))
        calm = np.clip((L[..., 0] - .09) / .06, 0, 1) * np.clip((.170 - b_) / .05, 0, 1); d = d + front * .012 * dent(np.hypot(b_ - .086, L[..., 2] - .046), .011); q = np.stack([L[..., 0] * 22, L[..., 1] * 60, L[..., 2] * 16], -1); back = np.stack([-L[..., 2] * .8 - L[..., 0] * .6, L[..., 1], L[..., 0]], -1); return d + locks(back, 6, 10., 30.) * .62 * (1 - .95 * calm) + noise3(q * 2.6, 7) * .0016
    def trunk(X):
        d = bone(X, (-1.10, -.12, .17), (.45, .0, .60), .235, .185); d = smin(d, bone(X, (.45, 0, .60), (1.62, .10, .98), .185, .125), .06); d = smin(d, bone(X, (.36, -.04, .52), (.92, -.42, .02), .150, .125), .08); d = smin(d, bone(X, (-.35, 0, .36), (-.55, .55, .02), .13, .10), .08); d = np.maximum(d, -(X[..., 0] + 1.14 + .18 * X[..., 2])); d = np.maximum(d, X[..., 0] - 1.60 + .3 * (X[..., 2] - .98))
        q = X @ np.array([[.95, 0, -.29], [0, 1, 0], [.29, 0, .95]], "f4"); return d + np.abs(noise3(q * np.array([5, 21, 21], "f4"), 4)) * .036 + noise3(q * np.array([14, 44, 44], "f4"), 5) * .010 - .012
    m = Mesh(); lo, hi = (-1.7, -.62, -.02), (1.75, .72, 2.85); carve(cat, lo, hi, .0125 if fine else .032, 33000 if fine else 3600, DARK_BRONZE, m, 1.2); carve(head, (.70, -.46, 1.80), (1.56, .40, 2.78), .0085 if fine else .025, 17000 if fine else 2300, DARK_BRONZE, m, 1.0); carve(trunk, lo, (1.75, .72, 1.3), .02 if fine else .05, 7500 if fine else 1200, DARK_BRONZE, m, .9); return m


def boulder(seed, size, mat, tris=900):
    """A block of sandstone with flat broken sides and worn edges."""
    r = np.random.default_rng(seed); N = r.normal(size=(11, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; N[0] = (0.1, .05, .99); D = r.uniform(.62, .95, 11); S = np.array(size, "f4")
    def f(X):
        q = X / S; d = -9.
        for n_, c in zip(N, D): d = -smin(-d, -(q @ n_.astype("f4") - c), .05) if not np.isscalar(d) else q @ n_.astype("f4") - c
        d = -smin(-d, -(np.linalg.norm(q, axis=-1) - 1.02), .05); return d * float(S.min()) + noise3(X * np.array([3, 3, 9], "f4"), seed) * .035 + noise3(X * 14, seed + 1) * .014
    m = Mesh(); b = S * 1.2; return carve(f, -b, b, float(S.max()) / 28, tris, mat, m, .55)




# --- the stone wall, Maxwell Place, halls -----------------------------------------------------------------------------------------------------------------------------
def ashlar(w, s0, s1, z0, z1, mats, seed=3, out=0., gap=.014, rough=.02, course=None, mortar=CONCRETE):
    """Cut limestone in courses, each block a little in front of or behind the next, with sunken joints. `course` = height and length of every block, else uneven."""
    r = random.Random(seed); w.quad(s0, s1, z0, z1, mortar, out - .035 if course else out - .03); z = z0; k = 0; deep = out - (.035 if course else .03)
    while z < z1 - .05:
        h = min(course[0] if course else r.choice((.30, .40, .40, .58)), z1 - z); h = z1 - z if z1 - z - h < .2 else h; s = s0 - (course[1] * (k % 2) / 2 if course else r.uniform(0, .7))
        while s < s1:
            L = course[1] if course else r.uniform(.55, 1.35) if h < .5 else r.uniform(.8, 1.5); a, b = max(s, s0), min(s + L, s1); o = out + r.uniform(-.006, rough)
            if b - a > .06: w.block(a + gap / 2, b - gap / 2, z + gap / 2, z + h - gap / 2, o, r.choice(mats), deep)
            s += L
        z += h; k += 1


def stone_wall(L=20.6, H=11.):
    """The limestone wall of the student center, with the mouldings Nathan's photo shows: a base, a buttress and a slanting band."""
    m = Mesh(); w = Wall(m, (-L / 2, 0), (L / 2, 0), 0.); S = (LIME_A, LIME_B, LIME_A, LIME_C); ashlar(w, 0, L, .34, H, S, course=(.34, .76), gap=.019, rough=-.006, mortar=SANDSTONE); ashlar(w, 0, L, -.6, .34, S, 9, .07, course=(.47, .76), gap=.019, rough=-.006, mortar=SANDSTONE); w.block(0, L, .34, .44, .14, LIME_B, .0); w.block(-.1, L + .1, H, H + .5, .30, LIME_B, -1.)
    for c in (L * .5 - 6.4, L * .5, L * .5 + 6.4):
        for a, b, z0, z1, o in ((c + .75, c + 1.0, .44, 1.9, .10), (c + .75, c + 1.55, 1.66, 1.92, .10), (c + 1.28, c + 1.55, 1.92, 7.4, .10), (c - .5, c + 1.55, 3.4, 3.66, .10)): w.block(a, b, z0, z1, o, LIME_B)
        g = shapely.Polygon([(c - .5, 3.4), (c - .5, 3.66), (c - 1.5, 4.72), (c - 1.72, 4.55)]); w.shape(g, LIME_B, .10); w.reveal(shapely.geometry.polygon.orient(g, -1), .1, LIME_B, None, .10); w.block(c - 1.74, c - 1.46, 4.6, 7.4, .10, LIME_B)
        g = arched(c - .1, 5.1, 2.1, 3.1, 1.05, 16); w.ring(g, .22, .12, LIME_B, base=5.1); w.shape(g, GLASS, .045); w.block(c - 1.3, c + 1.1, 4.95, 5.1, .16, LIME_B)
        for q in (-.35, .35): w.block(c - .1 + q - .04, c - .1 + q + .04, 5.1, 8.9, .08, DARK_METAL)
        for q in (6.1, 7.1, 8.1): w.block(c - 1.1, c + .9, q - .035, q + .035, .08, DARK_METAL)
    return m


MAX_AT, MAX_U = (-4.6, 350.), (5.9, 360.9)
MAX = [(-14., -2.7), (-9.9, -2.9), (-9.9, -4.1), (9., -4.1), (9., .9), (11., .9), (11., 10.8), (-1.4, 10.8), (-1.4, 12.9), (-8.4, 12.9), (-8.4, 11.6), (-14, 11.6)]


def maxwell_place(fine=True):
    """The president's house: an old brick villa with tall arched windows, white hoods and brackets under a wide eave."""
    m = Mesh(); H = 8.6
    for w in walls(m, MAX, 0.):
        L = w.L
        if L < 2.2: w.quad(0, L, -2, H, UK_BRICK); continue
        n = max(1, round(L / 3.1)); bay = L / n; holes = []
        for f, (z_, h_) in enumerate(((.95, 2.0), (4.9, 1.75))):
            for k in range(n):
                s = (k + .5) * bay; holes.append(w.window(s, z_, 1.05, h_, WHITE, GLASS, .16, (2, 3) if fine else (1, 1), arch=.32, sill=PALE)); w.ring(arched(s, z_, 1.05, h_, .32), .15, .09, WHITE, base=z_ + h_ * .62)
        w.pierced(holes, .5, H, UK_BRICK); w.block(0, L, -2, .5, .10, PALE); w.block(0, L, 4.25, 4.42, .06, PALE)
        for k in range(int(L / .95) + 1 if fine else 0): s = min(.2 + k * .95, L - .1); w.block(s - .07, s + .07, H - .75, H - .1, .45, WHITE)
    sweep(m, MAX, [(.02, H - .95), (.06, H - .95), (.06, H - .12), (.75, H - .08), (.80, H + .14), (.1, H + .2)], WHITE); R_ = shifted(MAX, .7); p = shapely.Polygon(R_); z_ = H + .16
    for k in range(4): a, b = p.buffer(-k * 1.25, join_style=2), p.buffer(-(k + 1) * 1.25, join_style=2); hip(m, a, b, z_ + k * .62, z_ + (k + 1) * .62, SLATE)
    lid(m, list(b.exterior.coords), z_ + 2.48, SLATE)
    for x, y in ((-8, 1.5), (5, 1.), (4.5, 7)): m.box(x - .7, x + .7, y - .45, y + .45, H + .6, H + 4.4, UK_BRICK); m.box(x - .82, x + .82, y - .57, y + .57, H + 4.4, H + 4.7, PALE, bottom=True)
    # the white porch along the garden front
    m.box(-9.4, 8.6, -7.2, -4.1, -1.5, .5, PALE); m.box(-9.8, 9., -7.6, -4.0, 3.55, 3.95, WHITE, WEATHERED, bottom=True)
    for x in np.linspace(-9.0, 8.2, 8): m.lathe([(.20, .5), (.20, .65), (.15, .75), (.13, 3.2), (.20, 3.35), (.20, 3.55)], 12 if fine else 6, WHITE, x, -6.9)
    return m


def hip(m, a, b, z0, z1, mat):
    """A sloping ring of roof between two outlines."""
    for t in triangles(a.difference(b)):
        f = [(x, y, z0 + (z1 - z0) * min(1, max(0, a.exterior.distance(shapely.Point(x, y)) / max(a.exterior.distance(shapely.Point(*b.exterior.coords[0])), .01)))) for x, y in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)


def garden_porch(L, D, fine=True):
    """The porch over the drive at Maxwell Place: piers of brick on stone, beams and curved brackets of pale timber, a low shingled roof."""
    m = Mesh(); X, Y = L / 2 - .5, D / 2 - .45; H = 2.75; T = SLAT_
    for x in np.linspace(-X, X, 3):
        for y in (-Y, Y):
            m.box(x - .40, x + .40, y - .40, y + .40, -1, .28, PALE); m.box(x - .30, x + .30, y - .30, y + .30, .28, H - .3, UK_BRICK); m.box(x - .38, x + .38, y - .38, y + .38, H - .3, H - .16, PALE, bottom=True); m.box(x - .15, x + .15, y - .15, y + .15, H - .16, H + .1, T)
            for sx, sy in ((1, 0), (-1, 0), (0, -np.sign(y)), (0, np.sign(y))):
                P_ = [(x + sx * (.18 + 1.0 * math.sin(t)), y + sy * (.18 + (1.0 if sy != np.sign(y) else .75) * math.sin(t)), H - .95 + 1.0 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 6 if fine else 3)]; [tube(m, a, b, .11, .13, T) for a, b in zip(P_, P_[1:])]
    for y in (-Y, Y): m.box(-X - 1.0, X + 1.0, y - .11, y + .11, H + .08, H + .36, T, bottom=True)
    for x in np.linspace(-X, X, 3): m.box(x - .11, x + .11, -Y - 1., Y + 1., H + .08, H + .34, T, bottom=True)
    ex, ey, z0 = X + 1.35, Y + 1.35, H + .42; ridge = z0 + 1.15; n = 24 if fine else 8
    for k in range(n): x = -ex + .1 + (2 * ex - .2) * k / (n - 1); [tube(m, (x, s * ey, z0 - .03), (x, 0, ridge - .06 if abs(x) < ex - ey else z0 + (ridge - z0) * (ex - abs(x)) / ey - .06), .07, .12, T) for s in (-1, 1)]
    a, b = (-ex + ey, 0, ridge), (ex - ey, 0, ridge); q = [(-ex, -ey, z0), (ex, -ey, z0), (ex, ey, z0), (-ex, ey, z0)]
    for f in ([q[0], q[1], b, a], [q[1], q[2], b], [q[2], q[3], a, b], [q[3], q[0], a]): toward(m, f, (0, 0, 1), SHINGLE); toward(m, [(x_, y_, z_ - .03) for x_, y_, z_ in f], (0, 0, -1), T)
    for (x0, y0, _), (x1, y1, _) in zip(q, [*q[1:], q[0]]): o = np.array([y1 - y0, x0 - x1]); toward(m, [(x0, y0, z0 - .20), (x1, y1, z0 - .20), (x1, y1, z0 + .04), (x0, y0, z0 + .04)], (*o, 0), T)
    return m


def office_tower(ring, H=71., fine=True):
    """Patterson Office Tower: ribs of pale concrete with narrow windows between them, and a closed crown that stands out."""
    m = Mesh()
    for w in walls(m, ring, 0.):
        n = max(2, round(w.L / 1.75)); bay = w.L / n; w.quad(0, w.L, -2, H - 6, DARK_METAL, -.3)
        for k in range(n + 1): s = k * bay; w.block(s - .45, s + .45, 5, H - 6, .1, PALE, -.3)
        for f in range(19): z = 5 + f * 3.17; w.block(0, w.L, z, z + 1.35, 0, PALE, -.3); fine and [w.quad((k + .5) * bay - .42, (k + .5) * bay + .42, z + 1.35, z + 3.17, GLASS, -.2) for k in range(n)]
        w.block(-.9, w.L + .9, H - 6, H, 1.2, PALE, -.3); w.block(0, w.L, 4.4, 5, .4, PALE, -.3)
    lid(m, [*shifted(ring, 1.), shifted(ring, 1.)[0]], H, WEATHERED); return m


def car_park(ring, H, fine=True):
    """Open decks of concrete between piers of brick."""
    m = Mesh()
    for w in walls(m, ring, 0.):
        w.quad(0, w.L, -4, H, DARK, -2.5); n = max(1, round(w.L / 8.2)); bay = w.L / n
        for f in range(5): z = -.6 + f * 3.05; w.block(0, w.L, z, z + 1.25, 0, CONCRETE, -2.4)
        for k in range(n + 1): s = min(max(k * bay, .6), w.L - .6); w.block(s - .6, s + .6, -4, H + .6, .25, UK_BRICK, -.4)
    lid(m, [*ring, ring[0]], H - .2, ASPHALT); return m


# --- the map ----------------------------------------------------------------------------------------------------------------------------------------------------------
HALLS = {"Chemistry Physics (Chem-Phys) Building": (15, 3), "Haggin Hall": (15.5, 5), "Lyman T. Johnson Hall": (15.5, 5), "Bradley Hall": (10.5, 3), "Bowman Hall": (10.5, 3), "Kinkhead Hall": (10.5, 3), "Breckinridge Hall": (10.5, 3), "Mining & Minerals Research Building": (14, 3), "Boone Center": (7.5, 2), "Singletary Center for the Arts": (11, 2), "Jewell Hall": (11.5, 3), "Roselle Hall": (15, 4), "Holmes Hall": (15, 4), "Blazer Dining": (8.5, 2), "College of Law": (12.5, 3), "Frazee Hall": (12, 3), "Barker Hall and Buell Armory": (11, 2), "Memorial Coliseum": (17, 3), "Don and Cathy Jacobs Science Building": (17, 4), "Kastle Hall": (12.5, 3), "Saint Augustine's Chapel": (8, 1), "Alpha Delta Pi Sorority House": (9, 2), "Delta Delta Delta Sorority House": (9, 2), "Chellgren Hall": (15, 4), "Woodland Glen I": (15, 4)}


def ribbon(line, wide): return shapely.LineString(line).buffer(wide / 2, cap_style=2, join_style=1)


def hosta(seed, fine=True):
    """A clump of broad leaves that arch outward."""
    r = random.Random(seed); m = Mesh()
    for k in range(26 if fine else 9):
        a, L, w, up = r.uniform(0, TAU), r.uniform(.26, .46), r.uniform(.10, .15), r.uniform(.35, 1.1); c, s = math.cos(a), math.sin(a); P = [(0, 0, 0), (.35, up * .62, .85), (.75, up * .86, 1.), (1.05, up * .70, .45), (1.2, up * .52, .02)]
        for (o0, h0, w0), (o1, h1, w1) in zip(P, P[1:]):
            for g in (-1, 1): q = lambda o, h, v, d: (c * o * L - s * v * w * g, s * o * L + c * v * w * g, h * L + d); toward(m, [q(o0, h0, 0, 0), q(o0, h0, w0, .03), q(o1, h1, w1, .03), q(o1, h1, 0, 0)], (c * .3, s * .3, 1), HEDGE)
    return m


def campus(kit):
    """Puts the campus where it stands. Returns what the place script hands to done()."""
    k = kit; world, many, z, load, name, finish_ = (k[n] for n in ("world", "many", "z", "load", "name", "finish")); B = load("building"); clear = []
    def put(file, big, small, z0, ring=None, at=None, u=None, under=None, **o):
        for m in (big, small):
            if at is not None and m is not None: settle(m, at, u)
            if m is not None: m.v = [(x, y, h + z0, *r) for x, y, h, *r in m.v]
            if m is not None and under: q = under(m is big); m.i += [i + len(m.v) for i in q.i]; m.v += q.v
        world(file, big, reach=o.pop("reach", 7), n=o.pop("n", 14), ground=o.pop("ground", z0 - .02), **o); c = k["OUT"][-1]["at"][0]
        if small is not None: small.v = [(x - c[0], y - c[1], *r) for x, y, *r in small.v]; k["OUT"][-1]["lite"] = finish_(small, file + "-lite", reach=7, n=8, ground=z0 - .02)
        if ring: k["AREAS"].append([[round(v, 1) for v in p] for p in ring])
    out = lambda at, u, ring: [tuple(np.array(at) + (lambda d: d * x + np.array([-d[1], d[0]]) * y)(np.subtract(u, at) / math.dist(u, at))) for x, y in ring]
    g = z(-318, 449) + .05
    put("memorial-hall", memorial_hall(), memorial_hall(False), g, HALL, HALL_AT, HALL_U); t, s = clock_tower(), clock_tower(False)
    for m in (t, s): m.v = [(x, y + TOWER_V, *r) for x, y, *r in m.v]
    put("clock-tower", t, s, g, None, HALL_AT, HALL_U, ground=None)
    put("young-library", library(), library(False), z(80, 24) + .1, out(LIB_AT, LIB_U, LIB), LIB_AT, LIB_U, n=10)
    put("maxwell-place", maxwell_place(), maxwell_place(False), z(4, 352) + .1, out(MAX_AT, MAX_U, MAX), MAX_AT, MAX_U)
    porch = next(a["g"] for a in B if a["g"].distance(shapely.Point(7, 365)) < 3 and a["g"].area < 60); r = porch.minimum_rotated_rectangle; q = list(r.exterior.coords); a, b, c = q[0], q[1], q[2]; a, b, c = (a, b, c) if math.dist(a, b) > math.dist(b, c) else (b, c, q[3]); mid = np.array(r.centroid.coords[0]); put("garden-porch", garden_porch(math.dist(a, b), math.dist(b, c)), garden_porch(math.dist(a, b), math.dist(b, c), False), z(*mid) + .05, None, tuple(mid), tuple(mid + np.subtract(b, a))); k["AREAS"].append([[round(v, 1) for v in p] for p in porch.exterior.coords[:-1]])
    ring = lambda n_: [(p[0], p[1]) for p in max(getattr(next(a["g"] for a in B if name(a) == n_), "geoms", [next(a["g"] for a in B if name(a) == n_)]), key=lambda g_: g_.area).simplify(.6).exterior.coords[:-1]]
    R_ = ring("Patterson Office Tower"); R_ = list(shapely.geometry.polygon.orient(shapely.Polygon(R_)).exterior.coords)[:-1]; put("office-tower", office_tower(R_), office_tower(R_, fine=False), z(*R_[0]), R_, n=6)
    R_ = list(shapely.geometry.polygon.orient(shapely.Polygon(ring("Parking Structure #2"))).exterior.coords)[:-1]; put("car-park", car_park(R_, 12.2), None, float(np.median([z(*p) for p in R_])), R_, n=6)
    # the student center: its long body, and the stone wall of the photos on the corner by the plaza
    R_ = list(shapely.geometry.polygon.orient(shapely.Polygon(ring("Gatton Student Center"))).exterior.coords)[:-1]; low = z(0, 803.6); from places.engineering import brick_hall; m = brick_hall(R_, low, 13, 3, None, mat=LIME_A); put("student-center", m, None, 0., R_, n=6, ground=low - .3)
    a, b = np.array((-17.1, 803.4)), np.array((-31.2, 819.6)); d = (b - a) / math.dist(a, b); o = np.array([d[1], -d[0]]); mid = (a + b) / 2 + o * .32; g = z(*(mid + o * 2)) + .12; put("stone-wall", stone_wall(math.dist(a, b)), None, g, None, tuple(mid), tuple(mid + d), n=16, reach=.8, longest=.4)
    walk = shapely.Polygon([tuple(a - d * 6 + o * .3), tuple(a - d * 6 + o * 8.4), tuple(b + d * 3 + o * 8.4), tuple(b + d * 3 + o * .3)]); m = Mesh(); X = Wall(m, tuple(a - d * 6 + o * .3), tuple(b + d * 3 + o * .3), 0.)
    for i in range(int(X.L / 1.22)):                                                # large slabs, and green glass over the lamps that shine up the wall
        for j in range(7):
            q = [X.at(i * 1.22 + (.61 if j % 2 else 0) + s_, 0, j * 1.16 + t_)[:2] for s_, t_ in ((.006, .006), (.006, 1.154), (1.214, 1.154), (1.214, .006))]; toward(m, [(*p, z(*p) + .27) for p in q], (0, 0, 1), HONED_ if (i * 7 + j * 3) % 5 else CONCRETE)
    toward(m, [(*X.at(s_, 0, t_)[:2], z(*X.at(s_, 0, t_)[:2]) + .21) for s_, t_ in ((0, 0), (0, 8.1), (X.L, 8.1), (X.L, 0))], (0, 0, 1), DARK_METAL)
    for i in range(7): p = X.at(5.2 + i * 3.1, 0, .85); g = z(*p[:2]) + .25; m.lathe([(.29, g + .02), (.29, g + .045), (.24, g + .05)], 20, STEEL, p[0], p[1]); m.lathe([(.24, g + .05), (0, g + .055)], 20, COPPER, p[0], p[1])
    world("wall-walk", m, n=16, reach=3); clear.append(walk)
    # halls around, near ones with frames in their windows
    S = [(154, 655), (6, 400), (-23, 117), (-20, 815), (-338, 474), (17, 78), (-131, 155), (-203, 530)]; near, far = Mesh(), Mesh()
    for a in B:
        if name(a) not in HALLS: continue
        for g_ in getattr(a["g"], "geoms", [a["g"]]):
            if g_.area < 80: continue
            if min(g_.distance(shapely.Point(*s_)) for s_ in S) > 95: continue
            H, st = HALLS[name(a)]; R_ = [(p[0], p[1]) for p in g_.simplify(.8).exterior.coords[:-1]]; low = float(np.percentile([z(*p) for p in R_], 40)); gap = min(g_.distance(shapely.Point(*s_)) for s_ in S); close = gap < 45; mat = LIME_B if "Jacobs" in name(a) else UK_BRICK; q = brick_hall(R_, low, H, st, False if close else None, mat=mat); m = near if close else far
            if len(m.v) + len(q.v) > 42000: world(f"campus-{len(k['OUT'])}", m, reach=6, n=6); m.v, m.i = [], []
            m.i += [i + len(m.v) for i in q.i]; m.v += q.v; k["AREAS"].append([[round(v, 1) for v in p] for p in R_])
    world("campus-near", near, longest=0, reach=6, n=6); world("campus-far", far, reach=6, n=6)
    # the Wildcat on its plaza
    C = np.array((147., 651.6)); g = z(*C) + .12; c, s = wildcat(), wildcat(False); way = np.array([math.sin(math.radians(245)), math.cos(math.radians(245))]); right = np.array([way[1], -way[0]]); front = right * math.cos(.3) - way * math.sin(.3); put("wildcat", c, s, g + .02, None, tuple(C), tuple(C + front), n=30, reach=2.5, under=lambda fine: paved_(shapely.Point(*C).buffer(3.4, quad_segs=16), z, .135, PLAZA, .24 if fine else .42))      # the bricks under the cat belong to it, so that they lie in its shade
    disc_ = shapely.Point(*C).buffer(9.4, quad_segs=16); m = paved_(disc_, z, .12, PLAZA); outer = shapely.Point(*C).buffer(15.5, quad_segs=16).difference(disc_); o2 = paved_(outer, z, .10, CONCRETE); m.i += [i + len(m.v) for i in o2.i]; m.v += o2.v
    for i in range(14): a = TAU * i / 14; p = C + np.array([math.cos(a), math.sin(a)]) * 5.9; h = z(*p) + .12; m.lathe([(.36, h), (.36, h + .012), (.17, h + .014)], 18, SANDSTONE, *p); m.lathe([(.17, h + .015), (.15, h + .03), (0, h + .034)], 14, STEEL, *p)
    world("cat-plaza", m, n=14, reach=4, longest=5); clear.append(outer.union(disc_).buffer(.3)); rr = random.Random(4); bl = Mesh()
    for i, (r_, a, size) in enumerate(((2.5, -.9, (.95, .55, .42)), (2.2, .1, (.75, .6, .40)), (3.6, 1.0, (.6, .45, .38)), (4.6, 2.3, (1.2, .7, .5)), (4.9, 2.9, (.9, .6, .42)), (6.6, 1.55, (.7, .5, .45)), (7.2, .55, (1.3, .8, .85)), (6.4, .25, (.7, .5, .6)), (7.6, 3.6, (1.1, .8, .6)), (7.4, 4.6, (1.0, .7, .7)), (7.3, 5.5, (.9, .8, .5)))):
        b = boulder(20 + i, size, SANDSTONE, 700); t_ = rr.uniform(0, TAU); p = C + right * r_ * math.cos(a) + way * r_ * math.sin(a); c_, s_ = math.cos(t_), math.sin(t_); h = z(*p) + size[2] * .55; n0 = len(bl.v); bl.v += [(x * c_ - y * s_ + p[0], x * s_ + y * c_ + p[1], zz + h, nx * c_ - ny * s_, nx * s_ + ny * c_, *q) for x, y, zz, nx, ny, *q in b.v]; bl.i += [j + n0 for j in b.i]
    left = np.array([-front[1], front[0]])
    for i, (a_, b_, size) in enumerate(((.22, -.42, (.85, .42, .34)), (-.62, -.30, (.50, .40, .24)), (.95, -.10, (.48, .42, .40)), (.35, .50, (.7, .4, .30)))):      # the rocks the trunk lies on
        b = boulder(40 + i, size, SANDSTONE, 700); p = C + front * a_ + left * b_; h = z(*p) + .12 + size[2] * .42; n0 = len(bl.v); bl.v += [(x * front[0] - y * front[1] + p[0], x * front[1] + y * front[0] + p[1], zz + h, nx * front[0] - ny * front[1], nx * front[1] + ny * front[0], *q) for x, y, zz, nx, ny, *q in b.v]; bl.i += [j + n0 for j in b.i]
    world("boulders", bl, n=20, reach=2.5, ground=g)
    m = Mesh()                                                                      # low walls of stone around the plaza
    for L in (((138.4, 661.0), (137.7, 651.2)), ((134.6, 654.1), (135.6, 668.6)), ((144.6, 643.1), (155.0, 642.5)), ((147.5, 639.9), (162.3, 639.1))):
        for A_, B_ in (L, L[::-1]): d = np.subtract(B_, A_) / math.dist(A_, B_); o = np.array([d[1], -d[0]]) * .24; w = Wall(m, tuple(np.array(A_) + o), tuple(np.array(B_) + o), z(*A_) + .1); ashlar(w, 0, w.L, -.3, .56, (SANDSTONE, LIME_B, LIME_A), 5, 0, .012, .03)
        k["rail"](m, L[0], L[1], z(*L[0]) + .64, z(*L[0]) + .78, .62, LIME_B)
    world("plaza-walls", m, n=14, reach=2)
    # the forecourt of Memorial Hall: dark slabs, clipped balls of box and grey pots
    E = lambda x, y: out(HALL_AT, HALL_U, [(x, y)])[0]; g = z(-318, 449); m = Mesh(); court = shapely.Polygon([E(-9.5, -13.2), E(9.5, -13.2), E(9.5, -22.5), E(-9.5, -22.5)]); toward(m, [(*p, z(*p) + .10) for p in court.exterior.coords[:-1]], (0, 0, 1), DARK_METAL)
    for i in range(21):
        for j in range(10): q = [E(-9.45 + i * .9 + x, -13.25 - j * .92 - y) for x, y in ((.008, .008), (.89, .008), (.89, .91), (.008, .91))]; toward(m, [(*p, z(*p) + .125) for p in q], (0, 0, 1), SLAB if (i * 5 + j * 3) % 7 else HONED)
    g = shapely.Polygon([E(-11, -25.2), E(11, -25.2), E(11, -52), E(-11, -52)]); G = paved_(g, z, .10, TURF); world('hall-lawn', G, n=6, reach=2); clear.append(g)      # the lawn he stood on
    path = shapely.Polygon([E(-1.6, -22.4), E(1.6, -22.4), E(1.6, -27), E(-1.6, -27)]); world("forecourt", m, n=12, reach=5); clear.append(court.buffer(.4))
    ball = lambda n_: (lambda m_: (m_.dome(.48, .30, .62, n_, HEDGE, 0, 0, 6), m_.lathe([(.30, 0), (.46, .16), (.48, .30)], n_, HEDGE), m_)[-1])(Mesh()); P_ = [E(x, y) for x in (-8.7, -7.2, 7.2, 8.7) for y in (-23.4,)] + [E(x, -24.1) for x in (-5.6, -4.2, 4.2, 5.6)]; many("box-balls", [(*p, 0, 1 + .2 * math.sin(i * 7), .02) for i, p in enumerate(P_)], ball(18), ball(8), n=10, reach=2)
    pot = Mesh(); pot.lathe([(.34, 0), (.40, .05), (.52, .78), (.56, .80), (.56, .88), (.46, .88), (.44, .76)], 20, CONCRETE); yewy = [(.40, .8), (.46, 1.2), (.36, 1.8), (.18, 2.3), (0, 2.6)]; pot.lathe(yewy, 14, HEDGE); many("pots", [(*E(x, -14.2), 0, 1, .12) for x in (-8.4, 8.4)], pot, n=12, reach=2)
    # the walk of bricks toward Maxwell Place, its curbs and beds
    line = [(4.2, 409.), (6.2, 401.), (8.3, 394.6)]; W_ = ribbon(line, 2.7); m = paved_(W_, z, .13, RED_WALK)
    for s_ in (-1, 1):
        q = shapely.LineString(line).offset_curve(s_ * 1.5); C_ = list(q.coords)
        for a, b in zip(C_, C_[1:]): n_ = max(1, round(math.dist(a, b) / 1.1)); [k["rail"](m, tuple(np.array(a) + np.subtract(b, a) * (i + .01) / n_), tuple(np.array(a) + np.subtract(b, a) * (i + .99) / n_), z(*a) - .1, z(*(np.array(a) + np.subtract(b, a) * i / n_)) + .30, .20, LIME_B) for i in range(n_)]
    world("brick-walk", m, n=16, reach=3); clear.append(ribbon(line, 3.3)); H_ = [[], []]; r = random.Random(8)
    for s_ in (-1, 1):
        for row in range(3):
            q = shapely.LineString(line).offset_curve(s_ * (2.05 + row * .62)); n_ = int(q.length / .62)
            for i in range(n_): p = q.interpolate((i + r.random() * .5) * .62); H_[i % 2].append((p.x + r.uniform(-.1, .1), p.y, r.uniform(0, 360), r.uniform(.8, 1.35), .02))
    for i in (0, 1): many(f"hosta-{i}", H_[i], hosta(i), hosta(i, False), n=16, reach=1.2)
    # the drive at Maxwell Place and its loop, on a smooth line through the points of the map, with a low curb
    from data import CFG
    def smooth(q):
        for _ in range(4): q = [q[0], *[tuple(np.array(a) * (1 - s) + np.array(b) * s) for a, b in zip(q, q[1:]) for s in (.25, .75)], q[-1]]
        return shapely.LineString(q)
    drive = shapely.union_all([smooth(list(a["g"].coords)).buffer(2.75, cap_style=2, quad_segs=12) for a in load("segment") if a.get("id") in CFG["without"]]).buffer(3, quad_segs=12).buffer(-3, quad_segs=12).buffer(-1.5, quad_segs=12).buffer(1.5, quad_segs=12).simplify(.012); m = paved_(drive, z, .13, ASPHALT, 2.); edge = drive.buffer(.17, quad_segs=6).difference(drive); c = paved_(edge, z, .22, CONCRETE, 2.); m.i += [i + len(m.v) for i in c.i]; m.v += c.v
    for g_, s_ in ((drive, 1), (drive.buffer(.17, quad_segs=6), -1)):
        for r_ in [*[g_.exterior], *g_.interiors]:
            L_ = r_.segmentize(1.); q = list(L_.coords); q = q if L_.is_ccw == (r_ is g_.exterior or r_.equals(g_.exterior)) else q[::-1]
            for a, b in zip(q, q[1:]): f = [(*a, z(*a) - .1), (*b, z(*b) - .1), (*b, z(*b) + .22), (*a, z(*a) + .22)]; m.face(f[::-1] if s_ > 0 else f, CONCRETE)
    world("drive", m, n=10, reach=1.5); clear.extend(p for s_ in (shapely.box(-99, 300, 26, 450), shapely.box(26, 300, 150, 450)) for p in getattr(drive.buffer(.3).intersection(s_), "geoms", [drive.buffer(.3).intersection(s_)]))
    # trees where his photos have them
    T = []; tree = lambda p, h, w: T.append([round(float(p[0]), 2), round(float(p[1]), 2), h, w, round(z(*p), 2)]); L_ = lambda x, y: out(LIB_AT, LIB_U, [(x, y)])[0]
    for x, y, h, w in ((-24, -11, 8.5, 6.5), (-33, -7, 10, 8), (-41, 3, 12, 10), (24, -10, 7.5, 6), (30, -16, 8, 6.5), (37, -6, 10, 8), (45, 6, 12, 10), (-29, -20, 7.5, 6)): tree(L_(x, y), h, w)
    for x, y, h, w in ((-17, -5, 13, 11), (17.5, -4, 12, 10), (-21, 8, 14, 12), (21, 11, 14, 12), (-20, -22, 12, 11), (21, -25, 11, 10), (-24, 24, 15, 13), (24, 27, 15, 13)): tree(E(x, y), h, w)
    v0 = C - way * 6.4
    for d_, r_, h, w in ((27, -9, 14, 13), (34, -3, 16, 14), (25, -18, 13, 12), (40, -13, 15, 13), (24, 7.5, 7.5, 6), (30, 12, 8.5, 7), (27, 19, 8, 7), (41, 4, 13, 11)): tree(v0 + way * d_ + right * r_, h, w)
    s0 = np.array((-19.5, 121.5)); v = np.array([math.sin(math.radians(132)), math.cos(math.radians(132))]); e = np.array([v[1], -v[0]])
    for d_, r_, h, w in ((12, -7.5, 14, 13), (16, 10.5, 13, 12), (34, -19, 11, 10), (38, 21, 11, 10), (50, -27, 11, 10)): tree(s0 + v * d_ + e * r_, h, w)
    s1 = np.array((-131.5, 155.4)); a = math.radians(48); v = np.array([math.sin(a), math.cos(a)]); e = np.array([v[1], -v[0]])
    for i in range(7):
        for g_ in (-1, 1): tree(s1 + v * (9 + i * 9.5) + e * g_ * (5.6 if g_ > 0 else 6.6), 11 + 2 * math.sin(i * 5 + g_), 10)
    clear.append(shapely.Polygon([(4.4, 402), (8.6, 402), (16.5, 372), (14, 360), (0, 360), (-2.5, 372)]))
    # the granite seat under the trees, before the library
    v = np.array([math.sin(math.radians(132)), math.cos(math.radians(132))]); p = s0 + v * 5.2; e = np.array([v[1], -v[0]]); m = Mesh(); k["rail"](m, tuple(p - e * 4), tuple(p + e * 4), z(*p) - .3, z(*p) + .40, .46, HONED_); k["rail"](m, tuple(p - e * 4.05), tuple(p + e * 4.05), z(*p) + .40, z(*p) + .53, .56, CONCRETE); world("granite-seat", m, n=16, reach=2)
    return dict(grove=T, clear=[[[round(x, 1), round(y, 1)] for x, y in c.simplify(.2).exterior.coords[:-1]] for c in clear], off=shapely.union_all(clear).buffer(1))


def parked(kit, reach=420, most=620):
    """Cars in the mapped parking lots around the stops and on the top deck of the parking structure, as x, y, heading and height above the sea."""
    z, load, name = kit["z"], kit["load"], kit["name"]; r = random.Random(12); S = kit["SPOTS"]; out = []
    def rows(g, full, h=None):
        q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; e = q[1] - q[0], q[3] - q[0]; u, v = e if np.hypot(*e[0]) > np.hypot(*e[1]) else e[::-1]; L, W = np.hypot(*u), np.hypot(*v); u, v = u / L, v / W; inner = g.buffer(-2.4); shapely.prepare(inner)
        for row in np.arange(3, W - 2, 17.):
            for side, off in ((0, 0.), (180, 5.4)):
                for s in np.arange(2, L - 1, 2.75):
                    p = q[0] + u * s + v * (row + off)
                    if r.random() < full and inner.contains(shapely.Point(p)) and min(math.dist(p, s_) for s_ in S) > 14: out.append((round(float(p[0]), 1), round(float(p[1]), 1), (math.degrees(math.atan2(*v)) + side + r.uniform(-2, 2) + (180 if r.random() < .3 else 0)) % 360, round((z(*p) + .06) if h is None else h, 2)))
    for a in load("infrastructure"):
        if a.get("class") != "parking": continue
        for g in getattr(a["g"], "geoms", [a["g"]]):
            if g.geom_type == "Polygon" and g.area > 200 and min(math.dist(g.centroid.coords[0], s_) for s_ in S) < reach: rows(g, r.uniform(.3, .75))
    r.shuffle(out); del out[most:]; deck = max((g for a in load("building") if name(a) == "Parking Structure #2" for g in getattr(a["g"], "geoms", [a["g"]])), key=lambda g: g.area); R = deck.simplify(.6).exterior.coords[:-1]; rows(deck, .42, float(np.median([z(*p) for p in R])) + 12.05); return out


def paved_(shape, z, lift, mat, cell=3.):
    from places.engineering import paved
    return paved(Mesh(), shape, z, lift, mat, cell)


HONED_, SLAB = 57, 58
CAMPUS_PAINTS |= {HONED_: [.30, .29, .285, .15, 3], SLAB: [.085, .083, .085, .2, 3]}


if __name__ == "__main__":
    from preview import look
    which = sys.argv[1]; out = sys.argv[2]
    if which == "hall": look(hall_whole(), out + "/hall-a.png", (8, -46, 1.7), (0, 0, 13), 48, (700, 1000), sun=(-.75, -.45, .55)); look(hall_whole(), out + "/hall-b.png", (-3, -24, 1.7), (0, 0, 6.5), 50, (900, 900), sun=(-.75, -.45, .55)); t = clock_tower(); look(t, out + "/hall-c.png", (-22, -26, 20), (0, 0, 32), 38, (700, 1000), sun=(-.75, -.45, .55), ground=False)
    if which == "library": look(library(), out + "/lib-a.png", (6, -95, -2), (0, 0, 22), 50, (1100, 800), sun=(-.5, -.75, .6), ground=False); look(library(), out + "/lib-b.png", (-8, -30, 2), (0, 0, 16), 60, (1100, 800), sun=(-.5, -.75, .6), ground=False)
    if which == "cat": c = wildcat(); print(len(c.i) // 3); look(c, out + "/cat-a.png", (.6, -6.5, 1.7), (.1, 0, 1.35), 32, (1100, 800), sun=(-.4, -.6, .7)); look(c, out + "/cat-b.png", (1.6, -2.2, 2.3), (1.12, -.1, 2.25), 28, (800, 800), sun=(-.4, -.6, .7), ground=False)
    if which == "misc":
        look(stone_wall(), out + "/m-a.png", (-1.5, -6.5, 1.7), (-.3, 0, 2.6), 60, (900, 700), sun=(-.4, -.6, .7)); look(maxwell_place(), out + "/m-b.png", (14, -26, 2.5), (0, 0, 5), 45, (900, 700), sun=(-.4, -.6, .7)); look(garden_porch(10, 4.6), out + "/m-c.png", (8, -9, 1.7), (0, 0, 2), 45, (900, 700), sun=(-.4, -.6, .7)); look([boulder(1, (1.1, .7, .6), WEATHERED)], out + "/m-d.png", (2, -4, 1.4), (0, 0, .1), 35, (900, 700), sun=(-.4, -.6, .7), ground=False)
