"""Seafair, Seattle: the ramp at Boeing Field where the Blue Angels park, with Mount Rainier behind, and the shore of Lake Washington below the show. Where on the ramp he stood isn't known, so these are places that fit his photos."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *
import lake_show, seattle_models as S_

C, YAW = (-640., -3130.), 151; at = ground(C, YAW); IDS = [i for s in P["spots"] for i in s["photos"]]; B = load("building"); I = load("infrastructure"); WL = P["base_m"]
RAMP = shapely.union_all([a["g"].buffer(0) for a in I if a.get("class") == "apron" and a["g"].area > 1 and math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 500]); BROWN = PAINT(len(PAINTS)); SNOW, BARE, SAND = (PAINT(len(PAINTS) + k) for k in (1, 2, 3)); MORE = PAINTS + [[.15, .072, .028, .35], [.40, .47, .57, 0], [.115, .165, .245, 0], [.33, .29, .22, 0]]


def rainier(far=14000., bearing=151.2, true=84200.):
    """Mount Rainier as it stands over the field, drawn nearer and smaller: its outline from the northwest, with the snow of August above bare ridges."""
    k = far / true; O = [(-19, 1050), (-15, 1350), (-11, 1800), (-8.4, 2250), (-6.6, 2800), (-5.7, 3120), (-5.35, 3390), (-5.0, 3150), (-4.3, 3230), (-3.2, 3620), (-2.0, 4010), (-1.0, 4290), (-.3, 4385), (.3, 4392), (.8, 4320), (1.4, 4301), (1.9, 4180), (2.8, 3800), (3.8, 3330), (5.2, 2820), (7.2, 2330), (10, 1880), (14, 1420), (19, 1050)]
    X = np.linspace(-19, 19, 170); T_ = np.interp(X, *zip(*O)); r = np.random.default_rng(4); lines = [(r.uniform(.5, 4.2), r.uniform(0, 6)) for _ in range(16)]; T_ = T_ + sum(np.sin(X * q * 2.4 + p) for q, p in lines) * 7
    b = math.radians(bearing); f, s = np.array((math.sin(b), math.cos(b))), np.array((math.cos(b), -math.sin(b))); rows = 34; spots_ = r.normal(0, .28, (rows, len(X))); P_ = np.zeros((rows, len(X), 3)); rib = np.zeros((rows, len(X)))
    for j, t in enumerate(np.linspace(0, 1, rows)):                                  # 0 at the foot, 1 at the crest
        h = 700 + (T_ - 700) * t; spread_ = X * (1 + .10 * (1 - t)); fan = np.arctan2(X, 1.2 + 3.5 * (1 - t) + .4); fold = sum(np.sin(fan * (4 + 3.2 * q) + p + 2.4 * t * math.sin(q * 5)) / (1 + i * .35) for i, (q, p) in enumerate(lines[:8])) * .5; rib[j] = fold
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


def visitor(name_, path, **k):
    make, paint = lake_show.NAMES[name_]; J = dict(pby=dict(gloss=.75, props=[[2.35, 19.46 / 2 - 3.45, 1.78, 1.83, 3], [-2.35, 19.46 / 2 - 3.45, 1.78, 1.83, 3]], slow=4), apache=dict(gloss=.12, rotor=[0, round(15.06 / 2 - lake_show.MAST, 3), 1.88, 7.6, 30], slow=2.5))[name_]; return craft(name_, make, paint, J) | dict(path=path) | k


if __name__ == "__main__":
    for k, a in enumerate(sorted((a for a in B if a["g"].area > 1500 and math.hypot(pt(a)[0] - C[0], pt(a)[1] - C[1]) < 950), key=lambda a: -a["g"].area)[:22]): drawn(f"bfi-{k}", a, a.get("height") or 8, "hangar")
    HEAD = YAW + 75; ROW = [(30 + 15 * k, -8 - 4 * k) for k in range(6)]                                # six jets side by side, their noses to the right and a little away from him
    ST = [(36.5, 16, -105, 4), (21, 9, -42, 5), (2, 0, 1, 5.5), (4, 14, -20, 13)]                                    # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.4) for a, b, *_ in ST] + [(a, b, 3) for a in np.arange(0, 24, 2.5) for b in (0, 8, 14)]; showground(at, YAW, 60, -22, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    shade = Mesh(); PARK = [parked("blues", [(*at(a, b), HEAD) for a, b in ROW], shade)]; world("shadows", shade, reach=.2, n=6)
    many("jet-brown", [(*at(a, b), YAW + w, 1.25, .05) for a, b, w in ((205, 44, 98), (216, 84, 96), (190, 124, 100))], jet(BROWN), jet(BROWN, False)); many("jet-blue", [(*at(a, b), YAW + w, 1.05, .05) for a, b, w in ((214, -62, 70), (168, -104, 64))], jet(BLUE), jet(BLUE, False))
    many("fuel-truck", [(*at(74, -34), YAW + 80, 1, 0), (*at(120, 48), YAW - 60, 1, 0)], truck(), reach=3, n=20); many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-20, -62), (150, 84), (238, -70))], flood(), reach=3, n=12); many("windsock", [(-470., -3140., 45, 1.2, 0)], windsock(), reach=2, n=12)
    OUT.append(dict(file=finish(rainier(), "rainier", reach=.1, n=2), x=0, y=0, z=0, yaw=0)); w = [(rnd.uniform(.05, .5), rnd.uniform(0, 6)) for _ in range(7)]; OUT.append(dict(file=finish(S_.ridge(C, 104, 204, 12600, lambda a: 165 + 14 * sum(math.sin(a * q * 2 + p) for q, p in w), base=-30), "foothills", reach=.1, n=2), x=0, y=0, z=0, yaw=0))
    # ---- the lake: boats tied up along the log boom, and what people bring to the lawn
    K = []; r = random.Random(5)
    for row, (x0, n) in enumerate(((1085, 26), (1118, 22))):
        for k in range(n): y = 2830 + 26 * k + r.uniform(-5, 5); K.append([round(x0 + (y - 2830) * .10 + r.uniform(-3, 3), 1), round(y, 1), round(r.choice((84, 88, 264, 270)) + r.uniform(-7, 7), 1), round(r.uniform(.9, 1.35), 2), round(WL, 2)])
    r.shuffle(K); boom = Mesh()
    for k in range(46): y = 2822 + 15 * k; x = 1074 + (y - 2830) * .10; tube(boom, (x, y, WL + .05), (x + 1.45, y + 14.4, WL + .05), .42, .36, SLATE)
    from PIL import Image                                                                                               # a strip of gravel and stones along the water
    import data; W_ = np.asarray(Image.open(data.S + "water.png").convert("L"), float); deep = lambda x, y: (W_[int((.5 - y / P["size_m"]) * W_.shape[0]), int((x / P["size_m"] + .5) * W_.shape[1])] - 128) / 2.2
    soft = lambda x, y: np.mean([deep(x + a, y + b) for a in (-4, 0, 4) for b in (-4, 0, 4)]); near_ = [(x, y, soft(x, y)) for x in np.arange(670, 930, 2) for y in np.arange(2776, 2960, 2)]
    beach = shapely.union_all([shapely.box(x - 1, y - 1, x + 1, y + 1) for x, y, s in near_ if -13 < s < 2.5]).buffer(3).buffer(-3).simplify(.6); gravel = Mesh(); drape(gravel, beach, .05, SAND, 6.); rim = shapely.segmentize(max(getattr(beach, 'geoms', [beach]), key=lambda g: g.area).exterior, 5.); q_ = list(rim.coords); [both(gravel, [(*a, z(*a) - 1.6), (*b, z(*b) - 1.6), (*b, z(*b) + .05), (*a, z(*a) + .05)], SAND) for a, b in zip(q_, q_[1:])]; world("beach", gravel, reach=.3, n=6); stones = Mesh(); edge = [(x, y) for x, y, s in near_ if -1.6 < s < 1.4]; r.shuffle(edge)
    for x, y in edge[:420]: X, Y = x + r.uniform(-1, 1), y + r.uniform(-1, 1); rock(stones, X, Y, max(z(X, Y), WL - .1) - .05, r.uniform(.25, .7), r)
    print("beach", round(beach.area), len(edge)); world("shore", stones, reach=2, n=10); world("log-boom", boom, reach=.5, n=6)
    for k, (n, f) in enumerate((("cruiser", lambda q: cruiser(13, q)), ("cruiser-red", lambda q: cruiser(10, q, RED)), ("sloop", lambda q: sloop(10.5, q)), ("cruiser-black", lambda q: cruiser(16, q, DARK)))): OUT.append(dict(file=finish(f(True), n, ground=0, reach=4, n=28), lite=finish(f(False), n + "-lite", ground=0, reach=4, n=16), at=K[k::4], level=True))
    LAKE = [(733., 2861., 80, 9), (741., 2869., 66, 11), (729., 2856., 90, 12)]; ok = lambda x, y: soft(x, y) < -15 and all(math.hypot(x - a, y - b) > 4 for a, b, *_ in LAKE); L = [(r.uniform(738, 790), r.uniform(2832, 2896)) for _ in range(160)]; L = spread([p for p in L if ok(*p)], 4.2, 40); far_ = [p for p in L if all(math.hypot(p[0] - a, p[1] - b) > 15 for a, b, *_ in LAKE)]; put = lambda q: [(x, y, r.uniform(55, 105), 1, 0) for x, y in q]
    many("umbrella", put(far_[0::6]), umbrella(RED, WHITE, False), umbrella(RED, WHITE, False, False), reach=2, n=20); many("umbrella-blue", put(far_[1::6]), umbrella(BLUE, YELLOW, False), umbrella(BLUE, YELLOW, False, False), reach=2, n=20); many("lawn-chair", [(x + d, y + e, w, 1, 0) for x, y, w, *_ in put(L[2:]) for d, e in ((0, 0), (.15, .8))], chair(), few=40, reach=.8, n=12); many("towel", put(L[3::6]), towel(), reach=1, n=8); many("sun-tent", put(far_[4::12]), tent(3, 3, BLUE), tent(3, 3, BLUE, False), reach=3, n=20)
    street_life(380, off=RAMP.buffer(15), lamps=False)
    # ---- where he stands, and what flies
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); num = lambda i: IDS.index(i) if i in IDS else 0; F1, F2 = P["spots"][0]["photos"], P["spots"][1]["photos"]; short = lambda i: i.replace("seafair-img-", "").replace("-enhanced-nr", ""); AIR = {"1556", "1331", "1334", "1343", "1419", "1513", "1514", "1517", "1524", "1527", "1562-2", "1562"}; LINE = {"1544", "1541", "1278", "1433", "1450", "1463", "1498", "1499", "1504", "1505"}; CREW = {"1178", "1470", "1203", "1205", "1345", "1348", "1351", "1354", "1365", "1369", "1375", "1388", "1394", "1396", "1399", "1434", "1436", "1437", "blues-smoke", "1438", "1440", "1441", "1442", "1446", "1473", "1477"}
    kind = lambda i: 3 if short(i) in AIR else 2 if short(i) in LINE else 1 if short(i) in CREW else 0; G_ = [[i for i in F1 if kind(i) == k] for k in range(4)]; H_ = [[i for i in F2 if short(i) in q] for q in (("2002", "1783", "1800"), ("2019", "2158"))]; H_.append([i for i in F2 if not any(i in q for q in H_)])
    way = lambda *L: [[*at(a, b)[:2], h, YAW + w, 5, 62] for a, b, h, w in L]; SP = []
    for k, (n, (a, b, w, p)) in enumerate(zip(("boeing-field", "crew", "rainier", "diamond"), ST)): x, y, h = eye(a, b); SP.append(dict(id="seafair-" + n, photos=G_[k], x=x, y=y, z=h, yaw=(YAW + w) % 360, pitch=p, hfov=(56, 52, 38, 62)[k], expose=1.15, estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {})))
    for n, q, (x, y, w, p) in zip(("lake", "catalina", "apache"), H_, LAKE): SP.append(dict(id="seafair-" + n, photos=q, x=x, y=y, z=round(z(x, y) + 1.75, 2), yaw=w, pitch=p, hfov=62, expose=1.1, estimated=["yaw", "pitch", "hfov"], **(dict(early=.34) if n != "lake" else {})))
    print([(s["id"], len(s["photos"])) for s in SP], sum(len(s["photos"]) for s in SP), len(IDS)); DIAMOND = [[0, 0, 0], [-8.5, -9.5, -1], [8.5, -9.5, -1], [0, -19, -2.2]]; DELTA = DIAMOND + [[-17, -19, -2], [17, -19, -2]]
    over = lambda *L: [[leg, x, y, h, b, 1] for leg, x, y, h, b in L]      # on the map, over the lake
    F = [f35([[1.30, 620, -330, 60, 0], [1.54, 260, -150, 46, -20], [1.70, 150, -20, 48, -46], [1.86, 170, 150, 100, -60], [2.04, 380, 420, 320, -30]], trails=dict(vapor=1.2)),
         fly("blues", [[2.30, 560, -420, 84, 0], [2.55, 210, -150, 56, -22], [2.68, 100, -26, 44, -56], [2.82, 150, 130, 70, -56], [3.03, 420, 420, 170, -30]], group=DIAMOND),
         f35(over((3.74, 1500, 3500, 190, 0), (3.84, 1080, 3140, 150, -20), (3.91, 905, 2960, 135, -55), (3.98, 930, 2760, 210, -60), (4.10, 1250, 2450, 420, -20)), flares=dict(at=.30, n=9, gap=16)),
         dict(file=finish(hydroplane(), "hydroplane", ground=0, reach=2, n=24), lite=finish(hydroplane(False), "hydroplane-lite", ground=0, reach=2, n=16), slow=9, trails=dict(pipes=[], engine=-4.6, fire=0, soot=0, show=[0, -5, .5, 7]), path=over(*[(g, x, y, WL + .12, b) for g, x, y, b in ((3.80, 1010, 3420, 0), (3.93, 890, 3060, 0), (4.02, 880, 2930, 3), (4.12, 935, 2850, 6), (4.30, 1040, 2900, 6))])),
         visitor("pby", over((4.22, 1500, 3380, 96, 0), (4.50, 1080, 3080, 74, -6), (4.72, 900, 2965, 62, -12), (4.90, 820, 2820, 66, -14), (5.08, 830, 2600, 84, -8))),
         visitor("apache", over((5.30, 1300, 2700, 60, 0), (5.58, 900, 2800, 44, 14), (5.76, 812, 2880, 36, 30), (5.92, 850, 2985, 44, 24), (6.06, 1000, 3120, 62, 8))),
         fly("blues", [[3.24, 760, -260, 40, 0], [3.42, 420, -120, 30, 6], [3.52, 260, -6, 34, 14], [3.60, 330, 130, 60, 20], [3.72, 620, 420, 150, 16]], group=DIAMOND),
         fly("blues", over((5.72, 1900, 2500, 210, 0), (5.88, 1500, 2830, 200, 6), (6.0, 1250, 3050, 210, 14), (6.12, 900, 3380, 260, 20)), group=DELTA)]
    done(flights=F + PARK, files=skins() , spots=SP, plants=dict(clear=[[[733, 2850], [800, 2815], [815, 2895], [742, 2880]]], rich=dict(paints=MORE)))
