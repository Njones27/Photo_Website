"""Aircraft of the flying displays, from published sizes and the photos in the stories: the F-16 in the red, white and blue of its first days, the B-25 Mitchell, the F4U Corsair and a P-51C Mustang of the Red Tails.
python3 warbirds.py <folder> <fonts> writes their skins there. Each name has a mesh, f16() and so on, and a paint, paint_f16() and so on."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aircraft import CANOPY, INTAKE, NOZZLE, SKIN, Paint, Plane, curve
DARKEN, WHITE = 33, 6


def canopy(p, body, s0, s1, bump, wide, base=.6, peak=.72, n=18):
    """Glass that rises from the back of a body between two places along it."""
    n = n if p.fine else 9; C = []
    for t in np.linspace(0, 1, n):
        s = s0 + (s1 - s0) * t; b = curve([r[0] for r in body], [r[1:] for r in body], np.array([s]))[0]; top = b[1] + b[3]; q = math.sin(math.pi * t ** peak) if 0 < t < 1 else 0; h = bump * max(q, 0) ** .8; w = min(wide, b[2] * .95) * max(q, 0) ** .45 if 0 < t < 1 else .01; z0 = b[1] + b[3] * base
        C.append([(w * -math.cos(a), s, z0 + (top - z0 + h) * math.sin(a) ** .8) for a in np.linspace(0, math.pi, 13 if p.fine else 7)])
    p.grid(C, CANOPY, (0, 0, 1))


def legs(p, L, strut=25, tire=33):
    """Wheels on the ground: (x, s, height where the leg begins, height of the axle, wheel radius, width, two wheels or one)."""
    for x, s, z0, z1, r, w, two in L:
        for e in ((-1, 1) if x else (1,)):
            p.bar((x * e, s, z0), (x * e, s, z1), r * .20, strut, 8); p.bar((x * e, s + r * 1.6, z0 + .05), (x * e, s + .04, z1 + (z0 - z1) * .35), r * .11, strut, 6)
            for k in ((-1, 1) if two else (0,)): p.wheel(x * e + k * w * .8, s, z1, r, w, tire, strut)
            if x: a = x * e + e * (r * .75 + .05); [p.poly([(a + d, s - r * 1.5, z0), (a + d, s + r * 1.5, z0), (a + d, s + r * 1.2, z0 + (z1 - z0) * .6), (a + d, s - r * 1.2, z0 + (z1 - z0) * .6)], SKIN, (g, 0, 0)) for d, g in ((.01, 1), (-.01, -1))]


def roundel(red=True, navy=(18, 30, 72), white=(236, 236, 232), bars=True):
    """The star of American aircraft, with its bars, as a picture 200 high."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (420, 212)); d = ImageDraw.Draw(im); cx, cy, r = 210, 106, 94
    if bars:
        d.rectangle((14, 58, 406, 154), fill=(*navy, 255)); d.rectangle((24, 68, 396, 144), fill=(*white, 255))
        if red: d.rectangle((24, 92, 396, 119), fill=(186, 28, 36, 255))
    d.ellipse((cx - r - 9, cy - r - 9, cx + r + 9, cy + r + 9), fill=(*navy, 255)); P = [(cx + r * (1 if k % 2 == 0 else .382) * math.sin(math.pi * k / 5), cy - r * (1 if k % 2 == 0 else .382) * math.cos(math.pi * k / 5)) for k in range(10)]; d.polygon(P, fill=(*white, 255)); return im


def lettering(fonts, weight=600, name="Oswald"):
    from PIL import ImageFont
    f = ImageFont.truetype(f"{fonts}/{name}.ttf", 200)
    try: f.set_variation_by_axes([weight] if name == "Oswald" else [100, weight])
    except Exception: pass
    return f


# ---- F-16, 15.0 m with its probe, 9.96 m across
F16 = [(.62, 0, 0, .02, .02, .02, 2), (1.0, 0, 0, .13, .12, .12, 2), (1.7, 0, .01, .27, .25, .25, 2), (2.6, 0, .03, .41, .36, .38, 2), (3.7, 0, .05, .50, .46, .48, 2.1), (5.0, 0, .06, .57, .62, .52, 2.2), (6.4, 0, .06, .66, .72, .58, 2.4), (8.4, 0, .04, .80, .66, .66, 2.8), (10.4, 0, .02, .82, .60, .66, 2.6), (12.4, 0, 0, .66, .56, .60, 2.2), (13.95, 0, 0, .54, .54, .54, 2)]


def f16(fine=True, gear=False):
    p = Plane(15., fine); p.hull(F16, n=30 if fine else 16, steps=36 if fine else 12); p.tube(0, 0, [(.0, .008), (.3, .016), (.7, .03)], SKIN, 8 if fine else 5); canopy(p, F16, 2.45, 6.15, .52, .47, .5, .66)
    F = p.hull([(4.95, 0, -.80, .56, .30, .36, 3), (6.0, 0, -.76, .60, .34, .42, 3), (8.0, 0, -.62, .62, .40, .40, 2.8), (10.4, 0, -.42, .62, .40, .32, 2.6), (12.2, 0, -.2, .50, .3, .38, 2.4)], n=28 if fine else 14, steps=18 if fine else 6, rake=lambda x, z: -.28 * (z + .8) / .3)      # the mouth under the chin
    c = np.array(F[0]).mean(0); lip = [tuple(c + (np.array(q) - c) * (.93, 1, .90) + (0, .03, 0)) for q in F[0]]; back = [tuple(c + (np.array(q) - c) * (.8, 1, .75) + (0, 1.1, .05)) for q in F[0]]; p.grid([F[0], lip], SKIN, (0, 1, 0), True); i0 = len(p.m.i); p.grid([lip, back], INTAKE, ("from", 0, -.8), True); p.m.i[i0:] = np.array(p.m.i[i0:]).reshape(-1, 3)[:, ::-1].ravel().tolist(); p.poly(back[:-1], INTAKE, (0, 1, 0))
    p.right(); S = np.linspace(3.7, 13.2, 24 if fine else 8); E = curve([3.7, 4.6, 5.6, 6.6, 7.4, 9, 12, 13.2], [[.46], [.64], [.88], [1.10], [1.22], [1.28], [1.24], [1.18]], S)[:, 0]
    for up in (1, -1): p.grid([[(.35 + (e - .35) * u, s, .04 + up * h * min(1, (s - 3.5) / 2)) for u, h in ((0, .30 if up > 0 else .2), (.4, .20 if up > 0 else .14), (.8, .07), (1, 0))] for s, e in zip(S, E)], SKIN, (0, 0, up))      # the strake and the shoulder behind it
    p.poly([(.4, 13.2, .3), (1.18, 13.2, .04), (.4, 13.2, -.15)], SKIN, (0, -1, 0)); p.blade([(1.1, .04, 7.25, 11.6), (4.72, .04, 10.35, 11.62)], (.040, .038), steps=7)
    p.tube(4.80, .04, [(9.4, .01), (9.55, .05), (9.8, .062), (12.1, .062), (12.3, .03)], SKIN, 10 if fine else 6)
    for z0, z1 in ((.10, .32), (-.02, -.24)): p.blade([(4.80, z0, 11.6, 12.05), (4.80, z1, 11.82, 12.05)], .05, steps=1); p.blade([(4.80, z0, 9.75, 10.1), (4.80, z1 * .8, 9.95, 10.1)], .05, steps=1)
    p.blade([(.95, -.02, 11.95, 14.25), (2.55, -.27, 13.4, 14.85), (2.82, -.31, 13.75, 14.7)], .035, steps=4); p.blade([(.42, -.50, 11.3, 12.75), (.72, -1.18, 11.9, 12.75)], .035, steps=2); p.both()
    p.blade([(0, .50, 9.5, 14.05), (0, .95, 10.75, 14.05), (0, 3.22, 12.75, 14.35)], (.05, .05, .04), steps=5); p.nozzle(0, 0, 13.9, 14.85, .53, .43, 14); gear and legs(p, [(0, 5.9, -1.05, -1.72, .23, .16, 0), (1.18, 9.6, -.45, -1.60, .35, .22, 0)]); return p.m


def paint_f16(path, fonts, wide=1024):
    """White, with red wings, a blue back and belly, and U.S. AIR FORCE along the sides."""
    W, R, N, K = (228, 228, 224), (206, 24, 34), (18, 48, 128), (24, 26, 34); a = Paint(15., 5.05, 3.3, 4.7, W, wide); f = lettering(fonts, 600); star = roundel()
    for v in ("top", "low"):
        a.mirrored(v, [(6.9, 1.22), (7.25, 1.22), (10.4, 5.1), (12.4, 5.1), (11.62, 1.22)], R); a.mirrored(v, [(9.2, 4.70), (12.6, 4.70), (12.6, 5.1), (9.2, 5.1)], W); a.area(v, [(0, 1), (2.0, 1), (2.0, -1), (0, -1)], (120, 122, 126))
        for w in (1, -1): a.line(v, [(11.15, 1.3 * w), (11.2, 4.6 * w)], .022, (120, 14, 20)); a.line(v, [(8.6, 2.0 * w), (10.7, 4.6 * w)], .016, (150, 16, 24)); a.line(v, [(13.2, 1.0 * w), (14.2, 2.7 * w)], .015, (150, 150, 150))
        for s in (4.4, 6.6, 8.2, 9.9, 11.6, 12.9): a.line(v, [(s, -.9), (s, .9)], .012, (160, 160, 160))
    a.area("top", [(2.2, .28), (3.2, .34), (6.3, .36), (8.0, .30), (13.9, .12), (13.9, -.12), (8.0, -.30), (6.3, -.36), (3.2, -.34), (2.2, -.28)], N); a.area("low", [(5.0, .6), (13.9, .42), (13.9, -.42), (5.0, -.6)], N); a.area("top", [(2.5, .4), (6.0, .4), (6.0, -.4), (2.5, -.4)], (30, 36, 44))
    a.stamp("top", star, 10.45, -3.3, .82, 90); a.text("top", "USAF", 10.35, 3.05, .74, f, K, 90, wide=1.9); a.stamp("low", star, 10.45, 3.3, .82, 90); a.text("low", "USAF", 10.35, -3.05, .74, f, K, 90, wide=1.9)
    for w in (.94, -.94): a.text("top", "U.S. AIR FORCE", 8.15, w, .27, f, K, wide=2.5)
    for v in ("left", "right"):
        a.area(v, [(0, 1), (2.0, 1), (1.8, -1), (0, -1)], (120, 122, 126)); a.area(v, [(2.0, .24), (6.3, .56), (9, .55), (13.9, .42), (13.9, 1), (2, 1.6)], N); a.area(v, [(5.0, -.75), (13.9, -.40), (13.9, -1.5), (5.0, -1.5)], N); a.area(v, [(9.2, .5), (15, .5), (15, 1.35), (9.2, 1.35)], N); a.area(v, [(10.3, 1.35), (15, 1.35), (15, 2.15), (10.9, 2.15)], W); a.area(v, [(11.0, 2.15), (15, 2.15), (15, 3.4), (11, 3.4)], R)
        a.text(v, "F-16", 13.05, 1.72, .52, f, K, wide=1.15); a.stamp(v, star, 11.0, .06, .55); a.area(v, [(11.2, -.5), (12.8, -.5), (12.8, -1.3), (11.2, -1.3)], N)
        a.area(v, [(2.6, .3), (3.2, .85), (4.4, 1.2), (5.2, 1.1), (6.1, .75), (5.8, .55)], (28, 32, 40)); [a.line(v, [(s, -.6), (s, .5)], .012, (150, 150, 150)) for s in (2.9, 4.5, 9.3, 12.2, 13.2)]
    a.wear(3, .025, .10, .01, 300); return a.save(path)


# ---- B-25J Mitchell, 16.1 m long, 20.6 m across
B25 = [(1.25, 0, -.12, .60, .64, .66, 2.3), (1.9, 0, -.05, .68, .80, .78, 2.6), (2.7, 0, 0, .71, .90, .86, 2.9), (4.2, 0, 0, .72, 1.02, .90, 2.9), (6.0, 0, 0, .72, .98, .95, 2.9), (8.6, 0, .02, .72, .90, .97, 2.9), (11.0, 0, .12, .62, .74, .80, 2.7), (13.4, 0, .28, .48, .52, .58, 2.4), (15.2, 0, .38, .38, .46, .42, 2.2), (15.55, 0, .40, .34, .42, .36, 2.2)]
B25_NOSE = [(.02, 0, -.25, .03, .03, .03, 2), (.12, 0, -.24, .22, .22, .22, 2), (.35, 0, -.21, .38, .39, .40, 2), (.75, 0, -.16, .52, .54, .55, 2.1), (1.25, 0, -.12, .60, .64, .66, 2.3)]
WZ = lambda x: .12 + .32 * min(1, x / 3.) - .02 * max(0, x - 3) * .3


def b25(fine=True, gear=False):
    p = Plane(16.1, fine); p.hull(B25_NOSE, CANOPY, 24 if fine else 14, 10 if fine else 5); p.hull(B25, n=30 if fine else 16, steps=30 if fine else 11); p.hull([(15.5, 0, .40, .33, .42, .30, 2.2), (15.9, 0, .42, .28, .34, .24, 2.1), (16.08, 0, .42, .12, .16, .12, 2)], CANOPY, 16 if fine else 10, 5 if fine else 3, cap=True)
    if fine:                                                                             # the frames of the glass nose
        for t in np.linspace(0, math.tau, 9)[:-1]:
            q = [(x + (w + .012) * math.cos(t), s, z + ((u if math.sin(t) > 0 else d) + .012) * math.sin(t)) for s, x, z, w, u, d, _ in B25_NOSE[1:]]
            for a, b in zip(q, q[1:]): p.bar(a, b, .018, SKIN, 5)
        for s, _, z, w, u, d, _ in B25_NOSE[2:4]:
            r = [((w + .01) * math.cos(t), s, z + ((u if math.sin(t) > 0 else d) + .01) * math.sin(t)) for t in np.linspace(0, math.tau, 17)]
            for a, b in zip(r, r[1:]): p.bar(a, b, .016, SKIN, 5)
    canopy(p, B25, 2.35, 4.75, .30, .56, .55, .55)
    p.grid([[(r * math.sin(t), 5.45 + r * math.cos(t), h) for t in np.linspace(0, math.tau, 17 if fine else 9)] for r, h in ((.46, .9), (.46, 1.16), (.38, 1.34), (.22, 1.45), (.02, 1.49))], CANOPY, (0, 0, 1), True)      # the turret behind the cockpit
    for x in (-.14, .14): p.bar((x, 5.1, 1.24), (x, 4.0, 1.42), .026, DARKEN); p.bar((x * .8, 15.95, .45), (x * .8, 16.65, .47), .024, DARKEN)
    p.bar((.12, .2, -.2), (.12, -.55, -.2), .022, DARKEN)
    p.right()
    for z in (-.10, -.34): p.hull([(2.55, .80, z, .02, .02, .02, 2), (2.7, .80, z, .09, .09, .09, 2), (3.7, .80, z, .09, .09, .09, 2), (4.0, .76, z, .02, .02, .02, 2)], n=8 if fine else 6, steps=6 if fine else 3); p.bar((.82, 2.7, z), (.82, 2.0, z), .022, DARKEN)      # guns beside the nose
    p.blade([(.55, WZ(.55), 5.05, 8.55), (2.95, WZ(2.95), 5.12, 8.25), (9.4, WZ(9.4), 6.02, 7.72), (10.0, WZ(10), 6.25, 7.55), (10.3, WZ(10.3), 6.6, 7.25)], (.17, .16, .115, .10, .08), steps=5)
    N_ = [(2.95, 2.95, .12, .60, .60, .60, 2), (3.12, 2.95, .12, .70, .70, .70, 2), (3.7, 2.95, .12, .74, .74, .74, 2), (4.5, 2.95, .10, .72, .72, .72, 2.1), (6.4, 2.95, .02, .62, .60, .72, 2.3), (8.4, 2.95, .02, .42, .40, .60, 2.2), (9.7, 2.95, .10, .16, .14, .26, 2), (10.2, 2.95, .14, .02, .02, .02, 2)]
    F = p.hull(N_, n=26 if fine else 14, steps=26 if fine else 9); p.grid([F[0], [(2.95 + (x - 2.95) * .82, s + .12, .12 + (z - .12) * .82) for x, s, z in F[0]], [(2.95 + (x - 2.95) * .75, s + .5, .12 + (z - .12) * .75) for x, s, z in F[0]]], DARKEN, (0, 1, 0), True); p.disc(2.95, .12, 3.42, .56, DARKEN, 16, False)
    for t in np.linspace(0, math.tau, 8)[:-1] if fine else (): p.bar((2.95 + .16 * math.cos(t), 3.36, .12 + .16 * math.sin(t)), (2.95 + .52 * math.cos(t), 3.36, .12 + .52 * math.sin(t)), .075, NOZZLE, 7)      # the cylinders
    p.hull([(2.55, 2.95, .12, .03, .03, .03, 2), (2.68, 2.95, .12, .15, .15, .15, 2), (3.0, 2.95, .12, .17, .17, .17, 2), (3.4, 2.95, .12, .28, .28, .28, 2)], NOZZLE, 12 if fine else 8, 6 if fine else 3)
    p.hull([(4.4, 2.95, .84, .05, .02, .05, 2), (4.55, 2.95, .86, .17, .13, .1, 2.4), (5.4, 2.95, .72, .14, .10, .1, 2.2), (5.9, 2.95, .66, .02, .02, .05, 2)], n=10 if fine else 6, steps=6 if fine else 3)
    p.blade([(.2, .72, 13.55, 15.55), (3.35, .72, 13.95, 15.45)], (.09, .08), steps=4); p.blade([(3.40, -.42, 14.35, 15.5), (3.40, -.1, 13.95, 15.85), (3.40, .72, 13.75, 16.0), (3.40, 1.75, 14.05, 15.9), (3.40, 2.15, 14.55, 15.55)], (.08, .09, .09, .08, .06), steps=3)
    p.both(); gear and legs(p, [(0, 2.5, -.75, -2.15, .42, .28, 0), (2.95, 6.1, -.55, -2.0, .58, .36, 0)]); return p.m


def paint_b25(path, fonts, silver=True, wide=1024):
    a = Paint(16.7, 10.4, 2.35, 3.8, (176, 178, 182) if silver else (74, 74, 52), wide, nose=16.1 / 2); f = lettering(fonts, 600); bar_ = roundel(False)
    if silver:
        for v in ("top", "low"):
            for s in np.arange(1.6, 15, .95): a.line(v, [(s, -.8), (s, .8)], .014, (120, 122, 126))
            for w in (1, -1):
                for x in np.arange(1.2, 10, .8): a.line(v, [(4.9, x * w), (8.6, x * w)], .012, (130, 132, 138))
                a.line(v, [(7.5, .8 * w), (7.15, 10 * w)], .03, (90, 92, 98))
        a.area("top", [(1.3, .5), (2.6, .55), (2.6, -.55), (1.3, -.5)], (62, 74, 50))
        for v in ("left", "right"):
            for s in np.arange(1.6, 15, .95): a.line(v, [(s, -1), (s, 1)], .014, (124, 126, 130))
            a.line(v, [(1.4, .1), (15, .45)], .014, (124, 126, 130)); a.area(v, [(13.5, -.5), (16.4, -.5), (16.4, 2.3), (13.5, 2.3)], (232, 232, 228)); [a.area(v, [(13.5, z), (16.4, z), (16.4, z + .30), (13.5, z + .30)], (198, 40, 34)) for z in (1.12, 1.72)]; a.text(v, "430734", 14.95, .78, .30, f, (24, 24, 28), wide=1.35)
            a.text(v, "PANCHITO", 2.15, .38, .26, f"{fonts}/Yesteryear.ttf", (190, 26, 26), wide=1.35, turn=4 if v == "left" else -4); x, y = a.px(v, 2.1, -.18); r = .26 * a.k; a.d.ellipse((x - r, y - r, x + r, y + r), fill=(236, 164, 20)); a.stamp(v, bar_, 11.4, .16, .95)
    else:
        a.area("low", [(0, 11), (17, 11), (17, -11), (0, -11)], (120, 122, 120))
        for v in ("left", "right"):
            a.area(v, [(0, -.42), (9, -.42), (15.5, .12), (15.5, -2), (0, -2)], (120, 122, 120)); a.area(v, [(2.8, -.7), (3.35, -.7), (3.35, .95), (2.8, .95)], (222, 172, 22)); a.text(v, "9C", 14.95, 1.45, .55, f, (226, 224, 214), wide=.95); a.text(v, "33634", 14.95, .55, .26, f, (222, 172, 22), wide=1.1); a.text(v, "BRIEFING TIME", 2.3, .30, .15, f, (222, 172, 22), wide=1.2); a.stamp(v, bar_, 11.4, .16, .95)
            a.line(v, [(5.2, -1), (5.2, 1)], .02, (58, 58, 40))
        for w in (1, -1): a.area("top", [(2.8, 2.2 * w), (3.35, 2.2 * w), (3.35, 3.7 * w), (2.8, 3.7 * w)], (222, 172, 22)); a.area("low", [(2.8, 2.2 * w), (3.35, 2.2 * w), (3.35, 3.7 * w), (2.8, 3.7 * w)], (222, 172, 22)); a.line("top", [(7.5, .8 * w), (7.15, 10 * w)], .03, (54, 54, 36)); a.line("low", [(7.5, .8 * w), (7.15, 10 * w)], .03, (90, 92, 90))
    a.stamp("top", bar_, 6.75, -7.4, 1.35, 90); a.stamp("low", bar_, 6.75, 7.4, 1.35, 90); silver and a.stamp("low", bar_, 6.75, -7.4, 1.35, 90)
    for v in ("left", "right"): a.area(v, [(2.5, .55), (2.95, 1.05), (3.6, 1.34), (4.6, 1.05), (4.6, .8)], (40, 48, 52))
    a.wear(5, .06, .16, .035 if silver else .02, 800); return a.save(path)


# ---- F4U-4 Corsair, 10.2 m long, 12.5 m across
F4U = [(.42, 0, 0, .60, .60, .60, 2), (.55, 0, 0, .67, .67, .67, 2), (1.0, 0, 0, .70, .70, .70, 2), (1.85, 0, 0, .70, .71, .70, 2), (1.95, 0, 0, .66, .69, .68, 2), (3.4, 0, .02, .62, .72, .66, 2.1), (4.8, 0, .04, .56, .72, .62, 2.1), (6.4, 0, .10, .43, .58, .52, 2.1), (8.2, 0, .20, .25, .38, .34, 2), (9.6, 0, .28, .08, .18, .14, 2), (9.95, 0, .30, .02, .04, .04, 2)]


def f4u(fine=True, gear=False):
    p = Plane(10.2, fine); F = p.hull(F4U, n=30 if fine else 16, steps=34 if fine else 11); p.grid([F[0], [(x * .86, s + .08, z * .86) for x, s, z in F[0]], [(x * .78, s + .4, z * .78) for x, s, z in F[0]]], DARKEN, (0, 1, 0), True); p.disc(0, 0, .82, .50, DARKEN, 16, False)
    for t in np.linspace(0, math.tau, 10)[:-1] if fine else (): p.bar((.16 * math.cos(t), .76, .16 * math.sin(t)), (.50 * math.cos(t), .76, .50 * math.sin(t)), .07, NOZZLE, 7)
    p.hull([(-.05, 0, 0, .02, .02, .02, 2), (.06, 0, 0, .12, .12, .12, 2), (.30, 0, 0, .14, .14, .14, 2), (.76, 0, 0, .26, .26, .26, 2)], SKIN, 14 if fine else 8, 7 if fine else 3); canopy(p, F4U, 3.72, 5.75, .34, .40, .62, .55); p.right()
    p.blade([(.45, -.42, 2.12, 4.85), (1.75, -.98, 2.20, 4.72), (2.1, -1.0, 2.22, 4.68), (5.4, -.28, 2.68, 4.28), (6.0, -.15, 2.92, 4.12), (6.25, -.10, 3.3, 3.85)], (.17, .16, .155, .12, .10, .08), steps=5)
    p.poly([(.62, 2.10, -.52), (1.45, 2.14, -.88), (1.45, 2.14, -.76), (.62, 2.10, -.40)], DARKEN, (0, 1, 0))      # the oil coolers in the front edge
    p.blade([(.1, .30, 8.35, 9.75), (2.1, .30, 8.72, 9.72), (2.5, .30, 9.0, 9.55)], (.09, .08, .07), steps=4); p.both()
    p.blade([(0, .30, 7.5, 10.05), (0, .75, 8.1, 10.2), (0, 1.55, 8.45, 10.15), (0, 1.88, 8.85, 9.85)], (.05, .06, .06, .05), steps=4); p.bar((0, 5.95, .7), (0, 6.0, 1.15), .025, SKIN); gear and legs(p, [(1.92, 2.7, -1.0, -1.78, .40, .24, 0), (0, 8.7, .0, -.50, .16, .1, 0)]); return p.m


def paint_f4u(path, fonts, wide=1024):
    N, W, Y = (13, 21, 43), (228, 228, 222), (226, 166, 24); a = Paint(10.4, 6.35, 2.05, 3.3, N, wide, nose=5.1); f = lettering(fonts, 600); star = roundel(navy=N)
    a.stamp("top", star, 3.55, -4.4, .95, 90); a.text("top", "416JT", 3.5, 4.3, .92, f, W, 90, wide=2.5); a.stamp("low", star, 3.55, 4.4, .95, 90); a.text("low", "416JT", 3.5, -4.3, .92, f, W, 90, wide=2.5)
    for v in ("top", "low"):
        a.area(v, [(-.1, .4), (.42, .4), (.42, -.4), (-.1, -.4)], Y)
        for w in (1, -1): a.line(v, [(2.3, 2.1 * w), (4.6, 2.1 * w)], .02, (30, 40, 66)); a.line(v, [(4.15, 1.0 * w), (3.95, 5.9 * w)], .02, (6, 10, 24))
    for v in ("left", "right"):
        a.area(v, [(-.1, .4), (.42, .4), (.42, -.4), (-.1, -.4)], Y); a.text(v, "416", .98, -.26, .30, f, W, wide=.68); a.stamp(v, star, 5.75, .06, .72); a.text(v, "NAVY", 7.55, .30, .36, f, W, wide=1.05); a.text(v, "VF-653", 7.55, -.02, .14, f, W, wide=.6); a.text(v, "JT", 9.2, 1.18, .46, f, W, wide=.72)
        a.area(v, [(8.2, 1.62), (10.3, 1.62), (10.3, 2.05), (8.2, 2.05)], Y); a.line(v, [(1.9, -.8), (1.9, .8)], .03, (90, 94, 104)); a.line(v, [(3.3, -.7), (3.3, .75)], .014, (34, 44, 70)); a.area(v, [(3.85, .5), (4.3, .95), (4.9, 1.08), (5.6, .8), (5.4, .55)], (44, 50, 52))
    a.wear(6, .05, .14, .02, 400); return a.save(path)


# ---- P-51C Mustang, 9.83 m long, 11.28 m across, with the closed back of the early ones
P51 = [(0, 0, 0, .01, .01, .01, 2), (.12, 0, 0, .15, .15, .15, 2), (.35, 0, 0, .28, .28, .28, 2), (.62, 0, 0, .35, .35, .35, 2), (.68, 0, 0, .37, .38, .42, 2.2), (1.6, 0, -.02, .42, .43, .52, 2.5), (2.8, 0, -.03, .45, .50, .60, 2.5), (3.7, 0, 0, .46, .66, .62, 2.3), (5.0, 0, .02, .43, .66, .58, 2.2), (6.5, 0, .10, .32, .50, .46, 2.1), (8.2, 0, .20, .17, .30, .26, 2), (9.5, 0, .27, .05, .12, .10, 2), (9.7, 0, .28, .02, .03, .03, 2)]


def p51(fine=True, gear=False):
    p = Plane(9.83, fine); p.hull(P51, n=28 if fine else 16, steps=34 if fine else 12); canopy(p, P51, 3.0, 4.75, .24, .38, .55, .6)
    F = p.hull([(4.35, 0, -.74, .24, .14, .20, 3), (5.0, 0, -.66, .29, .20, .30, 2.8), (6.2, 0, -.50, .27, .20, .32, 2.6), (7.3, 0, -.24, .16, .1, .16, 2.2)], n=20 if fine else 10, steps=12 if fine else 5); p.poly([(x * .92, s + .01, -.74 + (z + .74) * .9) for x, s, z in F[0][:-1]], DARKEN, (0, 1, 0)); p.right()
    p.blade([(.35, -.48, 2.2, 5.15), (.75, -.46, 2.45, 5.05), (5.35, -.06, 3.28, 4.62), (5.64, -.03, 3.45, 4.58)], (.15, .15, .12, .08), steps=6)
    for k in range(6) if fine else (): p.bar((.40, 1.15 + k * .19, .16), (.50, 1.24 + k * .19, .15), .045, NOZZLE, 6)      # the exhaust stubs
    p.blade([(.08, .30, 7.95, 9.35), (1.98, .30, 8.35, 9.30)], (.09, .08), steps=3); p.both(); p.blade([(0, .30, 7.45, 9.65), (0, .70, 8.0, 9.78), (0, 1.55, 8.55, 9.72), (0, 1.72, 8.8, 9.6)], (.05, .06, .06, .05), steps=4); p.bar((0, 5.7, .6), (0, 5.72, 1.1), .02, SKIN); gear and legs(p, [(1.80, 2.75, -.40, -1.62, .34, .2, 0), (0, 8.0, -.05, -.55, .15, .1, 0)]); return p.m


def paint_p51(path, fonts, wide=1024):
    M, R, Y, K = (178, 180, 182), (176, 24, 32), (228, 174, 26), (24, 24, 28); a = Paint(9.83, 5.75, 1.9, 2.95, M, wide); f = lettering(fonts, 600); star = roundel(False)
    for v in ("top", "low"):
        a.area(v, [(0, .6), (.66, .6), (.66, -.6), (0, -.6)], R); a.area(v, [(.66, .6), (1.35, .6), (1.35, -.6), (.66, -.6)], Y); a.mirrored(v, [(2, 3.0), (5.2, 3.0), (5.2, 3.42), (2, 3.42)], Y); a.mirrored(v, [(2, 5.3), (5.2, 5.3), (5.2, 5.8), (2, 5.8)], R); a.mirrored(v, [(7.9, .15), (10, .15), (10, 2.2), (7.9, 2.2)], R)
        for w in (1, -1): a.line(v, [(4.4, .8 * w), (4.25, 5.3 * w)], .02, (110, 112, 116)); [a.line(v, [(2.4, x * w), (5, x * w)], .012, (136, 138, 142)) for x in (1.2, 2.1, 3.9, 4.8)]
    a.area("top", [(1.35, .26), (3.1, .30), (3.1, -.30), (1.35, -.26)], (62, 68, 44)); a.stamp("top", star, 3.95, -4.4, .85, 90); a.stamp("low", star, 3.95, 4.4, .85, 90)
    for v in ("left", "right"):
        a.area(v, [(0, 1), (.66, 1), (.66, -1), (0, -1)], R); a.area(v, [(.66, 1), (1.35, 1), (1.35, -1), (.66, -1)], Y); a.area(v, [(7.55, 1.9), (10, 1.9), (10, -.5), (8.55, -.5), (7.75, .3)], R); a.area(v, [(9.55, .6), (10, .6), (10, 1.0), (9.55, 1.0)], Y)
        a.text(v, "A4", 5.05, .08, .50, f, K, wide=.78); a.text(v, "2", 7.25, .18, .46, f, K); a.stamp(v, star, 6.2, .10, .66); a.line(v, [(1.4, .28), (3.0, .32)], .02, (90, 90, 94)); a.area(v, [(3.05, .42), (3.5, .78), (4.1, .9), (4.7, .7), (5.4, .6), (5.4, .42)], (36, 42, 44)); [a.line(v, [(s, -.6), (s, .5)], .012, (130, 132, 136)) for s in (2.2, 2.95, 4.6, 5.6, 6.8, 7.6)]
    a.wear(7, .05, .12, .03, 400); return a.save(path)


NAMES = dict(f16=(f16, paint_f16), b25=(b25, paint_b25), b25_olive=(b25, lambda p, f: paint_b25(p, f, False)), f4u=(f4u, paint_f4u), p51=(p51, paint_p51))
if __name__ == "__main__": [print(n, q(os.path.join(sys.argv[1], n + ".webp"), sys.argv[2])) for n, (_, q) in NAMES.items()]
