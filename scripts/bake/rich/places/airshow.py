"""What the air show places share: aircraft with their paint, umbrellas, tents, chairs, boats and round windows."""
import urllib.request
from kit import *
from aircraft import *      # noqa: the paints of an aircraft
import raptor

RED, BLUE, YELLOW, TEAL, CLOTH, ORANGE = (PAINT(k) for k in range(6))      # colors these places add: PAINTS goes to `rich.paints`
PAINTS = [[.56, .04, .035, .35], [.02, .09, .30, .35], [.78, .47, .05, .2], [.02, .30, .34, .2], [.80, .79, .76, .1], [.80, .20, .03, .3]]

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
