"""What every place script works with: helpers that put drawings where they stand and list them for pack.py, streets with their lamps, cars and benches, bridges and big plain buildings.
A place script is places/<id>.py: `from kit import *`, draw and place things, then `done(...)`. x is metres east, y metres north of the middle, heights are above sea level."""
import json, math, os, random, sys
import mapbox_earcut as cutter, numpy as np
import shapely, shapely.ops
from shapely import Polygon
from models import *
from cars import car, square_car
from data import CFG, P, PLACE, WORK, blocks, dem, load, name

rnd = random.Random(7); z = lambda x, y: float(np.ravel(dem(x, y))[0]); SPOTS = [(s["x"], s["y"]) for s in P["spots"]]; near = lambda x, y: min(math.hypot(x - a, y - b) for a, b in SPOTS)
OUT, GONE = [], []                                                            # models, and [x, y, metres] where plain blocks make room
AREAS = []                                                                    # outlines of blocks that a model replaces
cars = []                                                                     # places on bridges for cars: (x, y, heading, height)
pt = lambda a: (a["g"].centroid.x, a["g"].centroid.y)


def turned(m, deg):
    """The drawing turned so that a front at heading `deg` faces north, as the format asks."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); m.v = [(x * c - y * s, x * s + y * c, h, nx * c - ny * s, nx * s + ny * c, nz, mat) for x, y, h, nx, ny, nz, mat in m.v]; return m


def one(name, x, y, h, yaw, big, small, front=0, **k):
    OUT.append(dict(file=finish(turned(big, front), name, ground=0, **k), lite=finish(turned(small, front), name + "-lite", ground=0, n=24), x=round(x, 2), y=round(y, 2), z=round(h, 2), yaw=yaw))


def many(name, spots, big, small=None, few=None, hd=False, **k):
    """spots: [(x, y, yaw, size, height above the ground)]. few: how many of them a phone draws."""
    if not spots: return
    r = [[round(x, 2), round(y, 2), round(yaw % 360, 1), round(s, 3), round(h, 2)] for x, y, yaw, s, h in spots]; f = finish(big, name, ground=0, **k)
    if few is None or few >= len(r):
        OUT.append(dict(file=f, at=r) | (dict(hd=True) if hd else dict(lite=finish(small, name + "-lite", ground=0, n=24, dim=k.get("dim", 1.))) if small else {}))
    else: OUT.extend([dict(file=f, at=r[:few]), dict(file=f, at=r[few:], hd=True)])


def world(name, m, big=False, soft=0, yaw=0, **k):
    """A drawing in the place's own metres and heights above sea level. yaw: which way it is turned when it is put back, for paving."""
    V = np.array(m.v); c = (V[:, :2].min(0) + V[:, :2].max(0)) / 2; C, S = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); back = lambda x, y: (x * C - y * S, x * S + y * C); m.v = [(*back(x - c[0], y - c[1]), h, *back(nx, ny), *r) for x, y, h, nx, ny, *r in m.v]
    OUT.append(dict(file=finish(m, name, **k), at=[[round(float(c[0]), 2), round(float(c[1]), 2), round(yaw, 3), 1, 0]], level=True) | (dict(hd=True) if big else {}))


def rail(m, a, b, z0, z1, w, mat):
    """A straight wall from a to b."""
    d = np.array(b) - a; l = np.hypot(*d); n = np.array([-d[1], d[0]]) / l * w / 2; m.prism([tuple(p) for p in (np.array(a) - n, np.array(b) - n, np.array(b) + n, np.array(a) + n)], z0, z1, mat)


def loft(m, rows, mat, flip=False):
    """Quads between neighbouring rows of points."""
    for A, B in zip(rows, rows[1:]):
        for k in range(len(A) - 1): f = [A[k], A[k + 1], B[k + 1], B[k]]; m.face([tuple(map(float, p)) for p in (f[::-1] if flip else f)], mat)



def sheet(m, g, h, mat, down=0., cell=0):
    """A flat floor in the shape of g, with sides."""
    for part in getattr(g, "geoms", [g]):
        o = shapely.geometry.polygon.orient(part); rings = [np.array(r_.coords)[:-1] for r_ in (o.exterior, *o.interiors)]; V = np.concatenate(rings); T_ = cutter.triangulate_float64(V, np.cumsum([len(r_) for r_ in rings]).astype(np.uint32)).reshape(-1, 3)
        for t in T_: f = [(*V[k], h) for k in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)
        if down:
            for r_ in rings:
                for p, q in zip(r_, np.roll(r_, -1, 0)): m.face([(*p, h - down), (*q, h - down), (*q, h), (*p, h)], mat)


def slab(m, a, b, w, lift, mat, n=9, deep=.5):
    """A strip of stone that follows the ground from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.hypot(*(b - a)); s = np.array([-d[1], d[0]]) * w / 2; q = [a + (b - a) * t for t in np.linspace(0, 1, n)]; h = [z(*p) + lift for p in q]
    for p, r, u, v in zip(q, q[1:], h, h[1:]):
        m.face([(*(p - s), u), (*(r - s), v), (*(r + s), v), (*(p + s), u)], mat)
        for e, g, c, f in ((p - s, r - s, u, v), (r + s, p + s, v, u)): m.face([(*e, c - deep), (*g, f - deep), (*g, f), (*e, c)], mat)
    for p, h_, k in ((a, h[0], -1), (b, h[-1], 1)): m.face([(*(p - s * k), h_ - deep), (*(p + s * k), h_ - deep), (*(p + s * k), h_), (*(p - s * k), h_)], mat)


def bridge(a, span, arch=False, mat=PALE, high=9., rails=PALE, deck=True, lanes=2, thick=1.7, steel=False, fine=False):
    g = a["g"]; g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g; q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]
    e0, e1 = ((q[0] + q[1]) / 2, (q[2] + q[3]) / 2) if np.hypot(*(q[1] - q[0])) < np.hypot(*(q[2] - q[1])) else ((q[1] + q[2]) / 2, (q[3] + q[0]) / 2); d = e1 - e0; L = np.hypot(*d); d /= L; o = np.array([-d[1], d[0]]); n = max(6, round(L / 14)); S = []
    for k in range(n + 1):
        t = .004 + .992 * k / n; c = e0 + d * L * t; cut_ = g.intersection(shapely.LineString([c - o * 90, c + o * 90]))
        if cut_.is_empty: continue
        part = max(cut_.geoms, key=lambda s: s.length) if hasattr(cut_, "geoms") else cut_; u = sorted(float((np.array(p) - c) @ o) for p in part.coords); S.append((t, c + o * u[0], c + o * u[-1]))
    wide = np.median([np.hypot(*(l - r)) for _, l, r in S]); S = [(t, (l + r) / 2, l, r) for t, l, r in S]; m = Mesh(); ends = [max(z(*S[0][1]), 2.6), max(z(*S[-1][1]), 2.6)]
    H = lambda t: ends[0] + (ends[1] - ends[0]) * t + (max(high, max(ends)) - (ends[0] + (ends[1] - ends[0]) * t)) * min(1, min(t, 1 - t) / .22) ** .7 * (1 if high > max(ends) else 0) + .12
    top = [[(*l, H(t)), (*(l * .5 + r * .5), H(t) + .12), (*r, H(t))] for t, c, l, r in S]; loft(m, top, ASPHALT if deck else GRANITE, flip=False)
    for side in (2, 3):
        s_ = -1 if side == 2 else 1; E = [s[side] for s in S]; T = [s[0] for s in S]
        for (t0, p), (t1, r) in zip(zip(T, E), zip(T[1:], E[1:])):
            if arch: continue
            f = [(*p, H(t0) - .55), (*r, H(t1) - .55), (*r, H(t1) + .25), (*p, H(t0) + .25)]; m.face(f if s_ < 0 else f[::-1], mat); g0, g1 = p - o * s_ * .9, r - o * s_ * .9
            f = [(*g0, H(t0) - thick), (*g1, H(t1) - thick), (*g1, H(t1) - .5), (*g0, H(t0) - .5)]; m.face(f if s_ < 0 else f[::-1], DARK if steel else WEATHERED); f = [(*g0, H(t0) - .55), (*g1, H(t1) - .55), (*r, H(t1) - .55), (*p, H(t0) - .55)]; m.face(f if s_ < 0 else f[::-1], mat)
            q = r - p; l_ = np.hypot(*q); q = q / l_
            for k in range(int(l_ / 2.8) if fine else 0):    # posts of the railing, and the ribs of the girder below them
                w = p + q * 2.8 * (k + .5); h = H(t0 + (t1 - t0) * 2.8 * (k + .5) / l_); inn = -o * s_
                for half, lo, hi, a_ in ((.05, h + .25, h + 1.2, w + inn * .1),) + (((.07, h - thick, h - .55, w + inn * .74),) if steel else ()): f = [(*(a_ - q * half), lo), (*(a_ + q * half), lo), (*(a_ + q * half), hi), (*(a_ - q * half), hi)]; m.face(f if s_ < 0 else f[::-1], rails); half <.06 and m.face(f[::-1] if s_ < 0 else f, rails)
            for lo, hi in ((1.12, 1.22), (.68, .74)) if fine else (): f = [(*p, H(t0) + lo), (*r, H(t1) + lo), (*r, H(t1) + hi), (*p, H(t0) + hi)]; m.face(f, rails); m.face(f[::-1], rails)
        for (t0, p), (t1, r) in zip(zip(T, E), zip(T[1:], E[1:])):       # walk and parapet
            if fine: continue
            i0, i1 = p - o * s_ * 2.2, r - o * s_ * 2.2
            if deck and wide > 14: f = [(*p, H(t0) + .25), (*r, H(t1) + .25), (*i1, H(t1) + .29), (*i0, H(t0) + .29)]; m.face(f if s_ < 0 else f[::-1], PALE); f = [(*i0, H(t0) - .1), (*i1, H(t1) - .1), (*i1, H(t1) + .29), (*i0, H(t0) + .29)]; m.face(f[::-1] if s_ < 0 else f, PALE)
            for w, inn in ((0, 0), (.35, 1)):
                a_, b_ = p - o * s_ * w, r - o * s_ * w; f = [(*a_, H(t0) + .2), (*b_, H(t1) + .2), (*b_, H(t1) + 1.15), (*a_, H(t0) + 1.15)]; m.face(f if (s_ < 0) != bool(inn) else f[::-1], rails)
            a_, b_ = p - o * s_ * .35, r - o * s_ * .35; f = [(*p, H(t0) + 1.15), (*r, H(t1) + 1.15), (*b_, H(t1) + 1.15), (*a_, H(t0) + 1.15)]; m.face(f if s_ < 0 else f[::-1], rails)
    for A, B_ in zip(S, S[1:]): f = [(*A[2], H(A[0]) - thick), (*A[3], H(A[0]) - thick), (*B_[3], H(B_[0]) - thick), (*B_[2], H(B_[0]) - thick)]; arch or m.face(f, mat)
    at = lambda t: next(((A[1] + (B_[1] - A[1]) * f, A[2] + (B_[2] - A[2]) * f, A[3] + (B_[3] - A[3]) * f) for A, B_ in zip(S, S[1:]) if A[0] - 1e-9 <= t <= B_[0] + 1e-9 for f in [(t - A[0]) / (B_[0] - A[0])]), S[-1][1:])
    spans = max(2, round(L / span)); t0, t1 = S[0][0], S[-1][0]
    for k in range(spans + (0 if arch else -1)):
        if arch:                                             # stone arches, their undersides and piers
            u0, u1 = t0 + (t1 - t0) * k / spans, t0 + (t1 - t0) * (k + 1) / spans; N = 14; pier = .10; rows = []
            for j in range(N + 1):
                f = j / N; u = u0 + (u1 - u0) * (pier + (1 - 2 * pier) * f); spring = .8; crown = H((u0 + u1) / 2) - 1.6; zz = spring + (crown - spring) * math.sin(math.pi * f) ** .62; c, l, r = at(u); rows.append((u, l, r, zz))
            for A, B_ in zip(rows, rows[1:]):
                for i, s_ in ((1, -1), (2, 1)): f = [(*A[i], A[3]), (*B_[i], B_[3]), (*B_[i], H(B_[0]) + .25), (*A[i], H(A[0]) + .25)]; m.face(f if s_ < 0 else f[::-1], mat)
                f = [(*A[1], A[3]), (*A[2], A[3]), (*B_[2], B_[3]), (*B_[1], B_[3])]; m.face(f, mat)
            for ua, ub in ((u0, u0 + (u1 - u0) * pier), (u1 - (u1 - u0) * pier, u1)):
                (c0, l0, r0), (c1, l1, r1) = at(ua), at(ub); hh = H(ua) + .25; e = o * 1.1
                m.prism([tuple(p) for p in (l0 - e * 0, l1 - e * 0, r1 + e * 0, r0 + e * 0)][::1] if np.cross(np.append(l1 - l0, 0), np.append(r1 - l1, 0))[2] > 0 else [tuple(p) for p in (r0, r1, l1, l0)], -4, hh - .05, mat)
        else:
            u = t0 + (t1 - t0) * (k + 1) / spans; c, l, r = at(u); w = np.hypot(*(l - r)) / 2 - 1.2; e = d * 1.0; ccw = lambda f: f if np.cross(np.append(np.subtract(f[1], f[0]), 0), np.append(np.subtract(f[2], f[1]), 0))[2] > 0 else f[::-1]; slab = lambda a_, b_, v: ccw([tuple(p) for p in (c + o * a_ - d * v, c + o * a_ + d * v, c + o * b_ + d * v, c + o * b_ - d * v)]); top_ = H(u) - thick
            if steel: m.prism(ccw([tuple(p) for p in (c - o * (w + 2.2), c - o * w - d * 1.3, c + o * w - d * 1.3, c + o * (w + 2.2), c + o * w + d * 1.3, c - o * w + d * 1.3)][::1]), -4, top_ - .6, WARM, scale=.9); m.prism(slab(-w * .95, w * .95, 1.35), top_ - .6, top_, WARM, bottom=True)      # stone piers with a cutwater at each end
            else:
                m.prism(slab(-w, w, .9), top_ - 1.3, top_, mat, bottom=True); count = max(2, round(w / 3.6))
                for q in range(count): a_ = -w + 1.2 + (2 * w - 2.4) * q / (count - 1); m.lathe([(.8, 1.2), (.8, top_ - 1.3)], 10, mat, *(c + o * a_))
                m.prism(slab(-w - .4, w + .4, 1.5), -4, 1.3, mat)
    if deck:
        for j in range(1, lanes):
            f_ = j / lanes; solid = lanes > 3 and j == lanes // 2
            for i in range(int(L / 12)):
                u = t0 + (t1 - t0) * (i + .2) / int(L / 12); c, l, r = at(u); w = l + (r - l) * (.09 + .82 * f_); h = H(u) + .10 + .10 * (1 - abs(f_ - .5) * 2); q0, q1 = w - d * (6 if solid else 1.8), w + d * (6 if solid else 1.8); t2 = 6 / L; h0, h1 = H(max(0, u - t2 * (1 if solid else .3))) + h - H(u), H(min(1, u + t2 * (1 if solid else .3))) + h - H(u); m.face([(*(q0 - o * .09), h0), (*(q1 - o * .09), h1), (*(q1 + o * .09), h1), (*(q0 + o * .09), h0)], WHITE)
        for i in range(int(L / 32)):
            u = rnd.uniform(.1, .9); c, l, r = at(u); j = rnd.randrange(lanes); w = l + (r - l) * (.09 + .82 * (j + .5) / lanes); two = lanes > 3; way = d if (j < lanes / 2 or not two) else -d; cars.append((*w, math.degrees(math.atan2(*(way if not two else -way if False else way))), H(u) + .17))
    return m, a



def drawn(file, a, h, style):
    p = shapely.Polygon(outline(a["g"], 0, .5)); c = p.centroid; low = float(np.percentile([z(*q) for q in p.exterior.coords], 15)); q = shapely.affinity.translate(p, -c.x, -c.y); AREAS.append([[round(v, 1) for v in k] for k in a["g"].simplify(.5).exterior.coords] if a["g"].geom_type == "Polygon" else [[round(v, 1) for v in k] for k in p.exterior.coords])
    OUT.append(dict(file=finish(hall(q, h, style), file, longest=16, reach=9, ground=0, n=16), lite=finish(hall(q, h, style, False), file + "-lite", ground=0, reach=9, n=12), at=[[round(c.x, 2), round(c.y, 2), 0, 1, round(low, 2)]], level=True))


def spread(L, gap, cap):
    out = []
    for p in sorted(L, key=lambda p: near(*p[:2])):
        if len(out) < cap and all(math.hypot(p[0] - q[0], p[1] - q[1]) > gap for q in out): out.append(p)
    return out


flags = lambda a: [v for f in (a.get("road_flags") or []) for v in f["values"]]


def open_view(x, y):
    """Nothing tall stands in front of a picture."""
    for s in P["spots"]:
        d = math.hypot(x - s["x"], y - s["y"]); turn = abs((math.degrees(math.atan2(x - s["x"], y - s["y"])) - s["yaw"] + 540) % 360 - 180)
        if d < 60 and turn < max(s["hfov"] / 2 + 6, 24) or d < 260 and turn < s["hfov"] / 2 + 2: return False
    return True


def along(L, gap, off, reach_):
    for a in L:
        g = a["g"]
        if near(g.centroid.x, g.centroid.y) > reach_ or set(flags(a)) & {"is_bridge", "is_tunnel", "is_indoor"}: continue
        for s in np.arange(gap * .4, g.length, gap): p, q = g.interpolate(s), g.interpolate(min(s + 1, g.length)); w = math.atan2(q.x - p.x, q.y - p.y); yield p.x + off * math.cos(w), p.y - off * math.sin(w), math.degrees(w)


def face_path(foot, x, y): p = shapely.Point(x, y); g = min(foot, key=lambda a: a["g"].distance(p))["g"]; q = g.interpolate(g.project(p)); return math.degrees(math.atan2(q.x - x, q.y - y))


def curbs(reach=110, high=.13, wide=.28, mat=PALE, off=None):
    """Real curbs along the streets around every spot, where the drawn ones would be seen up close."""
    from paths import make
    road = shapely.union_all([g for g in make()[0] if near(g.centroid.x, g.centroid.y) < reach + 400]).buffer(.6).buffer(-.6); land = shapely.union_all([shapely.Point(p).buffer(reach) for p, s in zip(SPOTS, P["spots"]) if not s.get("sky") and s["z"] - z(*p) < 30]); land = land.difference(off) if off is not None else land
    if road.is_empty or land.is_empty: return
    m = Mesh(); g = shapely.line_merge(road.boundary.simplify(.04).intersection(land))
    for line in getattr(g, "geoms", [g]):
        if line.length < 3: continue
        n = max(1, round(line.length / 2.6)); at = sorted({0., line.length, *(line.length * k / n for k in range(n + 1)), *(line.project(shapely.Point(c)) for c in line.coords)}); q = np.array([line.interpolate(s).coords[0] for s in at]); q = q[np.r_[True, np.hypot(*np.diff(q, axis=0).T) > .05]]
        if len(q) < 2: continue
        d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; o = np.column_stack([-d[:, 1], d[:, 0]]); mid = len(q) // 2; o = o if not road.contains(shapely.Point(q[mid] + o[mid] * .3)) else -o; flip = np.cross(np.append(d[mid], 0), np.append(o[mid], 0))[2] < 0
        rows = [[(*(p + e * a), z(*p) + h) for a, h in ((-.02, -.25), (.0, high - .025), (.03, high), (wide - .03, high), (wide, high - .02), (wide, -.25))] for p, e in zip(q, o)]; loft(m, rows, mat, flip=flip)
        if len(m.v) > 42000: break
    if m.v: world("curbs", m, longest=0, n=12, reach=1.2)


def street_life(reach=420, lamps=True, benches=True, traffic=True, off=None, curb=True, verge=None):
    """Curbs, lamps and benches along the paths, lamps and cars along the streets, near where he stood and never in front of his pictures. off: a shape to keep clear. verge: a shape where no lamp stands, such as the middle of the streets, which the paths cross."""
    dry = lambda p: verge is None or not verge.contains(shapely.Point(p[:2]))
    I = load("infrastructure"); W = [a for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString"]; foot = [a for a in W if a["class"] in ("footway", "path", "cycleway", "pedestrian")]; road = [a for a in W if a["class"] in ("primary", "secondary", "tertiary", "residential", "unclassified", "trunk", "motorway")]
    wet = [Polygon(w["ring"]).buffer(1) for w in P.get("pools") or [] if len(w["ring"]) > 3 and Polygon(w["ring"]).is_valid]; solid = [shapely.Polygon(p) for _, p in blocks() if len(p) > 2 and near(*p.mean(0)) < reach * 1.6]; shut = shapely.union_all(wet + [g.buffer(.4) for g in solid if g.is_valid] + ([off] if off is not None else [])); shapely.prepare(shut); free = lambda p: not shut.contains(shapely.Point(p[:2])) and near(*p[:2]) > 3.5
    if curb: curbs(off=off)
    if lamps:
        L = [(*pt(a), 0.) for a in I if a["class"] == "street_lamp" and near(*pt(a)) < reach * 2]; many("globe-lamp", [(x, y, w, 1, 0) for x, y, w in spread([p for p in L + list(along(foot, 34, 2.6, reach)) if free(p) and dry(p) and open_view(*p[:2])], 24, reach)], globe_lamp(False), few=110)
        many("road-lamp", [(x, y, w - 90, 1, 0) for x, y, w in spread([p for p in along(road, 46, 6.5, reach * 1.6) if free(p) and dry(p) and open_view(*p[:2])], 34, 160)], road_lamp(False), few=50)
    if benches and foot: many("bench", [(x, y, face_path(foot, x, y), 1, 0) for x, y, _ in spread([(*pt(a), 0.) for a in I if a["class"] == "bench" and near(*pt(a)) < reach], 3, 240)], bench(), few=60)
    if traffic:
        S = [(x, y, w, .06) for x, y, w in spread([p for p in along([a for a in road if a["class"] != "residential"], 13, 1.9, reach * 3) if rnd.random() < .45 and free(p) and near(*p[:2]) > 8], 9, 420)]; rnd.shuffle(S); rnd.shuffle(cars); i = j = 0; r1 = lambda v: [round(q, 2) for q in v]
        for n, (c, share) in enumerate(((WHITE, .3), (DARK, .3), (BRIGHT, .25), (RED, .15))):
            n1, n2 = int(len(S) * share), int(len(cars) * share); at = sorted(S[i:i + n1], key=lambda p: near(*p[:2])); up = cars[j:j + n2]; i += n1; j += n2; few = len(at) // 4
            if not at and not up: continue
            plain, best = finish(car(c, False), f"car-{n}", ground=0), finish(car(c), f"car-{n}-near", ground=0); put = lambda L: [r1((x, y, w % 360, 1, h)) for x, y, w, h in L]
            OUT.extend(m for m in (dict(file=best, lite=plain, at=put(at[:few])), dict(file=plain, at=put(at[few:]), hd=True), dict(file=plain, at=put(up), level=True)) if m["at"])
    print("roads", len(road), "paths", len(foot))


def done(flights=(), stand=None, plants=None, files=(), keep=None, spots=None):
    """Writes the lists for pack.py. flights: `rich.flights`. stand: {spot id: what changes there}. plants: grove (trees planted by hand: [x, y, height, width, ground]), clear (outlines without trees), beds, pools, mural.
    spots: a new list of spots, in place of the old one.
    files: more files in WORK that belong to the models, such as an aircraft's skin. keep: names of format 2 landmarks to leave as they were; all of them that were not drawn again when left out."""
    drawn_ = {m["file"].split("/")[-1] for m in OUT}; old = [m for m in P.get("models") or [] if (m["file"].split("/")[-1] not in drawn_ if keep is None else m["file"].split("/")[-1][:-4] in keep)]
    json.dump([*old, *OUT], open(WORK + "/models.json", "w"), separators=(",", ":")); json.dump(dict(near=GONE, areas=AREAS), open(WORK + "/gone.json", "w")); json.dump(dict(flights=list(flights), stand=stand or {}, plants=plants or {}, files=list(files), spots=spots), open(WORK + "/extras.json", "w"))
    print(len(OUT), "models,", len(json.dumps(OUT)) // 1024, "KB of list")
