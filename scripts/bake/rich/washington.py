"""Puts the finished models where they stand in Washington and lists them for pack.py: python3 scripts/bake/rich/washington.py
Places come from Overture Maps (OpenStreetMap); heights from the terrain of the place. Writes models.json, credit.json and gone.json (blocks a model replaces)."""
import json, math, random, sys
import shapely, shapely.ops
from models import *
from data import P, WORK, dem, load, name

rnd = random.Random(7); z = lambda x, y: float(np.ravel(dem(x, y))[0]); SPOTS = [(s["x"], s["y"]) for s in P["spots"]]; near = lambda x, y: min(math.hypot(x - a, y - b) for a, b in SPOTS)
OUT, GONE = [], []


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
        OUT.append(dict(file=f, at=r) | (dict(hd=True) if hd else dict(lite=finish(small, name + "-lite", ground=0, n=24)) if small else {}))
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


# ---- the great memorials
for q in P["models"]:
    n = q["file"].split("/")[-1][:-4]
    if n == "monument": one(n, q["x"], q["y"], q["z"], 0, monument(), monument(False), longest=12, reach=20)
    if n == "lincoln": one(n, q["x"], q["y"], q["z"], 90, lincoln(), lincoln(False), front=90, longest=4.2)
    if n in ("jefferson", "capitol"):
        import landmarks
        a = turned(getattr(landmarks, n)(), q["yaw"]); f = finish(a, n, longest=5 if n == "capitol" else 3.2, ground=0, reach=18); OUT.append(dict(file=f, lite=q["file"], x=q["x"], y=q["y"], z=q["z"], yaw=q["yaw"]))

I = load("infrastructure"); B = load("building"); pt = lambda a: (a["g"].centroid.x, a["g"].centroid.y); of = lambda k: [a for a in I if a["class"] == k]

# ---- the lodge beside the Monument
one("lodge", 226.8, 1051.7, min(z(x, y) for x in (221, 232.6) for y in (1045, 1058.4)) + .25, 0, lodge(), lodge(False), longest=3, reach=6); GONE.append([227, 1051.7, 9])

# ---- World War II Memorial
ring = [(a, pt(a)) for a in B if 0 < a["g"].area < 6 and math.hypot(pt(a)[0] + 392, pt(a)[1] - 1043) < 75]; mid = np.mean([p for _, p in ring], 0); print("pillars", len(ring))
many("ww2-pillar", [(x, y, math.degrees(math.atan2(mid[0] - x, mid[1] - y)), 1, 0) for _, (x, y) in ring], pillar(), pillar(False)); many("ww2-arch", [(-390.8, 989, 0, 1, 0), (-393, 1098.5, 180, 1, 0)], pavilion(), pavilion(False))
GONE += [[round(x, 1), round(y, 1), 2] for _, (x, y) in ring] + [[-390.8, 989, 9], [-393, 1098.5, 9]]

# ---- Korean War Veterans Memorial: nineteen soldiers crossing a field toward the pool, and the wall beside them
men = sorted(p for p in map(pt, of("artwork")) if -1042 < p[0] < -990 and 856 < p[1] < 886); print("soldiers", len(men))
for k in range(3): many(f"soldier-{k}", [(x, y, 98 + rnd.uniform(-16, 16), 1 + rnd.uniform(-.03, .03), .1) for x, y in men[k::3]], soldier(k), soldier(k, False), n=64, reach=3)
m = Mesh(); a, b = (-1041.8, 853.2), (-991.6, 853.8); h = min(z(*a), z(*b)); rail(m, a, b, h - 1, h + 2.5, .4, GRANITE); a, b = (-1042.3, 902.5), (-995.8, 869.4); rail(m, a, b, z(*a) - 1, z(*a) + .45, .6, GRANITE)
c = [(-977 + 11 * math.cos(t), 858 + 11 * math.sin(t)) for t in np.linspace(0, TAU, 33)]
for p, q in zip(c, c[1:]): rail(m, p, q, z(-977, 858) - 1, z(-977, 858) + .4, .8, GRANITE)
for a, b in (((-1040, 860.6), (-994, 858.6)), ((-1041, 867.2), (-995.4, 862.4)), ((-1041.5, 874.6), (-997.5, 866.2)), ((-1041.8, 884), (-1002, 870.6))):       # strips of granite the patrol walks across
    q = [np.array(a) + (np.array(b) - a) * t for t in np.linspace(0, 1, 9)]
    for u, v in zip(q, q[1:]): rail(m, u, v, min(z(*u), z(*v)) - .5, max(z(*u), z(*v)) + .07, .62, PALE)
world("korean-walls", m, longest=4)
STAND = {"dc-korean-memorial": dict(x=-994.2, y=867.2, z=round(z(-994.2, 867.2) + 1.62, 2), yaw=254, pitch=2, expose=1.75), "dc-three-servicemen": dict(expose=1.9)}                                             # where the photo of the soldiers was taken: they come toward it
GROVE = [(-1009.5, 870.8, 9.5, 8), (-1016, 874.6, 10, 8.5), (-1023.5, 879.6, 9.5, 8), (-1031.5, 884.6, 10, 8.5), (-1008, 855.4, 9.5, 7.5), (-1016.5, 855.6, 10, 8), (-1025, 855.8, 9.5, 8), (-1033.5, 856, 10, 8.5), (-1045, 860, 10.5, 9), (-1046.5, 868, 10, 8.5), (-1047, 876.5, 10.5, 9), (-1046, 885, 10, 8.5)]   # the lindens around them
s = next(s for s in P["spots"] if s["id"] == "dc-three-servicemen"); t = math.radians(s["yaw"]); GROVE += [(s["x"] + d * math.sin(t + a), s["y"] + d * math.cos(t + a), h, w) for d, a, h, w in ((21, -.33, 11, 9), (24, -.10, 12, 10), (22, .16, 11, 9.5), (26, .36, 12, 10), (31, .02, 13, 11), (31, -.24, 13, 11), (32, .24, 13, 11))]                    # and the trees behind the three
BEDS = [[(-1042, 854.6), (-991.6, 855.2), (-996.4, 867.6), (-1042.2, 900.4)], [(round(s["x"] + d * math.sin(t + a), 1), round(s["y"] + d * math.cos(t + a), 1)) for d, a in ((7.2, -.32), (7.2, .32), (8.9, .30), (8.9, -.30))]]
json.dump(dict(grove=[[round(x, 2), round(y, 2), h, w, round(z(x, y), 2)] for x, y, h, w in GROVE], beds=BEDS), open(WORK + "/plants.json", "w"))

# ---- The Three Servicemen, facing the wall
s = next(s for s in P["spots"] if s["id"] == "dc-three-servicemen"); t = math.radians(s["yaw"]); many("servicemen", [(s["x"] + 11 * math.sin(t), s["y"] + 11 * math.cos(t), s["yaw"] + 180 + 12, 1.05, .1)], servicemen(), servicemen(False), n=64, reach=4)

# ---- Vietnam Veterans Memorial: polished black granite in two arms, a lawn that comes down behind it, a stone walk before it
line = [np.array(p) for p in ((-1068.8, 1199.6), (-1015.0, 1252.7), (-941.3, 1239.5))]; apex = line[1]; there = None
for arm, end in ((0, line[0]), (1, line[2])):
    m = Mesh(); d = end - apex; L = np.hypot(*d); d = d / L; back = np.array([-d[1], d[0]]); back = back if back[1] > 0 else -back; n = 74 if arm else 74
    ts = np.linspace(0, 1, 40); walk = np.array([max(z(*(apex + d * L * t - back * w)) for w in (0, 1.6, 2.6, 3.7)) + .14 for t in ts]); low = lambda t: float(np.interp(t, ts, walk)); up = lambda t: low(t) + .25 + 2.95 * (1 - t); q3 = lambda t, w, h: (*(apex + d * L * t - back * w), h); quad = lambda f, mat, want: m.face(f if np.dot(np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0])), want) > 0 else f[::-1], mat); out = (*-back, 0); sky = (0, 0, 1)
    for k in range(n):                                       # one panel after the other, each a little lower than the last
        t0, t1 = k / n, (k + 1) / n; b0, b1 = t0 + .0004, t1 - .0004; top = up(t0); quad([q3(b0, 0, low(t0) - .2), q3(b1, 0, low(t1) - .2), q3(b1, 0, top), q3(b0, 0, top)], GRANITE, out); quad([q3(t0, 0, top), q3(t1, 0, top), q3(t1, -.3, top), q3(t0, -.3, top)], GRANITE, sky)
        quad([q3(t0, -.03, low(t0) - .1), q3(t1, -.03, low(t1) - .1), q3(t1, -.03, up(t1) - .02), q3(t0, -.03, up(t0) - .02)], DARK, out)      # the shadow in the joints
        lay = lambda w0, h0, w1, h1, mat, want: quad([q3(t0, w0, low(t0) + h0), q3(t1, w0, low(t1) + h0), q3(t1, w1, low(t1) + h1), q3(t0, w1, low(t0) + h1)], mat, want)
        lay(.07, -.1, .07, .05, HONED, out); lay(0, .05, .07, .05, HONED, sky); lay(.07, -.06, .27, -.06, HONED, sky)      # the foot of the wall and the gutter
        lay(.27, -.06, .27, .12, HONED, tuple(-c for c in out)); lay(.27, .12, .30, .14, HONED, sky); lay(.30, .14, .45, .14, HONED, sky); lay(.45, .14, .48, .11, HONED, sky); lay(.48, .11, .48, .0, HONED, out)      # a curb of dark granite, its edges taken off
        for w0, w1, mat in ((.48, .72, SETTS), (.72, 1.4, SETTS), (1.4, 2.35, SETTS), (2.35, 3.4, HONED), (3.4, 3.7, SETTS)): lay(w0, .02, w1, .02, mat, sky)      # the walk: rows of granite blocks, smooth slabs further out, blocks again at the lawn
        lay(3.7, .02, 3.72, -.9, HONED, out)
        for _ in range(27): rnd.uniform(0, 1), rnd.choice("abcd")      # keeps the cars and planes below where they were
    rows = []
    for w in (.3, 3, 7, 12, 18, 24): rows.append([q3(t, -w, up(t) - .03 + (z(*(apex + d * L * t + back * w)) - .4 - up(t)) * ((w - .3) / 23.7) ** 1.4) for t in np.linspace(0, 1, 20)])
    for A_, B_ in zip(rows, rows[1:]):
        for k in range(19): quad([A_[k], A_[k + 1], B_[k + 1], B_[k]], HEDGE, sky)
    if arm: c = q3(.035, 1.75, low(.035) + 1.55); there = dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), z=round(c[2], 2), yaw=94, pitch=0, wall=[float(v) for v in (*apex, *end)])   # wall: a mirror of polished stone, from one end to the other
    world(f"vietnam-wall-{'we'[arm]}", m, yaw=math.degrees(math.atan2(-d[1], d[0])), reach=5, n=32)      # turned along its arm, which is how the walk is laid
print("stand", there); json.dump(STAND | {"dc-vietnam-wall": there}, open(WORK + "/stand.json", "w"))

# ---- the stone edge of the Reflecting Pool
from shapely import Polygon
m = Mesh()
for w in P["pools"]:
    r = np.array(w["ring"]); c = r.mean(0)
    if len(r) > 3 and -1080 < r[:, 0].min() and r[:, 0].max() < -420 and 980 < c[1] < 1080:
        q = Polygon(r).simplify(.6); inner = q.buffer(.05, join_style=2); outer = q.buffer(1.5, join_style=2); a = np.array(inner.exterior.coords); b = np.array(outer.exterior.coords); top = w["z"] + .38
        for ring_, lo, hi, flip in ((a, w["z"] - 1, top, True), (b, w["z"] - 1.5, top, False)):
            for p, s in zip(ring_, ring_[1:]):
                f = [(*p, lo), (*s, lo), (*s, hi), (*p, hi)]; ccw = Polygon(ring_).exterior.is_ccw; m.face(f if ccw != flip else f[::-1], WARM)
        import mapbox_earcut as cutter
        o = shapely.geometry.polygon.orient(outer.difference(inner)); V = np.concatenate([np.array(r_.coords)[:-1] for r_ in (o.exterior, *o.interiors)]); E = np.cumsum([len(r_.coords) - 1 for r_ in (o.exterior, *o.interiors)]); T = cutter.triangulate_float64(V, E.astype(np.uint32)).reshape(-1, 3)
        for t in T:
            f = [(*V[k], top) for k in t]; f = f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1]; m.face(f, WARM)
        print("coping", w["z"], len(r))
if m.v: world("pool-edge", m)

# ---- bridges over the river
cars = []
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


by = {name(a): a for a in I if a["class"] == "bridge" and a["g"].area > 1500 and name(a)}; low = dict(ground=0.24)
for nm, args in {"Arlington Memorial Bridge": dict(span=73, arch=True, mat=WARM, rails=WARM, high=11, lanes=6), "Key Bridge": dict(span=62, arch=True, mat=PALE, high=22, lanes=6), "Long Bridge": dict(span=33, mat=DARK, rails=DARK, high=7.2, deck=False, thick=2.3, steel=True, fine=True), "Charles R. Fenwick Bridge": dict(span=60, high=9.2, deck=False, thick=2.1, fine=True), "Arland D. Williams Junior Memorial Bridge": dict(span=43, high=8.2, lanes=4), "George Mason Memorial Bridge": dict(span=43, high=8.4, lanes=4), "Rochambeau Bridge": dict(span=43, high=8.2, lanes=4), "Theodore Roosevelt Bridge": dict(span=58, high=11, lanes=6), "Francis Case Memorial Bridge": dict(span=52, high=12, lanes=6), "Kutz Bridge": dict(span=26, arch=True, mat=WARM, rails=WARM, high=6.2, lanes=6)}.items():
    a = by.get(nm) or next((by[k] for k in by if k.startswith(nm[:18])), None)
    if a is None: print("no", nm); continue
    m, _ = bridge(a, **args); world("bridge-" + nm.split()[0].lower(), m, longest=22, reach=9, n=32, **low)

# ---- the airport: control tower and parked airliners
T = (-668, -2821); many("dca-tower", [(*T, 20, 1, 0)], tower(), tower(False)); GONE.append([*T, 14])
AREAS = []                                                                    # outlines of blocks that a model replaces
def drawn(file, a, h, style):
    p = shapely.Polygon(outline(a["g"], 0, .5)); c = p.centroid; low = float(np.percentile([z(*q) for q in p.exterior.coords], 15)); q = shapely.affinity.translate(p, -c.x, -c.y); AREAS.append([[round(v, 1) for v in k] for k in a["g"].simplify(.5).exterior.coords] if a["g"].geom_type == "Polygon" else [[round(v, 1) for v in k] for k in p.exterior.coords])
    OUT.append(dict(file=finish(hall(q, h, style), file, longest=16, reach=9, ground=0, n=16), lite=finish(hall(q, h, style, False), file + "-lite", ground=0, reach=9, n=12), at=[[round(c.x, 2), round(c.y, 2), 0, 1, round(low, 2)]], level=True))
for k, a in enumerate(sorted((a for a in B if a["g"].area > 900 and -1000 < pt(a)[0] < -300 and -4250 < pt(a)[1] < -2600), key=lambda a: -a["g"].area)):
    n = name(a); s = "garage" if a["class"] == "parking" or n.startswith("Parking") else "terminal" if n.startswith("Terminal") or pt(a)[1] > -3000 else "hangar"; drawn(f"dca-{k}", a, 17.9 if n == "Terminal 2" and a["g"].area > 3e4 else 15 if n == "Terminal 2" else 11 if s == "terminal" else 13.5 if s == "garage" else 15 if a["g"].area > 5000 else 8.5, s)
halls = shapely.union_all([a["g"] for a in B if a["g"].area > 1500 and math.hypot(pt(a)[0] + 640, pt(a)[1] + 2700) < 1100]); planes = []
for x, y in sorted(map(pt, of("airport_gate"))):
    best = max(((halls.distance(shapely.Point(x + 30 * math.sin(t), y + 30 * math.cos(t))) + .4 * halls.distance(shapely.Point(x + 48 * math.sin(t), y + 48 * math.cos(t))), t) for t in np.linspace(0, TAU, 36, endpoint=False)))[1]
    x, y = x + 25 * math.sin(best), y + 25 * math.cos(best); body_ = shapely.LineString([(x - 17 * math.sin(best), y - 17 * math.cos(best)), (x + 17 * math.sin(best), y + 17 * math.cos(best))])
    if halls.distance(body_) > 3 and all(math.hypot(x - a, y - b) > 37 for a, b, _ in planes) and rnd.random() < .85: planes.append((x, y, math.degrees(best) + 180))
print("planes", len(planes))
for k, c in enumerate((BLUE, RED, DARK_METAL)): many(f"jet-{k}", [(x, y, w, 1, .05) for x, y, w in planes[k::3]], jet(c), jet(c, False))

# ---- lamps, benches and cars near where he stood
def spread(L, gap, cap):
    out = []
    for p in sorted(L, key=lambda p: near(*p[:2])):
        if len(out) < cap and all(math.hypot(p[0] - q[0], p[1] - q[1]) > gap for q in out): out.append(p)
    return out
paths_ = [a for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString"]; foot_ = [a for a in paths_ if a["class"] in ("footway", "path", "cycleway", "pedestrian")]; road = [a for a in paths_ if a["class"] in ("primary", "secondary", "tertiary", "trunk", "motorway")]; print("road classes", len(foot_), len(road))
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
wet = shapely.union_all([Polygon(w["ring"]).buffer(1) for w in P["pools"] if len(w["ring"]) > 3 and Polygon(w["ring"]).is_valid]); dry = lambda p: not wet.contains(shapely.Point(p[:2])) and near(*p[:2]) > 3.5 and halls.distance(shapely.Point(p[:2])) > 1
lamps = spread([p for p in [(*pt(a), 0.) for a in of("street_lamp") if near(*pt(a)) < 900] + list(along(foot_, 34, 2.6, 420)) if dry(p) and open_view(*p[:2]) and math.hypot(p[0] - 66, p[1] - 1052) > 45], 24, 420); many("globe-lamp", [(x, y, w, 1, 0) for x, y, w in lamps], globe_lamp(False), few=110)
hw = spread([p for p in along(road, 46, 7.5, 700) if dry(p) and open_view(*p[:2]) and not -1300 < p[0] < 0 or p[1] < -200], 34, 160); many("road-lamp", [(x, y, w - 90, 1, 0) for x, y, w in hw], road_lamp(False), few=50)
seats = spread([(*pt(a), 0.) for a in of("bench") if near(*pt(a)) < 420], 3, 240)
def face_path(x, y): p = shapely.Point(x, y); g = min(foot_, key=lambda a: a["g"].distance(p))["g"]; q = g.interpolate(g.project(p)); return math.degrees(math.atan2(q.x - x, q.y - y))
many("bench", [(x, y, face_path(x, y), 1, 0) for x, y, _ in seats], bench(), few=60)
street = [(x, y, w, .06) for x, y, w in spread([p for p in along(road, 13, 1.9, 1300) if rnd.random() < .45 and dry(p)], 9, 420)]
rnd.shuffle(street); rnd.shuffle(cars); paints = ((WHITE, .3), (DARK, .3), (SILVER, .25), (RED, .15)); print("cars", len(street), len(cars))
i = j = 0
for k, (c, share) in enumerate(paints):
    n1, n2 = int(len(street) * share), int(len(cars) * share); mesh = finish(car(c, False), f"car-{k}", ground=0); best = finish(car(c), f"car-{k}-near", ground=0); s_, b_ = street[i:i + n1], cars[j:j + n2]; i += n1; j += n2; r1 = lambda v: [round(q, 2) for q in v]
    near_first = sorted(s_, key=lambda p: near(*p[:2])); few = len(near_first) // 4; OUT += [dict(file=best, lite=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in near_first[:few]]), dict(file=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in near_first[few:]], hd=True), dict(file=mesh, at=[r1((x, y, w % 360, 1, h)) for x, y, w, h in b_], level=True)]

json.dump(OUT, open(WORK + "/models.json", "w"), separators=(",", ":")); json.dump(dict(near=GONE, areas=AREAS), open(WORK + "/gone.json", "w"))
print(len(OUT), "models,", len(json.dumps(OUT)) // 1024, "KB of list")
