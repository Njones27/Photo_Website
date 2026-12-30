"""JC's proposal at Cave Run Lake: the point of broken sandstone with its ledges and pines, seen across the cove, and the stony beach on its west side in the last sun. The setting only, no people.
The lake stood lower in the photos than in the survey, so the beach is drawn out over the edge of the water."""
from kit import *
import woods
from places.cave import block, limb, snag
from places.campus import boulder, carve, noise3
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, map_coordinates

from data import WORK
LAKE = P["base_m"]; U = np.array; EARTH, SAND, RUST, BLUEGRAY, DARKROCK, PALEROCK, BARK, BIRCH, NEEDLE, STRAW, TWIG, TRUNK = (PAINT(k) for k in range(12))
# --- the edge of the water, and the ground with the beach before it -------------------------------------------------------------------------------------------------
X0, Y0, G = 170., -240., .5; gx, gy = np.meshgrid(np.arange(X0, 430, G), np.arange(Y0, -70, G)); H0 = woods.dem(gx.ravel(), gy.ravel()).reshape(gx.shape); land = gaussian_filter(H0, 3) > LAKE; D = np.where(land, -edt(land), edt(~land)) * G; D = gaussian_filter(D, 3)
at = lambda F, x, y: map_coordinates(F, [(np.atleast_1d(np.asarray(y, float)) - Y0) / G, (np.atleast_1d(np.asarray(x, float)) - X0) / G], order=1, mode="nearest"); wet = lambda x, y: at(D, x, y)
west = np.clip((278 - gx + (gy + 190) * .35) / 16, 0, 1); west = west * west * (3 - 2 * west); WIDE = gaussian_filter(1.2 + 16.5 * west, 6); r0 = np.random.default_rng(2); lumps = gaussian_filter(r0.standard_normal(gx.shape), 5); lumps /= lumps.std(); fine_ = gaussian_filter(r0.standard_normal(gx.shape), 1.4); fine_ /= fine_.std()
WIDE = WIDE + lumps * .7 * (.3 + west); BEACH = LAKE + np.where(D < WIDE, .085, .16) * (WIDE - D) + (.05 * lumps + .025 * fine_) * np.clip((WIDE + 1 - D) / 4, 0, 1); TOP = np.maximum(H0 + .06, BEACH); top = lambda x, y: at(TOP, x, y)


def ground():
    """The stones and earth of the shore as one surface, finer where he stood."""
    m = Mesh(); cx, cy = SPOTS[1]
    for (x0, y0, x1, y1, step, inner) in ((cx - 24, cy - 24, cx + 24, cy + 24, .75, None), (186, -222, 402, -84, 1.5, (cx - 24, cy - 24, cx + 24, cy + 24))):
        xs, ys = np.arange(x0, x1 + .01, step), np.arange(y0, y1 + .01, step); X, Y = np.meshgrid(xs, ys); T, d, w = (at(F, X.ravel(), Y.ravel()).reshape(X.shape) for F in (TOP, D, WIDE)); gr = np.gradient(T, step); N = np.stack([-gr[1], -gr[0], np.ones_like(T)], -1); N /= np.linalg.norm(N, axis=-1)[..., None]; idx = {}
        def v(j, i):
            if (j, i) not in idx: idx[j, i] = len(m.v); m.v.append((float(X[j, i]), float(Y[j, i]), float(T[j, i]), *map(float, N[j, i]), EARTH))
            return idx[j, i]
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                q = d[j:j + 2, i:i + 2]; e = w[j:j + 2, i:i + 2]; mx, my = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                if (q > e + 5).all() or (q < -2.2).all() or (inner and inner[0] < mx < inner[2] and inner[1] < my < inner[3]): continue
                a, b, c, f = v(j, i), v(j, i + 1), v(j + 1, i + 1), v(j + 1, i); m.i += [a, b, c, a, c, f]
    return m


# --- the edge of the point, from its tip into the cove ---------------------------------------------------------------------------------------------------------------
def edge():
    p = [U((268., -186.))]; way = U((.8, .5))
    for _ in range(140):                                                          # walks along the water, half a metre at a time
        x, y = p[-1]; g = U((wet(x + .5, y)[0] - wet(x - .5, y)[0], wet(x, y + .5)[0] - wet(x, y - .5)[0])); g /= np.hypot(*g) + 1e-9; t = U((-g[1], g[0])); t = t if t @ way > 0 else -t; q = U((x, y)) + t * .5; q -= g * wet(*q)[0] * .5; way = t; p.append(q)
    return U(p)


EDGE = edge(); TAN = np.gradient(gaussian_filter(EDGE, (6, 0)), axis=0); TAN /= np.hypot(*TAN.T)[:, None]; IN = np.column_stack([-TAN[:, 1], TAN[:, 0]]); IN *= np.sign((wet(*(EDGE - IN).T) - wet(*(EDGE + IN).T)))[:, None]
on = lambda s, d: (lambda i: EDGE[i] + IN[i] * d)(int(np.clip(s * 2, 0, len(EDGE) - 1)))


def laid(name, spots, big, small=None, **k):
    """Like `many`, on the drawn shore instead of the ground of the survey, which lies deep under the beach. The heights are above that shore."""
    n = len(OUT); many(name, [(x, y, w, s, float(top(x, y)[0]) + h) for x, y, w, s, h in spots], big, small, **k)
    for o in OUT[n:]: o["level"] = True


def crag(seed, size, mat, tris):
    """A block of layered sandstone, long along x, its broken face toward -y: worn edges, deeper seams between the layers, bites where pieces fell out."""
    a, b, c = size; r = np.random.default_rng(seed); seams = np.sort(r.uniform(-c * .7, c * .7, 3)); out = r.uniform(-.10, .10, 4); lean = r.uniform(-.10, .10, 2)
    def f(X):
        x, y, h = X[..., 0], X[..., 1], X[..., 2] + X[..., 0] * lean[0] * .5; k = np.searchsorted(seams, h); wob = noise3(X * np.array([1.1, 1.1, .4], "f4"), seed) * .16 * min(a, b); q = np.stack([np.abs(x + wob) - a, np.abs(y + out[k] * b + wob * .7) - b, np.abs(h) - c], -1); d = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - .05
        for s in seams: d = d + .045 * np.exp(-((h - s) / .035) ** 2)
        return d + noise3(X * np.array([2.2, 2.2, 6], "f4"), seed + 1) * .085 + noise3(X * np.array([7, 7, 16], "f4"), seed + 2) * .030
    m = Mesh(); lo = -U(size) * 1.12 - .22; return carve(f, lo, -lo, max(a, b) / 30, tris, mat, m, .6)


CRAGS = [((1.5, 1.7, .34), SAND), ((1.1, 1.6, .42), DARKROCK), ((2.0, 1.8, .30), SAND), ((.8, 1.5, .38), RUST), ((1.4, 1.7, .26), PALEROCK), ((1.8, 1.7, .40), RUST)]


def ledge(B, s0, s1, d, layers, r, back=.35):
    """Layers of rock over each other along the shore from s0 to s1, their face d metres in from the water. Puts them into B, a list for each kind of block."""
    foot = gaussian_filter([float(top(*on(s / 2, d - .3))[0]) for s in range(0, int(s1 * 2) + 8)], 6); z0 = np.zeros(len(foot))
    for k in range(layers):
        s = s0 + r.uniform(0, 1.6) + k * .5
        while s < s1:
            i = int(r.integers(len(CRAGS))); (a, b, c), _ = CRAGS[i]; e = r.uniform(.88, 1.25); s += a * e; j = min(int(s * 2), len(foot) - 1); w = max(1, int(a * e * 2)); h = z0[max(0, j - w):j + w + 1].mean(); p = on(s, d + k * back + r.normal(0, .20) + b * e); n = IN[int(np.clip(s * 2, 0, len(EDGE) - 1))]; yaw = math.degrees(math.atan2(n[0], n[1])) + r.normal(0, 5)
            B[i].append((float(p[0]), float(p[1]), yaw, float(e), float(foot[j] + h + c * e - .16))); z0[max(0, j - w):j + w + 1] = h + 2 * c * e * .96; s += a * e * .94 + (r.uniform(.4, 1.2) if r.random() < .07 else 0)


def pebbles(seed, n=95, wide=2.1, fine=True):
    """A patch of the beach: flat broken stones, blue-gray, tan and rust."""
    r = random.Random(seed); m = Mesh()
    for i in range(n if fine else n // 3):
        s = r.choice((.035, .05, .05, .07, .07, .09, .12)) * r.uniform(.8, 1.35) * (1 if fine else 1.6); a, q = r.random() * TAU, wide / 2 * r.random() ** .5; c = (math.cos(a) * q, math.sin(a) * q, s * .12); block(m, c, (s, s * r.uniform(.55, .9), s * r.uniform(.16, .4)), r.random() * TAU, (r.uniform(-.22, .22), r.uniform(-.22, .22)), r.choice((BLUEGRAY, BLUEGRAY, BLUEGRAY, PALEROCK, SAND, RUST, EARTH, DARKROCK)), r)
    return m


def birch(seed, h=8.):
    """A thin pale tree without leaves, bent toward the light over the water (-y)."""
    r = random.Random(seed); m = Mesh(); p = U((0., 0., -.3)); d = U((r.uniform(-.1, .1), -.16, 1.)); w = .085; P_ = []
    for k in range(9): q = p + d / np.linalg.norm(d) * h / 9; limb(m, p, q, w, w * .84, BIRCH, 7); P_.append((q, w)); w *= .84; p = q; d = d + U((r.uniform(-.09, .09), r.uniform(-.10, .05), 0))
    def twig(o, e, w, n):
        limb(m, o, e, w, w * .45, BIRCH, 4)
        if n:
            for _ in range(3): t = r.uniform(.35, 1.); a = o + (e - o) * t; L = np.linalg.norm(e - o); twig(a, a + (e - o) / L * L * r.uniform(.25, .5) + U((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.1, .8))) * L * .28, w * .5, n - 1)
    for q, w in P_[2:]:
        for _ in range(3): a = r.random() * TAU; L = h * r.uniform(.12, .26); twig(q, q + U((math.cos(a) * L, math.sin(a) * L - L * .2, L * r.uniform(.3, .9))), w * .45, 2)
    return m


def log(L=4.6, w=.16):
    m = Mesh(); limb(m, (0, 0, 0), (L * .5, .12, .05), w, w * .9, BARK, 9); limb(m, (L * .5, .12, .05), (L, .02, .02), w * .9, w * .55, BARK, 9); limb(m, (L * .62, .1, .05), (L * .78, .55, .4), w * .3, w * .14, BARK, 5); return m


def blade(m, a, b, w, n, mat):
    """A needle or a stalk of grass from a to b, seen from both sides, lit as if it faced n."""
    a, b = U(a, float), U(b, float); o = np.cross(b - a, n); o = o / (np.linalg.norm(o) + 1e-9) * w / 2; n = tuple(U(n, float) / (np.linalg.norm(n) + 1e-9)); m.add([tuple(a - o), tuple(a + o), tuple(b)], [n] * 3, [(0, 1, 2), (0, 2, 1)], mat)


def pine(seed, h=15., fine=True):
    """A Virginia pine at the edge of the water: a thin bent trunk, bare and with dead stubs for more than half of its height, and an open crown of thin boughs with needles in tufts at their ends."""
    r = random.Random(seed); m = Mesh(); P_ = [U((0., 0., -.4))]; d = U((r.uniform(-.05, .05), -.05, 1.)); n = 10; w = lambda t: .115 * (1 - t) ** .8 + .014
    for k in range(n): d = d + U((r.uniform(-.05, .05), r.uniform(-.05, .03), 0)); P_.append(P_[-1] + d / np.linalg.norm(d) * h / n); limb(m, P_[-2], P_[-1], w(k / n), w((k + 1) / n), TRUNK, 8 if fine else 5)
    at_ = lambda t: (lambda q: P_[int(q)] + (P_[int(q) + 1] - P_[int(q)]) * (q % 1))(min(t, .999) * n); low = r.uniform(.40, .52)
    for k in range(9 if fine else 4): t = r.uniform(.2, low); a = r.random() * TAU; L = r.uniform(.3, 1.1); limb(m, at_(t), at_(t) + U((math.cos(a) * L, math.sin(a) * L, r.uniform(-.1, .25))), .018, .006, TRUNK, 3)
    for k in range(30):
        t = low + (1 - low) * (k + r.random()) / 30; a = k * 2.4 + r.uniform(-.5, .5); L = h * .165 * (1.15 - .8 * ((t - low) / (1 - low)) ** 1.5) * r.uniform(.6, 1.15); o = at_(t); e = o + U((math.cos(a) * L, math.sin(a) * L, L * r.uniform(.05, .45))); mid = (o + e) / 2 - U((0, 0, L * .06)); limb(m, o, mid, .035 * (1.2 - t), .02, TRUNK, 4 if fine else 3); limb(m, mid, e, .02, .008, TRUNK, 4 if fine else 3)
        for j in range(8 if fine else 5):
            q = mid + (e - mid) * r.uniform(-.2, 1.05); q = q + U((r.gauss(0, .15), r.gauss(0, .15), r.gauss(.06, .08))) * L; c = r.uniform(.24, .42)
            for _ in range(15 if fine else 7): v = U((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.35, .8))); v /= np.linalg.norm(v); blade(m, q, q + v * c * r.uniform(.7, 1.1), .035 if fine else .075, v * .6 + U((0, 0, .7)), NEEDLE)
    return m


def tuft(seed, n=34):
    """Dry grass, bent over by the wind."""
    r = random.Random(seed); m = Mesh()
    for _ in range(n): a = r.random() * TAU; q = U((r.gauss(0, .22), r.gauss(0, .22), -.06)); h = r.uniform(.22, .55); u = U((math.cos(a), math.sin(a), 0)) * h * r.uniform(.2, .7) + U((.10, .05, 0)); blade(m, q, q + u + U((0, 0, h)), .022, U((u[0], u[1], .9)), STRAW if r.random() < .8 else TWIG)
    return m


def brush(seed, fine=True):
    """A low bush after the leaves fell: many thin stems from the ground, with a few dry leaves left."""
    r = random.Random(seed); m = Mesh()
    for _ in range(22 if fine else 12):
        a = r.random() * TAU; h = r.uniform(.5, 1.1); q = U((math.cos(a), math.sin(a), 0)) * r.uniform(0, .22) - U((0, 0, .1)); e = q + U((math.cos(a) * h * r.uniform(.2, .8), math.sin(a) * h * r.uniform(.2, .8), h)); limb(m, q, e, .012, .004, TWIG, 3)
        for _ in range(5 if fine else 3):
            f = q + (e - q) * r.uniform(.35, 1); g = f + U((r.gauss(0, .16), r.gauss(0, .16), r.uniform(.05, .28))); blade(m, f, g, .016, (0, -.3, 1), TWIG)
            if r.random() < .55: blade(m, g, g + U((r.gauss(0, .06), r.gauss(0, .06), r.uniform(-.05, .05))), .06, (r.gauss(0, .4), r.gauss(0, .4), 1), RUST)
    return m


if __name__ == "__main__":
    from PIL import Image; K = np.array(Image.open(WORK + "/kind.png")); K[(K == 1) | (K == 4) | (K == 5) | (K == 6)] = 2; Image.fromarray(K).save(WORK + "/kind.png", optimize=True)      # the bare banks of the survey photo are leaves and stone here
    r = np.random.default_rng(11); world("shore-ground", ground(), n=6, reach=2)
    C_ = [[] for _ in CRAGS]; ledge(C_, 8, 64, 2.2, 4, r, .28); ledge(C_, 16, 66, 8.6, 4, r, .3); ledge(C_, 30, 64, -.8, 1, r)
    for k, (size_, mat) in enumerate(CRAGS): print("crags", len(C_[k])); n_ = len(OUT); many(f"crag-{k}", C_[k], crag(70 + k, size_, mat, 1500), crag(70 + k, size_, mat, 420), n=20, reach=1.6); [o.update(level=True) for o in OUT[n_:]]
    # broken blocks under the ledges, large ones by hand and the rest as they fell
    size = [(1., .62, .52), (.9, .75, .42), (1.1, .55, .66), (.8, .7, .6), (1.2, .7, .34)]; B = [[] for _ in size]; put = lambda k, p, s, sink=.25: B[k % len(B)].append((float(p[0]), float(p[1]), float(r.uniform(0, 360)), s, s * size[k % len(B)][2] * (1 - 2 * sink)))
    for i in range(330): s = r.uniform(4, 66); put(i, on(s, r.uniform(-1.6, 3.4)), float(np.clip(r.lognormal(-.32, .48), .3, 1.9)), .2)      # the broken slope down to the water
    for i in range(120): s = r.uniform(12, 66); put(i, on(s, r.uniform(3.8, 8.4)), float(np.clip(r.lognormal(-.85, .5), .2, 1.)), .5)      # fallen from the upper ledge
    for i in range(260):                                                                                                                     # where the point goes on into the cove
        p = U((r.uniform(304, 334), r.uniform(-162, -130))); -6 < wet(*p)[0] < 1.2 and put(i, p, float(np.clip(r.lognormal(-.45, .5), .25, 1.6)), .3)
    for i in range(90):                                                                                                                      # the shore he stood on for the first photo
        a = r.uniform(0, TAU); q = r.uniform(3, 26); p = U(SPOTS[0]) + q * U((math.cos(a), math.sin(a))); -1.5 < wet(*p)[0] < 5 and put(i, p, float(np.clip(r.lognormal(-.9, .5), .2, .9)), .25)
    for i in range(16): put(i, on(r.uniform(-2, 7), r.uniform(-2.6, 2.5)), r.uniform(.6, 1.25))                       # out along the tip
    b_ = lambda ahead, side: U(SPOTS[1]) + ahead * U((math.sin(math.radians(238)), math.cos(math.radians(238)))) + side * U((math.cos(math.radians(238)), -math.sin(math.radians(238))))
    def brim(s):
        f = next(f for f in np.arange(2, 40, .25) if top(*b_(f, s))[0] < LAKE + .10); return f
    for k, (f, s, q) in enumerate(((13.2, -4.6, .42), (13.4, -3.1, .75), (13.0, -.7, .62), (12.8, .3, .4), (12.2, 6.3, .85), (12.8, 7.4, .4), (11.9, 5.0, .45), (6.2, .6, .34), (7.8, -6.4, .38), (4.6, -1.3, .22), (5.4, 2.6, .24), (9.6, 9.2, .5), (13.6, -8.4, .5), (3.4, 1.1, .16))): put(k, b_(f if f < 10 else brim(s) + f - 13.2, s), q, .2)
    for i in range(90): s = r.uniform(4, 34); a = r.uniform(-75, 100); p = b_(s * math.cos(math.radians(a)), s * math.sin(math.radians(a))); abs(wet(*p)[0] - 5) < 9 and put(i, p, r.uniform(.12, .42), .15)
    for k, b in enumerate(B): laid(f"rock-{k}", b, boulder(60 + k, size[k], (RUST, DARKROCK, BLUEGRAY, SAND, DARKROCK)[k], 420), boulder(60 + k, size[k], (RUST, DARKROCK, BLUEGRAY, SAND, DARKROCK)[k], 240), n=20, reach=3)
    # the stones of the beach, close together at his feet
    S = []; seen_ = set()
    for i in range(9000):
        q = 7.6 + 29 * r.random() ** .8; a = r.uniform(0, TAU); p = U(SPOTS[1]) + q * U((math.cos(a), math.sin(a))); c = tuple((p // (1.15 if q < 12 else 1.5 if q < 22 else 2.1)).astype(int)) + (q < 12, q < 22)
        if c in seen_ or not (-5.5 < wet(*p)[0] < at(WIDE, *p)[0] + .3): continue
        g_ = np.hypot(top(p[0] + .6, p[1])[0] - top(p[0] - .6, p[1])[0], top(p[0], p[1] + .6)[0] - top(p[0], p[1] - .6)[0]) / 1.2
        if g_ > .24: continue
        seen_.add(c); S.append((q, (float(p[0]), float(p[1]), float(r.uniform(0, 360)), r.uniform(.8, 1.25), 0.)))
    for i in range(1500):
        a = r.uniform(0, TAU); q = r.uniform(1.5, 28); p = U(SPOTS[0]) + q * U((math.cos(a), math.sin(a)))
        c = tuple((p // 1.5).astype(int)) + (7,)
        if c not in seen_ and -1.5 < wet(*p)[0] < 4: seen_.add(c); S.append((45 + q, (float(p[0]), float(p[1]), float(r.uniform(0, 360)), r.uniform(1., 1.6), 0.)))
    for i in range(130): p = on(r.uniform(-4, 66), r.uniform(-1.2, 1.6)); S.append((60 + i * .1, (float(p[0]), float(p[1]), float(r.uniform(0, 360)), r.uniform(1.3, 2.2), 0.)))
    S = [p for _, p in sorted(S, key=lambda t: t[0])]; print("patches of stones", len(S))
    for k in range(4): laid(f"pebbles-{k}", S[:440][k::4], pebbles(k), pebbles(k, fine=False), n=10, reach=.5); laid(f"gravel-{k}", S[440:][k::4], pebbles(k + 4, 38), pebbles(k + 4, 38, fine=False), n=8, reach=.5)
    # single worn stones right at his feet, where every one of them is seen from close by
    kinds = [((1., .72, .34), BLUEGRAY), ((.9, .8, .26), SAND), ((1., .6, .42), RUST), ((1., .85, .22), BLUEGRAY), ((.8, .7, .45), DARKROCK), ((1., .66, .3), PALEROCK), ((.95, .75, .3), EARTH), ((1., .5, .3), BLUEGRAY)]; C_ = [[] for _ in kinds]; put_ = []
    for i in range(24000):
        q = 8. * r.random() ** .6; a = r.uniform(0, TAU); p = U(SPOTS[1]) + q * U((math.cos(a), math.sin(a))); s = float(np.clip(r.lognormal(-2.45, .42), .04, .17) * (1 + q / 9)) * (1 if i > 40 else 1.4)
        if any((p[0] - u) ** 2 + (p[1] - v) ** 2 < (.56 * (s + w)) ** 2 for u, v, w in put_): continue
        k = int(r.integers(len(kinds))); put_.append((p[0], p[1], s)); C_[k].append((float(p[0]), float(p[1]), float(r.uniform(0, 360)), s, s * kinds[k][0][2] * .55))
    print("stones at his feet", len(put_))
    for k, (size_, mat) in enumerate(kinds): laid(f"stone-{k}", C_[k], boulder(90 + k, size_, mat, 150), boulder(90 + k, size_, mat, 56), n=10, reach=.4)
    # driftwood and the two pale trees on the ledge
    laid("log", [(*on(26, .2), 68., 1., .35), (*on(16, 1.2), 100., .7, .3), (*b_(8.5, -4.4), 20., .5, .08), (*b_(5.5, 4.6), 305., .38, .06)], log(), n=12, reach=2)
    q = math.degrees(math.atan2(*IN[50])); [laid(f"birch-{k}", [(*on(s, 2.6), q + e, 1., 0.)], birch(k + 3, h), n=6) for k, (s, h, e) in enumerate(((25., 9.5, 10), (26.2, 8., -20)))]
    T = []; tree = lambda s, d, h, w, form, color, light: T.append((*map(float, on(s, d)), h, w, form, color, light))
    pines = [[] for _ in range(4)]
    for i in range(44): pines[i % 4].append((*map(float, on(16 + i * 1.12 + r.normal(0, .5), r.uniform(11.5, 21))), float(r.uniform(0, 360)), float(r.uniform(.82, 1.2)), 0.))
    for k, q in enumerate(pines): many(f"pine-{k}", q, pine(20 + k), pine(20 + k, fine=False), n=5, reach=4)
    G_ = [[] for _ in range(3)]; Q_ = [[] for _ in range(3)]
    for i in range(1500): s, d = r.uniform(8, 66), r.uniform(4., 16); G_[i % 3].append((*map(float, on(s, d)), float(r.uniform(0, 360)), float(r.uniform(.7, 1.5)), 0.))
    for i in range(230): s, d = r.uniform(8, 66), r.choice((r.uniform(4., 8.6), r.uniform(10.2, 16))); Q_[i % 3].append((*map(float, on(s, d)), float(r.uniform(0, 360)), float(r.uniform(.6, 1.5)), 0.))
    for k in range(3): laid(f"grass-{k}", G_[k], tuft(k), tuft(k, 14), n=2, reach=.2); laid(f"brush-{k}", Q_[k], brush(k), brush(k, False), n=3, reach=.4)
    for i in range(6): h = r.uniform(4.5, 7.5); tree(r.uniform(14, 60), r.uniform(14, 18), h, h * .7, 5, r.choice(["brown", "rust"]), int(r.integers(12, 24)))
    T.sort(key=lambda t: near(t[0], t[1])); tip = [tuple(on(s, d)) for s, d in ((0, -8), (66, -8), (66, 12), (16, 12), (10, 20), (0, 20))]; beach = [tuple(b_(f, s)) for f, s in ((-9, -30), (30, -30), (30, 46), (-9, 46))]
    woods.T["form"][woods.T["form"] == 5] = 0; woods.grow(clear=[tip, beach], extra=T); woods.reach_out(clear=[tip, beach], near=380.)
    seen_far = lambda x, y: math.hypot(x - 300, y + 180) > 1750
    from scipy.spatial import cKDTree; old = cKDTree(np.column_stack([woods.T["x"], woods.T["y"]])); X_, Y_ = np.concatenate([r.uniform(-680, 620, 600000), r.uniform(-1400, -300, 300000)]), np.concatenate([r.uniform(-330, 700, 600000), r.uniform(-500, 1250, 300000)]); H_ = woods.dem(X_, Y_) - LAKE; far_ = old.query(np.column_stack([X_, Y_]))[0]; mine = {}; M_ = []      # gaps in the woods across the cove, and brush down its bank
    for x, y, h_, d_ in zip(X_, Y_, H_, far_):
        low = h_ < 7; out_ = math.hypot(x - 300, y + 180) > 900; g_ = tuple(int(v // (4 if low else 10 if out_ else 6)) for v in (x, y)) + (low, out_)
        if h_ < 1.6 or (low and out_) or d_ < (2.5 if low else 7 if out_ else 4.5) or math.hypot(x - 300, y + 165) < 75 or g_ in mine or seen_far(x, y): continue
        mine[g_] = 1; h = r.uniform(1.4, 4.2) if low else r.uniform(10, 15) if out_ else r.uniform(8, 14); M_.append((float(x), float(y), h, h * (1.5 if low else 1. if out_ else .7), 0 if low else 5, r.choice(["brown", "gray", "gray", "rust"]), int(r.integers(8, 26))))
    print("filled in across the cove", len(mine))
    M_.sort(key=lambda q: math.hypot(q[0] - 300, q[1] + 180)); A = list(zip(*M_)); X_, Y_ = np.array(A[0]), np.array(A[1]); low = np.array(A[4]) == 0; new = dict(x=X_, y=Y_, z=woods.dem(X_, Y_), h=np.array(A[2]), w=np.array(A[3]), form=np.array(A[4]), color=np.array([woods.NAMES.index(k) for k in A[5]]), light=np.array(A[6]), vary=np.where(low, r.integers(0, 8, len(low)) * 4 + r.choice((0, 3), len(low)), r.integers(0, 32, len(low))))      # low ones only as the two full crowns, which reach the ground like brush
    O = woods.T; far_ = np.hypot(O["x"] - 300, O["y"] + 180); hand = np.arange(len(far_)) < len(T); all_ = {k: np.concatenate([O[k], new[k]]) for k in O}; far_ = np.concatenate([np.where(hand, 0, far_), np.hypot(X_ - 300, Y_ + 180)]); hides = np.ones(len(far_), bool)
    for ex, ey in ((316, -184), (291, -205), (270, -208), (262, -177)): q = np.linspace(.04, .985, 40)[:, None]; dx, dy = all_["x"] - ex, all_["y"] - ey; line = LAKE + 5 + (all_["z"] + all_["h"] - LAKE - 5) * q; hides &= ~(woods.dem((ex + dx * q).ravel(), (ey + dy * q).ravel()).reshape(line.shape) + np.where(np.hypot(dx, dy) * (1 - q) > 40, 5, 0) * (woods.dem((ex + dx * q).ravel(), (ey + dy * q).ravel()).reshape(line.shape) > LAKE + 1) < line).all(0)
    keep_ = ~hides | (np.arange(len(hides)) < len(O["x"])); all_ = {k: v[keep_] for k, v in all_.items()}; far_, hides = far_[keep_], hides[keep_]; far_ = far_ + 4000 * hides; print("trees seen on the way", int((~hides).sum())); woods.T = {k: v[np.argsort(far_, kind="stable")] for k, v in all_.items()}; woods.save()      # nearest first, so that the water mirrors the whole cove
    over = lambda x, y, h, *q: [x, y, round(LAKE + h - z(x, y), 2), *q]      # ways over the water, metres above the lake
    eye = lambda x, y, h: round(float(top(x, y)[0]) + h, 2); a, b = P["spots"]; sea = dict(sky=dict(hazeKm=4.5, tint=[.26, .34, .50], deep=[.030, .042, .060], deep2=[.036, .05, .07]))
    single = []
    for o in OUT:
        if not any(k in o["file"] for k in ("crag-", "rock-", "pine-", "birch-", "shore-ground")): continue
        for q in list(o["at"]):
            if "rock-" in o["file"] and (q[3] < .62 or near(q[0], q[1]) < 12): continue
            single.append({k: o[k] for k in ("file", "lite") if k in o} | dict(x=q[0], y=q[1], z=round(q[4] if o.get("level") else z(q[0], q[1]) + q[4], 2), yaw=q[2], k=q[3])); o["at"].remove(q)
    OUT[:] = single + [o for o in OUT if o["at"]]; print("mirrored one by one", len(single))
    done(keep=[], stand={"jc-point": dict(z=eye(a["x"], a["y"], 1.65)), "jc-shore": dict(z=eye(b["x"], b["y"], 1.05), mood=dict(dome=1, light=dict(sun=[1.5, .82, .38], sky=[.36, .38, .46]), **sea), via=[over(*q) for q in ((343, -160, 3.2, 262, 0, 40), (316, -184, 4.2, 283, 2, 50), (291, -205, 4.6, 290, 1, 54), (270, -208, 4., 268, 0, 54))])}, plants=dict(clear=[[[round(x, 1), round(y, 1)] for x, y in g] for g in (tip, beach)]))
