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
    m.lathe([(17.1, 158.1), (18.2, 161.3)], n // 2, GLASS); m.lathe([(18.2, 161.3), (17.1, 158.1)], n // 2, GLASS)              # tall panes that lean outward around the open deck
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
    n = 20 if fine else 10; rings_ = 11 if fine else 6
    for q, (cx, cy, R, zc, top) in enumerate(D):
        lo = -.62; pts = []
        for j in range(rings_ + 1):
            e = math.asin(lo) + (math.pi / 2 - math.asin(lo)) * j / rings_; k_ = n if j < rings_ else 1; pts.append([(cx + R * math.cos(e) * math.cos(TAU * (i + .5 * (j % 2)) / n), cy + R * math.cos(e) * math.sin(TAU * (i + .5 * (j % 2)) / n), zc + (top - zc) * math.sin(e) if e > 0 else zc + R * .9 * math.sin(e)) for i in range(k_)])
        inside = lambda p: any(((p[0] - x) / r) ** 2 + ((p[1] - y) / r) ** 2 + ((p[2] - z) / (t - z)) ** 2 < .93 for i, (x, y, r, z, t) in enumerate(D) if i != q)
        def pane(a, b, c):
            if inside(np.mean([a, b, c], 0)) or min(a[2], b[2], c[2]) < -.5: return
            m.face([a, b, c], GLASS)
            for u, v in ((a, b), (b, c), (c, a)):
                key = tuple(sorted((tuple(np.round(u, 2)), tuple(np.round(v, 2)))))
                if key in seen: continue
                seen.add(key); o = (np.mean([u, v], 0) - (cx, cy, zc)); o = o / np.linalg.norm(o) * .09; bar(m, np.array(u) + o, np.array(v) + o, .34, WHITE)
                if fine:                                        # each bay divided again by thinner bars
                    w = np.array([p for p in (a, b, c) if tuple(np.round(p, 2)) not in key][0]); mid = (np.array(u) + v) / 2; bar(m, mid + o, (mid + w) / 2 * .5 + (np.array(u) + w) / 2 * .5 + o, .13, WHITE)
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
    m.prism([(-39, -15), (40, -15), (40, 16), (-39, 16)], -1.5, .35, PALE); return m


if __name__ == "__main__":
    for n in sys.argv[1:]:
        for f in (True, False): finish(globals()[n](f), n + ("" if f else "-lite"), longest=9 if f else 0, ground=0, n=32 if f else 16)
