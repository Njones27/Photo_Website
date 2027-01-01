"""Walls for the brick buildings of Lexington: real openings with sills and reveals, arches, cornices. A wall runs from a to b with its outside on the right."""
from models import *
from uk_paints import *
from decals import triangles, words


class Wall:
    """A flat wall. Everything is drawn on it in metres: s along it, z up, out in front of it."""
    def __init__(self, m, a, b, z0):
        self.m, self.a, self.z0 = m, np.array(a, float), z0; d = np.array(b, float) - self.a; self.L = float(np.hypot(*d)); self.d = d / self.L; self.o = np.array([self.d[1], -self.d[0]])

    def at(self, s, z, out=0.): p = self.a + self.d * s + self.o * out; return (float(p[0]), float(p[1]), float(self.z0 + z))

    def quad(self, s0, s1, z0, z1, mat, out=0.): self.m.face([self.at(s0, z0, out), self.at(s1, z0, out), self.at(s1, z1, out), self.at(s0, z1, out)], mat)

    def shape(self, g, mat, out=0.):
        for t in triangles(g): f = [self.at(u, v, out) for u, v in t]; c = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])); self.m.face(f if c[:2] @ self.o > 0 else f[::-1], mat)

    def block(self, s0, s1, z0, z1, out, mat, back=0.):
        """A bar in front of the wall: its face, its ends, its top and its underside."""
        q = lambda s, z, o: self.at(s, z, o); f = self.m.face
        f([q(s0, z0, out), q(s1, z0, out), q(s1, z1, out), q(s0, z1, out)], mat); f([q(s0, z1, out), q(s1, z1, out), q(s1, z1, back), q(s0, z1, back)], mat); f([q(s0, z0, back), q(s1, z0, back), q(s1, z0, out), q(s0, z0, out)], mat); f([q(s0, z0, back), q(s0, z0, out), q(s0, z1, out), q(s0, z1, back)], mat); f([q(s1, z0, out), q(s1, z0, back), q(s1, z1, back), q(s1, z1, out)], mat)

    def pierced(self, holes, z0, z1, mat, s0=0., s1=None, out=0.):
        """The wall with openings cut out of it."""
        g = shapely.box(s0, z0, self.L if s1 is None else s1, z1); self.shape(g.difference(shapely.union_all(holes)) if holes else g, mat, out)

    def reveal(self, hole, deep, mat, back=None, out=0.):
        """The sides of an opening, and what closes it at the back."""
        r = list(shapely.geometry.polygon.orient(hole).exterior.coords)
        for (u, v), (x, y) in zip(r, r[1:]): self.m.face([self.at(u, v, out), self.at(u, v, out - deep), self.at(x, y, out - deep), self.at(x, y, out)][::-1], mat)
        if back is not None: self.shape(hole, back, out - deep)

    def window(self, s, z, w, h, frame=WHITE, glass=GLASS, deep=.16, bars=(1, 1), arch=0., sill=None, out=0., wide=.06):
        """A window with its frame. bars: panes across and up. arch: how much its top rises. Returns the opening."""
        g = arched(s, z, w, h, arch); self.reveal(g, deep, frame if sill is None else sill, glass, out); inner = g.buffer(-wide); self.shape(g.difference(inner), frame, out - deep + .05)
        for k in range(1, bars[0]): u = s - w / 2 + w * k / bars[0]; self.shape(shapely.box(u - wide * .4, z, u + wide * .4, z + h + arch).intersection(inner), frame, out - deep + .04)
        for k in range(1, bars[1]): v = z + (h + arch * .5) * k / bars[1]; self.shape(shapely.box(s - w / 2, v - wide * .4, s + w / 2, v + wide * .4).intersection(inner), frame, out - deep + .04)
        if sill is not None: self.block(s - w / 2 - .08, s + w / 2 + .08, z - .14, z, out + .10, sill, out)
        return g

    def ring(self, hole, wide, out, mat, base=0.):
        """A band around an opening that stands out a little."""
        b = shapely.box(*hole.bounds); g = hole.buffer(wide, join_style=2).difference(hole); g = g.intersection(shapely.box(b.bounds[0] - 9, base, b.bounds[2] + 9, 99)); self.shape(g, mat, out); r = list(shapely.geometry.polygon.orient(hole.buffer(wide, join_style=2)).exterior.coords)
        for (u, v), (x, y) in zip(r, r[1:]):
            if max(v, y) > base: self.m.face([self.at(u, max(v, base), 0), self.at(x, max(y, base), 0), self.at(x, max(y, base), out), self.at(u, max(v, base), out)], mat)

    def text(self, t, s, z, tall, mat, out=.03, font=None, spread=1., deep=0.):
        for g in words(t, tall, font=font, spread=spread): g = shapely.affinity.translate(g, s, z); self.shape(g, mat, out); deep and self.reveal(g, deep, mat, None, out)


def arched(s, z, w, h, rise=0., n=10):
    """An opening whose top is flat, or part of a circle that rises `rise` over its sides."""
    if rise <= 0: return shapely.box(s - w / 2, z, s + w / 2, z + h)
    r = (w * w / 4 + rise * rise) / 2 / rise; c = z + h + rise - r; t = math.asin(min(1, w / 2 / r)); t = math.pi - t if rise > w / 2 + 1e-6 else t
    return shapely.Polygon([(s - w / 2, z), (s + w / 2, z)] + [(s + r * math.sin(a), c + r * math.cos(a)) for a in np.linspace(t, -t, n + 1)])


def walls(m, ring, z0):
    """The walls of a building whose outline runs counterclockwise."""
    ring = list(shapely.geometry.polygon.orient(shapely.Polygon(ring)).exterior.coords); return [Wall(m, a, b, z0) for a, b in zip(ring, ring[1:]) if math.dist(a, b) > .3]


def roof(m, ring, z, mat, up=.9, thick=.35, cap=PALE):
    """A flat roof behind a raised edge with a stone cap."""
    p = shapely.geometry.polygon.orient(shapely.Polygon(ring)); r = list(p.exterior.coords); i = list(shapely.geometry.polygon.orient(p.buffer(-thick, join_style=2)).exterior.coords); lid(m, i, z - up, mat)
    for a, b in zip(i, i[1:]): m.face([(*b, z - up), (*a, z - up), (*a, z), (*b, z)], mat)
    for t in triangles(p.buffer(.08, join_style=2).difference(p.buffer(-thick, join_style=2))): f = [(*q, z + .02) for q in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], cap)
    o = list(shapely.geometry.polygon.orient(p.buffer(.08, join_style=2)).exterior.coords)
    for a, b in zip(o, o[1:]): m.face([(*a, z - .22), (*b, z - .22), (*b, z + .02), (*a, z + .02)], cap)
