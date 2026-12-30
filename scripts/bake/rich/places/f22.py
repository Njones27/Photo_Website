"""The F-22 over North Avenue Beach, Chicago: the beach house in the shape of a ship, its deck, the volleyball courts, the boats that anchor off the beach on air show days, and the towers of the Gold Coast."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *

S = P["spots"][0]; X, Y = S["x"], S["y"]; LAKE = P["base_m"]; land = lambda x, y: z(x, y) > LAKE + .35

# ---- North Avenue Beach House: 100 m of white concrete in the shape of a liner, round windows, blue rails, two red-banded funnels
h_ = next(a for a in load("building") if name(a) == "North Avenue Beach House")["g"]; RING = outline(h_, 0, .15); G = round(float(np.median([z(*p) for p in RING])), 2); FL, TOP = G + .15, G + 4.6; DECK = TOP + .15
AX = np.array((-87.4 + 3.4, 29.5 + 27.)); AX = AX / np.hypot(*AX); C0 = np.array(h_.centroid.coords[0]); SIDE = np.array([-AX[1], AX[0]]); at = lambda u, v: C0 + AX * u + SIDE * v      # u toward the bow, v to its port side


def house(fine=True):
    m = Mesh(); k = 0
    for a, b, o, l in sides(RING, 4.4 if fine else 9):
        d = (b - a) / l; p3 = lambda s, h, out=0.: (*(a + d * s + o * out), h); k += 1; strip(m, a, b, o, G - 1.2, G + .55, .12, BLUE, 0)
        if l > 3.4 and k % 5 not in (0, 1):                                              # an open arch with the hall behind it
            w = l - 1.0; x0 = .5; spring = G + 2.55; n = 10 if fine else 4; arc = [(x0 + w / 2 - w / 2 * math.cos(math.pi * j / n), spring + 1.05 * math.sin(math.pi * j / n)) for j in range(n + 1)]
            m.face([p3(0, G + .5), p3(x0, G + .5), p3(x0, TOP), p3(0, TOP)], WHITE); m.face([p3(x0 + w, G + .5), p3(l, G + .5), p3(l, TOP), p3(x0 + w, TOP)], WHITE)
            for (s0, h0), (s1, h1) in zip(arc, arc[1:]): m.face([p3(s0, h0), p3(s1, h1), p3(s1, TOP), p3(s0, TOP)], WHITE); m.face([p3(s0, h0, -.9), p3(s1, h1, -.9), p3(s1, h1), p3(s0, h0)], WHITE)
            for s, e in ((x0, 0), (x0 + w, 1)): f = [p3(s, G + .5), p3(s, G + .5, -.9), p3(s, spring, -.9), p3(s, spring)]; m.face(f if e else f[::-1], WHITE)
            i = -.9; m.face([p3(x0, G + .5, i), p3(x0 + w, G + .5, i), p3(x0 + w, G + 1.35, i), p3(x0, G + 1.35, i)], BLUE); m.face([p3(x0, G + 1.35, i - .05), p3(x0 + w, G + 1.35, i - .05), p3(x0 + w, G + 3.6, i - .05), p3(x0, G + 3.6, i - .05)], GLASS); m.face([p3(x0, G + .5), p3(x0 + w, G + .5), p3(x0 + w, G + .5, i), p3(x0, G + .5, i)], PALE)
            if fine:
                for s in (x0 + w / 3, x0 + w * 2 / 3): post(m, a + d * s + o * -.95, o, G + 1.35, G + 3.6, .07, .06, WHITE)
        else:                                                                            # a wall with round windows
            m.face([p3(0, G + .5), p3(l, G + .5), p3(l, TOP), p3(0, TOP)], WHITE)
            for s in ((l * .28, l * .72) if l > 3 else (l / 2,)):
                if l < 1.6: continue
                c = p3(s, G + 2.35, .03); disc(m, c, (*o, 0), .44, GLASS, 18 if fine else 8); fine and disc(m, p3(s, G + 2.35, .07), (*o, 0), .60, BLUE, 18, .42)
        strip(m, a, b, o, TOP - .75, TOP - .45, .04, BLUE, 0); strip(m, a, b, o, TOP - .1, DECK + .05, .34, WHITE, 0)      # a blue line around the hull, and the edge of the deck
        for h in ((.95, .55, .28) if fine else (.95,)): q, r = a + o * .2, b + o * .2; bar(m, (*q, DECK + h), (*r, DECK + h), .055 if h > .9 else .03, BLUE)
        for s in np.arange(.4, l, 1.45 if fine else 4.4): bar(m, p3(s, DECK, .2), p3(s, DECK + .95, .2), .05, WHITE)
    lid(m, [tuple(np.array(p)) for p in outline(h_, .3, .15)], DECK, PALE); return m


def upper(fine=True):
    """The deck house between the funnels, its awnings, the funnels, the bridge at the bow and a mast."""
    m = Mesh(); R = [at(u, v) for u, v in ((-20, -4.8), (16, -4.8), (16, 4.8), (-20, 4.8))]; R = R if np.cross(np.append(R[1] - R[0], 0), np.append(R[2] - R[1], 0))[2] > 0 else R[::-1]; R = [tuple(p) for p in R]; H = DECK + 3.5
    for a, b, o, l in sides([*R, R[0]], 3. if fine else 9):
        strip(m, a, b, o, DECK, DECK + .9, 0, WHITE); strip(m, a, b, o, DECK + .9, DECK + 2.5, -.06, GLASS); strip(m, a, b, o, DECK + 2.5, H, 0, WHITE); strip(m, a, b, o, H - .5, H - .25, .04, BLUE, 0); post(m, a, o, DECK, DECK + 2.5, .35, .06, WHITE)
        strip(m, a, b, o, H, H + .2, .45, WHITE, 0)
        n = max(1, round(l / .5)) if fine else 3                                          # awnings with red and white stripes
        for j in range(n): p, q = a + (b - a) * j / n, a + (b - a) * (j + 1) / n; mat = RED if j % 2 else WHITE; f = [(*(p + o * 1.7), DECK + 2.25), (*(q + o * 1.7), DECK + 2.25), (*q, DECK + 2.95), (*p, DECK + 2.95)]; both(m, f, mat); both(m, [(*(p + o * 1.7), DECK + 2.02), (*(q + o * 1.7), DECK + 2.02), (*(q + o * 1.7), DECK + 2.25), (*(p + o * 1.7), DECK + 2.25)], mat)
    lid(m, [*R, R[0]], H + .02, PALE)
    for a, b, o, l in sides([*R, R[0]], 1.8 if fine else 6): bar(m, (*a, H + 1.1), (*b, H + 1.1), .05, BLUE); bar(m, (*a, H + .6), (*b, H + .6), .03, BLUE); bar(m, (*a, H), (*a, H + 1.1), .05, WHITE)
    for u in (9., -11.5):                                                                # the funnels, which hold the stairs
        c = at(u, 0); n = 36 if fine else 14; q = 2.55
        for z0, z1, mat, r in ((DECK, H + 2.6, WHITE, q), (H + 2.6, H + 3.5, RED, q + .03), (H + 3.5, H + 4.1, WHITE, q), (H + 4.1, H + 5.0, RED, q + .03), (H + 5.0, H + 5.7, WHITE, q)): m.lathe([(r, z0), (r, z1)], n, mat, *c)
        m.lathe([(q, H + 5.7), (q + .22, H + 5.75), (q + .22, H + 6.15), (q - .1, H + 6.2), (q - .2, H + 5.6), (0, H + 5.6)], n, BLUE, *c)
        for g in range(6 if fine else 0): t = TAU * g / 6; e = (math.cos(t), math.sin(t)); p = (c[0] + e[0] * (q + .03), c[1] + e[1] * (q + .03), H + 1.4); disc(m, p, (*e, 0), .36, GLASS, 14); disc(m, (p[0] + e[0] * .03, p[1] + e[1] * .03, p[2]), (*e, 0), .5, BLUE, 14, .35)
    n = 20 if fine else 8; c = at(27, 0); arc = [tuple(at(27 + 5.2 * math.cos(t), 5.2 * math.sin(t))) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]; arc += [tuple(at(22.5, 5.2)), tuple(at(22.5, -5.2))]      # the round bridge at the bow
    if np.cross(np.append(np.subtract(arc[1], arc[0]), 0), np.append(np.subtract(arc[2], arc[1]), 0))[2] < 0: arc = arc[::-1]
    for z0, z1, mat, g in ((DECK, DECK + 1, WHITE, 1), (DECK + 1, DECK + 2.3, GLASS, .985), (DECK + 2.3, DECK + 2.9, WHITE, 1), (DECK + 2.9, DECK + 3.1, BLUE, 1.06)): m.prism([tuple(np.array(c) + (np.array(p) - c) * g) for p in arc], z0, z1, mat, WHITE)
    c = at(34.5, 0); tube(m, (*c, DECK), (*c, DECK + 13), .13, .06, WHITE); a, b = at(34.5, -2.4), at(34.5, 2.4); bar(m, (*a, DECK + 9), (*b, DECK + 9), .08, WHITE); [bar(m, (*c, DECK + 12.8), (*e, DECK + .9), .02, DARK_METAL) for e in (at(44, 0), at(26, 4), at(26, -4))]
    return m


def level(name, big, small, **k):
    a, b = big, small; V = np.array(a.v); c = (V[:, :2].min(0) + V[:, :2].max(0)) / 2; f = []
    for m, n in ((a, name), (b, name + "-lite")): m.v = [(x - c[0], y - c[1], h, *r) for x, y, h, *r in m.v]; f.append(finish(m, n, **(k if m is a else dict(n=20, reach=k.get("reach", 8)))))
    OUT.append(dict(file=f[0], lite=f[1], at=[[round(float(c[0]), 2), round(float(c[1]), 2), 0, 1, 0]], level=True))


level("beach-house", house(), house(False), longest=2.4, reach=7, ground=G); level("beach-house-top", upper(), upper(False), longest=2.4, reach=7, ground=DECK); GONE.append([*np.round(C0, 1).tolist(), 30])
# tables under umbrellas on the deck
seat = []; shape = h_.buffer(-2.6); keep_ = shapely.unary_union([shapely.Polygon([tuple(at(u, v)) for u, v in ((-23, -7.2), (34, -7.2), (34, 7.2), (-23, 7.2))])])
STAND_AT = at(-35.5, 1.5)
for u in np.arange(-44, 44, 3.3):
    for v in np.arange(-12, 12.1, 3.1):
        p = at(u + rnd.uniform(-.3, .3), v + rnd.uniform(-.3, .3)); q = shapely.Point(p)
        if shape.contains(q) and not keep_.contains(q) and np.hypot(*(p - STAND_AT)) > 3.4 and not (np.hypot(*(p - STAND_AT)) < 16 and abs((math.degrees(math.atan2(*(p - STAND_AT))) - 172 + 540) % 360 - 180) < 27) and shapely.LineString([(X + 17, Y + 12), (X + 11, Y - 14), STAND_AT]).distance(q) > 2.2: seat.append((*p, rnd.uniform(0, 90), 1, DECK))
print("tables", len(seat)); rnd.shuffle(seat); third = len(seat) // 2
for n, L, a in (("table-red", seat[:third], RED), ("table-blue", seat[third:], BLUE)): OUT.append(dict(file=finish(umbrella(a), n, ground=0, reach=3, n=24), lite=finish(umbrella(a, fine=False), n + "-lite", ground=0, reach=3, n=16), at=[[round(float(c), 2) for c in p] for p in L], level=True))

# ---- the sand: volleyball courts, lifeguard chairs, umbrellas, towels, tents
courts = [a["g"] for a in load("land_use") if a.get("class") == "pitch" and near(*pt(a)) < 420 and land(*pt(a)) and 80 < a["g"].area < 260]; N = []; m = Mesh(); A, B2 = (X + 34, Y + 6), (X + 5, Y + 27); WALK = shapely.LineString([(X + 12, Y - 36), (X + 12, Y - 22), (X + 16, Y - 2), A, (X + 30, Y + 22), B2, (X + 17, Y + 12)])      # where the camera goes
for g in courts:
    r = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; e, f = r[1] - r[0], r[2] - r[1]; e, f = (e, f) if np.hypot(*e) > np.hypot(*f) else (f, e); c = r.mean(0); WALK.distance(shapely.Point(c)) > 6.5 and N.append((*c, math.degrees(math.atan2(*e)), 1, 0))      # the net crosses the long way
    if near(*c) < 170:
        i, j = e / np.hypot(*e) * 8, f / np.hypot(*f) * 4; q = [c - i - j, c + i - j, c + i + j, c - i + j]
        for a, b in zip(q, q[1:] + q[:1]): slab(m, a, b, .06, .045, BLUE, 3, .05)
print("courts", len(N)); N.sort(key=lambda p: near(*p[:2])); many("net", N[:46], net(), net(False), reach=1, n=12); many("net-far", N[46:], net(False), few=0, reach=1, n=12) if len(N) > 46 else None; world("court-lines", m, reach=.5, n=8)
sand = shapely.union_all([a["g"].buffer(0) for a in load("land") if a.get("class") in ("beach", "sand") and a["g"].area > 1 and a["g"].distance(shapely.Point(X, Y)) < 500]); taken = shapely.union_all([g.buffer(1.5) for g in courts] + [h_.buffer(3)]); B_ = []
for _ in range(6000):
    a, d = rnd.random() * TAU, 9 + 260 * rnd.random() ** .8; x, y = X + d * math.cos(a), Y + d * math.sin(a); q = shapely.Point(x, y)
    if len(B_) < 210 and sand.contains(q) and WALK.distance(q) > 8 and not taken.contains(q) and z(x, y) > LAKE + .7 and all(math.hypot(x - o[0], y - o[1]) > 4.2 for o in B_): B_.append((x, y, rnd.uniform(0, 360), 1, 0))
print("on the sand", len(B_)); g = B_; pick = lambda k, n: g[k::n]
for k, (a, b) in enumerate(((BLUE, CLOTH), (RED, CLOTH), (YELLOW, TEAL))): many(f"parasol-{k}", pick(k, 6), umbrella(a, b, False, r=1.05, h=2.0), umbrella(a, b, False, False, r=1.05, h=2.0), reach=2, n=16)
many("tent", pick(3, 6)[:22], tent(), tent(fine=False), reach=3, n=20); many("tent-blue", pick(4, 6)[:16], tent(roof=BLUE), tent(roof=BLUE, fine=False), reach=3, n=20)
side = [(x + 1.3 * math.cos(math.radians(w)), y + 1.3 * math.sin(math.radians(w)), w + 180, 1, 0) for x, y, w, *_ in g]; many("lounger", side[::2], lounger(), few=50, reach=1, n=16); many("towel", side[1::2], towel(), few=50, reach=.5, n=8); many("towel-blue", [(x + 1.6, y + .5, w + 12, 1, 0) for x, y, w, *_ in side[::3]], towel(BLUE), few=30, reach=.5, n=8)
shore = [(x, y, w) for k in range(9) for t in [k / 9] for x, y, w in [(X + 30 + 32 * k * .8, Y + 45 - 7 * k, 20)] if land(x, y)]
W0 = []
for a in np.arange(-75, 80, 13.):                                                       # the chairs stand where the sand meets the water
    for d in np.arange(20, 260, 2.):
        x, y = X + d * math.sin(math.radians(a)), Y + d * math.cos(math.radians(a))
        if z(x, y) < LAKE + .55:
            x, y = X + (d - 5) * math.sin(math.radians(a)), Y + (d - 5) * math.cos(math.radians(a))
            if all(math.hypot(x - o[0], y - o[1]) > 45 for o in W0): W0.append((x, y, a, 1, 0))
            break
many("guard-chair", W0, guard_chair(), reach=2, n=20); many("rowboat", [(x + 5, y - 1, w + 60, 1, .05) for x, y, w, *_ in W0[::2]], rowboat(), reach=2, n=20)

# ---- boats at anchor, as on every day of the air show
wet = lambda x, y, r=14: all(z(x + r * math.cos(t), y + r * math.sin(t)) < LAKE - 1.2 for t in np.arange(0, TAU, .8)); K = []
for _ in range(9000):
    a, d = math.radians(rnd.uniform(-38, 150)), 95 + 900 * rnd.random() ** 1.5; x, y = X + d * math.sin(a), Y + d * math.cos(a)
    if len(K) < 120 and wet(x, y) and all(math.hypot(x - o[0], y - o[1]) > 26 + d * .03 for o in K): K.append((x, y, 205 + rnd.uniform(-16, 16)))
print("boats", len(K)); K.sort(key=lambda p: near(*p[:2])); r1 = lambda L, s=1.: [[round(x, 1), round(y, 1), round(w, 1), round(s * rnd.uniform(.85, 1.2), 2), LAKE] for x, y, w in L]
for k, (n, f) in enumerate((("cruiser", lambda q: cruiser(13, q)), ("cruiser-red", lambda q: cruiser(10, q, RED)), ("sloop", lambda q: sloop(10.5, q)), ("cruiser-black", lambda q: cruiser(16, q, BLACK if False else DARK)))): OUT.append(dict(file=finish(f(True), n, ground=0, reach=4, n=28), lite=finish(f(False), n + "-lite", ground=0, reach=4, n=16), at=r1(K[k::4]), level=True))

# ---- the breakwaters: long steps of concrete with a rim of stones
m = Mesh(); r = random.Random(3)
for a in load("infrastructure"):
    if a["class"] != "breakwater" or a["g"].geom_type != "LineString" or a["g"].distance(shapely.Point(X, Y)) > 700: continue
    g = a["g"]
    for part in [g]:
        for k in np.arange(0, part.length, 2.3):
            p, q = part.interpolate(k), part.interpolate(k + .5)
            if math.hypot(p.x - X, p.y - Y) < 330 and z(p.x, p.y) < LAKE + 2.2:
                d = np.array((q.x - p.x, q.y - p.y)); d = d / (np.hypot(*d) or 1)
                for s in (-1, 1): rock(m, p.x - d[1] * s * r.uniform(1.2, 2.6), p.y + d[0] * s * r.uniform(1.2, 2.6), max(z(p.x, p.y), LAKE) - .3, r.uniform(.6, 1.15), r)
if m.v: world("shore-stones", m, reach=2, n=16)


# ---- 875 North Michigan, once the John Hancock Center: 344 m, leaning in, with its great crosses and two white masts
def hancock(fine=True):
    m = Mesh(); w0, d0, w1, d1, H = 40.4, 25.1, 24.8, 15.4, 343.7; F = [.0, .055] + [.055 + .945 * k / 5.6 for k in range(1, 6)] + [1]
    ring = lambda t, g=0.: [(sx * (w0 + (w1 - w0) * t + g), sy * (d0 + (d1 - d0) * t + g)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; n = 50 if fine else 12
    for k in range(4):
        for j in range(n):
            t0, tm, t1 = j / n, (j + .62) / n, (j + 1) / n
            for a, b, mat, g in ((t0, tm, GLASS, 0), (tm, t1, DARK, .12)): p, q, r_, s = ring(a, g)[k], ring(a, g)[(k + 1) % 4], ring(b, g)[(k + 1) % 4], ring(b, g)[k]; m.face([(*p, a * H), (*q, a * H), (*r_, b * H), (*s, b * H)], mat)
        P_ = lambda t, s, g=.5: np.array([*(np.array(ring(t, g)[k]) * (1 - s) + np.array(ring(t, g)[(k + 1) % 4]) * s), t * H])
        for a, b in zip(F[1:], F[2:]): bar(m, P_(a, 0), P_(b, 1), 2.4, DARK, 1.2); bar(m, P_(a, 1), P_(b, 0), 2.4, DARK, 1.2)
        for t in F[1:]: bar(m, P_(t, 0), P_(t, 1), 2.6, DARK, 1.2)
        for s in (0, .2, .4, .6, .8, 1) if fine else (0, 1): bar(m, P_(0, s), P_(1, s), 1.5, DARK, 1.)
    m.face([(*p, H) for p in ring(1)], DARK); m.box(-19, 19, -11, 11, H, H + 9, DARK)
    for x in (-13, 13): m.lathe([(2.6, H + 9), (2.6, H + 26), (1.7, H + 27), (1.7, H + 62), (.8, H + 63), (.5, H + 112)], 10, WHITE, x, 0)
    return m


T = next(a for a in load("building") if name(a) == "875 N Michigan")["g"]; q = np.array(T.minimum_rotated_rectangle.exterior.coords); e = max((q[1] - q[0], q[2] - q[1]), key=lambda v: np.hypot(*v)); c = T.centroid; one("hancock", c.x, c.y, z(c.x, c.y), 90 - math.degrees(math.atan2(e[1], e[0])), hancock(), hancock(False), reach=12); GONE.append([round(c.x, 1), round(c.y, 1), 45])

street_life(330, off=sand)

# ---- where he stands: on the sand beside the ship, and on its deck. The jet passes between the photos
J = f22(); hi = round(DECK + 1.65, 2); g_ = lambda x, y, h=1.7: round(z(x, y) + h, 2); D = STAND_AT
ids = S["photos"]; spot = lambda id_, photos, x, y, z_, yaw, pitch, hfov, **k: dict(id=id_, photos=photos, x=round(float(x), 2), y=round(float(y), 2), z=z_, yaw=yaw, pitch=pitch, hfov=hfov, estimated=S["estimated"], **k)
SP = [spot("f22-lakefront", ["f22-planform", "f22-ad0a0035"], X + 12, Y - 22, g_(X + 12, Y - 22, 2.3), 177, 10, 62),
      spot("f22-courts", ["f22-vertical", "f22-ad0a0209", "f22-ad0a0302", "f22-burner"], *A, g_(*A), 38, 9, 62, early=.3, via=[[X + 16, Y - 2, 2.2, 100, 9, 62]]),
      spot("f22-ship", ["f22-flares", "f22-ad0a9766"], *B2, g_(*B2), 236, 11, 64, early=.3, via=[[X + 30, Y + 22, 2.4, 330, 7, 62]]),
      spot("f22-deck", [i for i in ids if i in ("f22-belly", "f22-ad0a9896", "f22-ad0a9991")] + ids[11:], *D, hi, 172, 9, 64, sky=True,      # no mirror picture from here, where red umbrellas would shine in every tower
           early=.3, via=[[X + 17, Y + 12, 7.5, 215, 4, 62], [X + 11, Y - 14, 9.2, 200, 4, 62]])]
vap = lambda s: dict(J["trails"], over=[0, 0, .5, 13, 1.8, 3.4, s])
FL_ = [dict(J, path=[[.30, 420, -330, 120, 0], [.52, 150, -120, 52, -35], [.68, 72, 4, 27, -78], [.84, 170, 170, 70, -70], [1.02, 420, 420, 170, -40]], trails=vap(.8)),
       dict(J, path=[[1.30, 520, 260, 60, 0], [1.52, 190, 90, 42, 20], [1.68, 82, -4, 38, 60], [1.84, 130, -110, 90, 75], [2.02, 330, -330, 260, 40]], trails=vap(.6), flares=dict(at=.42, n=8, gap=13)),
       dict(J, path=[[2.30, 460, -420, 95, 0], [2.55, 210, -150, 60, -15], [2.70, 85, -6, 32, -62], [2.86, 190, 130, 95, -70], [3.03, 480, 330, 300, -30]], trails=vap(1.))]
done(flights=FL_, files=["f22.webp"], spots=SP, plants=dict(rich=dict(paints=PAINTS)))
