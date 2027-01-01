"""What the air show places share: aircraft with their paint, umbrellas, tents, chairs, boats and round windows."""
import urllib.request
from kit import *
from aircraft import *      # noqa: the paints of an aircraft
import raptor

RED, BLUE, YELLOW, TEAL, CLOTH, ORANGE, SHADE = (PAINT(k) for k in range(7))      # colors these places add: PAINTS goes to `rich.paints`
PAINTS = [[.56, .04, .035, .35], [.02, .09, .30, .35], [.78, .47, .05, .2], [.02, .30, .34, .2], [.80, .79, .76, .1], [.80, .20, .03, .3], [.014, .015, .018, 0]]

FONTS = "/tmp/fonts"


def fonts():
    """Open Font License lettering for the markings, fetched once."""
    os.makedirs(FONTS, exist_ok=True)
    for n in ("Oswald", "Saira", "Yesteryear"):
        f = f"{FONTS}/{n}.ttf"
        if not os.path.exists(f):
            for p in (f"{n.lower()}/{n}%5Bwght%5D.ttf", f"{n.lower()}/{n}%5Bwdth,wght%5D.ttf", f"{n.lower()}/{n}-Regular.ttf"):
                try: open(f, "wb").write(urllib.request.urlopen(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{p}").read()); break
                except urllib.error.HTTPError: os.path.exists(f) and os.remove(f)
    return FONTS


def f22():
    hull = raptor.livery(WORK + "/f22.webp", fonts())
    return dict(file=finish(raptor.raptor(), "f22", longest=1.2, reach=5, n=40), lite=finish(raptor.raptor(False), "f22-lite", n=24, reach=5), paint="f22.webp", hull=hull, gloss=.45, metal=.12, gold=1, burn=1, pipe=[.65, -7.7, -.04, .5],
                trails=dict(pipes=[-.65, .65], engine=-7.8, low=-.04, soot=.16, fire=1, flame=[6.5, .42, .08, 4], glow=1.7, tip=[6.7, -3.6, 0], vapor=.35))


def disc(m, c, u, r, mat, n=16, r0=0., up=(0, 0, 1)):
    """A flat round thing, or a ring, that faces along u."""
    u = np.array(u, float); u /= np.linalg.norm(u); s = np.cross(up, u); s /= np.linalg.norm(s); t = np.cross(u, s); at = lambda k, q: tuple(np.array(c) + (s * math.cos(TAU * k / n) + t * math.sin(TAU * k / n)) * q)
    if r0:
        for k in range(n): m.face([at(k, r0), at(k, r), at(k + 1, r), at(k + 1, r0)], mat)
    else: m.face([at(k, r) for k in range(n)], mat)


def bar(m, a, b, w, mat, h=None):
    """A square stick from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / (np.linalg.norm(b - a) or 1); s = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); s /= np.linalg.norm(s); t = np.cross(s, d); s, t = s * w / 2, t * (h or w) / 2
    q = [[p - s - t, p + s - t, p + s + t, p - s + t] for p in (a, b)]
    for k in range(4): f = [q[0][k], q[0][(k + 1) % 4], q[1][(k + 1) % 4], q[1][k]]; m.face([tuple(p) for p in f[::-1]], mat)


def both(m, f, mat): m.face(f, mat); m.face(f[::-1], mat)


def umbrella(a=RED, b=WHITE, table=True, fine=True, r=1.35, h=2.35):
    m = Mesh(); n = 8; tube(m, (0, 0, 0), (0, 0, h + .12), .024, .024, WHITE)
    for k in range(n):
        p, q = ((r * math.cos(TAU * j / n), r * math.sin(TAU * j / n)) for j in (k, k + 1)); mat = a if k % 2 else b; M = lambda c, t, z_: (c[0] * t, c[1] * t, z_)
        for lo, hi, z0, z1 in ((1, .8, h - .5, h - .34), (.8, .5, h - .34, h - .155), (.5, .22, h - .155, h - .04), (.22, 0, h - .04, h + .02)) if fine else ((1, .55, h - .5, h - .18), (.55, 0, h - .18, h)): both(m, [M(p, lo, z0), M(q, lo, z0), M(q, hi, z1), M(p, hi, z1)] if hi else [M(p, lo, z0), M(q, lo, z0), (0, 0, z1)], mat)
        both(m, [(*p, h - .68), (*q, h - .68), (*q, h - .5), (*p, h - .5)], mat)
    if table:
        m.lathe([(.28, 0), (.28, .05), (0, .06)], 10, DARK_METAL); m.lathe([(.52, .70), (.52, .74), (0, .745)], 14 if fine else 8, WHITE)
        for k in range(4 if fine else 0):
            a_ = TAU * k / 4 + .5; c, s = math.cos(a_), math.sin(a_); P_ = lambda x, y, z_: (c * x - s * y, s * x + c * y, z_)
            m.face([P_(.62, -.2, .45), P_(1.02, -.2, .45), P_(1.02, .2, .45), P_(.62, .2, .45)], WHITE); both(m, [P_(1.02, -.2, .5), P_(1.02, .2, .5), P_(1.08, .2, .88), P_(1.08, -.2, .88)], WHITE)
            for x, y in ((.64, -.18), (.64, .18), (1.0, -.18), (1.0, .18)): bar(m, P_(x, y, 0), P_(x, y, .45), .025, BRIGHT)
    return m


def tent(w=3., d=3., roof=WHITE, fine=True, h=2.2):
    """A pop-up tent with a roof in four slopes."""
    m = Mesh(); c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; top = h + min(w, d) * .3
    for k in range(4):
        p, q = c[k], c[(k + 1) % 4]; both(m, [(*p, h), (*q, h), (0, 0, top)], roof); both(m, [(*p, h - .28), (*q, h - .28), (*q, h), (*p, h)], roof); tube(m, (*p, 0), (*p, h), .025, .025, BRIGHT)
    if fine: m.box(-w * .32, w * .32, d * .2, d * .2 + .6, .70, .74, WHITE, bottom=True); [bar(m, (x, d * .2 + .3, 0), (x, d * .2 + .3, .7), .04, DARK_METAL) for x in (-w * .28, w * .28)]
    return m


def lounger(mat=BLUE):
    m = Mesh(); both(m, [(-.29, -.9, .32), (.29, -.9, .32), (.29, .35, .32), (-.29, .35, .32)], mat); both(m, [(-.29, .35, .32), (.29, .35, .32), (.29, .95, .82), (-.29, .95, .82)], mat)
    for x in (-.3, .3): bar(m, (x, -.92, .31), (x, .36, .31), .035, WHITE); bar(m, (x, .35, .31), (x, .97, .83), .035, WHITE); bar(m, (x, -.7, 0), (x, -.7, .31), .035, WHITE); bar(m, (x, .3, 0), (x, .3, .31), .035, WHITE)
    return m


def towel(mat=RED): m = Mesh(); m.box(-.45, .45, -.9, .9, 0, .03, mat); [m.box(-.45, .45, y - .06, y + .06, .03, .036, WHITE) for y in (-.7, -.5, .5, .7)]; return m


def hull(m, long, wide, low, sheer, mat, stripe=None, n=14, deck=WHITE):
    """A pointed boat hull, bow to the north, and its deck. Returns half the width at a place along it."""
    half = lambda t: wide / 2 * (min(1, (1 - t) / .55) ** .62) * (.86 + .14 * min(1, t / .2)); rows = {}; Y = [long * (t - .5) for t in np.linspace(0, 1, n)]
    for s in (-1, 1):
        R = []
        for t, y in zip(np.linspace(0, 1, n), Y): w = half(t); top = sheer * (1 + .35 * t * t); R.append([(s * w * .80, y - (long * .05 * t ** 3), -.3), (s * w * .93, y - long * .02 * t ** 3, low * .4), (s * w, y, top * .72), (s * w, y, top)])
        loft(m, [[r[0], r[1], r[2]] for r in R], mat, flip=s > 0); loft(m, [[r[2], r[3]] for r in R], stripe if stripe is not None else mat, flip=s > 0); rows[s] = R
        both(m, [rows[s][0][0], rows[s][0][3], (0, Y[0], sheer), (0, Y[0], -.3)], mat)
    loft(m, [[a[3], b[3]] for a, b in zip(rows[-1], rows[1])], deck); return lambda y: half(y / long + .5)


def cruiser(long=13., fine=True, stripe=BLUE):
    """A motor yacht: a hull with a dark band, a cabin with leaning windows, a bridge, rails and an arch."""
    m = Mesh(); W_ = long * .30; H = long * .115; half = hull(m, long, W_, H, H, WHITE, stripe, 16 if fine else 9); lev = H * 1.05
    def cabin(y0, y1, w0, w1, z0, z1, lean, tail=.15):
        A = [(-w0, y0), (w0, y0), (w0, y1 - w0 * .8), (w0 * .45, y1), (-w0 * .45, y1), (-w0, y1 - w0 * .8)]; mid = lambda p, t: (p[0] * (1 - (1 - w1 / w0) * t), p[1] - (lean if p[1] > y0 + .1 else -tail) * t); lv = [(0, WHITE), (.38, GLASS), (.86, WHITE), (1, None)]
        for (t0, mat), (t1, _) in zip(lv, lv[1:]):
            for k in range(6): p, q = A[k], A[(k + 1) % 6]; m.face([(*mid(p, t0), z0 + (z1 - z0) * t0), (*mid(q, t0), z0 + (z1 - z0) * t0), (*mid(q, t1), z0 + (z1 - z0) * t1), (*mid(p, t1), z0 + (z1 - z0) * t1)], mat)
        m.face([(*mid(p, 1), z1) for p in A], WHITE); m.prism([mid(p, 1) for p in A], z1, z1 + .08, WHITE, scale=1.0)
    cabin(-long * .22, long * .26, W_ * .40, W_ * .33, lev, lev + 1.75, long * .13); cabin(-long * .16, long * .06, W_ * .30, W_ * .26, lev + 1.8, lev + 2.75, long * .05)
    y = -long * .15; bar(m, (-W_ * .33, y, lev + 1.7), (-W_ * .26, y - .5, lev + 4.0), .16, WHITE); bar(m, (W_ * .33, y, lev + 1.7), (W_ * .26, y - .5, lev + 4.0), .16, WHITE); m.box(-W_ * .30, W_ * .30, y - 1.3, y + .9, lev + 3.95, lev + 4.05, WHITE, bottom=True); m.dome(.32, lev + 4.05, .3, 10, WHITE, 0, y - .4, 3); bar(m, (0, y - .4, lev + 4.3), (0, y - .6, lev + 6.2), .03, WHITE)
    if fine:
        Y = np.linspace(-long * .1, long * .485, 12)
        for s in (-1, 1):
            q = [(s * half(v) * .95, v, H * (1 + .35 * (v / long + .5) ** 2)) for v in Y]
            for a, b in zip(q, q[1:]): bar(m, (*a[:2], a[2] + .7), (*b[:2], b[2] + .7), .035, BRIGHT); bar(m, a, (*a[:2], a[2] + .7), .03, BRIGHT)
        m.box(-W_ * .34, W_ * .34, -long * .47, -long * .40, H, H + .55, WHITE)
    return m


def sloop(long=10.5, fine=True, mat=WHITE, stripe=BLUE):
    """A sailboat at anchor, its sail rolled on the boom under a blue cover."""
    m = Mesh(); W_ = long * .29; H = long * .1; hull(m, long, W_, H, H, mat, stripe, 14 if fine else 8); m.prism([(-W_ * .24, -long * .1), (W_ * .24, -long * .1), (W_ * .17, long * .2), (-W_ * .17, long * .2)], H, H + .55, WHITE, scale=.9)
    for s in (-1, 1): f = [(s * W_ * .238, -long * .06, H + .18), (s * W_ * .185, long * .15, H + .18), (s * W_ * .18, long * .148, H + .4), (s * W_ * .228, -long * .058, H + .4)]; both(m, f, GLASS)
    top = H + long * 1.25; y = long * .07; tube(m, (0, y, H), (0, y, top), .075, .05, BRIGHT); tube(m, (0, y, H + 1.3), (0, -long * .34, H + 1.35), .06, .06, BRIGHT); tube(m, (0, y - .2, H + 1.52), (0, -long * .33, H + 1.48), .17, .10, BLUE)
    for a in ((0, long * .49, H * 1.3), (0, -long * .49, H), (-W_ * .48, y - .2, H), (W_ * .48, y - .2, H)): bar(m, a, (0, y, top - .1 if a[0] == 0 else top * .82), .018, BRIGHT)
    for z_ in (top * .45, top * .7) if fine else (): bar(m, (-W_ * .28, y, z_), (W_ * .28, y, z_), .04, BRIGHT)
    return m


def rowboat():
    """The red lifeguard boat of a city beach."""
    m = Mesh(); hull(m, 4.6, 1.5, .3, .5, RED, WHITE, 10, deck=DARK_BRICK)
    for y in (-1.2, 0, 1.1): m.box(-.6, .6, y - .12, y + .12, .5, .56, WHITE, bottom=True)
    for s in (-1, 1): tube(m, (s * .3, -1.4, .6), (s * .9, 1.5, .62), .025, .025, WARM)
    return m


def guard_chair():
    m = Mesh(); q = [(-.75, -.75), (.75, -.75), (.75, .75), (-.75, .75)]; top = [(x * .62, y * .62) for x, y in q]; h = 1.75
    for a, b in zip(q, top): bar(m, (*a, 0), (*b, h), .09, WHITE)
    for k in range(4):
        for t in (.3, .65): a, b = ((np.array(q[j % 4]) * (1 - .38 * t)) for j in (k, k + 1)); bar(m, (*a, h * t), (*b, h * t), .06, WHITE)
    m.box(-.55, .55, -.55, .55, h, h + .06, WHITE, bottom=True); m.box(-.4, .4, -.35, .15, h + .45, h + .50, WHITE, bottom=True); m.box(-.4, .4, -.42, -.36, h + .45, h + 1.15, RED, bottom=True)
    for x in (-.42, .42): m.box(x - .03, x + .03, -.4, .2, h, h + .72, WHITE)
    return m


def net(fine=True, w=8.6, h=2.43):
    """A beach volleyball net, its posts and the ropes that hold them."""
    m = Mesh()
    for s in (-1, 1):
        x = s * w / 2; tube(m, (x, 0, 0), (x, 0, h + .1), .055, .05, WHITE); m.lathe([(.10, .1), (.10, 1.7), (.05, 1.72)], 8, BLUE, x, 0)
        for y in (-1.6, 1.6) if fine else (): bar(m, (x, 0, h), (x + s * 1.3, y, 0), .016, WHITE)
    x0, x1 = -w / 2 + .25, w / 2 - .25
    for z0, z1, mat in ((h - .08, h, BLUE), (h - 1.0, h - .95, WHITE)): both(m, [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], mat)
    if fine:
        for x in np.arange(x0, x1, .22): both(m, [(x, 0, h - .95), (x + .012, 0, h - .95), (x + .012, 0, h - .08), (x, 0, h - .08)], DARK)
        for z_ in np.arange(h - .85, h - .1, .20): both(m, [(x0, 0, z_), (x1, 0, z_), (x1, 0, z_ + .012), (x0, 0, z_ + .012)], DARK)
    for s in (-1, 1): bar(m, (s * w / 2, 0, h - .04), (s * (w / 2 - .25), 0, h - .04), .02, WHITE); bar(m, (s * w / 2, 0, h - .97), (s * (w / 2 - .25), 0, h - .97), .02, WHITE)
    return m


# ---- aircraft: what a flight needs, and the same one standing on the ramp
import fighter, heavies, hornet, warbirds
SEEN = {}


def craft(name, make, paint, facts, longest=1.2, gear=False):
    """The files of one aircraft, made once, as the start of an entry of rich.flights."""
    file, key = name + ("-parked" if gear else ""), name + (" parked" if gear else " flying")
    if name not in SEEN: SEEN[name] = paint(f"{WORK}/{name}.webp", fonts())
    if key not in SEEN: m = lambda f: make(f, True) if gear else make(f); SEEN[key] = dict(file=finish(m(True), file, longest=longest, reach=5, n=32), lite=finish(m(False), file + "-lite", n=20, reach=5))
    return dict(SEEN[key], paint=f"{name}.webp", hull=SEEN[name], **facts)


def fly(name, path, **k):
    J = dict(blues=dict(gloss=.9, burn=.3, pipe=[.53, -9.05, -.07, .40], trails=dict(pipes=[-.53, .53], engine=-8.6, low=-.07, fire=0, soot=.10, show=[0, -9, -.2, 3])),
             f16=dict(gloss=.75, burn=1, pipe=[0, -7.3, 0, .43], trails=dict(pipes=[0], engine=-7.2, soot=.10, fire=1, flame=[7, .40, .08, 4], glow=1.6, tip=[1.25, 1.5, .05], vapor=1.3)),
             b25=dict(gloss=.55, metal=.75, props=[[2.95, 5.42, .12, 1.93, 3], [-2.95, 5.42, .12, 1.93, 3]]), b25_olive=dict(gloss=.15, props=[[2.95, 5.42, .12, 1.93, 3], [-2.95, 5.42, .12, 1.93, 3]]),
             f4u=dict(gloss=.8, props=[[0, 4.95, 0, 2.0, 4]]), p51=dict(gloss=.6, metal=.7, props=[[0, 4.6, 0, 1.7, 4]]),
             kc135=dict(gloss=.4, trails=dict(pipes=[-14.2, -8.2, 8.2, 14.2], engine=-1., low=-2.2, fire=0, soot=.08)), af1=dict(gloss=.8), af1new=dict(gloss=.8), b52=dict(gloss=.1, trails=dict(pipes=[-18.2, -10.2, 10.2, 18.2], engine=0, low=.6, fire=0, soot=.35)), b1=dict(gloss=.15, trails=dict(pipes=[-2.9, 2.9], engine=-13, low=-1, fire=0, soot=.25)), b2=dict(gloss=.1))[name]
    J = json.loads(json.dumps(J)); J["trails"] = {**J["trails"], **k.pop("trails", {})} if "trails" in J else k.pop("trails", None); J = {a: b for a, b in J.items() if b is not None}
    if name == "blues": k.setdefault("numbers", list(range(1, 1 + len(k.get("group", [0])))))
    make, paint = (hornet.hornet, hornet.livery) if name == "blues" else (warbirds.NAMES.get(name) or heavies.NAMES[name]); big = name in heavies.NAMES
    return craft(name, make, paint, J, 4 if big else 1.2) | dict(path=path) | k


def f35(path, **k):
    if "f35" not in SEEN: fighter.skin(WORK + "/f35-skin.webp"); SEEN["f35"] = dict(file=finish(fighter.fighter(), "f35", n=24, reach=3), lite=finish(fighter.fighter(False), "f35-lite", n=16, reach=3))
    k["trails"] = dict(tip=[5.33, -2.6, .02], engine=-7.2) | k.get("trails", {}); return dict(SEEN["f35"], skin="f35-skin.webp", path=path) | k


def skins(): return sorted({f"{n}.webp" for n in SEEN if " " not in n and os.path.exists(f"{WORK}/{n}.webp")} | ({"f35-skin.webp"} if "f35" in SEEN else set()))


FEET = dict(blues=(1.85, 0), f16=(1.95, 0), b25=(2.58, 0), b25_olive=(2.58, 0), p51=(1.80, 10.5), f4u=(2.05, 11))      # how high the middle of each stands, and how far its nose is raised
SUN = P["light"]["dir"]


def drape(m, g, lift, mat, cell=3.):
    """A thin sheet that lies on the ground."""
    boxes = [shapely.box(x, y, x + cell, y + cell) for x in np.arange(g.bounds[0], g.bounds[2], cell) for y in np.arange(g.bounds[1], g.bounds[3], cell)]
    for b in boxes:
        q = b.intersection(g)
        for part in getattr(q, "geoms", [q]):
            if part.geom_type != "Polygon" or part.area < .01: continue
            o = shapely.geometry.polygon.orient(part); rings = [np.array(r.coords)[:-1] for r in (o.exterior, *o.interiors)]; V = np.concatenate(rings)
            for t in cutter.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3): f = [(*V[k], z(*V[k]) + lift) for k in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)


def parked(name, places, shade, **k):
    """Aircraft on the ramp at [(x, y, heading)], which all face the same way, and their shadows in the mesh `shade`."""
    h, nose = FEET[name]; make, paint = (hornet.hornet, hornet.livery) if name == "blues" else warbirds.NAMES[name]; J = fly(name, []); J = {a: b for a, b in J.items() if a not in ("trails", "props", "burn", "file", "lite", "path")} | craft(name, make, paint, {}, 1.2, True); t = math.radians(places[0][2]); f, r = np.array((math.sin(t), math.cos(t))), np.array((math.cos(t), -math.sin(t))); o = np.array(places[0][:2]); z0 = z(*o)
    if name != "blues": J.pop("numbers", None)
    else: J["numbers"] = list(range(1, len(places) + 1))
    G_ = [[round(float((np.array(p[:2]) - o) @ r), 2), round(float((np.array(p[:2]) - o) @ f), 2), round(z(*p[:2]) - z0, 2)] for p in places]; m = make(False); V = np.array(m.v)[:, :3]; T_ = np.array(m.i).reshape(-1, 3); H = V[:, 2] + h; S_ = V[:, :1] * r + V[:, 1:2] * f - np.outer(H, SUN[:2]) / SUN[2]
    tri = [shapely.Polygon(S_[q]) for q in T_]; shape = shapely.union_all([q.buffer(.02) for q in tri if q.area > 1e-4]).simplify(.06).buffer(0)
    for p in places: drape(shade, shapely.affinity.translate(shape, *p[:2]), .06, SHADE)
    at = lambda d: [*(round(float(v), 2) for v in o + f * d), round(z0 + h, 2), 0, 1]; return dict(J, parked=True, nose=nose, group=G_, path=[[-1, *at(0)], [99, *at(12)]]) | k


# ---- what stands around at an air show
def barrier(fine=True):
    m = Mesh(); w, h = 2.3, 1.08; s = .04
    for x in (-w / 2, w / 2): bar(m, (x, 0, .1), (x, 0, h), s, BRIGHT); m.box(x - .03, x + .03, -.32, .32, 0, .05, BRIGHT)
    for z_ in (.18, h): bar(m, (-w / 2, 0, z_), (w / 2, 0, z_), s, BRIGHT)
    for x in np.linspace(-w / 2, w / 2, 16)[1:-1] if fine else (): bar(m, (x, 0, .18), (x, 0, h), .018, BRIGHT)
    return m


def chair(mat=BLUE):
    m = Mesh(); both(m, [(-.22, -.2, .45), (.22, -.2, .45), (.22, .2, .45), (-.22, .2, .45)], mat); both(m, [(-.22, -.22, .62), (.22, -.22, .62), (.22, -.30, .86), (-.22, -.30, .86)], mat)
    for x in (-.23, .23): bar(m, (x, .24, 0), (x, -.30, .88), .025, BRIGHT); bar(m, (x, -.28, 0), (x, .2, .46), .025, BRIGHT)
    return m


def truck(tank=True):
    """A fuel truck of the airfield."""
    m = Mesh(); m.box(-1.2, 1.2, -4.2, 3.9, .75, 1.0, DARK_METAL, bottom=True); c = [(-1.2, 2.0), (1.2, 2.0), (1.2, 4.1), (-1.2, 4.1)]; m.prism(c, .7, 1.75, WHITE); m.prism(c, 1.75, 2.65, GLASS, scale=.93); m.prism([(x * .93, 3.05 + (y - 3.05) * .93) for x, y in c], 2.62, 2.75, WHITE)
    n = 18; R = [(1.18 * math.copysign(abs(math.cos(t)) ** .7, math.cos(t)), 1.9 + .9 * math.copysign(abs(math.sin(t)) ** .8, math.sin(t))) for t in np.linspace(0, TAU, n + 1)]; loft(m, [[(x, -4.2, h) for x, h in R], [(x, 1.7, h) for x, h in R]], WHITE, flip=False)
    for y, w in ((-4.2, 1), (1.7, -1)): m.face([(x, y, h) for x, h in R[:-1]][::w], WHITE)
    for s in (-1, 1):
        m.box(min(s * 1.19, s * 1.22), max(s * 1.19, s * 1.22), -3.9, 1.4, 1.78, 2.02, RED, bottom=True)
        for y in (-3.2, -2.1, 3.0):
            for x0, x1 in ((.85, 1.15),): ring = [(y + .5 * math.cos(t), .5 + .5 * math.sin(t)) for t in np.linspace(0, TAU, 17)]; m.face([(s * x1, a, b) for a, b in (ring[:-1] if s > 0 else ring[:-1][::-1])], DARK); loft(m, [[(s * x0, a, b) for a, b in ring], [(s * x1, a, b) for a, b in ring]], DARK, flip=s < 0); disc(m, (s * (x1 + .01), y, .5), (s, 0, 0), .26, BRIGHT, 12)
    m.face([(.95, 4.12, .95), (-.95, 4.12, .95), (-.95, 4.12, 1.3), (.95, 4.12, 1.3)], DARK); [disc(m, (x, 4.13, 1.1), (0, 1, 0), .13, LAMP, 10) for x in (-.85, .85)]; return m


def cart():
    """A golf cart, as the crews use."""
    m = Mesh(); m.prism([(-.6, -1.2), (.6, -1.2), (.6, 1.1), (-.6, 1.1)], .28, .62, WHITE, bottom=True); m.box(-.58, .58, -.55, -.05, .62, .9, DARK); both(m, [(-.58, -.55, .9), (.58, -.55, .9), (.58, -.66, 1.3), (-.58, -.66, 1.3)], DARK); m.prism([(-.6, .75), (.6, .75), (.6, 1.2), (-.6, 1.2)], .6, .95, WHITE, scale=.9); m.box(-.62, .62, -1.1, .85, 1.88, 1.95, WHITE, bottom=True)
    for x in (-.57, .57):
        bar(m, (x, .85, .9), (x, .62, 1.9), .035, DARK_METAL); bar(m, (x, -1.05, .6), (x, -1.0, 1.9), .035, DARK_METAL)
        for y in (-.85, .85): disc(m, (x * 1.09, y, .24), (x, 0, 0), .24, DARK, 12); disc(m, (x * 1.11, y, .24), (x, 0, 0), .12, BRIGHT, 10)
    return m


def booth(mat=BLUE): m = Mesh(); m.box(-.58, .58, -.58, .58, .05, 2.05, mat); m.prism([(-.6, -.6), (.6, -.6), (.6, .6), (-.6, .6)], 2.05, 2.3, WHITE, scale=.8); m.box(-.42, .42, .58, .60, .2, 1.95, WHITE); return m


def speaker():
    m = Mesh(); m.box(-.7, .7, -.7, .7, 0, .5, DARK_METAL)
    for x, y in ((-.55, -.55), (.55, -.55), (.55, .55), (-.55, .55)): bar(m, (x, y, .5), (x * .6, y * .6, 5.4), .06, BRIGHT)
    for z_ in np.arange(1, 5.4, .75): q = [(x * (1 - .08 * z_), y * (1 - .08 * z_), z_) for x, y in ((-.55, -.55), (.55, -.55), (.55, .55), (-.55, .55))]; [bar(m, q[k], q[(k + 1) % 4], .035, BRIGHT) for k in range(4)]
    for k in range(3): m.box(-.5, .5, .05, .75, 3.6 + k * .62, 4.18 + k * .62, DARK, bottom=True)
    return m


def flood():
    m = Mesh(); tube(m, (0, 0, 0), (0, 0, 21), .28, .16, BRIGHT); m.box(-1.5, 1.5, -.12, .12, 20.4, 20.55, DARK_METAL, bottom=True); [m.box(x - .3, x + .3, .1, .3, 20.5, 21.0, WHITE, bottom=True) for x in (-1.2, -.4, .4, 1.2)]; return m


def windsock():
    m = Mesh(); tube(m, (0, 0, 0), (0, 0, 6.2), .08, .06, WHITE); C = [(0, .1 + .55 * k, 6.0 - .05 * k * k, .38 - .045 * k) for k in range(6)]
    for k, (a, b) in enumerate(zip(C, C[1:])): loft(m, [[(p[3] * math.cos(t), p[1], p[2] + p[3] * math.sin(t)) for t in np.linspace(0, TAU, 11)] for p in (a, b)], WHITE if k % 2 else ORANGE)
    return m


def ground(mid, yaw):
    """A frame on the showground: (metres ahead, metres to the right) to x and y."""
    t = math.radians(yaw); f, r = np.array((math.sin(t), math.cos(t))), np.array((math.cos(t), -math.sin(t))); return lambda a, b: tuple(float(v) for v in np.array(mid) + f * a + r * b)


def showground(at, yaw, wide=95, back=-30, ok=lambda x, y: True, free=()):
    """The crowd line and what stands behind it: barriers, rows of folding chairs, tents, booths, loudspeakers, carts and trucks. free: places (ahead, right, metres) to keep open for the camera."""
    clear = lambda a, b, r=0: all(math.hypot(a - p, b - q) > d + r for p, q, d in free) and ok(*at(a, b)); put = lambda L: [(*at(a, b), yaw + w, 1, 0) for a, b, w in L if clear(a, b)]
    many("barrier", put([(9, b, 0) for b in np.arange(-wide, wide, 2.36)]), barrier(), barrier(False), reach=1, n=12)
    rows = [(a, b, rnd.uniform(-7, 7)) for a in (4.4, 5.8, 7.2) for g in np.arange(-wide + 6, wide - 6, 13) for b in np.arange(g, g + 9.5, .62) if rnd.random() < .86]; L = put(rows); many("chair", L[::2], chair(), few=90, reach=.8, n=12); many("chair-white", L[1::2], chair(CLOTH), few=90, reach=.8, n=12)
    T_ = [(back + rnd.uniform(-1, 1), b, 0) for b in np.arange(-wide + 4, wide - 4, 7.2)]; mats = [CLOTH, BLUE, RED, YELLOW]
    for k, q in enumerate(mats): many(f"stall-{k}", put(T_[k::4]), tent(3.6, 3.6, q), tent(3.6, 3.6, q, False), reach=3, n=20)
    many("booth", put([(back - 1, wide + 3 + 1.4 * k, 0) for k in range(9)]), booth(), reach=2, n=16); many("speaker", put([(11.5, b, 180) for b in (-75, -40, 40, 75)]), speaker(), reach=2, n=16); many("cart", put([(13, -44, 80), (15, 38, 200), (back + 9, 26, 30), (back + 8, -52, 120)]), cart(), reach=2, n=20); many("flag", put([(10.5, b, 0) for b in (-45, 45)]), flag(), flag(False), n=20, reach=3)
