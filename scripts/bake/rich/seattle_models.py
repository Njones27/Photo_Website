"""The models of the rich Seattle places. Shapes follow public dimensions, Nathan's own photos and OpenStreetMap.
Every function draws in metres from the middle of the base, x east and y north, and `fine=False` gives what a phone loads."""
from meshes import *
from landmarks import tube
import random

TAU = 2 * math.pi


def bar(m, a, b, w, mat, w1=None): tube(m, a, b, w, w if w1 is None else w1, mat)


def flatbar(m, a, b, wide, tall, mat, side):
    """A beam of `wide` along `side` and `tall` across it."""
    a, b, u = np.array(a, float), np.array(b, float), np.array(side, float); d = (b - a) / np.linalg.norm(b - a); u = u - d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u)
    p = [(a + u * x * wide / 2 + v * y * tall / 2, b + u * x * wide / 2 + v * y * tall / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4): j = (k + 1) % 4; m.face([p[k][0], p[j][0], p[j][1], p[k][1]], mat)
    m.face([q[0] for q in p[::-1]], mat); m.face([q[1] for q in p], mat)


def both(m, f, mat): m.face(f, mat); m.face(f[::-1], mat)


def ring(m, r0, r1, z0, z1, n, mat, a0=0., a1=TAU):
    """A flat hoop: outer and inner wall, top and bottom."""
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n; q = lambda t, r, z: (r * math.cos(t), r * math.sin(t), z)
        m.face([q(a, r1, z0), q(b, r1, z0), q(b, r1, z1), q(a, r1, z1)], mat); m.face([q(b, r0, z0), q(a, r0, z0), q(a, r0, z1), q(b, r0, z1)], mat)
        m.face([q(a, r0, z1), q(a, r1, z1), q(b, r1, z1), q(b, r0, z1)], mat); m.face([q(b, r0, z0), q(b, r1, z0), q(a, r1, z0), q(a, r0, z0)], mat)


LEG = [(0, 18.2), (9, 16.2), (20, 13.9), (32, 11.7), (46, 9.6), (62, 7.75), (78, 6.4), (94, 5.55), (108, 5.2), (118, 5.3), (128, 5.85), (138, 6.9), (147, 8.2)]
SPLIT = [(0, 2.55), (20, 2.3), (46, 1.95), (78, 1.6), (100, 1.5), (118, 1.62), (128, 2.05), (138, 2.75), (147, 3.55)]
def needle(fine=True):
    """Space Needle, 184 m: three legs of two flanges and a web that open like a wishbone, the dark lattice core with its lifts, both platforms, the ribbed saucer and its open halo."""
    m = Mesh(); R = lambda z: float(np.interp(z, *zip(*LEG))); G = lambda z: float(np.interp(z, *zip(*SPLIT))); Z = [z for z, _ in LEG] if fine else [0, 20, 46, 78, 108, 128, 147]; notch = 116.
    if fine: Z = sorted(set(Z + [14.5, 26, 39, 54, 70, 86, 101, 113, 123, 133, 143]))
    for k in range(3):
        t = TAU * k / 3 + math.pi / 2; c, s = math.cos(t), math.sin(t); q = lambda r, u, z: (r * c - u * s, r * s + u * c, z); w = lambda z: float(np.interp(z, (0, 60, 118, 147), (1.15, 1.0, .82, .72))); deep = lambda z: float(np.interp(z, (0, 60, 118, 147), (3.0, 2.4, 1.75, 1.25)))
        for a, b in zip(Z, Z[1:]):
            for u in (-1, 1):                                   # a flange: a slab standing on edge, seen from outside as one of two rails
                P = [[q(R(z) + dr, u * G(z) + du, z) for dr, du in ((deep(z) / 2, -w(z) / 2), (deep(z) / 2, w(z) / 2), (-deep(z) / 2, w(z) / 2), (-deep(z) / 2, -w(z) / 2))] for z in (a, b)]
                for i in range(4): j = (i + 1) % 4; m.face([P[0][i], P[0][j], P[1][j], P[1][i]], WHITE)
            if a < notch:                                       # the web between them, set back
                e = min(b, notch)
                for off, flip in ((.42, False), (-.42, True)):
                    f = [q(R(a) + off, -G(a) + w(a) / 2, a), q(R(a) + off, G(a) - w(a) / 2, a), q(R(e) + off, G(e) - w(e) / 2, e), q(R(e) + off, -G(e) + w(e) / 2, e)]; m.face(f[::-1] if flip else f, WHITE)
        n = 10 if fine else 4                                   # the round end of the web where the two part
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n; g = G(notch) - w(notch) / 2; e = lambda a: (g * math.cos(a), notch + 4.6 - 4.6 * math.sin(a))
            (u0, z0), (u1, z1) = e(a0), e(a1); both(m, [q(R(notch) + .3, u0, notch - .05), q(R(notch) + .3, u0, z0), q(R(notch) + .3, u1, z1), q(R(notch) + .3, u1, notch - .05)], WHITE)
        if fine:                                                # plates bolted on the web
            for z in np.arange(6, 112, 7.5):
                for u in (-.5, .5): r = R(z) + .5; f = [q(r, u * G(z) - .35, z), q(r, u * G(z) + .35, z), q(R(z + 1.2) + .5, u * G(z) + .35, z + 1.2), q(R(z + 1.2) + .5, u * G(z) - .35, z + 1.2)]; m.face(f, PALE)
    # ---- the core: six dark posts with cross bracing, three lift rails and the stairs around
    H = 3.05; post = [(H * math.cos(TAU * k / 6 + TAU / 12), H * math.sin(TAU * k / 6 + TAU / 12)) for k in range(6)]; step = 4.1 if fine else 14.
    for x, y in post: bar(m, (x, y, 0), (x, y, 150), .62, DARK_METAL)
    for z in np.arange(1, 147, step):
        for k in range(6):
            a, b = post[k], post[(k + 1) % 6]; bar(m, (*a, z), (*b, z), .26, DARK_METAL)
            bar(m, (*a, z), (*b, z + step), .2, BRONZE if k % 2 else DARK_METAL)
            if fine: bar(m, (*b, z), (*a, z + step), .2, BRONZE if k % 2 else DARK_METAL)
    m.prism(circle(6, 1.55), 0, 150, DARK)
    for k in range(3):
        t = TAU * k / 3 - math.pi / 2; c, s = math.cos(t), math.sin(t)
        for u in (-1.25, 1.25): bar(m, (4.0 * c - u * s, 4.0 * s + u * c, 0), (4.0 * c - u * s, 4.0 * s + u * c, 149), .24, DARK_METAL)
        if fine:
            for z in np.arange(2, 148, 2.05): bar(m, (4.0 * c + 1.5 * s, 4.0 * s - 1.5 * c, z), (4.0 * c - 1.5 * s, 4.0 * s + 1.5 * c, z), .13, DARK_METAL)
        z = (66., 112., 21.)[k]; m.lathe([(0, z), (1.1, z + .3), (1.5, z + .9), (1.5, z + 3.2), (1.0, z + 3.8), (0, z + 4)], 14 if fine else 7, GOLD, 4.9 * c, 4.9 * s)
    # ---- entrance hall: a spiral of glass
    m.lathe([(17.5, 0), (17.5, 5.6)], 48 if fine else 20, CURTAIN); m.lathe([(18.4, 5.6), (18.4, 6.3), (0, 6.5)], 48 if fine else 20, WHITE); m.lathe([(17.5, 5.6), (18.4, 5.6)], 48 if fine else 20, WHITE)
    # ---- the platform 30 m up: three arms between the legs, each a trough of ribs with a band of windows over it
    for k in range(3):
        t = TAU * k / 3 - math.pi / 2; c, s = math.cos(t), math.sin(t); q = lambda r, u, z: (r * c - u * s, r * s + u * c, z); W = 11.2
        prof = [(6.2, 27.2), (11.2, 28.9), (13.9, 32.1), (14.1, 32.7)]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            a, b = W * (.62 + .38 * (r0 - 6.2) / 7.9), W * (.62 + .38 * (r1 - 6.2) / 7.9); m.face([q(r1, -b, z1), q(r0, -a, z0), q(r0, a, z0), q(r1, b, z1)][::-1], WHITE)
        for u in (-1, 1): f = [q(6.2, u * W * .62, 27.2), q(11.2, u * W * .86, 28.9), q(13.9, u * W * .99, 32.1), q(14.1, u * W, 36.2), q(6.2, u * W * .62, 36.2)]; m.face(f if u < 0 else f[::-1], WHITE)
        m.face([q(13.75, -W, 32.7), q(13.75, W, 32.7), q(13.75, W, 35.2), q(13.75, -W, 35.2)], GLASS); m.face([q(14.1, -W, 32.7), q(14.1, W, 32.7), q(13.75, W, 32.7), q(13.75, -W, 32.7)], WHITE)
        n = 13 if fine else 5
        for i in range(n + 1): u = -W + 2 * W * i / n; flatbar(m, q(13.85, u, 32.7), q(13.85, u, 35.2), .14, .22, DARK_METAL, (-s, c, 0))
        if fine:
            for i in range(10):
                f_ = -1 + 2 * (i + .5) / 10
                for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]): a, b = W * (.62 + .38 * (r0 - 6.2) / 7.9), W * (.62 + .38 * (r1 - 6.2) / 7.9); flatbar(m, q(r0, f_ * a, z0 - .16), q(r1, f_ * b, z1 - .16), .22, .5, WHITE, (-s, c, 0))
        flatbar(m, q(13.4, -W - .3, 35.9), q(13.4, W + .3, 35.9), 3.0, .9, WHITE, (c, s, 0)); m.face([q(3, -W * .55, 36.4), q(14.6, -W, 36.4), q(14.6, W, 36.4), q(3, W * .55, 36.4)], ASPHALT)
        for z, r_ in ((23.6, 11.6), (62, 6.6)):                 # frames that tie the legs together, with struts back to the core
            L = 10.2 if z < 30 else 6.5; flatbar(m, q(r_, -L, z), q(r_, L, z), .8, 1.7 if z < 30 else 1.2, WHITE, (c, s, 0))
            for u in (-1, 1): bar(m, q(r_, u * L * .8, z - .3), q(2.8, u * 1.2, z - (3.6 if z < 30 else 5.2)), .5, WHITE); bar(m, q(r_, u * L * .8, z + .2), q(2.8, u * 1.2, z + .2), .45, WHITE)
            if fine: m.face([q(r_, -L, z + .7), q(r_, L, z + .7), q(2.5, 1.5, z + .7), q(2.5, -1.5, z + .7)], WHITE); m.face([q(r_, -L, z + .5), q(2.5, -1.5, z + .5), q(2.5, 1.5, z + .5), q(r_, L, z + .5)], WHITE)
    # ---- the saucer
    n = 96 if fine else 32
    m.lathe([(7.4, 145.6), (8.9, 145.9), (9.15, 146.7), (8.9, 147.5), (7.4, 147.8), (7.4, 145.6)], n // 2, WHITE); m.lathe([(0, 149.4), (7.4, 149.2)], n // 2, DARK)
    m.lathe([(8.6, 147.2), (12.4, 149.3), (15.1, 151.6)], n, DARK_METAL); ribs = 48 if fine else 24                        # the dark soffit with its sunburst of white fins
    for k in range(ribs):
        t = TAU * (k + .5) / ribs; c, s = math.cos(t), math.sin(t); side = np.array([-s, c, 0]) * .13; low = [(8.8, 146.4), (12.6, 148.4), (16.9, 151.9)]; up = [(8.8, 147.5), (12.4, 149.6), (15.2, 151.9)]
        for (r0, z0), (r1, z1), (r2, z2), (r3, z3) in zip(low, low[1:], up, up[1:]):
            A = [np.array([r * c, r * s, z]) for r, z in ((r0, z0), (r1, z1), (r3, z3), (r2, z2))]; m.face([p - side for p in A], WHITE); m.face([p + side for p in A[::-1]], WHITE); m.face([A[1] - side, A[0] - side, A[0] + side, A[1] + side], WHITE)
    m.lathe([(15.1, 151.6), (15.9, 154.7)], n, GLASS); m.lathe([(15.9, 154.7), (16.6, 154.9), (16.6, 155.6), (16.0, 155.8)], n, DARK_METAL)
    if fine:
        for k in range(48): t = TAU * k / 48; c, s = math.cos(t), math.sin(t); bar(m, (15.2 * c, 15.2 * s, 151.6), (16.0 * c, 16.0 * s, 154.7), .12, DARK_METAL)
    ring(m, 20.35, 21.05, 155.0, 156.0, n, DARK_METAL); spokes = 96 if fine else 24                                           # the halo, an open grille
    for k in range(spokes): t = TAU * k / spokes; c, s = math.cos(t), math.sin(t); flatbar(m, (16.4 * c, 16.4 * s, 155.35), (20.5 * c, 20.5 * s, 155.5), .10 if k % 2 else .2, .34 if k % 2 else .6, DARK_METAL, (-s, c, 0))
    for r in (17.1, 17.9, 18.7, 19.5) if fine else (18.4,): ring(m, r, r + .09, 155.35, 155.55, n // 2 * 2, DARK_METAL)
    m.lathe([(16.4, 155.8), (16.4, 157.4), (17.3, 157.6), (17.3, 158.1), (13.4, 158.15)], n, WHITE); m.lathe([(13.4, 158.15), (13.4, 161.5)], n // 2, CURTAIN)
    ring(m, 18.12, 18.24, 161.2, 161.32, n // 2, BRIGHT)                                                                     # the top edge of the panes around the open deck; the glass itself is left out, because it would hide the deck
    m.lathe([(13.4, 161.5), (14.9, 161.7), (15.0, 162.3), (13.2, 163.0), (9.4, 164.6), (7.2, 165.2), (7.2, 167.0), (6.3, 167.4), (4.6, 168.2), (4.2, 169.8), (2.2, 170.6), (2.2, 171.6), (0, 171.7)], n // 2, WHITE)
    if fine:
        for k in range(24):                                     # clamps of the glass and lamps on the roof
            t = TAU * k / 24; c, s = math.cos(t), math.sin(t); bar(m, (17.0 * c, 17.0 * s, 158), (18.25 * c, 18.25 * s, 161.6), .07, BRIGHT); bar(m, (14.2 * c, 14.2 * s, 162.2), (15.6 * c, 15.6 * s, 163.9), .06, DARK_METAL)
    for k in range(4):                                          # the mast, a slim lattice
        a, b = TAU * k / 4, TAU * (k + 1) / 4; p = lambda t, z: (float(np.interp(z, (171, 180), (.62, .16))) * math.cos(t), float(np.interp(z, (171, 180), (.62, .16))) * math.sin(t), z); bar(m, p(a, 171), p(a, 180), .11, DARK_METAL)
        for z in range(171, 180) if fine else (): bar(m, p(a, z), p(b, z + 1), .06, DARK_METAL)
    bar(m, (0, 0, 180), (0, 0, 184), .14, DARK_METAL, .04); m.lathe([(0, 179.7), (.28, 179.9), (.28, 180.4), (0, 180.6)], 8, LAMP); return m


def spheres(fine=True):
    """The Spheres: three joined glass domes on Seventh Avenue, 29 m at the highest, their panes held by white steel. The row runs along x."""
    m = Mesh(); D = [(-20.5, 0, 14.3, 11.2, 25.4), (0., 1.0, 17.6, 12.0, 28.9), (21.5, 0, 14.6, 10.5, 24.2)]     # x, y, radius, height of the middle, top
    n = 16 if fine else 10; rings_ = 9 if fine else 6
    for q, (cx, cy, R, zc, top) in enumerate(D):
        lo = -(zc - .2) / (R * .9); pts = []                     # down to the terrace they stand on
        for j in range(rings_ + 1):
            e = math.asin(lo) + (math.pi / 2 - math.asin(lo)) * j / rings_; k_ = n if j < rings_ else 1; pts.append([(cx + R * math.cos(e) * math.cos(TAU * (i + .5 * (j % 2)) / n), cy + R * math.cos(e) * math.sin(TAU * (i + .5 * (j % 2)) / n), zc + (top - zc) * math.sin(e) if e > 0 else zc + R * .9 * math.sin(e)) for i in range(k_)])
        inside = lambda p: any(((p[0] - x) / r) ** 2 + ((p[1] - y) / r) ** 2 + ((p[2] - z) / (t - z)) ** 2 < .93 for i, (x, y, r, z, t) in enumerate(D) if i != q)
        def pane(a, b, c):
            if inside(np.mean([a, b, c], 0)) or min(a[2], b[2], c[2]) < -.5: return
            m.face([a, b, c], GLASS)
            for u, v in ((a, b), (b, c), (c, a)):
                key = tuple(sorted((tuple(np.round(u, 2)), tuple(np.round(v, 2)))))
                if key in seen: continue
                seen.add(key); o = (np.mean([u, v], 0) - (cx, cy, zc)); o = o / np.linalg.norm(o) * .09; bar(m, np.array(u) + o, np.array(v) + o, .24, WHITE)
            if fine:                                            # each bay divided again by thinner bars from its middle
                g = np.mean([a, b, c], 0); o = g - (cx, cy, zc); o = o / np.linalg.norm(o) * .05
                for p in (a, b, c): bar(m, g + o, np.array(p) + o, .08, WHITE)
        seen = set()
        for j in range(rings_):
            A, B = pts[j], pts[j + 1]
            for i in range(n):
                if len(B) == 1: pane(A[i], A[(i + 1) % n], B[0]); continue
                if j % 2 == 0: pane(A[i], A[(i + 1) % n], B[i]); pane(A[(i + 1) % n], B[(i + 1) % n], B[i])
                else: pane(A[i], B[(i + 1) % n], B[i]); pane(A[i], A[(i + 1) % n], B[(i + 1) % n])
        for z in (4.5, 9., 13.5, 18.):                          # floors and planting inside
            r = R * .62 * math.sqrt(max(0, 1 - ((z - zc) / (top - zc)) ** 2)) if z > zc else R * .6
            if r > 2: m.lathe([(0, z), (r, z), (r, z + .4), (0, z + .45)], 16 if fine else 8, CONCRETE, cx, cy); m.dome(r * .8, z + .45, 2.6, 10 if fine else 6, HEDGE, cx, cy, 3)
        m.lathe([(3.4, 0), (3.0, top - 4)], 12, HEDGE, cx, cy)
    for cx, cy, R, *_ in D: m.lathe([(R * .98, -4), (R * .98, .12), (R * .90, .12), (R * .90, .35), (0, .35)], 28 if fine else 14, PALE, cx, cy)      # a round terrace under each dome, inside the lot
    return m



# ---------- boats, bow to the north, waterline at 0 ----------
def hull(m, L, B, high, mat, bow=1.6, full=.30, deep=.8, deck=WARM, n=14, round_=.55, stripe=None, planks=0):
    """A hull L long and B wide whose side stands `high` over the water amidships and `bow` more at the stem. Returns half the width and the height of the deck at y."""
    half = lambda t: B / 2 * (1 - max(0, (t - (1 - full * 1.5)) / (full * 1.5)) ** 1.9) * (round_ + (1 - round_) * min(1, t / .16) ** .6); top = lambda t: high + bow * max(0, t - .45) ** 2 / .30 + .25 * max(0, .2 - t) / .2
    T = [k / n for k in range(n + 1)]; Y = lambda t: -L / 2 + L * t; rake = lambda t: .045 * L * max(0, t - .8) / .2
    rows = [(1, lambda t: top(t)), (.985, lambda t: top(t) * .55), (.93, lambda t: .0), (.80, lambda t: -deep)]
    for side in (1, -1):
        for r, ((ka, za), (kb, zb)) in enumerate(zip(rows, rows[1:])):
            for a, b in zip(T, T[1:]):
                p = lambda t, k, zf: (side * max(half(t) * k, .02), Y(t) + rake(t) * (zf(t) / max(top(t), .1)), zf(t)); f = [p(a, kb, zb), p(b, kb, zb), p(b, ka, za), p(a, ka, za)]; m.face(f if side > 0 else f[::-1], stripe if stripe is not None and r == 0 else mat)
            for j in range(1, planks if r < 2 else 0):                             # the seam between two planks
                w = j / planks; q = lambda t, dz: tuple(np.array(p(t, ka, za)) * (1 - w) + np.array(p(t, kb, zb)) * w + np.array([side * .014, 0, dz]))
                for a, b in zip(T, T[1:]): f = [q(a, -.012), q(b, -.012), q(b, .012), q(a, .012)]; m.face(f if side > 0 else f[::-1], WEATHERED)
    e = lambda k, zf: (half(0) * k, -L / 2, zf(0)); m.face([(-half(0), -L / 2, top(0)), (-half(0) * .93, -L / 2, 0), (half(0) * .93, -L / 2, 0), (half(0), -L / 2, top(0))], mat)
    for a, b in zip(T, T[1:]): m.face([(-half(a), Y(a) + rake(a), top(a) - .35), (half(a), Y(a) + rake(a), top(a) - .35), (half(b), Y(b) + rake(b), top(b) - .35), (-half(b), Y(b) + rake(b), top(b) - .35)], deck); [m.face(f, mat) for f in ([(-half(a) * .97, Y(a) + rake(a), top(a) - .4), (-half(a) * .97, Y(a) + rake(a), top(a)), (-half(b) * .97, Y(b) + rake(b), top(b)), (-half(b) * .97, Y(b) + rake(b), top(b) - .4)][::-1], [(half(a) * .97, Y(a) + rake(a), top(a) - .4), (half(a) * .97, Y(a) + rake(a), top(a)), (half(b) * .97, Y(b) + rake(b), top(b)), (half(b) * .97, Y(b) + rake(b), top(b) - .4)])]
    return lambda y: half((y + L / 2) / L), lambda y: top((y + L / 2) / L) - .35


def cabin(m, x, y0, y1, z0, z1, mat=WHITE, windows=True, pitch=1.5, roof=WHITE, eave=.25, lit=.45, seed=3, rounded=True, frame=None):
    """A deckhouse 2x wide from y0 to y1, its windows in frames, some of them lit."""
    c = min(.8, x * .5) if rounded else 0; ringP = [(-x, y0), (x, y0), (x, y1 - c), (x - c, y1), (-x + c, y1), (-x, y1 - c)] if c else [(-x, y0), (x, y0), (x, y1), (-x, y1)]; m.prism(ringP, z0, z1, mat); cx, cy = 0, (y0 + y1) / 2
    k = lambda e: [(px + math.copysign(e, px), py + math.copysign(e, py - cy)) for px, py in ringP]; m.prism(k(eave), z1, z1 + .14, roof, bottom=True)
    if not windows: return
    r = random.Random(seed); h = z1 - z0; w0, w1 = z0 + h * .42, z0 + h * .80
    for (ax, ay), (bx, by) in zip(ringP, ringP[1:] + ringP[:1]):
        l = math.dist((ax, ay), (bx, by)); n = int(l / pitch); d = ((bx - ax) / l, (by - ay) / l); o = (d[1], -d[0])
        for i in range(n):
            s0, s1 = l * (i + .18) / n, l * (i + .82) / n; f = lambda s, z: (ax + d[0] * s + o[0] * .03, ay + d[1] * s + o[1] * .03, z); m.face([f(s0, w0), f(s1, w0), f(s1, w1), f(s0, w1)], LAMPLIT if r.random() < lit * .35 else GLASS)
            if frame is None: continue
            g = lambda s, z, k=.055: (ax + d[0] * s + o[0] * k, ay + d[1] * s + o[1] * k, z); t = .07
            for u0, u1, v0, v1 in ((s0 - t, s1 + t, w0 - t, w0), (s0 - t, s1 + t, w1, w1 + t), (s0 - t, s0, w0, w1), (s1, s1 + t, w0, w1), (s0, s1, w0 + (w1 - w0) * .62, w0 + (w1 - w0) * .62 + .04)): m.face([g(u0, v0), g(u1, v0), g(u1, v1), g(u0, v1)], frame)


def rails(m, ringP, z, mat=WHITE, h=1., gap=1.6, wide=.05):
    for a, b in zip(ringP, ringP[1:]):
        for t in (h, h * .55): bar(m, (*a, z + t), (*b, z + t), wide, mat)
        n = max(1, int(math.dist(a, b) / gap))
        for i in range(n + 1): x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n; bar(m, (x, y, z), (x, y, z + h), wide, mat)


def steamer(fine=True):
    """Virginia V, the wooden steamer of 1922: 38 m, white, two decks of windows, a wheelhouse on top and a black funnel."""
    m = Mesh(); wide, deck = hull(m, 38, 7.4, 1.5, WHITE, 1.3, .34, stripe=None, n=18 if fine else 8, planks=5 if fine else 0); side = lambda e, y0, y1, n=9: [(wide(y) - e, y) for y in np.linspace(y0, y1, n)]
    fr = WARM if fine else None; cabin(m, 3.0, -16.5, 11.0, 1.2, 3.7, pitch=1.25, eave=.65, frame=fr); cabin(m, 2.75, -14.5, 8.2, 3.85, 6.1, pitch=1.25, eave=.75, seed=5, frame=fr); cabin(m, 1.7, 3.2, 7.4, 6.25, 8.6, pitch=.95, lit=.2, eave=.3, frame=fr)
    m.lathe([(.62, 6.2), (.62, 11.2), (.70, 11.25), (.70, 11.8), (.5, 11.8), (.5, 11)], 16 if fine else 7, DARK, 0, -2.2); m.lathe([(.64, 9.7), (.64, 10.4)], 16 if fine else 7, RED, 0, -2.2)
    bar(m, (0, 7.8, 6), (0, 7.2, 15.5), .16, WARM, .07); bar(m, (0, -13, 6), (0, -13.4, 11.5), .13, WARM, .06); bar(m, (0, 18.6, 3), (0, 21.2, 4.6), .16, WARM, .08)
    if fine:
        for s in (1, -1):
            P = [(s * x, y) for x, y in side(.15, -18.4, 17.0)]; rails(m, P, 1.25, h=.95); rails(m, [(s * 3.35, y) for y in (-15, -8, 0, 8.6)], 3.85, h=.95); rails(m, [(s * 2.9, y) for y in (-14.5, 2.5)], 6.2, h=.9)
            for y in np.arange(-15, 9, 2.6): bar(m, (s * 3.45, y, 1.2), (s * 3.45, y, 3.7), .09, WHITE); bar(m, (s * 3.35, y, 3.85), (s * 3.35, y, 6.1), .09, WHITE)
            for i in range(26):                                 # bunting along the upper rail, as on the Fourth of July
                y = -14 + i * .88; f = [(s * 3.42, y, 4.75), (s * 3.42, y + .8, 4.75), (s * 3.42, y + .4, 4.15)]; both(m, f, (RED, WHITE, BLUE)[i % 3])
        for s in (1, -1):
            for y in np.arange(-13.5, 12, 2.1):                       # portholes with brass rims
                x = wide(y) * .984 + .02; z = .52; n = 10; c = [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)]
                for r_, mat_, dx in ((.24, GOLD, .015), (.17, GLASS, .03)): f = [(s * (x + dx), y + r_ * p * s, z + r_ * q) for p, q in c]; m.face(f, mat_)
            for y in (-12.8, -5.0, 2.9, 9.6):                          # life rings on the rail
                n = 12
                for i in range(n): a0, a1 = TAU * i / n, TAU * (i + 1) / n; bar(m, (s * 3.46, y + .33 * math.cos(a0), 2.0 + .33 * math.sin(a0)), (s * 3.46, y + .33 * math.cos(a1), 2.0 + .33 * math.sin(a1)), .13, RED if i % 3 == 0 else WHITE)
            for y in (-14, -7, 0, 7): m.lathe([(0, .1), (.17, .2), (.17, .95), (0, 1.05)], 8, DARK, s * (wide(y) + .22), y); bar(m, (s * (wide(y) + .22), y, 1.0), (s * wide(y), y, 1.5), .04, WARM)   # fenders
            for y in np.arange(-16, 10.6, .42): bar(m, (s * 3.02, y, 1.25), (s * 3.02, y, 2.12), .018, WEATHERED)     # the seams of its boards
            m.box(s * 3.03 - .02, s * 3.03 + .04, 4.6, 5.5, 1.25, 3.2, WARM); flatbar(m, (s * (wide(-8) + .06), -17.6, 1.02), (s * (wide(8) + .06), 9, 1.12), .13, .10, WARM, (0, 0, 1))
            for y in (-15.5, -11.5): bar(m, (s * 2.4, y, 6.25), (s * 2.4, y, 7.1), .05, WHITE)
            m.lathe([(0, 6.9), (.34, 7.0), (.34, 7.25), (0, 7.35)], 8, WHITE, s * 2.3, -9.2)
        for y0, y1 in ((-12.5, -6.7), (-5.6, -.4)): m.loft([[(e * .75 * w, y0 + (y1 - y0) * v, 6.95 - .45 * w * w + .2 * abs(v - .5)) for e in (-1, 1)] for v, w in ((0, .1), (.2, .9), (.5, 1), (.8, .9), (1, .1))], WHITE) if hasattr(m, "loft") else None
        for k in range(4): m.lathe([(0, 6.35), (.5, 6.5), (.45, 7.0), (0, 7.1)], 8, WHITE, (-1) ** k * 1.9, -5 - 2.4 * (k // 2))
        for a, b in (((0, 21.2, 4.6), (0, 7.2, 15.4)), ((0, 7.2, 15.4), (0, -13.4, 11.4)), ((0, -13.4, 11.4), (0, -18.7, 2.6))):       # lights strung from bow to stern
            n = 14
            for i in range(n): t = (i + .5) / n; p = np.array(a) * (1 - t) + np.array(b) * t; m.lathe([(0, p[2] - .07), (.08, p[2]), (0, p[2] + .07)], 4, LAMP, p[0], p[1])
            bar(m, a, b, .025, DARK)
    return m


def lightship(fine=True):
    """Lightship 83 Swiftsure: 39 m of red steel with a white deckhouse, two masts and a black funnel."""
    m = Mesh(); wide, deck = hull(m, 39, 8.7, 2.6, RED, 1.9, .30, n=16 if fine else 8); cabin(m, 2.6, -9, 5, 2.3, 4.7, pitch=2.1, lit=.25, frame=WEATHERED if fine else None); cabin(m, 1.9, 1.5, 5.0, 4.8, 7.1, pitch=1.1, lit=.2, frame=WEATHERED if fine else None)
    m.lathe([(.75, 4.7), (.75, 9.4), (.6, 9.4), (.6, 8.8)], 14 if fine else 7, DARK, 0, -3.6)
    for y, h in ((8.6, 18.6), (-10.6, 15.5)): m.lathe([(.32, 2), (.24, h)], 8 if fine else 4, WARM, 0, y); m.lathe([(0, h - .1), (.75, h), (.75, h + .15)], 10, DARK_METAL, 0, y); m.lathe([(.5, h + .15), (.5, h + 1.3), (0, h + 1.9)], 10, GLASS, 0, y)
    if fine:
        for s in (1, -1):
            rails(m, [(s * (wide(y) - .15), y) for y in np.linspace(-19, 16.5, 9)], 2.6, h=1.)
            for y0, h in ((8.6, 18), (-10.6, 15)):
                for dy in (-2.4, 0, 2.4): bar(m, (s * 3.9, y0 + dy, 2.6), (s * .2, y0, h), .045, DARK_METAL)
    return m


def tug(fine=True, colour=HEDGE):
    """Arthur Foss, the wooden tug of 1889: 34 m, a tall wheelhouse forward and a long low cabin."""
    m = Mesh(); wide, deck = hull(m, 34, 7.4, 1.5, colour, 2.0, .34, stripe=WHITE, n=16 if fine else 8, planks=5 if fine else 0); cabin(m, 2.3, -8, 7.5, 1.2, 3.8, pitch=1.6, lit=.2, frame=WARM if fine else None); cabin(m, 1.9, 2.2, 7.2, 3.9, 6.5, pitch=1.0, lit=.25, frame=WARM if fine else None)
    m.lathe([(.85, 3.8), (.85, 8.4), (.7, 8.4), (.7, 7.8)], 14 if fine else 7, DARK, 0, -1.5); bar(m, (0, 1.2, 4), (0, .6, 14.5), .2, WARM, .08)
    for k in range(9 if fine else 0):
        for s in (1, -1): y = -15 + k * 3.4; m.lathe([(.18, .55), (.45, .55), (.45, .95), (.18, .95)], 8, DARK, s * (wide(y) + .12), y)
    if fine:
        for s in (1, -1): rails(m, [(s * 2.2, y) for y in (-8, 2)], 3.95, h=.9)
    return m


def fireboat(fine=True):
    """Duwamish, the fireboat of 1909: 37 m, low, with towers of water cannon."""
    m = Mesh(); wide, deck = hull(m, 37, 8.6, 1.9, DARK, .8, .24, stripe=RED, n=14 if fine else 8); cabin(m, 2.8, -11, 8, 1.6, 4.3, pitch=2.0, lit=.2, frame=GOLD if fine else None); cabin(m, 2.0, 5.2, 9.2, 4.4, 6.8, pitch=1.0, lit=.2); m.lathe([(.9, 4.3), (.9, 8.6), (.75, 8.6), (.75, 8)], 14 if fine else 7, DARK, 0, .4)
    for y in (3.2, -6.5): m.prism([(-.6, y - .6), (.6, y - .6), (.6, y + .6), (-.6, y + .6)], 4.4, 8.6, RED, scale=.6); bar(m, (0, y, 8.7), (0, y + 1.5, 9.3), .3, GOLD)
    return m


def yacht(fine=True, seed=1):
    """A white cruiser of 15 m at anchor, lit up."""
    m = Mesh(); hull(m, 15, 4.5, 1.35, WHITE, .75, .5, n=8 if fine else 5, stripe=WHITE); cabin(m, 1.75, -5, 3.0, 1.2, 2.75, pitch=1.4, lit=.7, seed=seed); cabin(m, 1.4, -3.6, 1.0, 2.9, 4.3, pitch=1.2, lit=.3, seed=seed + 1); bar(m, (0, -1.5, 4.3), (0, -2, 7.4), .09, WHITE); m.lathe([(0, 7.3), (.16, 7.45), (0, 7.6)], 5, LAMP, 0, -2)
    if fine: rails(m, [(1.5, 3), (1.1, 5.5), (0, 7.6), (-1.1, 5.5), (-1.5, 3)], 1.5, h=.7, wide=.035)
    return m


def sailboat(fine=True):
    m = Mesh(); hull(m, 11, 3.3, 1.0, WHITE, .45, .62, n=8 if fine else 5, stripe=BLUE); cabin(m, .95, -1.6, 2.2, .8, 1.5, pitch=1.2, lit=.5, eave=.05); bar(m, (0, 1, .8), (0, 1, 14.6), .15, BRIGHT, .09); bar(m, (0, .9, 2.0), (0, -3.8, 2.1), .32, BLUE); m.lathe([(0, 14.5), (.14, 14.65), (0, 14.8)], 5, LAMP, 0, 1)
    if fine:
        for q in ((0, 5.6, 1.3), (0, -5.4, 1.1), (1.5, .6, 1), (-1.5, .6, 1)): bar(m, q, (0, 1, 14.4), .03, BRIGHT)
    return m


def barge(fine=True):
    """The fireworks barge: a flat steel deck with racks of mortars and two containers."""
    m = Mesh(); m.box(-9, 9, -30, 30, -1, 2.2, DARK_METAL, WEATHERED); m.box(-7, -4.5, -27, -15, 2.2, 4.8, RED); m.box(-3.5, -1, -27, -15, 2.2, 4.8, BLUE)
    for i in range(6 if fine else 3):
        for j in range(3): x, y = -6 + j * 5, -9 + i * 6; m.box(x, x + 3.6, y, y + 1.6, 2.2, 3.5, WARM, DARK)
    for x, y in ((-8.5, -29), (8.5, -29), (-8.5, 29), (8.5, 29)): bar(m, (x, y, 2.2), (x, y, 5), .1, DARK); m.lathe([(0, 5), (.2, 5.2), (0, 5.4)], 5, LAMP, x, y)
    return m


def pontoon(fine=True):
    """A covered party boat with an open deck at the bow: 11 by 3.6 m, bow to the north, an arched canopy on dark posts."""
    m = Mesh(); W, L = 1.8, 5.5
    for s in (-1, 1): tube(m, (s * 1.25, -L + .1, .05), (s * 1.25, L - .3, .05), .62, .5, BRIGHT)
    m.box(-W, W, -L, L, .42, .62, WEATHERED, WARM)
    for s in (-1, 1): m.box(s * W - .05, s * W + .05, -L, L, .36, .68, DARK_METAL)
    m.box(-W, W, L - .06, L + .06, .30, .70, DARK_METAL); posts = [(s * 1.62, y) for s in (-1, 1) for y in (-5.0, -1.6, 1.8)]
    for x, y in posts: bar(m, (x, y, .6), (x, y, 3.05), .16, DARK_METAL, .13)
    n = 10 if fine else 5; arc = [(1.95 * math.sin(t), 3.0 + .42 * math.cos(t * .92)) for t in np.linspace(-1.35, 1.35, n + 1)]
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]): both(m, [(x0, -5.3, z0), (x1, -5.3, z1), (x1, 2.3, z1), (x0, 2.3, z0)], SLATE)
    for y in (-5.3, 2.3):
        for (x0, z0), (x1, z1) in zip(arc, arc[1:]): bar(m, (x0, y, z0), (x1, y, z1), .13, RED if y > 0 else DARK_METAL)
    for s in (-1, 1): m.box(s * 1.36 - .3, s * 1.36 + .3, -4.6, 1.4, .62, .98, DARK_METAL, WARM); m.box(s * 1.66 - .06, s * 1.66 + .06, -4.6, 1.4, 1.12, 1.5, WARM)
    for s in (-1, 1):
        for y in np.arange(-4.5, 1.4, .95): m.box(s * 1.36 - .27, s * 1.36 + .27, y, y + .88, .98, 1.08, BLUE)
        for y in (-4.5, -1.6, 1.3): bar(m, (s * 1.66, y, .98), (s * 1.66, y, 1.5), .06, DARK_METAL)
    m.box(-.7, .1, .9, 1.7, .62, 1.75, WEATHERED, DARK); m.box(-.45, .45, -L - .35, -L + .1, .3, 1.35, DARK)
    if fine: rails(m, [(-W, 1.9), (-W, L), (W, L), (W, 1.9)], .62, BRIGHT, h=.95, gap=1.1, wide=.045)
    return m


def gasworks(fine=True):
    """The old gas plant in the park across the lake: six rusty generator towers with their pipes, 26 m high, lit from below."""
    m = Mesh(); k = 14 if fine else 7
    for i, (x, y, r, h) in enumerate(((-17, 3, 3.6, 25), (-8.5, 5, 3.6, 26), (0, 4, 3.9, 24), (9, 5, 3.4, 26), (-12, -8, 2.8, 17), (3, -9, 3.0, 19), (16, -4, 2.4, 14))):
        m.lathe([(r, 0), (r, h * .72), (r * .78, h * .78), (r * .78, h * .93), (r * .3, h), (0, h)], k, BRONZE if i % 2 else DARK_BRICK, x, y)
        for t in (.25, .5, .72): m.lathe([(r + .02, h * t), (r + .55, h * t), (r + .55, h * t + .25), (r + .02, h * t + .25)], k, DARK_METAL, x, y)
        bar(m, (x, y, h * .9), (x + 7, y - 1, h * .74), 1.1, BRONZE); m.lathe([(0, .3), (.7, .6), (0, .9)], 5, LAMP, x + r + 1, y - r)
    return m


def lights(points):
    """Lamps far away over a dark slope: [x, y, height, how wide]."""
    m = Mesh()
    for x, y, z, r in points:
        for sx, sy in ((1, 1), (-1, -1)): m.face([(x - r * sx, y, z), (x, y, z - r), (x + r * sx, y, z), (x, y, z + r)], LAMP)
    return m


BOX = [RED, BLUE, DARK_BRICK, WEATHERED, WHITE, WARM, HEDGE, DARK_METAL, RED, BLUE, DARK_BRICK, BRONZE]      # colors of shipping containers


def crane(fine=True, up=False):
    """A container crane over the quay: x is out over the ship. White lattice, 30 m between its legs along x, the boom 44 m up and 60 m out, an A frame 75 m high, floodlights under the boom."""
    m = Mesh(); W = WHITE; k = 1 if fine else 0
    for y in (-9, 9):
        for x in (0, -30): bar(m, (x, y, 0), (x, y, 42), 1.7, W, 1.4)
        bar(m, (0, y, 14), (-30, y, 14), 1.4, W); bar(m, (0, y, 14), (-30, y, 41), 1.0, W); bar(m, (-30, y, 42), (0, y, 42), 1.6, W)
        bar(m, (0, y, 42), (-6, y * .35, 74), 1.3, W, .9); bar(m, (-30, y, 42), (-6, y * .35, 74), .9, W, .7)
        if up: bar(m, (0, y * .5, 43), (36, y * .5, 88), 1.6, W)
        else: bar(m, (0, y * .5, 43), (58, y * .5, 43), 1.7, W); bar(m, (-6, y * .35, 74), (52, y * .5, 44), .55, W); bar(m, (-6, y * .35, 74), (26, y * .5, 44), .55, W)
        bar(m, (0, y * .5, 43), (-52, y * .5, 43), 1.7, W); bar(m, (-6, y * .35, 74), (-48, y * .5, 44), .55, W); m.box(-31.5, 1.5, y - 1.1, y + 1.1, .2, 2.4, DARK_METAL)
    for x, z in ((0, 14), (-30, 14), (0, 42), (-30, 42)): bar(m, (x, -9, z), (x, 9, z), 1.4, W)
    bar(m, (-6, -3.2, 74), (-6, 3.2, 74), 1., W); m.box(-46, -33, -5.5, 5.5, 44, 49.5, WHITE, WEATHERED); m.box(8, 11, -2, 2, 38.5, 41.6, GLASS)
    if fine:
        for x in np.arange(-48, 0 if up else 58, 5.5): bar(m, (x, -4.5, 43.4), (x + 2.7, 4.5, 43.4), .5, W); bar(m, (x + 2.7, 4.5, 43.4), (x + 5.5, -4.5, 43.4), .5, W)
        for y in (-9, 9):
            for z in range(3, 40, 5): bar(m, (0, y, z), (-1.9 if z % 2 else 1.9, y, z + 2.5), .25, W)
    for x in (-44, -34, -24, -14, -4, *(() if up else (8, 20, 32, 44, 55))):
        for y in (-5.4, 5.4): m.box(x - .8, x + .8, y - .5, y + .5, 41.6, 42.1, 41)
    for z in (12.6, 28, 40.4):
        for x in (0, -30): m.box(x - .6, x + .6, -8.2, -7.0, z, z + .7, 41)
    m.box(-6.5, -5.5, -.5, .5, 74.6, 75.6, 43)
    return m


def boxes(m, x0, y0, z0, across, along, high, r, wide=2.5, long=12.4, fill=.9, plain=False):
    """A block of containers, each in its own color, only what can be seen from outside."""
    H = [[max(1, high - (r.random() > fill) - (r.random() > fill) * 2) for _ in range(across)] for _ in range(along)]; G = lambda j, i: H[j][i] if 0 <= j < along and 0 <= i < across else 0; tall = 2.6
    for j in range(along):
        for i in range(across):
            a, b, c, d = x0 + i * wide, x0 + (i + 1) * wide - .1, y0 + j * long, y0 + (j + 1) * long - .3
            for k in range(H[j][i]):
                q = r.choice(BOX); u, v = z0 + k * tall, z0 + (k + 1) * tall - .06
                if G(j, i - 1) <= k: m.face([(a, d, u), (a, c, u), (a, c, v), (a, d, v)], q)
                if G(j, i + 1) <= k: m.face([(b, c, u), (b, d, u), (b, d, v), (b, c, v)], q)
                if G(j - 1, i) <= k: m.face([(a, c, u), (b, c, u), (b, c, v), (a, c, v)], q)
                if G(j + 1, i) <= k: m.face([(b, d, u), (a, d, u), (a, d, v), (b, d, v)], q)
                if k == H[j][i] - 1: m.face([(a, c, v), (b, c, v), (b, d, v), (a, d, v)], q)


def ship(fine=True, L=300, B=43, paint=DARK, seed=4, high=7):
    """A container ship, bow to the north, loaded."""
    r = random.Random(seed); m = Mesh(); hull(m, L, B, 11, paint, 6, .16, deep=2, deck=WEATHERED, n=18 if fine else 9, round_=.86); w = 2.5; bays = int((L * .80) / 13.6); n = int(B / w); y = -L * .43
    for j in range(bays):
        if j == int(bays * .28):      # the bridge
            m.box(-B / 2 + 1, B / 2 - 1, y + 1.5, y + 11, 10.5, 41, WHITE); m.box(-B / 2 - 1, B / 2 + 1, y + 5, y + 10, 38, 41.4, WHITE, WEATHERED); m.box(-B / 2 + 1, B / 2 - 1, y + 10.98, y + 11.08, 38.6, 40.4, GLASS); m.box(-6, 6, y - 7, y + 1, 10.5, 45, RED)
            for x in np.arange(-B / 2 + 2, B / 2 - 2, 3.4): m.box(x, x + .9, y + 1.36, y + 1.5, 36.4, 37.2, 48)
            y += 13.6; continue
        k = n - 2 * max(0, j - bays + 4) ** 1; boxes(m, -k * w / 2, y, 11.2, k, 1, high - (j > bays - 3), r, fill=.86); y += 13.6
        if fine: m.box(-B / 2 + 1, B / 2 - 1, y - .9, y - .5, 11, 11 + 2.6 * (high - 2), DARK_METAL)
    bar(m, (0, L * .46, 14), (0, L * .455, 30), .9, WHITE); m.box(-.7, .7, L * .455 - .7, L * .455 + .7, 30, 31.4, 48)
    return m


def yard(fine=True, seed=1):
    """A block of the container yard: 15 m wide, 100 m long."""
    m = Mesh(); boxes(m, -7.5, -50, 0, 6, 8, 5, random.Random(seed), fill=.62); return m


def gantry(fine=True):
    """A yard crane on rubber tires that straddles a block."""
    m = Mesh()
    for y in (-4, 4):
        for x in (-11, 11): bar(m, (x, y, 1), (x, y, 21), 1.1, BLUE)
        bar(m, (-12, y, 21.5), (12, y, 21.5), 1.5, BLUE)
    for x in (-11, 11): m.box(x - 1, x + 1, -7, 7, .2, 2, DARK); m.box(x - .6, x + .6, -5, -3.6, 20, 20.6, 48)
    return m


def mast(fine=True):
    """A light mast of the port, 32 m."""
    m = Mesh(); m.lathe([(.45, 0), (.22, 32)], 6, BRIGHT); m.lathe([(0, 31.4), (1.5, 31.6), (1.5, 32.1), (0, 32.4)], 8, DARK_METAL); m.lathe([(0, 30.9), (1.2, 31.2), (1.2, 31.4)], 8, 48); return m


def streetcar(fine=True, body=PAINT(0), tail=PAINT(1)):
    """The South Lake Union Streetcar: 20 m in three parts, low floor, big windows, front to the north."""
    m = Mesh(); W = 1.23
    for y0, y1, c, nose in ((-10, -4.1, tail, -1), (-3.7, 3.7, body, 0), (4.1, 10, body, 1)):
        ends = [(-W, y0 + (.9 if nose < 0 else 0)), (-W * .62, y0), (W * .62, y0), (W, y0 + (.9 if nose < 0 else 0)), (W, y1 - (.9 if nose > 0 else 0)), (W * .62, y1), (-W * .62, y1), (-W, y1 - (.9 if nose > 0 else 0))]
        m.prism(ends, .32, 3.05, c); m.prism([(x * .9, y * .985) for x, y in ends], 3.05, 3.42, WEATHERED); m.prism([(x * .96, y) for x, y in ends], .1, .34, DARK)
        for s in (-1, 1):
            a, b = y0 + (1.1 if nose < 0 else .25), y1 - (1.1 if nose > 0 else .25); n = max(1, int((b - a) / 1.25))
            for i in range(n):
                u, v = a + (b - a) * (i + .05) / n, a + (b - a) * (i + .95) / n; low = .55 if i == n // 2 else 1.18; f = [(s * (W + .012), u, low), (s * (W + .012), v, low), (s * (W + .012), v, 2.55), (s * (W + .012), u, 2.55)]; m.face(f if s > 0 else f[::-1], GLASS)
        if nose:
            y = (y1 + .012) if nose > 0 else (y0 - .012); f = [(-W * .58, y, 1.15), (W * .58, y, 1.15), (W * .58, y, 2.75), (-W * .58, y, 2.75)]; m.face(f[::-1] if nose > 0 else f, GLASS)
            for x in (-.62, .62): m.box(x - .14, x + .14, y - .03, y + .03, .68, .84, LAMP if nose > 0 else RED)
    for y in (-3.9, 3.9): m.box(-1.1, 1.1, y - .25, y + .25, .4, 2.95, DARK)
    m.box(-.8, .8, -2.6, 2.6, 3.4, 3.75, BRIGHT); bar(m, (0, 1.4, 3.7), (0, .2, 4.7), .07, DARK_METAL); bar(m, (0, .2, 4.7), (0, 1.1, 5.75), .07, DARK_METAL); m.box(-.8, .8, 1.05, 1.2, 5.72, 5.8, DARK)
    return m


def signal(fine=True):
    """A traffic light on a mast over the street: the arm reaches 6 m to the east, lights to the south."""
    m = Mesh(); m.lathe([(.16, 0), (.12, 6.4)], 7, DARK_METAL); bar(m, (0, 0, 6.0), (6.2, 0, 6.3), .13, DARK_METAL, .08)
    for x in (3.2, 5.9):
        m.box(x - .30, x + .30, -.16, .08, 5.0, 6.15, GOLD); m.box(x - .19, x + .19, -.24, -.1, 5.08, 6.07, DARK)
        for z, c in ((5.86, 43), (5.56, DARK), (5.26, DARK)): m.face([(x + .13 * math.cos(TAU * k / 8), -.25, z + .13 * math.sin(TAU * k / 8)) for k in range(8)], c)
    m.box(-.2, .2, -.3, -.1, 2.4, 2.9, DARK); return m


def red_chair(fine=True):
    """A big red wooden garden chair, front to the south."""
    m = Mesh(); R = PAINT(0)
    for i in range(6): x = -.29 + i * .116; h = 1.05 + .10 * (1 - abs(i - 2.5) / 2.5); flatbar(m, (x, .30, .34), (x, .62, h), .10, .025, R, (1, 0, 0))
    for i in range(6): y = -.32 + i * .115; m.box(-.32, .32, y, y + .10, .40 - i * .012, .425 - i * .012, R)
    for s in (-1, 1): flatbar(m, (s * .40, -.42, .62), (s * .40, .48, .60), .15, .03, R, (1, 0, 0)); m.box(s * .36 - .02, s * .36 + .02, -.38, -.28, 0, .61, R); flatbar(m, (s * .36, -.34, .36), (s * .36, .72, .03), .03, .12, R, (1, 0, 0))
    return m


def ridge(at, a0, a1, far, tops, base=-60, step=.2, seed=1, mat=SLATE, folds=.10):
    """Mountains on the horizon, drawn nearer and smaller than they are: seen from `at` they fill the headings a0 to a1 at a distance of `far`, two ranges behind each other. tops(heading) is how high the crest stands in metres. Rounded shading, so that only the outline and the folds of the slopes show through the haze."""
    r = random.Random(seed); m = Mesh(); A = np.arange(a0, a1 + step / 2, step); w = [(r.uniform(1.2, 9), r.uniform(0, 6)) for _ in range(9)]; fold = lambda a, t: sum(math.sin(a * q + p + t * 2.1) / (1 + i * .5) for i, (q, p) in enumerate(w)) * .3
    for back, low in ((0, 1.), (-1700, .56)):
        rows = [[(at[0] + d * math.sin(math.radians(a)), at[1] + d * math.cos(math.radians(a)), base + (tops(a * (1 if low == 1 else 1.31) + (0 if low == 1 else 7)) * low + 22 * fold(a * 1.7, 3) - base) * h) for a in A] for d, h in ((far + back - 1500, 0), (far + back - 800, .45), (far + back - 300, .80), (far + back, 1.))]
        P, N, F = [], [], []; n = len(A)
        for j, row in enumerate(rows):
            for i, p in enumerate(row): q = math.radians(A[i]) + folds * 6 * fold(A[i], j * .8); N.append(tuple(np.array([-math.sin(q), -math.cos(q), .75]) / 1.25)); P.append(p)
        for j in range(3):
            for i in range(n - 1): u = j * n + i; F += [(u + 1, u, u + n), (u + 1, u + n, u + n + 1)]
        m.add(P, N, F, mat)
    return m


def armory(fine=True):
    """The Museum of History & Industry, once the Naval Reserve Armory: a white streamlined hall between two wings, tall window bays, front to the south. 47 m wide, 63 m deep."""
    m = Mesh(); W, D = 23.5, 31.5; wing = 8.6; H = 13.2
    m.prism([(-W, -D), (W, -D), (W, D), (-W, D)], -2, 7.2, WHITE, WEATHERED); m.box(-W + 6.5, W - 6.5, -D + 5, D - 5, 7.2, H - 1.2, WHITE, None)
    ridge = 15.0; x = W - 6.5; y0, y1 = -D + 5, D - 5
    m.face([(-x - .4, y1, H - 1.4), (-x - .4, y0, H - 1.4), (0, y0, ridge), (0, y1, ridge)], SLATE); m.face([(x + .4, y0, H - 1.4), (x + .4, y1, H - 1.4), (0, y1, ridge), (0, y0, ridge)], SLATE)
    for y, s in ((y0, -1), (y1, 1)): f = [(-x, y, H - 1.4), (x, y, H - 1.4), (0, y, ridge)]; m.face(f if s < 0 else f[::-1], WHITE)
    def bay(ax, ay, bx, by, z0, z1, n, lit=.5, seed=1):
        l = math.dist((ax, ay), (bx, by)); d = ((bx - ax) / l, (by - ay) / l); o = (d[1], -d[0]); r = random.Random(seed); f = lambda s, z, e: (ax + d[0] * s + o[0] * e, ay + d[1] * s + o[1] * e, z)
        for i in range(n):
            a, b = l * (i + .22) / n, l * (i + .78) / n; m.face([f(a, z0, .04), f(b, z0, .04), f(b, z1, .04), f(a, z1, .04)], LAMP if r.random() < lit else GLASS)
            if fine:
                for t in (.33, .67): bar(m, f(a + (b - a) * t, z0, .08), f(a + (b - a) * t, z1, .08), .09, WHITE)
                for t in (.25, .5, .75): bar(m, f(a, z0 + (z1 - z0) * t, .08), f(b, z0 + (z1 - z0) * t, .08), .09, WHITE)
                for q in (l * (i + .06) / n,): m.prism([f(q - .3, 0, 0)[:2], f(q + .3, 0, 0)[:2], f(q + .3, 0, .45)[:2], f(q - .3, 0, .45)[:2]][::-1], -1, 7.0, WHITE)
    for z0, z1, s in ((1.0, 3.0, 1), (4.0, 6.2, 2)):
        bay(W, -D, W, D, z0, z1, 15, seed=s); bay(-W, D, -W, -D, z0, z1, 15, seed=s + 3); bay(-W, -D, W, -D, z0, z1, 9, seed=s + 5); bay(W, D, -W, D, z0, z1, 9, seed=s + 7)
    bay(x, y0, x, y1, 8.2, 11.2, 12, .7, 9); bay(-x, y1, -x, y0, 8.2, 11.2, 12, .7, 10); bay(x, y1, -x, y1, 8.2, 11.4, 6, .8, 11); bay(-x, y0, x, y0, 8.2, 11.4, 6, .8, 12)
    for z in (7.2, 3.5): m.prism([(-W - .25, -D - .25), (W + .25, -D - .25), (W + .25, D + .25), (-W - .25, D + .25)], z, z + .28, WHITE, WEATHERED if z > 5 else None, bottom=True)
    m.box(-5.5, 5.5, -D - 1.4, -D, -1, 9.4, WHITE); m.box(-3.8, 3.8, -D - 1.5, -D - 1.4, .2, 7.4, CURTAIN); m.box(-7, 7, -D - 5, -D - 1.4, -1, .3, PALE)
    if fine: bar(m, (0, -D - .6, 9.4), (0, -D - .6, 17), .13, BRIGHT)
    return m


if __name__ == "__main__":
    for n in sys.argv[1:]:
        for f in (True, False): finish(globals()[n](f), n + ("" if f else "-lite"), longest=9 if f else 0, ground=0, n=32 if f else 16)
