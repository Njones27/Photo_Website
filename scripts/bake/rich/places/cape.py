"""Cape Canaveral, Florida: sunrise at the beach beside the fishing pier, a launch seen from the visitor complex, and the Vehicle Assembly Building and pad 39A from the observation gantry between them."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *
from places.spacecoast import *
from places.spacecoast import PAINTS      # the longer list
from data import S as S_
from places.stones import boulder, riprap

r = random.Random(11); I = load("infrastructure"); B = load("building"); SEG = [a for a in load("segment") if a["subtype"] == "road"]; PH = {s["id"]: s["photos"] for s in P["spots"]}; base = P["base_m"]
def head(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def far(name, x, y, h, yaw, f, **k): OUT.append(dict(file=finish(f(True), name, n=16, **k), lite=finish(f(False), name + "-lite", n=12, **k), at=[[x, y, yaw % 360, 1, h]], level=True))


def scrubland():
    """The aerial photo of the land, worked over for a low flight: no teal of shallow water on the shore, greens drawn toward olive, and the crowns of palmetto and scrub oak, which the photo is too coarse to hold."""
    from PIL import Image; from scipy.ndimage import gaussian_filter as soft
    q = np.asarray(Image.open(S_ + "near-hd.webp").convert("RGB")).astype("f4") / 255; l = q @ np.array([.3, .6, .1], "f4"); teal = np.clip((q[..., 2] - q[..., 0] * .92) / .10, 0, 1)[..., None]; Image.fromarray((np.clip(q * (1 - teal) + np.stack([l * 1.16, l * 1.02, l * .80], -1) * teal, 0, 1) * 255 + .5).astype("u1")).save(WORK + "/own-near-hd.webp", quality=96)
    im = np.asarray(Image.open(S_ + "ground-hd.webp").convert("RGB")).astype("f4") / 255; h, w = im.shape[:2]; g = np.random.default_rng(5); n = lambda s: (lambda a: (a - a.mean()) / a.std())(soft(g.standard_normal((h, w)).astype("f4"), s, mode="wrap"))
    l = im @ np.array([.3, .6, .1], "f4"); teal = np.clip((im[..., 2] - im[..., 0] * .92) / .10, 0, 1)[..., None]; sand = np.stack([l * 1.16, l * 1.02, l * .80], -1); im = im * (1 - teal) + sand * teal
    l = im @ np.array([.3, .6, .1], "f4"); green = np.clip((im[..., 1] - im[..., 0]) / .05 + 1.3, 0, 1) * np.clip((.58 - l) / .14, 0, 1) * (1 - teal[..., 0]); olive = np.stack([l * .97, l * 1.06, l * .60], -1); im = im + (olive - im) * (.85 * green)[..., None]
    crown = np.clip(n(.75) * .8 + n(1.7) * .7, -2.2, 2.2); thick = np.clip(.5 + .5 * n(9) * .6 + n(28) * .35, 0, 1); im *= (1 + green * (.10 + .24 * thick) * crown - green * thick * .16)[..., None]; clear = green * np.clip(n(5) * .6 + n(16) * .8 - 1.75, 0, 1); im = im * (1 - .7 * clear[..., None]) + np.array([.42, .44, .30], "f4") * .7 * clear[..., None]
    x_, out_ = (np.arange(w) + .5) / w * 24000 - 12000, None; out_ = np.clip((x_ - 4870) / 130, 0, 1)[None, :, None]; dry = np.clip((im[..., 1] - im[..., 2]) / .06, 0, 1)[..., None]; im = im + (np.array([.33, .345, .215], "f4") - im) * .45 * out_ * dry      # the cape beyond the box of drawn ground, in the same tone
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype("u1")).save(WORK + "/own-ground-hd.webp", quality=96)


def open_sea():
    """The survey has a bank of sand off the end of the pier where the sea is open: taken out of the water's outline."""
    from PIL import Image; q = np.asarray(Image.open(S_ + "water.png").convert("L")).copy(); n = q.shape[0]; col = lambda x: int((x / P["size_m"] + .5) * n); row = lambda y: int((.5 - y / P["size_m"]) * n); w = q[row(-11050):row(-11170) + 1, col(3645):col(3810) + 1]; w[:] = np.maximum(w, 236); Image.fromarray(q).save(WORK + "/own-water.png", optimize=True)


if __name__ == "__main__":
    scrubland(); open_sea()
    # ---- 1. the beach at Jetty Park: the pier on the stones of the jetty, the surf, foam on the wet sand
    sea = base + .02
    m = Mesh(); zp = 3.1; a, b = (3290., -11094.5), (3719., -11076.); K = shapely.LineString([a, (3578, -11093), b])
    for p, q in zip(K.coords, K.coords[1:]):
        rail(m, p, q, zp - .3, zp, 5.4, PALE); d = np.subtract(q, p); L = np.hypot(*d); d /= L; o = np.array((-d[1], d[0]))
        for s in (-2.6, 2.6):
            for h in (.45, .8, 1.1): rail(m, tuple(p + o * s), tuple(q + o * s), zp + h - .045, zp + h + .045, .07, BRIGHT)
            for t in np.arange(0, L, 2.4): e = p + d * t + o * s; bar(m, (*e, zp), (*e, zp + 1.12), .08, BRIGHT)
        for t in np.arange(4, L, 9.5):
            for s in (-1.9, 1.9): e = p + d * t + o * s; tube(m, (*e, -4), (*e, zp - .3), .5, .5, PALE)
    for h in (.45, .8, 1.1): rail(m, tuple(b + o * -2.6), tuple(b + o * 2.6), zp + h - .045, zp + h + .045, .07, BRIGHT)      # the rail across its end
    for t in np.linspace(-2.6, 2.6, 4)[1:-1]: bar(m, (*(b + o * t), zp), (*(b + o * t), zp + 1.12), .08, BRIGHT)
    world("pier", m, longest=6, reach=4, n=14); LAMPS = [K.interpolate(12 + 29 * k) for k in range(14) if 12 + 29 * k < K.length - 14]; many("pier-lamp", [(p.x - .3, p.y + 2.35, 180, 1, zp - z(p.x - .3, p.y + 2.35)) for p in LAMPS], road_lamp(), road_lamp(False))
    WAY = shapely.LineString([(3288, -11096.5), (3450, -11095.5), (3640, -11088)]); L_ = riprap(random.Random(4), (3465., -11094.), 190, dry=3.2, wet=7., deep=1.6, keep=WAY.buffer(13), sizes=((2.3, .03), (1.8, .06), (1.4, .10), (1.0, .2), (.7, .3))); print("stones", len(L_)); JETTY = PAINT(len(PAINTS)); PAINTS.append([.30, .275, .25, .05])
    [OUT.append(dict(file=finish(boulder(k, 4, JETTY), f"boulder-{k}", reach=1, n=24), lite=finish(boulder(k, 3, JETTY), f"boulder-{k}-lite", reach=1, n=24), at=[[round(float(v), 2) for v in q] for q in L_[k::5]], level=True)) for k in range(5)]
    many("guard-chair", [(3478, -11186, 118, 1.15, 0), (3428, -11276, 118, 1.15, 0)], guard_chair(), reach=2)

    # ---- 2. the visitor complex: the tank and boosters, the rocket garden, the Saturn IB, the halls
    eye2 = (-5494., 1774.); st = (-5433., 1829.); many("stack", [(*st, 155, 1, 0)], stack(), stack(False), longest=5, reach=8, n=20)
    many("saturn", [(-5714.5, 1735, 4, 1, 0)], saturn(), saturn(False), longest=5, reach=5, n=16)
    for k, (kind, L) in enumerate(dict(redstone=[(-5668, 1722)], atlas=[(-5655, 1738), (-5688, 1700)], titan=[(-5672, 1752)], delta=[(-5684, 1735), (-5650, 1712)]).items()): many("garden-" + kind, [(x, y, 20, 1, 0) for x, y in L], rocket(kind), rocket(kind, False), longest=3, reach=4, n=16)
    for k, a in enumerate(sorted((a for a in B if a["g"].area > 260 and math.hypot(pt(a)[0] + 5540, pt(a)[1] - 1770) < 290 and "Saturn" not in (name(a) or "")), key=lambda a: -a["g"].area)[:16]):
        if a["g"].centroid.distance(shapely.Point(-5458, 1775)) < 22: GONE.append([*pt(a), 45]); continue
        big = a["g"].area > 6000 and pt(a)[1] > 1850; drawn(f"ksc-{k}", a, 24 if big else 9 if a["g"].area > 1500 else 6, "hangar" if big else "terminal")
    many("flag", [(-5480, 1812, 60, 1.2, 0), (-5476, 1808, 60, 1.2, 0)], flag(), flag(False), n=20, reach=3)
    m = Mesh(); [bush(m, x, y, z(x, y) - .1, r.uniform(.7, 1.3), r.uniform(.7, 1.2), r) for x, y in ((st[0] - 16 + r.uniform(-7, 7), st[1] - 15 + r.uniform(-4, 4)) for _ in range(26))]; world("beds", m, reach=2, n=10)

    # ---- 3. the launch complex: the assembly building, the control center, the crawlerway, the gantry, pad 39A
    far("vab", -2544., 8632., 2.4, 346.5, vab, longest=22, reach=30); far("lcc", -2368., 8545., 2.4, 35.5, control_center, longest=18, reach=12); GONE.append([-2535, 8594, 115]); GONE.append([-2368, 8545, 60])
    # the crawlerway: two raised lanes of river rock, 12 m wide, with sloping shoulders, drawn in pieces of about a kilometer
    lanes = [a["g"] for a in load("segment") if name(a) == "Crawlerway" and a["g"].length > 60]; cells = {}
    for i, g in enumerate(lanes):
        n = max(1, round(g.length / 11)); Q = [g.interpolate(k / n, normalized=True) for k in range(n + 1)]; Q = np.array([(p.x, p.y) for p in Q]); d = np.gradient(Q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); o = np.c_[-d[:, 1], d[:, 0]]; up = .42 + .035 * (i % 5)
        lift = np.array([max(z(*(q + v * s)) for s in (-6, 0, 6)) for q, v in zip(Q, o)]); lift = np.maximum(lift, np.r_[lift[:1], lift[:-1]]); lift = np.maximum(lift, np.r_[lift[1:], lift[-1:]])
        rows = [[(*(q + v * s), h + (up if abs(s) < 7 else -1.2)) for s in (-10.5, -6.1, 0, 6.1, 10.5)] for q, v, h in zip(Q, o, lift)]
        for A, C_ in zip(rows, rows[1:]):
            m = cells.setdefault((int(A[2][0] // 1100), int(A[2][1] // 1100)), Mesh())
            for j in range(4): m.face([A[j + 1], A[j], C_[j], C_[j + 1]], ROCK)
    for k, m in enumerate(cells.values()): world(f"crawlerway-{k}", m, n=4, reach=2)
    # the roads and lots the way passes, laid as asphalt with a pale edge, so that they stay whole on a phone too
    LAID = shapely.box(*CFG["laid"][0]); wide_ = dict(motorway=11, trunk=11, primary=10, secondary=9, tertiary=8, residential=7, unclassified=7, service=6); skip = shapely.union_all([g.buffer(9) for g in lanes])
    net = shapely.union_all([a["g"].buffer(wide_[a["class"]] / 2, cap_style="round") for a in SEG if a.get("class") in wide_ and LAID.contains(a["g"].centroid) and a["g"].length > (70 if a["class"] == "service" else 0)] + [a["g"].buffer(0) for a in I if a.get("class") == "parking" and a["g"].area > 500 and LAID.contains(a["g"].centroid)]).buffer(6).buffer(-6).difference(skip); edge = net.buffer(1.1).difference(net).difference(skip); cells = {}
    for what, mat, up in ((net.simplify(.35), ASPHALT, .30), (edge.simplify(.35), WARM, .26)):
        for i in range(math.floor(LAID.bounds[0] / 900), math.ceil(LAID.bounds[2] / 900)):
            for j in range(math.floor(LAID.bounds[1] / 900), math.ceil(LAID.bounds[3] / 900)):
                q = what.intersection(shapely.box(i * 900, j * 900, i * 900 + 900, j * 900 + 900))
                if q.area > 5: drape(cells.setdefault((i, j), Mesh()), q, up, mat, 30.)
    print("laid", len(cells), round(net.area)); [world(f"road-{k}", m, n=3, reach=.5) for k, m in enumerate(cells.values())]
    top, F, ST = 14.3, (2012., 11096.), (2335., 11088.); m = Mesh()
    ring = lambda cx, cy, wx, wy, h, c=.35: [(cx + x * wx, cy + y * wy, h) for x, y in ((-1, -1 + c), (-1 + c, -1), (1 - c, -1), (1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c))]
    for cx, cy, wx, wy, h, out in ((2034, 11098, 66, 60, top, 80), (2335, 11084, 44, 44, 5.0, 8)):
        A, C_ = ring(cx, cy, wx + out, wy + out, -4), ring(cx, cy, wx, wy, h); [m.face([A[k], A[(k + 1) % 8], C_[(k + 1) % 8], C_[k]], WARM) for k in range(8)]; m.face(C_, WARM)
    P0, P1 = (2030., 10800.), (2030., 11042.); w = 21.; m.face([(P0[0] - w, P0[1], 3.2), (P0[0] + w, P0[1], 3.2), (P1[0] + w, P1[1], top + .05), (P1[0] - w, P1[1], top + .05)], WARM)      # the ramp the crawler climbs
    for s in (-1, 1): q = [(P0[0] + s * w, P0[1], 3.2), (P0[0] + s * (w + 3), P0[1], 1.5), (P1[0] + s * (w + 30), P1[1], 1.5), (P1[0] + s * w, P1[1], top + .05)]; m.face(q if s < 0 else q[::-1], PALE) if False else both(m, q, WARM)
    world("pad", m, longest=14, reach=20, n=16)
    far("tower-39a", *F, top, 0, pad_tower, longest=12, reach=6); far("water-tower", 2064., 11118., top - 9, 0, water_tower, longest=10, reach=6); far("starship-tower", *ST, 5.0, 32, starship_tower, longest=12, reach=6); GONE.extend([[2012, 11092, 20], [2042, 11096, 24], [2335, 11088, 16]])
    far("crane", 2400., 11060., 3.0, 318, crane, longest=20, reach=8); far("crane-2", 2250., 11160., 3.0, 70, lambda f: crane(f, 62., ORANGE, ORANGE), longest=20, reach=8); far("crane-3", 2130., 11190., 3.0, 200, lambda f: crane(f, 84.), longest=20, reach=8)
    many("tank-ball", [(1629, 11347, 0, 1, 0), (2397, 11331, 0, 1, 0), (2358, 11392, 0, .8, 0)], (lambda m: (m.lathe([(3, 3), (7.4, 6), (9.5, 11), (9.3, 14), (7, 18), (3.6, 20), (0, 20.6)], 28, VW), [tube(m, (7.5 * math.cos(t), 7.5 * math.sin(t), 0), (8.6 * math.cos(t), 8.6 * math.sin(t), 10), .7, .7, VW) for t in np.linspace(0, TAU, 9)[:-1]], m)[-1])(Mesh()), longest=6, reach=6)
    many("tank-long", [(2230 + 9 * k, 11218 - 6 * k, 37, 1, 0) for k in range(6)] + [(1560 + 9 * k, 11290, 37, 1, 0) for k in range(3)], (lambda m: (loft(m, [[(1.9 * math.cos(t), y, 3 + 1.9 * math.sin(t)) for t in np.linspace(0, TAU, 15)] for y in (-20, 20)], VW), [disc(m, (0, y, 3), (0, y, 0), 1.9, VW, 14) for y in (-20, 20)], [m.box(-1.6, 1.6, y - .5, y + .5, 0, 1.6, PALE) for y in (-14, 14)], m)[-1])(Mesh()), longest=8, reach=4)
    # the gantry: open floors of steel and concrete, stairs, and the deck he stood on
    G = (700., 9688.); gy = 48.7; E = (694.54, 9686.38); H = 15.27; m = Mesh(); t = math.radians(gy); u_, v_ = np.array((math.sin(t), math.cos(t))), np.array((math.cos(t), -math.sin(t))); at = lambda a, b: tuple(np.array(E) + u_ * a + v_ * b); hw, hd = 11., 9.; box_ = lambda w, d: [at(-d, -w), at(-d, w), at(d, w), at(d, -w)]
    for h in (5.4, 10.3, H): m.prism(box_(hw, hd)[::1] if shapely.Polygon(box_(hw, hd)).exterior.is_ccw else box_(hw, hd)[::-1], h - .35, h, PALE, bottom=True)
    for a in (-hd + .6, 0, hd - .6):
        for b in (-hw + .6, -hw / 3, hw / 3, hw - .6): tube(m, (*at(a, b), 1.2), (*at(a, b), H - .3), .42, .42, STEELY)
    for h in (5.4, 10.3, H):
        c = [*box_(hw - .12, hd - .12)]; c.append(c[0])
        for p, q in zip(c, c[1:]):
            L = math.dist(p, q); n = int(L / 1.5)
            for e in (.12, .36, .60, .84, 1.10): bar(m, (*p, h + e), (*q, h + e), .045 if e < 1 else .075, BRIGHT)
            for k in range(n + 1): w_ = np.array(p) + (np.array(q) - p) * k / n; bar(m, (*w_, h), (*w_, h + 1.1), .06, BRIGHT)
    for k in range(3): h0 = (1.6, 5.4, 10.3)[k]; h1 = (5.4, 10.3, H)[k]; p, q = at(-hd - 1.6, -hw + 2), at(-hd - 1.6, hw - 4); p, q = (p, q) if k % 2 == 0 else (q, p); [bar(m, (*(np.array(p) + v_ * 0 + u_ * s), h0), (*(np.array(q) + u_ * s), h1), .3, STEELY) for s in (-1, 1)]; [m.prism((lambda c: c if shapely.Polygon(c).exterior.is_ccw else c[::-1])([tuple(np.array(p) + (np.array(q) - p) * (j + e) / 16 + u_ * s) for e, s in ((0, -1), (0, 1), (.8, 1), (.8, -1))]), h0 + (h1 - h0) * j / 16, h0 + (h1 - h0) * j / 16 + .06, STEELY, bottom=True) for j in range(16)]
    for b in (-6.5, 6.5):      # telescopes on posts, as visitors use them
        for a in (-hd + 1.1, hd - 1.1): p = at(a, b); tube(m, (*p, H), (*p, H + 1.1), .11, .11, STEELY); d = u_ * (1 if a > 0 else -1); bar(m, (*(np.array(p) - d * .22), H + 1.24), (*(np.array(p) + d * .3), H + 1.28), .22, CRANE)
    world("gantry", m, longest=5, reach=4, n=20); GONE.append([700, 9688, 34]); AREAS.append([[round(v, 1) for v in q] for q in box_(hw + 1, hd + 3)])

    # ---- the scrub: palmetto and wax myrtle on every dry spot in front of the gantry and the pads
    wet = shapely.union_all([a["g"].buffer(0) for a in load("water") if a["g"].area > 60 and -3300 < pt(a)[0] < 3300 and 7600 < pt(a)[1] < 12000]); shapely.prepare(wet)
    hard = shapely.union_all([a["g"].buffer(17 if name(a) == "Crawlerway" else 8) for a in SEG if -3300 < a["g"].centroid.x < 3300 and 7600 < a["g"].centroid.y < 12000] + [a["g"].buffer(14) for a in B if -3300 < pt(a)[0] < 3300 and 7600 < pt(a)[1] < 12000 and a["g"].area > 60]); shapely.prepare(hard); grove = []; tries = 0
    pad_ = shapely.Point(2042, 11080).buffer(330)
    while len(grove) < 9000 and tries < 300000:
        tries += 1; to = r.choice((head(E, (-2535, 8594)), head(E, (2150, 11090)), 300)); d = 30 + 2900 * r.random() ** 1.9; a = math.radians(to + r.gauss(0, 17)); x, y = E[0] + d * math.sin(a), E[1] + d * math.cos(a); p = shapely.Point(x, y)
        if hard.contains(p) or wet.contains(p) or pad_.contains(p): continue
        h = z(x, y)
        if h < base + .45: continue
        t_ = r.uniform(1.6, 4.4) * (.8 + .3 * min(1, d / 600)); grove.append((x, y, t_, t_ * r.uniform(1.0, 1.6), h - .25))
    # the scrub and the pines below the way from the visitor complex to the assembly building
    way = shapely.LineString([(-2100, -2000), (-3700, -300), (-5100, 1200), (-5400, 1900), (-4500, 4200), (-3300, 6900), (-1900, 8280), (-1100, 9260)]); wet2 = shapely.union_all([a["g"].buffer(2) for a in load("water") if a["g"].area > 60 and way.distance(a["g"]) < 1500]); road2 = shapely.union_all([a["g"].buffer(16 if name(a) == "Crawlerway" else 9) for a in SEG if way.distance(a["g"]) < 1500] + [a["g"].buffer(14) for a in B if way.distance(a["g"]) < 1500]); shapely.prepare(wet2); shapely.prepare(road2); n0 = len(grove); tries = 0
    while len(grove) < n0 + 37000 and tries < 600000:
        tries += 1; p = way.interpolate(way.length * r.random()); w_ = r.choice((130, 260, 420, 700)); x, y = p.x + r.gauss(0, w_), p.y + r.gauss(0, w_); q = shapely.Point(x, y)
        if math.sin(x / 110 + 1.3 * math.sin(y / 170)) + math.sin(y / 140 + x / 400) + r.uniform(-.8, .8) < -.5 or wet2.contains(q) or road2.contains(q): continue      # in thickets, with open grass between them
        h = z(x, y)
        if h < base + .45 or math.hypot(x + 5480, y - 1790) < 260: continue
        t_ = r.uniform(2.2, 5) * r.choice((1, 1, 1, 1.7)); grove.append((x, y, t_, t_ * r.uniform(1.3, 2.2) if t_ < 5 else t_ * r.uniform(.8, 1.2), h - .3))
    print("scrub", len(grove), tries)
    for x, y in [(-5505 + 9 * k, 1772 - 2 * k) for k in range(-1, 3)] + [(-5452, 1846), (-5414, 1808), (-5474, 1826)]: grove.append((x, y, r.uniform(6, 8), 4.2, z(x, y)))
    street_life(330, lamps=False, benches=False, traffic=True, off=None)

    # ---- the five stops
    first = next(k for k in PH if any("6000" in p for p in PH[k])); lev = lambda x, y, h=1.75: round(max(z(x, y), base) + h, 2); est = ["x", "y", "yaw", "pitch", "hfov"]
    HAZE = dict(low=[.70, .70, .72], mid=[.62, .64, .68], high=[.46, .50, .57], glow=[1, .88, .76], glowAmount=.35, tint=[.90, .92, .96], hazeKm=16, photo=[1.35, 1.45, 1.35], land=[1, 1, 1], deep=[.06, .085, .10], deep2=[.085, .115, .13], leaf=[.86, 1.05, .66], windows=.05)
    DAY = dict(low=[.74, .83, .91], mid=[.50, .68, .89], high=[.18, .38, .72], glow=[1, .97, .90], glowAmount=.3, tint=[.90, .95, 1], hazeKm=26, photo=[1.6, 1.75, 1.55], land=[.98, .84, .84], leaf=[1, 1.0, .80], windows=0, deep=[.03, .09, .15], deep2=[.045, .13, .21])
    noon = dict(sky={**DAY, "mid": [.60, .69, .80]}, light=dict(sun=[1.95, 1.86, 1.72], sky=[.62, .52, .40]), dome=2)
    gray = dict(sky=HAZE, light=dict(sun=[.55, .50, .45], sky=[.42, .44, .48]), dome=1); day = dict(sky=DAY, light=dict(sun=[1.95, 1.86, 1.72], sky=[.36, .38, .43]), dome=2)
    dawn = dict(sky=dict(glowAmount=.25, glow=[1, .66, .50], low=[.70, .52, .50], deep=[.055, .085, .125], deep2=[.08, .11, .15], shallow=[.30, .26, .24], hazeKm=13, leaf=[.80, 1.04, .62]), light=dict(sun=[1.35, .92, .74], sky=[.36, .35, .46]))
    SP = [dict(id="cape-pier", photos=[p for p in PH[first] if "6000" in p], x=3715.2, y=-11077.5, z=zp + 1.7, deck=1, yaw=107, pitch=5, hfov=52, estimated=est[2:], mood=dawn),      # Nathan: he stood at the end of the pier. The sun comes up a little to the left of the clouds and the moon
          dict(id="cape-pier-rail", photos=[p for p in PH[first] if "6000" not in p], x=3717.9, y=-11077.7, z=zp + 1.7, deck=1, yaw=122, pitch=-7, hfov=17, minLens=17, estimated=est[2:], mood=dawn),      # and at its rail, down at the pelicans over the breaking waves
          dict(id="cape-launch", photos=PH["cape-launch"], x=eye2[0], y=eye2[1], z=lev(*eye2), yaw=58, pitch=17, hfov=56, estimated=est, mood=gray, early=.34, via=[[2300, -7400, 230, 322, -4, 60], [-3700, -300, 170, 314, -7, 60], [-5470, 1560, 34, 6, 0, 60]]),
          dict(id="cape-vab", photos=PH["cape-vab"], x=E[0], y=E[1], z=H + 1.75, yaw=head(E, (-2500, 8600)), pitch=1.9, hfov=14, minLens=14, estimated=est, mood=day, early=.34, via=[[-3300, 6900, 150, 24, -3, 60], [-1900, 8280, 120, 330, -2, 60], [-1150, 9260, 90, 40, -8, 60], [300, 9560, 42, 48, -3, 56]]),
          dict(id="cape-pads", photos=PH["cape-pads"], x=E[0], y=E[1], z=H + 1.75, yaw=45.4, pitch=1.4, hfov=12.5, minLens=12.5, estimated=est, mood=noon)]
    stand = next(i for i, s in enumerate(SP) if s["id"] == "cape-launch")      # the launch goes by this stop, wherever it stands in the list: it lifts off when the visitor has arrived (the last `early` of the way) and is up as the photo comes
    FALCON = dict(file=finish(falcon9(), "falcon9", n=20, reach=8), lite=finish(falcon9(False), "falcon9-lite", n=16, reach=8), slow=9, trails=dict(pipes=[0], engine=-35.5, soot=0, fire=1, flame=[120, 2.6, 3.4, 15], glow=26, vapor=0, show=[0, -110, 0, 26]), path=[[round(stand + l, 2), eye2[0] + 880 * math.sin(math.radians(67)) + d, eye2[1] + 880 * math.cos(math.radians(67)) + d * .2, h, 0, 1] for l, d, h in ((-.40, 0, -60), (-.33, 0, 20), (-.24, 2, 125), (-.12, 10, 260), (0, 22, 405), (.24, 70, 820))])
    done(flights=[FALCON], spots=SP, files=skins(), plants=dict(rich=dict(paints=PAINTS), grove=grove, clear=[[list(q) for q in box_(hw + 6, hd + 7)], [[c[0], c[1]] for c in shapely.LineString([eye2, st]).buffer(9).exterior.coords[:-1]]]))
