"""Things painted on a curved body: windows, doors, lettering. A Skin is a body with a smooth outline that is known at every point."""
import math
import bpy, numpy as np, shapely, shapely.affinity, mapbox_earcut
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

    def draw(self, m, S, n, mat, half=False):
        t = np.linspace(0, math.pi, n + 1) if half else np.linspace(0, math.tau, n + 1); w, lo, mid, hi, p = self.at(S); P = np.zeros((len(S), n + 1, 3)); c, s = np.cos(t), np.sin(t)
        for i in range(len(S)): e = 2 / p[i]; P[i, :, 0] = w[i] * np.sign(c) * np.abs(c) ** e; P[i, :, 1] = self.Y(S[i]); P[i, :, 2] = mid[i] + np.where(s > 0, hi[i] - mid[i], mid[i] - lo[i]) * np.sign(s) * np.abs(s) ** e
        N = np.zeros_like(P)
        for i in range(len(S)):
            for j in range(n + 1): N[i, j] = self.normal(S[i], P[i, j, 0], P[i, j, 2])
        k = n + 1; m.add([tuple(q) for q in P.reshape(-1, 3)], [tuple(q) for q in N.reshape(-1, 3)], [f for i in range(len(S) - 1) for j in range(n) for f in ((i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j), (i * k + j, i * k + j + 1, (i + 1) * k + j + 1))], mat)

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
