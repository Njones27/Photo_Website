"""Landmarks as small meshes, built from public dimensions: python3 scripts/bake/landmarks.py   (writes site/w/landmarks/<hash>/<id>.bin)

Each function draws in metres from the center of the base, x east and y north as it really stands. `front` in landmarks.json
is the heading its front faces; the file is turned so the front faces north, as the format asks."""
import hashlib, json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "..", "site", "w", "landmarks")
MARBLE, STONE, CONCRETE, GLASS, BRIGHT, DARK_METAL, WHITE, DARK, BRICK, COPPER, LAMP = range(11)
circle = lambda n, r, cx=0, cy=0, start=0.: [(cx + r * math.cos(start + 2 * math.pi * i / n), cy + r * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


class Mesh:
    def __init__(self): self.v, self.i = [], []

    def add(self, pts, normals, faces, mat):
        o = len(self.v); self.v += [(*p, *n, mat) for p, n in zip(pts, normals)]; self.i += [o + k for f in faces for k in f]

    def face(self, pts, mat):       # flat, convex, counterclockwise from outside
        a, b, c = (np.array(pts[k], float) for k in (0, 1, 2)); n = np.cross(b - a, c - a); n = n / (np.linalg.norm(n) or 1)
        self.add(pts, [n] * len(pts), [(0, k, k + 1) for k in range(1, len(pts) - 1)], mat)

    def prism(self, ring, z0, z1, mat, top=None, scale=1., bottom=False):
        """Walls and a flat top over a counterclockwise convex ring. scale shrinks the top about the ring's middle."""
        cx, cy = np.mean(ring, 0); up = [(cx + (x - cx) * scale, cy + (y - cy) * scale) for x, y in ring]; n = len(ring)
        for k in range(n):
            a, b, c, d = ring[k], ring[(k + 1) % n], up[(k + 1) % n], up[k]; self.face([(*a, z0), (*b, z0), (*c, z1), (*d, z1)] if scale > 0 else [(*a, z0), (*b, z0), (*c, z1)], mat)
        if scale > 0: self.face([(*p, z1) for p in up], mat if top is None else top)
        if bottom: self.face([(*p, z0) for p in ring[::-1]], mat)

    def box(self, x0, x1, y0, y1, z0, z1, mat, top=None, bottom=False): self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, top, bottom=bottom)

    def lathe(self, prof, n, mat, cx=0, cy=0):
        """Round body from (radius, height) pairs going up. Smooth around; an edge stays sharp where the profile turns hard."""
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            l = math.hypot(r1 - r0, z1 - z0) or 1; nr, nz = (z1 - z0) / l, (r0 - r1) / l; P, N, F = [], [], []
            for k in range(n + 1):
                c, s = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n); P += [(cx + r0 * c, cy + r0 * s, z0), (cx + r1 * c, cy + r1 * s, z1)]; N += [(nr * c, nr * s, nz)] * 2
            for k in range(n):
                a = 2 * k
                if r0 > 1e-6: F.append((a, a + 2, a + 1 if r1 < 1e-6 else a + 3))
                if r1 > 1e-6: F.append((a, a + 3, a + 1))
            self.add(P, N, F, mat)

    def dome(self, r, z0, h, n, mat, cx=0, cy=0, rings=8, end=0.):
        """Smooth dome: normals follow the curve. end is the radius left open at the top."""
        t1 = math.acos(min(end / r, 1)); P, N, F = [], [], []
        for j in range(rings + 1):
            t = t1 * j / rings; rr, z = r * math.cos(t), z0 + h * math.sin(t) / math.sin(t1); nr, nz = math.cos(t) / r, math.sin(t) / h; l = math.hypot(nr, nz)
            for k in range(n + 1): c, s = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n); P.append((cx + rr * c, cy + rr * s, z)); N.append((nr / l * c, nr / l * s, nz / l))
        w = n + 1
        for j in range(rings):
            for k in range(n): a = j * w + k; F += [(a, a + 1, a + w + 1)] + ([(a, a + w + 1, a + w)] if j < rings - 1 or end else [])
        self.add(P, N, F, mat); return lambda t: (r * math.cos(t1 * t), z0 + h * math.sin(t1 * t) / math.sin(t1))

    def column(self, x, y, r, z0, z1, mat, n=8, cap=True):
        zt = z1 - (r * .7 if cap else 0); P, N = [], []
        for k in range(n + 1): c, s = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n); P += [(x + r * c, y + r * s, z0), (x + r * .84 * c, y + r * .84 * s, zt)]; N += [(c, s, 0)] * 2
        self.add(P, N, [f for k in range(n) for f in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))], mat)
        if cap: e = r * 1.12; self.box(x - e, x + e, y - e, y + e, zt, z1, mat, bottom=True)

    def gable(self, x0, x1, y0, y1, z0, z1, along, mat, top):
        """Pitched roof with its ridge along "x" or "y"."""
        if along == "x": m = (y0 + y1) / 2; R = [(x0, m, z1), (x1, m, z1)]; self.face([(x0, y0, z0), (x1, y0, z0), R[1], R[0]], top); self.face([(x1, y1, z0), (x0, y1, z0), R[0], R[1]], top); self.face([(x1, y0, z0), (x1, y1, z0), R[1]], mat); self.face([(x0, y1, z0), (x0, y0, z0), R[0]], mat)
        else: m = (x0 + x1) / 2; R = [(m, y0, z1), (m, y1, z1)]; self.face([(x1, y0, z0), (x1, y1, z0), R[1], R[0]], top); self.face([(x0, y1, z0), (x0, y0, z0), R[0], R[1]], top); self.face([(x0, y0, z0), (x1, y0, z0), R[0]], mat); self.face([(x1, y1, z0), (x0, y1, z0), R[1]], mat)

    def hip(self, x0, x1, y0, y1, z0, z1, mat, flat=.45):
        """Low hipped roof with a flat middle."""
        a, b = (x1 - x0) / 2, (y1 - y0) / 2; e = min(a, b) * (1 - flat); r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; u = [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
        for k in range(4): j = (k + 1) % 4; self.face([(*r[k], z0), (*r[j], z0), (*u[j], z1), (*u[k], z1)], mat)
        self.face([(*p, z1) for p in u], mat)

    def steps(self, x0, x1, y0, y1, z0, z1, toward, n, mat):
        """A flight going down toward "E" or "N"."""
        for k in range(n):
            z = z1 - (z1 - z0) * k / n; f0 = k / n
            if toward == "E": a, b = x0 + (x1 - x0) * f0, x0 + (x1 - x0) * (k + 1) / n; self.box(a, b, y0, y1, z0, z, mat)
            else: a, b = y0 + (y1 - y0) * f0, y0 + (y1 - y0) * (k + 1) / n; self.box(x0, x1, a, b, z0, z, mat)

    def windows(self, a, b, rows, w, h, gap, mat=GLASS, out=.06):
        """Dark panes along the wall from a to b (outside on the right when walking a -> b)."""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.array([u[1], -u[0]]) * out; k = int((L - gap * .6) // gap)
        for i in range(k):
            c = a + u * (L / 2 + (i - (k - 1) / 2) * gap) + n
            for z in rows: p, q = c - u * w / 2, c + u * w / 2; self.face([(*p, z), (*q, z), (*q, z + h), (*p, z + h)], mat)

    def pack(self, front):
        V = np.array(self.v, float); I = np.array(self.i, "<u2"); t = math.radians(front); c, s = math.cos(t), math.sin(t)
        for k in (0, 3): x, y = V[:, k].copy(), V[:, k + 1].copy(); V[:, k], V[:, k + 1] = x * c - y * s, x * s + y * c
        assert len(V) <= 65535 and len(I) <= 36000 and len(I) % 3 == 0, (len(V), len(I)); size = float(np.abs(V[:, :3]).max()); rec = np.zeros(len(V), dtype=[("p", "<i2", 3), ("n", "i1", 3), ("m", "u1")])
        rec["p"], rec["n"], rec["m"] = np.round(V[:, :3] / size * 32767), np.round(V[:, 3:6] * 127), V[:, 6]
        return np.array([len(V), len(I)], "<u4").tobytes() + np.array([size], "<f4").tobytes() + rec.tobytes() + I.tobytes()


def monument():
    """Washington Monument: 169.3 m, base 16.8 m square, shaft top 10.5 m square at 152.4 m. The marble changes shade at 46 m."""
    m = Mesh(); sq = lambda w: [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)]; w = lambda z: 16.8 - 6.3 * z / 152.4
    m.prism(sq(w(0)), 0, 45.7, STONE, scale=w(45.7) / w(0)); m.prism(sq(w(45.7)), 45.7, 152.4, MARBLE, scale=w(152.4) / w(45.7))
    m.prism(sq(10.5), 152.4, 169.1, MARBLE, scale=.02); m.prism(sq(.3), 168.9, 169.3, BRIGHT, scale=.05)
    for k in range(4):          # two lookout windows and red-lamp openings on each face of the point
        c, s = [(0, -1), (1, 0), (0, 1), (-1, 0)][k]; t = np.array([-s, c]) if k % 2 else np.array([-s, 0]); t = np.array([-s, c], float); n = np.array([c, s], float)
        for u in (-1.6, 1.6):
            for z, e, wd in ((153.4, .9, .9), (156.6, .3, .35)):
                d = lambda zz: 5.25 * (1 - .98 * (zz - 152.4) / 16.7) + .04; p = lambda uu, zz: (*(n * d(zz) + t * uu), zz); m.face([p(u - wd / 2, z), p(u + wd / 2, z), p(u + wd / 2, z + e * .7), p(u - wd / 2, z + e * .7)], DARK)
    m.prism(circle(40, 34), -.6, .12, CONCRETE, STONE)
    for x, y in circle(50, 36.):
        m.column(x, y, .07, 0, 7.6, BRIGHT, 4, False); m.face([(x, y, 6.1), (x + 2.1, y + .9, 6.0), (x + 2.1, y + .9, 7.3), (x, y, 7.5)], WHITE); m.face([(x - .02, y + .05, 7.5), (x + 2.08, y + .95, 7.3), (x + 2.08, y + .95, 6.0), (x - .02, y + .05, 6.1)], WHITE)
    return m


def lincoln():
    """Lincoln Memorial: 36 columns 13.4 m high around a hall, 57.8 x 36.1 m, front to the east."""
    m = Mesh(); F = 7.3
    for k, e in enumerate((2.4, 1.6, .8)): m.box(-18.6 - e, 18.6 + e, -28.6 - e, 28.6 + e, -2 if k == 0 else 0, F - 1.8 + .6 * k, STONE if k == 0 else MARBLE)
    m.box(-18.6, 18.6, -28.6, 28.6, F - .7, F, MARBLE); xs, ys = np.linspace(-17., 17., 8), np.linspace(-27.2, 27.2, 12)
    for x, y in [(x, y) for x in xs for y in ys if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]: m.column(x, y, 1.13, F, 20.7, MARBLE, 12)
    m.box(-18.3, 18.3, -28.5, 28.5, 20.7, 22.7, MARBLE, bottom=True); m.box(-18.9, 18.9, -29.1, 29.1, 22.7, 24.2, MARBLE, STONE, bottom=True)
    m.box(-13.4, 13.4, -22.4, 22.4, 24.2, 28.6, MARBLE); m.box(-13.9, 13.9, -22.9, 22.9, 28.6, 29.6, MARBLE, STONE, bottom=True); m.box(-10, 10, -19.6, 19.6, 29.6, 30.0, GLASS)
    for y in (-20.5, 20.5): m.box(-12.5, 12.5, min(y, y * .95), max(y, y * .95), F, 20.7, MARBLE)
    m.box(-12.5, -11.5, -20.5, 20.5, F, 20.7, MARBLE)
    for a, b in ((-20.5, -6.7), (6.7, 20.5)): m.box(11.5, 12.5, a, b, F, 20.7, MARBLE)
    m.box(-11.5, 11.5, -19.5, 19.5, 20.2, 20.7, STONE, bottom=True); m.box(-4, 2, -4, 4, 19.8, 20.2, LAMP, bottom=True)
    for x in (10.8, 12.0):          # the two inner columns of the entrance
        for y in (-3.1, 3.1): m.column(x, y, .95, F, 20.2, MARBLE, 8) if x < 11 else None
    m.box(-9.5, -4, -2.6, 2.6, F, F + 3.2, STONE); m.box(-9.2, -8.2, -2.2, 2.2, F + 3.2, F + 7.4, MARBLE); m.box(-8.6, -5.6, -1.5, 1.5, F + 3.2, F + 5.2, MARBLE); m.box(-8.4, -7, -1.2, 1.2, F + 5.2, F + 7.6, MARBLE); m.dome(.62, F + 7.6, 1.3, 8, MARBLE, -7.6, 0, 4)       # Lincoln, seated
    for y in (-1.95, 1.95): m.box(-8.6, -5.4, y - .4, y + .4, F + 3.2, F + 5.6, MARBLE)
    m.steps(21, 38, -12, 12, -2, F, "E", 12, STONE)
    for y in (-13.6, 13.6): m.box(21, 29, y - 1.6, y + 1.6, -2, F + .2, STONE)
    return m


def jefferson():
    """Jefferson Memorial: domed hall 39 m high in a ring of 26 columns, with an eight-column porch to the north."""
    m = Mesh(); F = 4.
    for r, z in ((28.6, 1.6), (27.4, 2.6), (26.2, F)): m.lathe([(r, -2), (r, z), (r - 2.4, z)], 48, MARBLE)
    m.prism(circle(48, 24.5), F - .5, F, STONE); m.box(-15.4, 15.4, 10, 31.4, -2, F, MARBLE); m.steps(-19, 19, 31.4, 45, -2, F, "N", 12, MARBLE)
    for s in (-1, 1): m.box(min(s * 15.4, s * 22), max(s * 15.4, s * 22), 24, 33.5, -2, F, MARBLE)
    for k in range(26): t = math.radians(-90 + (k - 12.5) * 10.6); m.column(22.7 * math.cos(t), 22.7 * math.sin(t), .84, F, 16.5, MARBLE, 10)
    m.lathe([(16.6, F), (16.6, 16.5)], 48, MARBLE); m.lathe([(24.0, 16.5), (24.0, 18.6), (24.7, 18.8), (24.7, 19.9), (23.6, 20.1), (23.6, 24.0), (17, 24.0)], 48, MARBLE)
    P, N = [], []
    for k in range(49): c, s = math.cos(math.pi * k / 24), math.sin(math.pi * k / 24); P += [(16.6 * c, 16.6 * s, 16.5), (24 * c, 24 * s, 16.5)]; N += [(0, 0, -1)] * 2        # ceiling of the ring
    m.add(P, N, [f for k in range(48) for f in ((2 * k, 2 * k + 3, 2 * k + 1), (2 * k, 2 * k + 2, 2 * k + 3))], STONE)
    m.lathe([(18.6, 24.0), (18.6, 27.2), (17.9, 27.2), (17.9, 28.2), (17.2, 28.2), (17.2, 29.1), (16.5, 29.1), (16.5, 30)], 48, MARBLE); m.dome(16.2, 30, 9, 48, MARBLE, rings=10)
    for a in (0, 90, 180, 270):         # doorways
        t = math.radians(a); c, s = math.cos(t), math.sin(t); q = lambda u, z: (16.72 * c - u * s, 16.72 * s + u * c, z); m.face([q(-3.6, F), q(3.6, F), q(3.6, 14.2), q(-3.6, 14.2)], DARK); m.face([tuple(np.array(q(u, z)) * [1.004, 1.004, 1]) for u, z in ((-1.2, F), (1.2, F), (1.2, 9.8), (-1.2, 9.8))], DARK_METAL)
    for k in range(8): m.column(-13.3 + 3.8 * k, 28.3, .84, F, 16.5, MARBLE, 10)
    for x in (-13.3, 13.3): m.column(x, 24.2, .84, F, 16.5, MARBLE, 10)
    for x in (-9.5, -5.7, 5.7, 9.5): m.column(x, 24.2, .84, F, 16.5, MARBLE, 8)
    m.box(-15, 15, 16, 29.8, 16.5, 20.4, MARBLE, bottom=True); m.box(-15.5, 15.5, 15.8, 30.3, 20.4, 21.4, MARBLE, bottom=True); m.gable(-15.5, 15.5, 12, 30.3, 21.4, 26.4, "y", MARBLE, MARBLE)
    return m


def capitol():
    """United States Capitol: 229 m long, dome 87.6 m high, front to the east. Plan and heights follow the OpenStreetMap outline."""
    m = Mesh(); W = lambda x0, x1, y0, y1, z, roof, h: (m.box(x0, x1, y0, y1, -3, z, MARBLE), m.box(x0 - .5, x1 + .5, y0 - .5, y1 + .5, z, z + 1.1, MARBLE, bottom=True), m.hip(x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, z + 1.1, z + 1.1 + h, COPPER) if roof else None)
    rows = (2.2, 7.6, 13.4)
    def panes(x0, x1, y0, y1, sides):
        E = dict(S=((x0, y0), (x1, y0)), E=((x1, y0), (x1, y1)), N=((x1, y1), (x0, y1)), W=((x0, y1), (x0, y0)))
        for s in sides: m.windows(*E[s], rows, 1.5, 2.9, 4.3)
    for s in (-1, 1):
        f = lambda a, b: (min(s * a, s * b), max(s * a, s * b)); W(-37, 39, *f(68, 111), 20.1, True, 3.); panes(-37, 39, *f(68, 111), "SENW")       # House and Senate
        W(-9, 22, *f(53, 68), 18.6, False, 0); panes(-9, 22, *f(53, 68), "EW"); W(-19, 28, *f(26, 53), 20.1, False, 0); panes(-19, 28, *f(26, 53), "EW")
        m.lathe([(11.4, 21.2), (11.4, 22.6)], 32, MARBLE, -2, s * 38.5); m.dome(11.2, 22.6, 4.2, 32, COPPER, -2, s * 38.5, 5, 1.6); m.lathe([(1.6, 26.6), (1.6, 28.4), (0, 29.4)], 10, WHITE, -2, s * 38.5)
        a, b = f(76, 103); m.box(39, 47, a, b, -3, 6.2, MARBLE); m.box(39, 47.4, a, b, 16.8, 20.2, MARBLE, bottom=True); mid = (a + b) / 2; m.gable(39, 47.4, mid - 9.5, mid + 9.5, 20.2, 24.6, "x", MARBLE, COPPER); m.steps(47, 60, mid - 9.5, mid + 9.5, -3, 6.2, "E", 10, MARBLE)
        for y in np.linspace(a + 1.2, b - 1.2, 10): m.column(46, y, .55, 6.2, 16.8, MARBLE, 8)
        for side in (-1, 1):            # columns along the ends of each wing
            if side == s:
                for x in np.linspace(-22, 24, 12): m.column(x, s * 113.2, .55, 6.2, 16.8, MARBLE, 6)
                m.box(-24, 26, *f(111, 114.2), -3, 6.2, MARBLE); m.box(-24, 26, *f(111, 114.4), 16.8, 20.2, MARBLE, bottom=True)
        for y in np.linspace(*f(73, 106), 9): m.column(-39.2, y, .55, 6.2, 16.8, MARBLE, 6)
        m.box(-40.4, -37, *f(72, 107), -3, 6.2, MARBLE); m.box(-40.4, -37, *f(72, 107), 16.8, 20.2, MARBLE, bottom=True)
    W(-41, 32, -26, 26, 20.1, False, 0); panes(-41, 32, -26, 26, "EW"); W(-45, -41, -16.5, 16.5, 20.1, False, 0)
    m.box(32, 42, -24, 24, -3, 6.2, MARBLE); m.box(32, 42.4, -24, 24, 16.8, 20.2, MARBLE, bottom=True); m.gable(32, 42.4, -11, 11, 20.2, 25., "x", MARBLE, COPPER); m.steps(42, 55, -11, 11, -3, 6.2, "E", 10, MARBLE)
    for y in np.linspace(-23, 23, 16): m.column(41, y, .55, 6.2, 16.8, MARBLE, 8)
    for y in np.linspace(-15, 15, 9): m.column(-46.2, y, .55, 6.2, 16.8, MARBLE, 6)
    m.box(-47.4, -45, -16.5, 16.5, -3, 6.2, MARBLE); m.box(-47.4, -45, -16.5, 16.5, 16.8, 20.2, MARBLE, bottom=True)
    # the great dome
    m.prism(circle(8, 23.5, start=math.pi / 8), 20, 27, MARBLE); m.lathe([(20.6, 27), (20.6, 28.6), (19.8, 28.6)], 48, MARBLE); m.prism(circle(48, 20), 28, 28.7, MARBLE); m.lathe([(15.9, 28.6), (15.9, 38)], 48, MARBLE)
    ring = lambda n, r, z0, z1, w, mat: [m.face([(r * math.cos(t) + w / 2 * math.sin(t), r * math.sin(t) - w / 2 * math.cos(t), z0), (r * math.cos(t) - w / 2 * math.sin(t), r * math.sin(t) + w / 2 * math.cos(t), z0), (r * math.cos(t) - w / 2 * math.sin(t), r * math.sin(t) + w / 2 * math.cos(t), z1), (r * math.cos(t) + w / 2 * math.sin(t), r * math.sin(t) - w / 2 * math.cos(t), z1)], mat) for t in (2 * math.pi * (k + .5) / n for k in range(n))]
    for x, y in circle(36, 18.6): m.column(x, y, .5, 28.7, 37, WHITE, 8)
    ring(36, 15.98, 30, 35.6, 1.3, GLASS); m.lathe([(15.9, 37), (19.5, 37), (19.5, 38.6), (20, 38.9), (20, 39.5), (19.2, 39.5), (19.2, 40.6), (16, 40.6), (15.6, 41), (15.6, 48.4), (16.6, 48.9), (16.6, 49.8), (15.2, 49.8), (14.9, 52.2), (14.3, 52.2)], 48, WHITE)
    ring(36, 15.68, 42.4, 47.2, 1.15, GLASS)
    for x, y in circle(36, 15.75): m.column(x, y, .36, 41, 48.4, WHITE, 5, False)
    at = m.dome(14.1, 52.2, 15.3, 48, WHITE, rings=10, end=4.6)
    for k in range(36):         # ribs
        t = 2 * math.pi * k / 36; c, s = math.cos(t), math.sin(t); w = .34
        for j in range(5):
            (r0, z0), (r1, z1) = at(j / 5), at((j + 1) / 5); g = lambda r, z, u: (r * c - u * s, r * s + u * c, z); o = .32
            m.face([g(r0 + o, z0, -w), g(r0 + o, z0, w), g(r1 + o, z1 + o * .5, w), g(r1 + o, z1 + o * .5, -w)], WHITE); m.face([g(r0, z0, -w), g(r0 + o, z0, -w), g(r1 + o, z1 + o * .5, -w), g(r1, z1, -w)], WHITE); m.face([g(r0 + o, z0, w), g(r0, z0, w), g(r1, z1, w), g(r1 + o, z1 + o * .5, w)], WHITE)
    m.lathe([(4.6, 67.3), (5.2, 67.5), (5.2, 68.6), (3.9, 68.6), (3.9, 69.6), (2.1, 69.6), (2.1, 74.6)], 24, WHITE); m.lathe([(2.12, 70.2), (2.12, 73.8)], 16, LAMP)
    for x, y in circle(12, 3.): m.column(x, y, .28, 69.6, 74.4, WHITE, 6, False)
    m.lathe([(2.1, 74.4), (3.6, 74.4), (3.6, 75.4), (2.9, 75.4), (2.9, 76.6)], 24, WHITE); m.dome(2.8, 76.6, 2.9, 24, WHITE, rings=5, end=1.); m.lathe([(1., 79.4), (1.15, 80.4), (.9, 81.6)], 12, WHITE)
    m.lathe([(.9, 81.6), (1.05, 82.6), (.75, 84.6), (.8, 85.6), (.42, 86.3), (.45, 87.), (0, 87.6)], 10, DARK_METAL)
    return m


def tube(m, a, b, w0, w1, mat, side=None):
    """Square beam from a to b, w0 thick at a and w1 at b."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .95 else [1., 0, 0]) if side is None else np.array(side, float); u /= np.linalg.norm(u); v = np.cross(d, u)
    p = [(a + (u * x + v * y) * w0 / 2, b + (u * x + v * y) * w1 / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4): j = (k + 1) % 4; m.face([p[k][0], p[j][0], p[j][1], p[k][1]], mat)


def space_needle():
    """Space Needle, Seattle: 184 m. Three pairs of curved legs pinched at 114 m, a deck 30 m up, the round top 42 m wide, a mast."""
    m = Mesh(); R = [(0, 17.5), (15, 14.6), (30, 12), (50, 9.2), (75, 6.7), (100, 5.2), (114, 4.9), (128, 5.6), (140, 7.4), (150, 10.2)]
    for k in range(3):
        t = 2 * math.pi * k / 3 + math.pi / 2; c, s = math.cos(t), math.sin(t)
        for (z0, r0), (z1, r1) in zip(R, R[1:]):
            for u in (-1, 1): g = lambda r, z: 1.25 + 2.6 * max(0, 1 - z / 100) ** 1.3; q = lambda r, z: (r * c - u * g(r, z) * s, r * s + u * g(r, z) * c, z); tube(m, q(r0, z0), q(r1, z1 + .05), 1.75, 1.75, WHITE, (-s, c, 0))
        for z in (12, 24, 44, 60, 78, 96): r = float(np.interp(z, *zip(*R))); g = 1.25 + 2.6 * max(0, 1 - z / 100) ** 1.3; tube(m, (r * c + g * s, r * s - g * c, z), (r * c - g * s, r * s + g * c, z), .9, .9, WHITE)
    m.prism(circle(6, 2.9), 0, 150, CONCRETE); m.lathe([(16.5, 0), (16.5, 4.5), (0, 5.2)], 24, GLASS)       # core and entrance hall
    m.prism(circle(24, 13.6), 27.6, 28.6, WHITE, bottom=True); m.lathe([(12.4, 28.6), (12.4, 32.2)], 24, GLASS); m.prism(circle(24, 13.8), 32.2, 33.4, WHITE, bottom=True)
    m.lathe([(5.5, 146.5), (12, 149.6), (15.6, 151.2)], 48, WHITE); m.lathe([(15.6, 151.2), (16.4, 154.6)], 48, GLASS); m.lathe([(16.4, 154.6), (21.2, 155.2), (21.2, 156.1), (17.6, 156.5), (17.6, 158.4)], 48, WHITE)       # restaurant and halo
    m.lathe([(17.6, 158.4), (18.6, 160.9)], 48, GLASS); m.lathe([(17.4, 158.4), (13.2, 158.5)], 48, CONCRETE); m.lathe([(13.2, 158.5), (13.2, 161.6)], 48, GLASS); m.lathe([(13.2, 161.6), (14.6, 161.8), (14.4, 162.5), (8, 165.2), (4.2, 167.4), (3.4, 170.5), (1.4, 171.2)], 48, WHITE)
    for k in range(24):         # sunburst fins under the halo
        t = 2 * math.pi * k / 24; c, s = math.cos(t), math.sin(t); tube(m, (13 * c, 13 * s, 149.4), (21 * c, 21 * s, 155.3), .32, .32, WHITE)
    m.prism(circle(6, 1.3), 171, 177, WHITE, scale=.5); m.lathe([(.5, 177), (.12, 184)], 6, WHITE); m.lathe([(.4, 183.6), (.4, 184.2), (0, 184.4)], 6, LAMP)
    return m


def vab():
    """Vehicle Assembly Building, Kennedy Space Center: 160.3 m high, 158 x 218 m, tall doors to the east and west, a lower wing to the south."""
    m = Mesh(); H = 158.; a, b, c = 79., 66., 48.
    m.box(-a, a, -b, b, 0, H, WHITE, CONCRETE); m.box(-22, 22, -b - 3, b + 3, 0, H - 1, CONCRETE); m.box(-a + 12, a - 12, -b + 14, b - 14, H, H + 2.3, WHITE, CONCRETE)
    m.box(-62, 62, -b - 86, -b, 0, 64, WHITE, CONCRETE); m.box(-40, 40, -b - 86.5, -b - 80, 0, 52, CONCRETE)
    for s in (-1, 1):
        x = s * (a + .3); wall = lambda y0, y1, z0, z1, mat, o=0.: m.face([(x + s * o, y0, z0), (x + s * o, y1, z0), (x + s * o, y1, z1), (x + s * o, y0, z1)] if s > 0 else [(x + s * o, y1, z0), (x + s * o, y0, z0), (x + s * o, y0, z1), (x + s * o, y1, z1)], mat)
        for y in (-33, 33):         # an upside-down T: wide at the ground, narrow above
            wall(y - 23, y + 23, 0, 35, DARK_METAL); wall(y - 11, y + 11, 35, 139, DARK_METAL)
            for k in range(1, 7): wall(y - 11, y + 11, 35 + k * 14.8, 35.8 + k * 14.8, CONCRETE, .2)
        for y in (-62, -4, 4, 62): wall(y - 1.6, y + 1.6, 4, H - 6, GLASS)
    for s in (-1, 1):
        for x in (-66, -50, -34, 34, 50, 66):
            y = s * (b + .3); q = [(x - 1.6, y), (x + 1.6, y)]; q = q if s < 0 else q[::-1]; m.face([(*q[0], 66 if s < 0 else 4), (*q[1], 66 if s < 0 else 4), (*q[1], H - 6), (*q[0], H - 6)], GLASS)
    return m


def lattice(m, x, y, w, z0, z1, step, beam, mat):
    """Open steel tower with crossed braces on all four sides."""
    c = [(x - w / 2, y - w / 2), (x + w / 2, y - w / 2), (x + w / 2, y + w / 2), (x - w / 2, y + w / 2)]; n = max(1, round((z1 - z0) / step)); Z = np.linspace(z0, z1, n + 1)
    for p in c: tube(m, (*p, z0), (*p, z1), beam * 1.6, beam * 1.6, mat)
    for k in range(4):
        p, q = c[k], c[(k + 1) % 4]
        for i in range(n): tube(m, (*p, Z[i + 1]), (*q, Z[i + 1]), beam, beam, mat); tube(m, (*(p if i % 2 else q), Z[i]), (*(q if i % 2 else p), Z[i + 1]), beam * .8, beam * .8, mat)


def launch_tower():
    """Launch Complex 39A: the dark service tower with its white lightning mast (about 106 m), the water tower and the mound it stands on."""
    m = Mesh(); G = 12.
    m.prism([(-95, -60), (75, -60), (75, 60), (-95, 60)], -1, G, CONCRETE, scale=.72); lattice(m, 0, 0, 12.5, G, G + 78, 6.6, .75, DARK_METAL)
    for k in range(1, 12): m.box(-6.4, 6.4, -6.4, 6.4, G + 6.5 * k, G + 6.5 * k + .5, DARK_METAL, bottom=True)
    m.box(-3, 3, -3, 3, G, G + 80, DARK); m.box(-7, 7, -7, 7, G + 78, G + 79.5, DARK_METAL, bottom=True); m.box(-26, -6, -2.1, 2.1, G + 62, G + 66, WHITE, bottom=True)       # crew arm
    m.lathe([(1.7, G + 79), (1.7, G + 102), (.5, G + 104), (0, G + 106)], 12, WHITE)
    x, y = 58., 52.                 # water tower
    m.lathe([(4, 0), (2.6, 8), (2.6, 62), (9.5, 70), (9.5, 77), (6, 82), (0, 84)], 20, WHITE, x, y)
    for px, py in circle(6, 9, x, y): tube(m, (px, py, 0), (x + (px - x) * .9, y + (py - y) * .9, 71), .9, .9, WHITE)
    for px, py in ((-70, 45), (-62, 45), (-54, 45)): m.lathe([(4, 0), (4, 8), (0, 11)], 14, WHITE, px, py)
    return m


def soldiers_sailors():
    """Soldiers' and Sailors' Monument, Indianapolis: 86.7 m with the statue on top, strung with its Christmas lights."""
    m = Mesh(); sq = lambda w: [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)]
    for r, z in ((33, .5), (31, 1), (29, 1.5)): m.prism(circle(48, r), 0, z, STONE)
    for k in range(4): m.box(-13 + k, 13 - k, -13 + k, 13 - k, 1.5, 2.6 + k * 1.1, STONE)
    for t in (0, 1):
        for s in (-1, 1):
            for j in range(9): e, z = 22 - j * 1.2, 1.5 + j * .5; x0, x1 = sorted((s * 9, s * e)); m.box(*((x0, x1, -7, 7) if t else (-7, 7, x0, x1)), 1.5, z + .5, STONE)
            x0, x1 = sorted((s * 8.5, s * 13)); m.box(*((x0, x1, -5, -2.4) if t else (-5, -2.4, x0, x1)), 5, 11, DARK_METAL); m.box(*((x0, x1, 2.4, 5) if t else (2.4, 5, x0, x1)), 5, 11, DARK_METAL)       # bronze groups
    m.prism(sq(17.5), 5.9, 8, STONE); m.prism(sq(15), 8, 14.5, STONE, scale=.92); m.prism(sq(14.6), 14.5, 15.6, STONE, bottom=True); m.prism(sq(11.4), 15.6, 24, STONE, scale=.93)
    m.prism(sq(12.6), 24, 25.4, DARK_METAL, bottom=True); m.prism(sq(9.9), 25.4, 62, STONE, scale=.74); m.prism(sq(9.4), 40, 41.2, DARK_METAL, bottom=True)
    m.prism(sq(8.4), 62, 63.6, DARK_METAL, bottom=True); m.prism(sq(9.6), 63.6, 65, STONE, bottom=True); m.prism(sq(7), 65, 69, STONE); m.windows((-3.5, -3.5), (3.5, -3.5), (66,), 1.2, 2, 2.1); m.windows((3.5, 3.5), (-3.5, 3.5), (66,), 1.2, 2, 2.1); m.windows((3.5, -3.5), (3.5, 3.5), (66,), 1.2, 2, 2.1); m.windows((-3.5, 3.5), (-3.5, -3.5), (66,), 1.2, 2, 2.1)
    m.prism(sq(7.8), 69, 70, STONE, bottom=True); m.lathe([(3, 70), (2.6, 73.5), (2.9, 74), (1.6, 74.8)], 16, STONE)
    m.lathe([(1.5, 74.6), (1.15, 77.5), (.75, 80), (.95, 81.8), (.45, 83)], 12, DARK_METAL); m.dome(.6, 82.9, 1.2, 10, DARK_METAL, rings=4); tube(m, (.6, 0, 81.6), (2.2, 0, 86.5), .45, .3, DARK_METAL); tube(m, (-.7, 0, 81.4), (-1.7, 0, 78), .4, .3, DARK_METAL)       # Victory with her torch
    n = 52; k = 24                  # garlands of lights from the balcony to the edge of the circle
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t)
        for j in range(k):
            f = (j + .5 * (i % 2)) / k; r, z = 5 + 29 * f, 62 - 60 * f - 6 * f * (1 - f); p = np.array([r * c, r * s, z]); e = .13; q = [p + np.array(v) * e for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
            for a in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)): m.face([q[v] for v in a], LAMP)
    return m


def write(name, front):
    """-> address of the file, written once under a folder named after its content."""
    raw = globals()[name]().pack(front); h = hashlib.sha256(raw).hexdigest()[:8]; d = os.path.join(OUT, h); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".bin"), "wb") as f: f.write(raw)
    return f"/w/landmarks/{h}/{name}.bin", raw


if __name__ == "__main__":
    for name, m in json.load(open(os.path.join(HERE, "landmarks.json"))).items():
        if name in globals(): url, raw = write(name, m["front"]); n, i = np.frombuffer(raw[:8], "<u4"); print(f"{url}  {len(raw) / 1024:.0f} KB, {n} vertices, {i // 3} triangles")
