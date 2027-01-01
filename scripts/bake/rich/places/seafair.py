"""Seafair, Seattle: the ramp at Boeing Field with Mount Rainier behind, and the shore of Lake Washington below the show, both without the aircraft. Where on the ramp he stood isn't known, so these are places that fit his photos."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *
from places.terrace import *
import seattle_models as S_
from far_shore import suburbs, HILL

C, YAW = (-640., -3130.), 151; at = ground(C, YAW); IDS = [i for s in P["spots"] for i in s["photos"]]; B = load("building"); I = load("infrastructure"); WL = P["base_m"]
RAMP = shapely.union_all([a["g"].buffer(0) for a in I if a.get("class") == "apron" and a["g"].area > 1 and math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 500]); BROWN = PAINT(len(PAINTS)); SNOW, BARE, SAND = (PAINT(len(PAINTS) + k) for k in (1, 2, 3)); MORE = PAINTS + [[.15, .072, .028, .35], [.40, .47, .57, 0], [.115, .165, .245, 0], [.33, .29, .22, 0]] + HILL + [[.44, .43, .41, 0, 3]]; CONCRETE_ = PAINT(len(PAINTS) + 11)


def noise_(u, v, seed):
    """Smooth random hills between 0 and 1."""
    G = np.random.default_rng(seed).random((97, 97)); u, v = np.broadcast_arrays(np.asarray(u, float) + 400, np.asarray(v, float) + 40); i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: G[p % 97, q % 97]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b


ridge_ = lambda u, v, seed: 1 - 2 * abs(2 * noise_(u, v, seed) - 1)


def rainier(far=14000., bearing=151.2, true=84200.):
    """Mount Rainier as it stands over the field, drawn nearer and smaller: its outline from the northwest, with the snow of August above bare ridges."""
    k = far / true; O = [(-19, 1050), (-15, 1350), (-11, 1800), (-8.4, 2250), (-6.6, 2800), (-5.7, 3120), (-5.35, 3390), (-5.0, 3150), (-4.3, 3230), (-3.2, 3620), (-2.0, 4010), (-1.0, 4290), (-.3, 4385), (.3, 4392), (.8, 4320), (1.4, 4301), (1.9, 4180), (2.8, 3800), (3.8, 3330), (5.2, 2820), (7.2, 2330), (10, 1880), (14, 1420), (19, 1050)]
    X = np.linspace(-19, 19, 210); T_ = np.interp(X, *zip(*O)); r = np.random.default_rng(4); lines = [(r.uniform(.5, 4.2), r.uniform(0, 6)) for _ in range(16)]; T_ = T_ + sum(np.sin(X * q * 2.4 + p) for q, p in lines) * 7
    b = math.radians(bearing); f, s = np.array((math.sin(b), math.cos(b))), np.array((math.cos(b), -math.sin(b))); rows = 46; spots_ = r.normal(0, .28, (rows, len(X))); P_ = np.zeros((rows, len(X), 3)); rib = np.zeros((rows, len(X)))
    for j, t in enumerate(np.linspace(0, 1, rows)):                                  # 0 at the foot, 1 at the crest
        h = 700 + (T_ - 700) * t; spread_ = X * (1 + .10 * (1 - t)); fan = np.arctan2(X, 1.2 + 3.5 * (1 - t) + .4); fold = 1.1 * ridge_(fan * 4.2 + .5 * noise_(fan * 5, t * 4, 7), t * 1.7, 1) + .6 * ridge_(fan * 11, t * 4 + X * .12, 2) + .35 * ridge_(X * 2.6, t * 10, 3); rib[j] = fold
        d = far / k / 1000 - (1 - t) * 9.5 * np.clip((T_ - 700) / 3700, .15, 1) - fold * .55 * np.sin(math.pi * min(1, t * .98 + .02)) ** .5; P_[j, :, :2] = np.array(C) + (f * d[:, None] + s * spread_[:, None]) * 1000 * k; P_[j, :, 2] = (h - 477) * k
    N = np.cross(np.gradient(P_, axis=1), np.gradient(P_, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None]; N *= np.sign((N[..., :2] @ -f).sum()) or 1; m = Mesh(); W, R_ = [], []; n = len(X)
    for j in range(rows - 1):
        for i in range(n - 1):
            h = P_[j, i, 2] / k + 477; q = rib[j, i] + spots_[j, i]; snow = h > 2050 + 420 * q and not (q > .82 and h < 3700); u = j * n + i; F_ = [(u, u + 1, u + n + 1), (u, u + n + 1, u + n)]; (W if snow else R_).extend(F_)
    a, b_, c = (P_.reshape(-1, 3)[q] for q in (W or R_)[0]); flip = np.cross(b_ - a, c - a)[:2] @ -f < 0; turn = (lambda F: [t[::-1] for t in F]) if flip else (lambda F: F); V, M_ = [tuple(map(float, p)) for p in P_.reshape(-1, 3)], [tuple(map(float, p)) for p in N.reshape(-1, 3)]
    m.add(V, M_, turn(W), SNOW); m.add(V, M_, turn(R_), BARE); return m


def hydroplane(fine=True):
    """An unlimited hydroplane: two runners in front, a closed cockpit, the engine's cowl and the wing across the tail."""
    m = Mesh(); L = lambda ps, mat: both(m, ps, mat)
    for s in (-1, 1):
        A = [(s * 1.05, 4.6, .55), (s * 1.85, 4.5, .55), (s * 2.1, 1.0, .72), (s * 2.1, -1.2, .75), (s * 1.0, -1.2, .8), (s * .95, 1.6, .85)]; L(A, RED); L([(s * 1.05, 4.6, .55), (s * 1.85, 4.5, .55), (s * 1.95, 1.2, .05), (s * 1.0, 1.2, .05)], WHITE); L([(s * 1.85, 4.5, .55), (s * 2.1, 1.0, .72), (s * 2.1, -1.2, .75), (s * 2.0, -1.2, .1), (s * 1.95, 1.2, .05)], RED); L([(s * 1.05, 4.6, .55), (s * .95, 1.6, .85), (s * 1.0, -1.2, .8), (s * 1.0, -1.2, .1), (s * 1.0, 1.2, .05)], WHITE)
        L([(s * .95, 1.6, .85), (s * 1.0, -1.2, .8), (s * 1.15, -4.6, .75), (s * .5, -4.6, 1.05), (s * .5, 1.6, 1.05)], WHITE); L([(s * 1.0, -1.2, .8), (s * 1.15, -4.6, .75), (s * 1.15, -4.6, .15), (s * 1.0, -1.2, .1)], RED); L([(s * 1.3, -4.3, .7), (s * 1.3, -5.1, .7), (s * 1.3, -5.3, 2.3), (s * 1.3, -4.4, 2.3)], RED)
    ring = lambda y, w, h, z0: [(w * math.cos(t), y, z0 + h * math.sin(t)) for t in np.linspace(0, math.pi, 13 if fine else 7)]; loft(m, [ring(3.3, .12, .12, .8), ring(2.6, .38, .35, .85), ring(1.7, .5, .55, .9)], RED, flip=True); loft(m, [ring(1.7, .5, .55, .9), ring(1.0, .5, .85, .9), ring(.2, .5, .9, .95)], GLASS, flip=True); loft(m, [ring(.2, .52, .92, .95), ring(-1.2, .6, 1.0, .95), ring(-3.2, .55, .9, .95), ring(-4.3, .35, .5, .95)], WHITE, flip=True)
    m.box(-1.95, 1.95, -5.3, -4.5, 2.3, 2.38, RED, bottom=True); m.box(-.95, .95, -4.6, 1.6, .1, .8, WHITE, bottom=True); L([(-1.0, 1.6, .85), (1.0, 1.6, .85), (.95, 2.6, .8), (-.95, 2.6, .8)], RED); return m


if __name__ == "__main__":
    for k, a in enumerate(sorted((a for a in B if a["g"].area > 1500 and math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 950), key=lambda a: -a["g"].area)[:22]): drawn(f"bfi-{k}", a, a.get("height") or 8, "hangar")
    ST = [(36.5, 16, -105, 4), (21, 9, -42, 5), (2, 0, 1, 5.5), (4, 14, -20, 13)]                                    # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.4) for a, b, *_ in ST] + [(a, b, 3) for a in np.arange(0, 24, 2.5) for b in (0, 8, 14)]; showground(at, YAW, 60, -22, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-20, -62), (150, 84), (238, -70))], flood(), reach=3, n=12); many("windsock", [(-470., -3140., 45, 1.2, 0)], windsock(), reach=2, n=12)
    rail_ = Mesh()                                                                            # the low red and white barricades of his photo, end to end along the ramp
    for k in range(6): rail_.box(-1.5 + .5 * k, -1.0 + .5 * k, -.07, .07, .16, .40, RED if k % 2 else WHITE)
    for x in (-1.1, 1.1): rail_.box(x - .05, x + .05, -.22, .22, 0, .50, DARK)
    many("barricade", [(*at(47 + .1 * b, b), YAW - 5.7, 1, 0) for b in np.arange(-34, 70, 3.02)], rail_, reach=.8, n=14)
    fence = Mesh(); fence.box(-3.02, 3.02, -.09, .09, 0, 2.9, CONCRETE_); fence.box(-3.02, 3.02, -.13, .13, 2.9, 3.0, PALE)
    for x in (-3, 0): fence.box(x - .10, x + .10, -.16, -.09, 0, 2.95, PALE)
    far_side = [(*at(168 + .1 * b, b), YAW - 5.7, 1, 0) for b in np.arange(-150, 40, 6.02)] + [(*at(a, -152), YAW + 90, 1, 0) for a in np.arange(-60, 154, 6.02)]; many("blast-fence", far_side, fence, reach=2, n=16)
    post = Mesh()
    for k in range(9): post.box(-.22, .22, -.22, .22, 1.1 * k, 1.1 * k + 1.1, (RED, WHITE)[k % 2])
    post.box(-1.1, 1.1, -.3, .3, 9.9, 10.3, PALE); many("banded-post", [(*at(163, b), YAW, 1, 0) for b in (-140, -78, -34, 34)] + [(*at(a, -145), YAW + 90, 1, 0) for a in (-40, 10, 60, 110)], post, reach=2, n=14)
    # ---- what stands at the edge of the ramp in each view: hangars with round roofs, tents, light towers, carts and trucks
    def round_hangar(w=38., d=30., h=7.5, fine=True):
        m = Mesh(); n = 24 if fine else 12; arc = [(w / 2 * math.cos(t), h + 5.2 * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]; out = [(x * 1.02, u + .25) for x, u in arc]
        loft(m, [[(x, y, u) for x, u in out] for y in np.linspace(-d / 2 - .8, d / 2 + .8, 9)], BROWN, flip=True)
        for y, q in ((d / 2, 1), (-d / 2, -1)): both(m, [(x, y, u) for x, u in arc], TAN)
        for x in (-w / 2, w / 2): both(m, [(x, -d / 2, 0), (x, d / 2, 0), (x, d / 2, h), (x, -d / 2, h)], TAN)
        both(m, [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, -d / 2, h), (-w / 2, -d / 2, h)], TAN)
        for k in range(8):                                                                    # tall sliding doors, two of them pushed aside
            x0 = -w / 2 + w / 8 * k; dark = k in (3, 4); m.box(x0 + .06, x0 + w / 8 - .06, d / 2 - (.9 if dark else .1), d / 2 + (.02 if dark else .12 + .10 * (k % 2)), 0, h - .5, DARK if dark else CLOTH if k % 2 else PALE)
            if not dark: m.box(x0 + .5, x0 + w / 8 - .5, d / 2 + .1, d / 2 + .26 + .10 * (k % 2) - .1, h - 2.4, h - 1.1, GLASS)
        both(m, [(-w / 2, d / 2 + .02, 0), (w / 2, d / 2 + .02, 0), (w / 2, d / 2 + .02, h), (-w / 2, d / 2 + .02, h)], TAN) if not fine else None; m.box(-w / 2, w / 2, d / 2, d / 2 + .3, h - .5, h, PALE); return m
    TAN = PAINT(len(PAINTS) + 12); MORE.append([.52, .43, .30, 0]); run = [shapely.LineString([(a, b), (c, d)]) for a, b, c, d in ((-379.2, -3075, -1890.3, -428.2), (-1038, -1689.8, -1598.9, -709.5))]; solid = [a["g"] for a in B]
    def seen(k, side, far):
        a, b, w, _ = ST[k]; q = math.radians(YAW + w + side); x, y = at(a, b); return x + far * math.sin(q), y + far * math.cos(q), (YAW + w + side + 180) % 360
    def fits(x, y, r_): g = shapely.Point(x, y).buffer(r_); return all(g.distance(q) > 45 for q in run) and not any(g.intersects(q) for q in solid)
    Hs = []
    for k, side, far in ((0, -17, 215), (0, 2, 235), (0, 24, 205), (1, -20, 225), (1, 6, 240), (1, 19, 215), (3, -24, 230), (3, 27, 235)):
        for f_ in (0, 25, 50, 80, -25):
            x, y, w = seen(k, side, far + f_); good = fits(x, y, 21) and all(math.hypot(x - u, y - v) > 44 for u, v, *_ in Hs)
            if good: break
        print("hangar", k, side, far + f_, good); Hs += [(x, y, w, 1, 0)] if good else []
    many("round-hangar", Hs, round_hangar(), round_hangar(fine=False), reach=8, n=16)
    many("ramp-tent", [(*seen(k, s_, f_), 1, 0) for k, s_, f_ in ((0, -21, 74), (0, -16, 76), (1, 14, 92), (1, 18.5, 94), (3, -22, 88))], tent(6, 6, CLOTH), tent(6, 6, CLOTH, False), reach=4, n=22); many("ramp-tent-blue", [(*seen(k, s_, f_), 1, 0) for k, s_, f_ in ((0, -11, 79), (1, 23, 97))], tent(6, 6, BLUE), tent(6, 6, BLUE, False), reach=4, n=22)
    tower_ = Mesh(); tower_.box(-.7, .7, -1.3, 1.3, .45, 1.5, YELLOW, bottom=True); tube(tower_, (0, 0, 1.5), (0, 0, 7.2), .09, .06, BRIGHT); tower_.box(-1.0, 1.0, -.06, .06, 7.1, 7.2, DARK_METAL, bottom=True)
    for x in (-.8, -.27, .27, .8): tower_.box(x - .2, x + .2, .06, .22, 7.2, 7.6, WHITE, bottom=True)
    for s_ in (-1, 1): disc(tower_, (s_ * .78, 0, .34), (s_, 0, 0), .34, DARK, 14); tower_.box(min(s_ * .6, s_ * .78), max(s_ * .6, s_ * .78), -.3, .3, .1, .6, DARK, bottom=True)
    many("light-cart", [(*seen(k, s_, f_), 1, 0) for k, s_, f_ in ((0, 15, 58), (0, -5, 82), (1, -13, 70), (1, 9, 84), (2, 13, 66), (3, 14, 72))], tower_, reach=2, n=20); many("ramp-cart", [(p[0], p[1], p[2] + 70, 1, 0) for p in (seen(0, 7, 52), seen(1, -5, 60), seen(2, -12, 58), seen(3, -9, 64))], cart(), reach=2, n=20)
    many("ramp-truck", [(p[0], p[1], p[2] + 80, 1, 0) for p in (seen(0, 19, 118), seen(1, -16, 130), seen(3, 20, 125))], truck(), reach=3, n=20)
    OUT.append(dict(file=finish(rainier(), "rainier", reach=.1, n=2), x=0, y=0, z=0, yaw=0)); w = [(rnd.uniform(.05, .5), rnd.uniform(0, 6)) for _ in range(7)]; OUT.append(dict(file=finish(S_.ridge(C, 104, 204, 12600, lambda a: 165 + 14 * sum(math.sin(a * q * 2 + p) for q, p in w), base=-30), "foothills", reach=.1, n=2), x=0, y=0, z=0, yaw=0))
    # ---- the lake: boats tied up along the log boom, and what people bring to the lawn
    K = []; r = random.Random(5)
    for row, (x0, n) in enumerate(((1085, 26), (1118, 22))):
        for k in range(n): y = 2830 + 26 * k + r.uniform(-5, 5); K.append([round(x0 + (y - 2830) * .10 + r.uniform(-3, 3), 1), round(y, 1), round(r.choice((84, 88, 264, 270)) + r.uniform(-7, 7), 1), round(r.uniform(.9, 1.35), 2), round(WL, 2)])
    for a, d in ((-22, 390), (-14, 430), (-9, 370), (-4, 450), (1, 400), (6, 470), (-24, 640), (-19, 700), (-15, 610), (-11, 760), (-7, 690), (-3, 820), (2, 730), (6, 640), (9, 860), (13, 700), (17, 780), (21, 660), (25, 720), (-21, 880), (-13, 930), (-1, 960), (11, 990), (19, 900)): K.append([round(766 + d * math.sin(math.radians(a)), 1), round(2878 + d * math.cos(math.radians(a)), 1), round(r.uniform(180, 250), 1), round(r.uniform(1, 1.4), 2), round(WL, 2)])      # and at anchor past the course
    r.shuffle(K); boom = Mesh()
    for k in range(46): y = 2822 + 15 * k; x = 1074 + (y - 2830) * .10; tube(boom, (x, y, WL + .05), (x + 1.45, y + 14.4, WL + .05), .42, .36, SLATE)
    from PIL import Image                                                                                               # a strip of gravel and stones along the water
    import data; W_ = np.asarray(Image.open(data.S + "water.png").convert("L"), float); deep = lambda x, y: (W_[int((.5 - y / P["size_m"]) * W_.shape[0]), int((x / P["size_m"] + .5) * W_.shape[1])] - 128) / 2.2
    soft = lambda x, y: np.mean([deep(x + a, y + b) for a in (-4, 0, 4) for b in (-4, 0, 4)]); near_ = [(x, y, soft(x, y)) for x in np.arange(640, 930, 2) for y in np.arange(2776, 3050, 2)]
    beach = shapely.union_all([shapely.box(x - 1, y - 1, x + 1, y + 1) for x, y, s in near_ if -13 < s < 2.5]).buffer(3).buffer(-3).simplify(.6); gravel = Mesh(); drape(gravel, beach, .05, SAND, 6.); q_ = list(shapely.segmentize(max(getattr(beach, "geoms", [beach]), key=lambda g: g.area).exterior, 4.).coords)
    for a, b in zip(q_, q_[1:]): both(gravel, [(*a, z(*a) - .8), (*b, z(*b) - .8), (*b, z(*b) + .05), (*a, z(*a) + .05)], SAND)
    world("beach", gravel, reach=.3, n=6); stones = Mesh(); edge = [(x, y) for x, y, s in near_ if -1.6 < s < 1.4]; r.shuffle(edge)
    for x, y in edge[:420]: X, Y = x + r.uniform(-1, 1), y + r.uniform(-1, 1); rock(stones, X, Y, max(z(X, Y), WL - .1) - .05, r.uniform(.25, .7), r)
    print("beach", round(beach.area), len(edge)); world("shore", stones, reach=2, n=10); world("log-boom", boom, reach=.5, n=6)
    for k, (n, f) in enumerate((("cruiser", lambda q: cruiser(13, q)), ("cruiser-red", lambda q: cruiser(10, q, RED)), ("sloop", lambda q: sloop(10.5, q)), ("cruiser-black", lambda q: cruiser(16, q, DARK)))): OUT.append(dict(file=finish(f(True), n, ground=0, reach=4, n=28), lite=finish(f(False), n + "-lite", ground=0, reach=4, n=16), at=K[k::4], level=True))
    # ---- the view north: the two floating bridges of Interstate 90, low on the water, climbing onto piers at both shores, and the hills behind
    lid = Mesh(); W0, E0 = np.array((40., 5050.)), np.array((2410., 5000.)); rise = lambda t: 5.2 + 13 * max(0, 1 - t / .13, 1 - (1 - t) / .13) ** 1.3
    for off, wide in ((0, 15), (52, 11)):
        for k in range(60):
            t0, t1 = k / 60, (k + 1) / 60; p, q = W0 + (E0 - W0) * t0, W0 + (E0 - W0) * t1; h0, h1 = WL + rise(t0), WL + rise(t1); S, N = off - wide, off + wide
            for y0, a0, b0, a1, b1 in ((S, -2., 1., -2., 1.), (N, -2., 1., -2., 1.)): both(lid, [(p[0], p[1] + y0, h0 + a0), (q[0], q[1] + y0, h1 + a1), (q[0], q[1] + y0, h1 + b1), (p[0], p[1] + y0, h0 + b0)], PALE)
            both(lid, [(p[0], p[1] + S, h0), (q[0], q[1] + S, h1), (q[0], q[1] + N, h1), (p[0], p[1] + N, h0)], SLATE)
            if .13 < t0 < .87: lid.box(p[0], q[0], p[1] + S - 2, p[1] + N + 2, WL - .5, WL + 2.4, PALE)
            if not .13 < t0 < .87: lid.box(p[0] - 1.6, p[0] + 1.6, p[1] + S + 2, p[1] + N - 2, WL - 1, h0 - 1.9, PALE)
            else:
                for e in (.0, .33, .66): c = p + (q - p) * e; lid.box(c[0] - .6, c[0] + .6, c[1] + S + 1, c[1] + N - 1, WL + 2.4, h0 - 1.9, PALE)
    OUT.append(dict(file=finish(lid, "floating-bridges", reach=.1, n=2), x=0, y=0, z=0, yaw=0)); suburbs((766, 2878), (-62, 62), (-3600, 7000), (-600, 9400), len(PAINTS) + 4, most=620, near=2600)
    LAKE = [(766.1, 2878.4, 0, 4), (770., 2873., 14, 6), (760., 2875., 350, 7)]; ok = lambda x, y: -60 < soft(x, y) < -9 and all(math.hypot(x - a, y - b) > 4 for a, b, *_ in LAKE); L = [(r.uniform(690, 800), r.uniform(2850, 2935)) for _ in range(260)]; L = spread([p for p in L if ok(*p)], 4.2, 46); far_ = [p for p in L if all(math.hypot(p[0] - a, p[1] - b) > 11 for a, b, *_ in LAKE)]; put = lambda q: [(x, y, r.uniform(55, 105), 1, 0) for x, y in q]
    NEAR = [(761, 2888.5), (755, 2884)], [(776, 2884.5)], [(762.6, 2887), (768.6, 2888.2), (774.4, 2884), (756.6, 2883)]; print('near', [round(soft(*p), 1) for q in NEAR for p in q])
    near_u = [(x, y, r.uniform(0, 45), 1, 0) for x, y in NEAR[0]]; many("umbrella-near", near_u, parasol(RED, WHITE, 2), parasol(RED, WHITE, 1), reach=2, n=26); many("umbrella-near-blue", [(*NEAR[1][0], 20, 1, 0)], parasol(BLUE, YELLOW, 2), parasol(BLUE, YELLOW, 1), reach=2, n=26)
    many("umbrella", put(far_[0::6]), parasol(RED, WHITE, 1), parasol(RED, WHITE, 0), reach=2, n=16); many("umbrella-blue", put(far_[1::6]), parasol(BLUE, YELLOW, 1), parasol(BLUE, YELLOW, 0), reach=2, n=16); many("lawn-chair", [(x + d, y + e, w, 1, 0) for x, y, w, *_ in put(NEAR[2] + L[2:]) for d, e in ((0, 0), (.15, .8))], chair(), few=40, reach=.8, n=12); many("towel", put(L[3::6]), towel(), reach=1, n=8); many("sun-tent", put([p for p in far_[4::12] if math.hypot(p[0] - 766, p[1] - 2875) > 24]), tent(3, 3, BLUE), tent(3, 3, BLUE, False), reach=3, n=20)
    street_life(380, off=RAMP.buffer(15), lamps=False)
    # ---- where he stands, and what flies
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); num = lambda i: IDS.index(i) if i in IDS else 0; F1, F2 = P["spots"][0]["photos"], P["spots"][1]["photos"]; short = lambda i: i.replace("seafair-img-", "").replace("-enhanced-nr", ""); AIR = {"1556", "1331", "1334", "1343", "1419", "1513", "1514", "1517", "1524", "1527", "1562-2", "1562"}; LINE = {"1544", "1541", "1278", "1433", "1450", "1463", "1498", "1499", "1504", "1505"}; CREW = {"1178", "1470", "1203", "1205", "1345", "1348", "1351", "1354", "1365", "1369", "1375", "1388", "1394", "1396", "1399", "1434", "1436", "1437", "blues-smoke", "1438", "1440", "1441", "1442", "1446", "1473", "1477"}
    kind = lambda i: 3 if short(i) in AIR else 2 if short(i) in LINE else 1 if short(i) in CREW else 0; G_ = [[i for i in F1 if kind(i) == k] for k in range(4)]; H_ = [[i for i in F2 if short(i) in q] for q in (("2002", "1783", "1800"), ("2019", "2158"))]; H_.append([i for i in F2 if not any(i in q for q in H_)])
    way = lambda *L: [[*at(a, b)[:2], h, YAW + w, 5, 62] for a, b, h, w in L]; SP = []
    for k, (n, (a, b, w, p)) in enumerate(zip(("boeing-field", "crew", "rainier", "diamond"), ST)): x, y, h = eye(a, b); SP.append(dict(id="seafair-" + n, photos=G_[k], x=x, y=y, z=h, yaw=(YAW + w) % 360, pitch=p, hfov=(56, 52, 38, 62)[k], expose=1.15, mood=dict(sky=dict(hazeKm=(1.5, 1.7, 15, 2.2)[k], air=[.90, .97, 1.06], leaf=[.60, .66, .62], land=[.92, .90, .84])), estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {})))
    for n, q, (x, y, w, p) in zip(("lake", "catalina", "apache"), H_, LAKE): SP.append(dict(id="seafair-" + n, photos=q, x=x, y=y, z=round(z(x, y) + 1.75, 2), yaw=w, pitch=p, hfov=62, expose=1.1, mood=dict(sky=dict(leaf=[.74, .80, .70])), estimated=["pitch", "hfov"] if n == "lake" else ["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if n != "lake" else {})))
    print([(s["id"], len(s["photos"])) for s in SP], sum(len(s["photos"]) for s in SP), len(IDS))
    over = lambda *L: [[leg, x, y, h, b, 1] for leg, x, y, h, b in L]      # on the map, over the lake
    F = [dict(file=finish(hydroplane(), "hydroplane", ground=0, reach=2, n=24), lite=finish(hydroplane(False), "hydroplane-lite", ground=0, reach=2, n=16), slow=9, trails=dict(pipes=[], engine=-4.6, fire=0, soot=0, show=[0, -5, .5, 7]), path=over(*[(g, x, y, WL + .12, b) for g, x, y, b in ((3.80, 1010, 3560, 0), (3.93, 890, 3200, 0), (4.02, 800, 3085, -3), (4.12, 700, 3075, -6), (4.30, 590, 3180, -6))]))]                 # no aircraft: only his photos show them (Nathan, December 30)
    done(flights=F, spots=SP, plants=dict(clear=[[[745, 2862], [785, 2862], [830, 2960], [690, 2960], [690, 2900]]], rich=dict(paints=MORE)))
