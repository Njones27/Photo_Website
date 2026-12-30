"""Things painted on a curved body: windows, doors, lettering. A Skin is a body with a smooth outline that is known at every point."""
import math
import bpy, numpy as np, shapely, shapely.affinity, shapely.prepared, mapbox_earcut
from fighter import curve


def triangles(g):
    out = []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area < 1e-7: continue
        rings = [np.array(r.coords)[:-1, :2] for r in (p.exterior, *p.interiors)]; V = np.concatenate(rings); T = mapbox_earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3); out += [[tuple(V[k]) for k in t] for t in T]
    return out


_said = {}
def words(text, tall, italic=False, font=None, spread=1.):
    """The outlines of a line of text, its middle at 0 and its foot on 0. tall: height of a capital."""
    if (text, tall, italic, font, spread) in _said: return _said[text, tall, italic, font, spread]
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.align_x = "CENTER"; c.size = tall / .70; c.resolution_u = 1; c.space_character = spread; c.shear = .25 if italic else 0
    if font: c.font = bpy.data.fonts.load(font)
    o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    P = [shapely.Polygon([me.vertices[k].co[:2] for k in t.vertices]) for t in me.loop_triangles]; u = shapely.union_all([p.buffer(1e-5) for p in P if p.area > 1e-9]); bpy.data.objects.remove(o); u = u.simplify(tall * .02); _said[text, tall, italic, font, spread] = list(getattr(u, "geoms", [u])); return _said[text, tall, italic, font, spread]


def bar(a, b, w): return shapely.LineString([a, b]).buffer(w / 2, cap_style=2)


class Skin:
    """rows: (metres from the nose, half width, lowest, height where it is widest, highest, how square). Y: metres from the nose to the model's own north."""
    def __init__(self, rows, Y): self.R = np.array(rows, float); self.Y = Y

    def at(self, s): return curve(self.R[:, 0], self.R[:, 1:], np.clip(np.atleast_1d(np.asarray(s, float)), self.R[0, 0], self.R[-1, 0])).T

    def spot(self, s, t):
        """The point of the skin at s metres from the nose and the angle t around it, 0 on the right, a quarter turn on top."""
        w, lo, mid, hi, p = (float(v[0]) for v in self.at(s)); c, n = math.cos(t), math.sin(t); e = 2 / p; return np.array((w * np.sign(c) * abs(c) ** e, self.Y(s), mid + (hi - mid if n > 0 else mid - lo) * np.sign(n) * abs(n) ** e))

    def around(self, g, x):
        """A drawing on (metres from the nose, height) of the side x, as (metres from the nose, angle)."""
        def to(q):
            w, lo, mid, hi, p = (float(v[0]) for v in self.at(q[0])); v = (q[1] - mid) / (hi - mid if q[1] > mid else mid - lo); t = math.copysign(math.asin(min(1, abs(v)) ** (p / 2)), v); return (q[0], t if x > 0 else math.pi - t)
        return shapely.Polygon([to(q) for q in shapely.segmentize(g.exterior, .06).coords]).buffer(0)

    def draw(self, m, S, n, mat, half=False, holes=None, off=0., inside=False):
        """holes: a drawing on (metres from the nose, angle) that is left open. inside: the skin as it looks from within."""
        S = np.asarray(S, float); t = np.linspace(0, math.pi, n + 1) if half else np.linspace(-math.pi / 2, 1.5 * math.pi, n + 1); w, lo, mid, hi, p = self.at(S); P = np.zeros((len(S), n + 1, 3)); c, s = np.cos(t), np.sin(t)
        for i in range(len(S)): e = 2 / p[i]; P[i, :, 0] = w[i] * np.sign(c) * np.abs(c) ** e; P[i, :, 1] = self.Y(S[i]); P[i, :, 2] = mid[i] + np.where(s > 0, hi[i] - mid[i], mid[i] - lo[i]) * np.sign(s) * np.abs(s) ** e
        N = np.zeros_like(P); turn = -1 if inside else 1
        for i in range(len(S)):
            for j in range(n + 1): N[i, j] = self.normal(S[i], P[i, j, 0], P[i, j, 2])
        P = P + N * off; k = n + 1; F = []; G = holes and shapely.prepared.prep(holes); A, B, C = [], [], []
        for i in range(len(S) - 1):
            for j in range(n):
                cell = holes and shapely.box(S[i], t[j], S[i + 1], t[j + 1])
                if holes and G.intersects(cell):
                    for q in triangles(cell.difference(holes)):
                        a = [self.spot(*v) for v in q]; e = [self.normal(v[0], u[0], u[2]) for v, u in zip(q, a)]; a = [u + v * off for u, v in zip(a, e)]; l = len(A); A += [tuple(u) for u in a]; B += [tuple(v * turn) for v in e]; r = np.cross(a[1] - a[0], a[2] - a[0]) @ e[0] * turn; C.append((l, l + 1, l + 2) if r > 0 else (l, l + 2, l + 1))
                    continue
                f = ((i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j), (i * k + j, i * k + j + 1, (i + 1) * k + j + 1)); F += [q[::-1] for q in f] if inside else f
        m.add([tuple(q) for q in P.reshape(-1, 3)], [tuple(q) for q in (N * turn).reshape(-1, 3)], F, mat); A and m.add(A, B, C, mat)

    def rim(self, m, g, x, deep, mat):
        """The edge of an opening in the side x, as deep as the wall."""
        q = [np.array(v) for v in shapely.segmentize(g.exterior, .12).coords]; on = lambda v: self.side_at(v[0], v[1], x); c = np.array(g.representative_point().coords[0])
        for a, b in zip(q, q[1:]):
            (p, n), (r, o) = on(a), on(b); f = [p, r, r - o * deep, p - n * deep]; mid_, _ = on(c); u = np.cross(f[1] - f[0], f[2] - f[0]); m.face([tuple(v) for v in (f if u @ (mid_ - p) > 0 else f[::-1])], mat)

    def side_at(self, s, z, x):
        w, lo, mid, hi, p = (float(v[0]) for v in self.at(s)); h = hi - mid if z > mid else mid - lo; q = w * max(0, 1 - min(1, abs(z - mid) / h) ** p) ** (1 / p); return np.array((x * q, self.Y(s), z)), self.normal(s, x * q, z)

    def rivets(self, m, a, b, x, mat, every=.062, size=.0065, off=.007):
        """A row of rivet heads on the side x, from a to b, each (metres from the nose, height)."""
        a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); u = np.array((0, 1., 0)); P, N, F = [], [], []
        for k in range(int(L / every) + 1):
            p, n = self.side_at(*(a + (b - a) * k * every / L), x); e = np.cross(n, u); e /= np.linalg.norm(e); i = len(P); P += [tuple(p + n * off + d) for d in (u * size, e * size, -u * size, -e * size)]; N += [tuple(n)] * 4; F += [(i, i + 1, i + 2), (i, i + 2, i + 3)] if np.cross(e - u, -2 * u) @ n > 0 else [(i, i + 2, i + 1), (i, i + 3, i + 2)]
        m.add(P, N, F, mat)

    def _f(self, s, x, z): w, lo, mid, hi, p = (float(v[0]) for v in self.at(s)); h = hi - mid if z > mid else mid - lo; return (abs(x) / max(w, .01)) ** p + (abs(z - mid) / max(h, .01)) ** p

    def normal(self, s, x, z):
        e = .01; s = min(max(s, self.R[0, 0] + .02), self.R[-1, 0] - .02); g = np.array([self._f(s, x + e, z) - self._f(s, x - e, z), -(self._f(s + e, x, z) - self._f(s - e, x, z)), self._f(s, x, z + e) - self._f(s, x, z - e)]); l = np.linalg.norm(g); return g / l if l > 1e-9 else np.array([0, 1., 0])

    def _lay(self, m, g, mat, to, cell):
        """Cut a drawing into pieces small enough to follow the body, and put each corner on it."""
        P, N, F = [], [], []; x0, y0, x1, y1 = g.bounds
        for i in range(int((x1 - x0) / cell) + 1):
            for j in range(int((y1 - y0) / cell) + 1):
                q = g.intersection(shapely.box(x0 + i * cell, y0 + j * cell, x0 + (i + 1) * cell, y0 + (j + 1) * cell))
                for t in triangles(q):
                    a = [to(*c) for c in t]; k = len(P); P += [p for p, _ in a]; N += [n for _, n in a]; c = np.cross(np.subtract(P[k + 1], P[k]), np.subtract(P[k + 2], P[k])); F.append((k, k + 1, k + 2) if c @ N[k] > 0 else (k, k + 2, k + 1))
        P and m.add(P, N, F, mat)

    def side(self, m, g, mat, x, off=.01, cell=.2):
        """g is drawn on (metres from the nose, height) and laid on the right (x = 1) or left side."""
        def to(s, z): w, lo, mid, hi, p = (float(v[0]) for v in self.at(s)); h = hi - mid if z > mid else mid - lo; q = w * max(0, 1 - min(1, abs(z - mid) / h) ** p) ** (1 / p); n = self.normal(s, x * q, z); return tuple(np.array((x * q, self.Y(s), z)) + n * off), tuple(n)
        self._lay(m, g, mat, to, cell)

    def top(self, m, g, mat, off=.01, cell=.2):
        """g is drawn on (metres to the right, metres from the nose) and laid on from above."""
        def to(x, s): w, lo, mid, hi, p = (float(v[0]) for v in self.at(s)); z = mid + (hi - mid) * max(0, 1 - min(1, abs(x) / w) ** p) ** (1 / p); n = self.normal(s, x, z); return tuple(np.array((x, self.Y(s), z)) + n * off), tuple(n)
        self._lay(m, g, mat, to, cell)
