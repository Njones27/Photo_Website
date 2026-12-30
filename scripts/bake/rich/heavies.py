"""The big ones of the flyovers, from published sizes and the photos in the stories: the KC-135 tanker with its boom, both Air Force One 747s, and the B-52, B-1 and B-2 bombers.
python3 heavies.py <folder> <fonts> writes their skins there."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aircraft import INTAKE, NOZZLE, SKIN, Paint, Plane
from warbirds import lettering, roundel
DARKEN = 33


def pod(p, x, z, s, long, r, pylon=None, square=2, core=True, mat=SKIN):
    """A jet engine in its pod: a round lip, the dark fan behind it, the pipe at the back. pylon: (height of the wing over it, where it meets the wing, how far back it goes)."""
    F = p.hull([(s, x, z, r * .86, r * .86, r * .86, square), (s + long * .06, x, z, r * .97, r * .97, r * .97, square), (s + long * .25, x, z, r, r, r, square), (s + long * .62, x, z, r * .92, r * .92, r * .92, square), (s + long, x, z, r * .66, r * .66, r * .66, square)], mat, n=26 if p.fine else 10, steps=9 if p.fine else 4); G = lambda t, d: [(x + (a - x) * t, s + d, z + (c - z) * t) for a, _, c in F[0]]
    p.grid([F[0], G(.90, .03 * r), G(.88, .55 * r)], mat, ("from", x, z), True); p.disc(x, z, s + .5 * r, r * .80, INTAKE, 20 if p.fine else 10, False); p.disc(x, z, s + long * .985, r * .64, INTAKE, 16 if p.fine else 8)
    if core: p.tube(x, z, [(s + .3 * r, .02), (s + .5 * r, .22 * r)], NOZZLE, 10 if p.fine else 6); p.tube(x, z, [(s + long * .9, r * .5), (s + long * 1.14, r * .36), (s + long * 1.16, .02)], NOZZLE, 14 if p.fine else 7)
    if pylon: h, a, b = pylon; w = r * .11; q = [(s + long * .12, z + r * .9), (a, z + h), (b, z + h), (s + long * 1.02, z + r * .45)]; [p.poly([(x + e * w, u, v) for u, v in q], mat, (e, 0, 0)) for e in (-1, 1)]; p.poly([(x - w, *q[0]), (x + w, *q[0]), (x + w, *q[1]), (x - w, *q[1])], mat, (0, 1, 1))


# ---- the Boeing 747 as VC-25A (70.6 m) and as the longer 747-8 (76.3 m)
def b747(fine=True, eight=False):
    k = 5.6 if eight else 0; L = 76.3 if eight else 70.6; H = 30. if eight else 23.      # the longer one has a longer upper deck
    B = [(0, 0, -1.15, .05, .05, .05, 2), (.5, 0, -1.08, .95, 1.05, .85, 2), (1.8, 0, -.75, 1.85, 2.05, 1.65, 2), (3.6, 0, -.40, 2.5, 3.5, 2.45, 2.05), (5.6, 0, -.1, 2.95, 4.55, 2.95, 2.1), (9, 0, 0, 3.25, 5.05, 3.25, 2.15), (H - 7, 0, 0, 3.25, 4.95, 3.25, 2.12), (H - 2, 0, 0, 3.25, 4.1, 3.25, 2.05), (H + 3, 0, 0, 3.25, 3.32, 3.25, 2), (46 + k, 0, 0, 3.25, 3.25, 3.25, 2), (52 + k, 0, .28, 3.0, 3.0, 2.85, 2), (60 + k, 0, 1.15, 2.05, 2.25, 1.95, 2), (66 + k, 0, 1.95, 1.0, 1.35, 1.05, 2), (69.2 + k, 0, 2.35, .35, .55, .4, 2), (69.9 + k, 0, 2.4, .1, .15, .1, 2)]
    p = Plane(L, fine); p.hull(B, n=36 if fine else 16, steps=48 if fine else 16); p.right(); q = k * .55; tip = 34.2 if eight else 29.8; zw = lambda x: -2.0 + (x - 3) * .115 + (x / 30) ** 2 * .9; le = lambda x: 19.2 + q + (x - 3) * .905; te = lambda x: 37.6 + q + max(0, x - 12) * .50 + min(9, max(0, x - 3)) * .06
    cuts = [(2.6, zw(2.6), le(2.6), te(2.6)), (7.5, zw(7.5), le(7.5), te(7.5)), (12, zw(12), le(12), te(12)), (21, zw(21), le(21), te(21)), (28.6, zw(28.6), le(28.6), te(28.6))] + ([(31.6, zw(31.6) + .15, le(31.6) + .5, te(31.6) + .9), (34.2, zw(34.2) + .4, le(34.2) + 1.8, te(34.2) + .9)] if eight else [(29.8, zw(29.8), le(29.8) + 1.1, te(29.8))])
    p.blade(cuts, [.125, .115, .10, .09, .085] + ([.08, .06] if eight else [.06]), steps=4); p.hull([(17 + q, .9, -2.5, .3, .3, .3, 2), (22 + q, 1.7, -2.6, 1.9, .9, 1.05, 2.5), (33 + q, 1.7, -2.6, 2.1, .9, 1.05, 2.5), (41 + q, .9, -2.4, .5, .4, .5, 2)], n=18 if fine else 10, steps=9 if fine else 4)
    r = 1.62 if eight else 1.38
    for x in (11.7, 21.1): pod(p, x, zw(x) - r - .85, le(x) - (4.4 if x < 15 else 3.9), 5.6, r, (r + .75, le(x) + .3, le(x) + 4.2), mat=6 if eight else SKIN)
    for x in (6.2, 9.6, 15.2, 18.6) if fine else (): p.hull([(te(x) - 4.6, x, zw(x) - .45, .05, .05, .05, 2), (te(x) - 2.6, x, zw(x) - .5, .28, .2, .45, 2.2), (te(x) + 1.1, x, zw(x) - .35, .03, .05, .05, 2)], n=8, steps=6)      # the fairings of the flaps
    p.blade([(.9, 1.55, 58.6 + k, 66.8 + k), (10.9, 2.75, 66.7 + k, 69.4 + k), (11.1, 2.78, 67.4 + k, 69.4 + k)], (.09, .08, .06), steps=4); p.both()
    p.blade([(0, 2.6, 51.4 + k, 66.6 + k), (0, 4.6, 56.2 + k, 67.4 + k), (0, 14.0, 66.6 + k, 71.0 + k), (0, 14.25, 67.1 + k, 71.0 + k)], (.07, .09, .08, .06), steps=5); return p.m


def flag_():
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (247, 130), (236, 236, 236, 255)); d = ImageDraw.Draw(im); [d.rectangle((0, k * 10, 247, k * 10 + 9), fill=(178, 34, 52, 255)) for k in range(0, 13, 2)]; d.rectangle((0, 0, 99, 69), fill=(40, 50, 100, 255)); [d.ellipse((8 + i * 17, 6 + j * 13, 14 + i * 17, 12 + j * 13), fill=(236, 236, 236, 255)) for i in range(6) for j in range(5)]; return im


def paint_747(path, fonts, eight=False, wide=1700):
    from PIL import ImageOps
    k = 5.6 if eight else 0; L = 76.6 if eight else 70.9; W = (232, 234, 234); BL, SKY, GR = (22, 70, 138), (112, 190, 222), (150, 156, 164); a = Paint(L, 34.6 if eight else 30.1, 14.4, 21.2, W, wide, nose=(76.3 if eight else 70.6) / 2); f = lettering(fonts, 400); star = roundel(); X = L + 1
    if eight: R, N, G = (170, 24, 40), (16, 30, 66), (206, 160, 70)
    for v in ("left", "right"):
        if eight:
            a.area(v, [(0, -1.2), (3, -.55), (52, -.55), (X, 1.9), (X, -9), (0, -9)], N); a.area(v, [(.2, -1.0), (3, -.05), (52, .02), (X, 2.6), (X, 1.9), (52, -.55), (3, -.55), (.2, -1.3)], R); a.line(v, [(.4, -.95), (3, .02), (52, .10), (X, 2.75)], .16, G); a.line(v, [(.4, -1.35), (3, -.62), (52, -.62), (X, 1.8)], .12, G)
        else:
            a.area(v, [(0, 6), (9.2, 6), (10.4, 3.4), (12.6, 1.5), (18, 1.25), (54, 1.05), (X, 3.5), (X, -9), (0, -9)], SKY); a.area(v, [(3.5, 6), (7.5, 6), (9.0, 2.9), (12.0, .95), (18, .72), (54, .5), (X, 2.8), (X, 2.0), (54, -.35), (18, -.35), (8, -.2), (4.6, 1.2), (2.3, 1.1), (2.8, 2.4)], BL); a.area(v, [(0, -9), (0, -1.5), (6, -2.3), (52, -2.2), (X, .5), (X, -9)], SKY); a.area(v, [(14, -1.2), (52, -1.2), (66, .6), (66, -9), (14, -9)], (166, 172, 180)); a.line(v, [(9.3, 5), (10.6, 3.3), (12.7, 1.42), (18, 1.17), (54, .97), (X, 3.4)], .10, (200, 164, 84))
        for s in np.arange(8.2 if eight else 11.5, 62 + k, 1.02):                                       # windows
            if 26 < s < 27.5 or 43 < s < 44.6: continue
            h = .28 + max(0, s - 52 - k) * .10; a.area(v, [(s, h), (s + .34, h), (s + .34, h + .48), (s, h + .48)], (30, 34, 42))
        for s in np.arange(8.6, 27 if eight else 17, 1.05): a.area(v, [(s, 3.0), (s + .32, 3.0), (s + .32, 3.42), (s, 3.42)], (30, 34, 42))
        a.area(v, [(3.35, 2.62), (4.2, 3.42), (5.4, 3.62), (5.4, 3.05), (3.9, 2.5)], (18, 20, 26))
        for s in (10.2, 25.6 + k, 37 + k, 50 + k): a.line(v, [(s, -.9), (s, 1.1), (s + 1.1, 1.1), (s + 1.1, -.9), (s, -.9)], .05, (140, 146, 152))
        a.text(v, "UNITED STATES OF AMERICA", 30.5 + k * .8, 1.98, .98, f"{fonts}/Cinzel.ttf" if os.path.exists(f"{fonts}/Cinzel.ttf") else f, (30, 44, 84), wide=24); x, y = a.px(v, 11.8 if not eight else 14.2, -.95)
        for r, c in ((1.0, (206, 170, 80)), (.86, (24, 44, 96)), (.42, (214, 190, 120))): r *= a.k * .95; a.d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        a.area(v, [(51 + k, 2.9), (56 + k, 4.6), (67.5 + k, 14.6), (X, 14.6), (X, 2.4), (64 + k, 2.6)], W)
        if not eight: a.area(v, [(50.5, 2.6), (56.0, 4.6), (67.5, 15), (69.2, 15), (58.6, 4.6), (56, 3.0)], BL); a.area(v, [(51, 2.4), (56.6, 4.6), (68.2, 15), (69.0, 15), (58, 4.2), (55, 2.6)], SKY)
        fl = flag_(); a.stamp(v, ImageOps.mirror(fl) if v == "right" else fl, 64.6 + k, 8.2, 2.5 if eight else 1.9); eight or a.text(v, "28000", 65.2 + k, 5.6, .62, lettering(fonts), (40, 44, 54), wide=2.3); a.stamp(v, star, 58 + k, 1.9, .95)
    for v in ("top", "low"):
        half = a.half; wing = GR if v == "low" else (176, 180, 186); a.mirrored(v, [(17, 3.2), (17, half), (56 + k, half), (50 + k, 3.2)], wing); a.mirrored(v, [(57 + k, 1.0), (57 + k, 12), (X, 12), (X, 1.0)], wing)
        for w in (1, -1): a.line(v, [(38 + k * .5, 3.4 * w), (40, 12 * w), (47.0 + k * .5, 28 * w)], .10, (120, 126, 134)); a.line(v, [(20.5 + k * .5, 4 * w), (43.5 + k * .5, 29 * w)], .5, (206, 208, 210)); a.line(v, [(35 + k * .5, 3.4 * w), (38 + k * .5, 13 * w), (45, 28 * w)], .06, (120, 126, 134))
        for x in (11.7, 21.1): s = 19.2 + k * .55 + (x - 3) * .905 - 4.6; a.mirrored(v, [(s, x - 1.7), (s + 4.6, x - 1.7), (s + 4.6, x + 1.7), (s, x + 1.7)], W if eight else SKY)
    if not eight: a.area("top", [(0, 4), (8.5, 4), (9.8, 2.2), (9.8, -2.2), (8.5, -4), (0, -4)], SKY); a.area("top", [(3.0, 4), (7.6, 4), (8.6, 2.6), (6.8, 2.1), (4, 1.9)], BL); a.area("top", [(3.0, -4), (7.6, -4), (8.6, -2.6), (6.8, -2.1), (4, -1.9)], BL)
    a.area("low", [(0, 3.2), (X, 3.2), (X, -3.2), (0, -3.2)], (16, 30, 66) if eight else SKY); not eight and a.area("low", [(14, 3.2), (54, 3.2), (54, -3.2), (14, -3.2)], (166, 172, 180)); a.area("low", [(17, 3.6), (42 + k, 3.6), (42 + k, -3.6), (17, -3.6)], GR); a.area("top", [(3.3, 1.5), (4.3, 1.9), (4.3, -1.9), (3.3, -1.5)], (18, 20, 26))
    a.stamp("top", star, 40 + k, -21, 2.2, 90); a.stamp("low", star, 40 + k, 21, 2.2, 90)
    a.wear(8, .012, .02, 0, 100); return a.save(path, 80)


# ---- KC-135R Stratotanker, 41.5 m, 39.9 m across, its boom down
def kc135(fine=True):
    B = [(0, 0, -.5, .04, .04, .04, 2), (.4, 0, -.46, .62, .60, .60, 2), (1.6, 0, -.22, 1.25, 1.35, 1.25, 2), (3.4, 0, 0, 1.70, 2.05, 1.85, 2.05), (5, 0, .05, 1.83, 2.12, 2.05, 2.1), (28, 0, .05, 1.83, 2.12, 2.05, 2.1), (33, 0, .38, 1.45, 1.75, 1.65, 2.05), (38, 0, .9, .72, .98, .85, 2), (40.6, 0, 1.15, .22, .35, .3, 2), (41., 0, 1.18, .05, .08, .08, 2)]
    p = Plane(41.5, fine); p.hull(B, n=30 if fine else 14, steps=34 if fine else 12); p.right(); zw = lambda x: -1.35 + (x - 1.5) * .122; le = lambda x: 11.6 + (x - 1.5) * .72; te = lambda x: 21.6 + max(0, x - 6.5) * .47
    p.blade([(1.4, zw(1.4), le(1.4), te(1.4)), (6.5, zw(6.5), le(6.5), te(6.5)), (13, zw(13), le(13), te(13)), (19.4, zw(19.4), le(19.4), te(19.4)), (19.95, zw(19.95), le(19.95) + .9, te(19.95) - .1)], (.13, .115, .10, .09, .06), steps=4)
    for x in (8.2, 14.2): pod(p, x, zw(x) - 1.72, le(x) - 3.0, 4.3, 1.08, (1.6, le(x) + .2, le(x) + 3))
    p.blade([(.7, .95, 32.8, 38.0), (6.1, 1.6, 36.7, 39.0), (6.3, 1.62, 37.2, 39.0)], (.09, .08, .05), steps=3); p.both()
    p.blade([(0, 1.6, 29.6, 38.6), (0, 2.6, 31.6, 39.0), (0, 8.6, 36.9, 41.0), (0, 8.8, 37.3, 40.9)], (.06, .09, .08, .05), steps=4)
    a, b = (0, 33.4, -1.6), (0, 41.8, -6.4); p.bar(a, b, .16, SKIN, 8); p.bar(b, (0, 44.6, -8.0), .07, NOZZLE, 6)
    for e in (-1, 1): p.blade([(e * .1, -5.0, 38.8, 40.0), (e * 1.25, -4.4, 39.3, 40.2)], .06, steps=1)
    return p.m


def paint_kc135(path, fonts, wide=1300):
    G, D, B, Y = (150, 156, 162), (108, 114, 120), (62, 132, 196), (232, 182, 40); a = Paint(45, 20.2, 9.0, 17.4, G, wide, nose=41.5 / 2); f = lettering(fonts); star = roundel()
    for v in ("left", "right"):
        a.area(v, [(0, 3), (42, 3), (42, .75), (0, .3)], B); a.area(v, [(0, .3), (42, .75), (42, .5), (0, .05)], Y); a.text(v, "U.S. AIR FORCE", 13, 1.15, .75, f, (232, 234, 236), wide=9); a.stamp(v, star, 29.5, .9, 1.0); a.area(v, [(33, 6.6), (42, 6.6), (42, 7.8), (33, 7.8)], B); a.line(v, [(33, 6.5), (42, 6.5)], .2, Y); a.area(v, [(0, 1), (1.0, 1), (1.0, -2), (0, -2)], (30, 32, 36)); a.area(v, [(1.8, .95), (3.3, 1.5), (3.3, .85), (2, .55)], (22, 24, 30))
        for s in np.arange(4, 34, 3.1): a.line(v, [(s, -2), (s, 2)], .03, D)
    a.area("top", [(1, 1.75), (36, 1.75), (36, -1.75), (1, -1.75)], B); a.area("low", [(13.5, .32), (32, .32), (32, -.32), (13.5, -.32)], Y); a.area("low", [(0, .8), (1.0, .8), (1.0, -.8), (0, -.8)], (30, 32, 36))
    for v in ("top", "low"):
        for w in (1, -1): a.line(v, [(20.0, 2 * w), (20.6, 6.5 * w), (26.0, 19 * w)], .07, D); a.line(v, [(12.6, 2.4 * w), (24.6, 19.4 * w)], .35, (178, 182, 186))
        a.stamp(v, star, 21.8, -15 if v == "top" else 15, 1.5, 65 if v == "top" else 65); a.text(v, "USAF", 21.8, 15 if v == "top" else -15, 1.5, f, (52, 56, 62), 115, wide=3.8)
        a.mirrored(v, [(13, 7.1), (16.6, 7.1), (16.6, 9.3), (13, 9.3)], (92, 98, 106)); a.mirrored(v, [(17.4, 13.1), (21, 13.1), (21, 15.3), (17.4, 15.3)], (92, 98, 106))
    a.wear(9, .03, .08, .012, 400); return a.save(path)


# ---- B-52H, 48.5 m, 56.4 m across
def b52(fine=True):
    B = [(0, 0, -.35, .05, .05, .05, 2), (.5, 0, -.35, .62, .62, .62, 2.1), (2, 0, -.2, 1.12, 1.25, 1.3, 2.5), (4, 0, 0, 1.45, 1.95, 1.85, 3), (6.5, 0, 0, 1.5, 1.95, 1.95, 3.2), (32, 0, 0, 1.5, 1.95, 1.95, 3.2), (39, 0, .3, 1.2, 1.55, 1.5, 3), (46, 0, .6, .78, 1.0, .95, 2.8), (48.4, 0, .7, .62, .8, .7, 2.6)]
    p = Plane(48.5, fine); p.hull(B, n=30 if fine else 14, steps=26 if fine else 11, cap=True); p.right(); zw = lambda x: 1.45 + (x - 1) * .03 + (x / 28) ** 2 * 1.5; le = lambda x: 11.2 + (x - 1) * .745; te = lambda x: 21.6 + (x - 1) * .50
    p.blade([(1., zw(1), le(1), te(1)), (10, zw(10), le(10), te(10)), (19, zw(19), le(19), te(19)), (27.6, zw(27.6), le(27.6), te(27.6)), (28.2, zw(28.2), le(28.2) + 1, te(28.2))], (.14, .12, .10, .08, .05), steps=4)
    for x in (10.2, 18.2):
        for e in (-.72, .72): pod(p, x + e, zw(x) - 2.05, le(x) - 5.2, 5.2, .70)
        q = [(le(x) - 4.2, -1.5), (le(x) + .4, -.1), (le(x) + 4, -.1), (le(x) - .2, -1.9)]; [p.poly([(x + e * .14, s, zw(x) + h) for s, h in q], SKIN, (e, 0, 0)) for e in (-1, 1)]
    p.hull([(le(24.4) - 3.2, 24.4, zw(24.4) - .85, .02, .02, .02, 2), (le(24.4) - 1.4, 24.4, zw(24.4) - .85, .42, .42, .42, 2), (le(24.4) + 3, 24.4, zw(24.4) - .85, .45, .45, .45, 2), (le(24.4) + 5.6, 24.4, zw(24.4) - .85, .02, .02, .02, 2)], n=12 if fine else 8, steps=9 if fine else 4)
    p.blade([(.6, 1.1, 40.2, 46.8), (8.4, 1.15, 45.2, 48.2), (8.6, 1.15, 45.7, 48.2)], (.09, .08, .05), steps=3); p.both(); p.blade([(0, 1.3, 37.6, 46.8), (0, 2.4, 40.4, 47.0), (0, 8.7, 45.3, 48.9), (0, 8.9, 45.7, 48.9)], (.06, .08, .07, .05), steps=4); return p.m


def paint_dark(name, long, half, up, tall, nose, base, fonts, marks):
    def write(path, _=None, wide=700 if half > 1.2 * long else 1024):
        a = Paint(long, half, up, tall, base, wide, nose=nose); f = lettering(fonts or _); c = tuple(v + 34 for v in base); d = tuple(int(v * .72) for v in base); marks(a, lettering(_ or fonts), c, d); a.wear(10, .06, .12, .03, 600); return a.save(path)
    return write


def marks_b52(a, f, c, d):
    for v in ("left", "right"): a.area(v, [(0, .4), (1.2, .4), (1.2, -1), (0, -1)], d); a.text(v, "MT", 46.0, 5.4, 1.1, f, c); a.text(v, "U.S. AIR FORCE", 9, -.1, .5, f, c, wide=5); a.area(v, [(2.0, .8), (3.9, 1.7), (3.9, 1.1), (2.2, .5)], (20, 22, 26)); [a.line(v, [(s, -2), (s, 2)], .04, d) for s in np.arange(5, 44, 3.3)]
    for v in ("top", "low"): [a.line(v, [(20.8, 1.5 * w), (33.6, 27 * w)], .07, d) for w in (1, -1)]; [a.line(v, [(12.3, 2 * w), (31.5, 27.6 * w)], .3, c) for w in (1, -1)]


# ---- B-1B Lancer, 44.5 m, its wings half swept
def b1(fine=True):
    B = [(0, 0, -.3, .04, .04, .04, 2), (.6, 0, -.28, .42, .42, .40, 2), (3, 0, -.05, 1.05, 1.0, .98, 2.1), (6.5, 0, .1, 1.35, 1.55, 1.3, 2.2), (9.5, 0, .15, 1.45, 1.55, 1.45, 2.2), (16, 0, .1, 1.5, 1.45, 1.5, 2.3), (28, 0, .1, 1.5, 1.4, 1.35, 2.3), (36, 0, .35, 1.1, 1.05, .95, 2.2), (42, 0, .6, .45, .5, .4, 2), (44.4, 0, .7, .04, .04, .04, 2)]
    p = Plane(44.5, fine); p.hull(B, n=28 if fine else 14, steps=32 if fine else 12); p.right(); S = np.linspace(8, 34, 22 if fine else 8); E = np.interp(S, [8, 12, 16, 19, 30, 34], [1.3, 2.3, 3.8, 4.9, 5.0, 4.3])
    for up in (1, -1): p.grid([[(.8 + (e - .8) * u, s, .12 + up * h * min(1, (s - 7) / 5)) for u, h in ((0, 1.0 if up > 0 else .8), (.35, .72 if up > 0 else .6), (.7, .36), (.93, .1), (1, 0))] for s, e in zip(S, E)], SKIN, (0, 0, up))
    p.poly([(.8, 34, 1.1), (4.3, 34, .12), (.8, 34, -.6)], SKIN, (0, -1, 0)); p.blade([(4.0, .15, 18.6, 27.2), (18.6, .35, 30.2, 33.2), (19.0, .35, 30.9, 33.2)], (.10, .09, .05), steps=6); p.blade([(.6, 3.3, 35.6, 41.8), (6.7, 3.3, 40.4, 43.0)], (.08, .07), steps=3)
    F = p.hull([(21, 2.9, -1.35, 1.40, .72, .72, 7), (24, 2.9, -1.3, 1.42, .8, .8, 6), (30, 2.9, -1.15, 1.4, .85, .8, 5), (34.0, 2.9, -1.0, 1.35, .75, .72, 4)], n=28 if fine else 12, steps=10 if fine else 4, rake=lambda x, z: .5 * abs(x - 2.9)); p.poly([(2.9 + (x - 2.9) * .93, s + .05, -1.35 + (z + 1.35) * .9) for x, s, z in F[0][:-1]], INTAKE, (0, 1, 0))
    for x in (2.2, 3.6): p.nozzle(x, -1.0, 33.8, 35.6, .70, .56, 10)
    p.poly([(1.0, 2.4, -.2), (1.9, 3.3, -.55), (1.9, 3.7, -.55), (1.0, 3.5, -.2)], SKIN, (0, 0, 1)); p.poly([(1.0, 2.4, -.21), (1.9, 3.3, -.56), (1.9, 3.7, -.56), (1.0, 3.5, -.21)], SKIN, (0, 0, -1)); p.both()
    p.blade([(0, 1.0, 31.5, 41.0), (0, 2.6, 34.8, 41.8), (0, 7.9, 39.6, 43.4), (0, 8.1, 40.0, 43.3)], (.07, .09, .08, .05), steps=4); return p.m


def marks_b1(a, f, c, d):
    for v in ("left", "right"): a.text(v, "EL", 40.7, 5.2, .9, f, c); a.area(v, [(5.2, 1.0), (6.6, 1.55), (8, 1.5), (7.6, 1.05)], (18, 20, 24)); [a.line(v, [(s, -2), (s, 2)], .04, d) for s in np.arange(4, 34, 3.)]
    for v in ("top", "low"): [a.line(v, [(26.6, 5 * w), (32.6, 18 * w)], .07, d) for w in (1, -1)]; [a.line(v, [(19.6, 5 * w), (30.6, 18.6 * w)], .25, c) for w in (1, -1)]; [a.line(v, [(s, -1.5), (s, 1.5)], .04, d) for s in np.arange(4, 40, 3.)]


# ---- B-2 Spirit, 21 m, 52.4 m across: one wing, its back edge a double W
def b2(fine=True):
    K, T = .70, 26.2; le = lambda x: K * x; X = [0, 5.0, 8.6, 14.2, 22.9, T]; back = [18.6, 15.1, 17.62, 13.7, 19.8, le(T) + .05]; te = lambda x: float(np.interp(x, X, back)); p = Plane(21., fine); p.right(); U = np.linspace(0, 1, 20 if fine else 8) ** 1.4
    xs = np.unique(np.concatenate([np.linspace(a, b, max(2, round((b - a) * (1.6 if fine else .45)))) for a, b in zip(X, X[1:])])); G = lambda v, m, w: math.exp(-((v - m) / w) ** 2)
    def h(x, u, up):
        s = le(x) + (te(x) - le(x)) * u; edge = (1 - (1 - min(1, u * 3.2)) ** 2) * (1 - u ** 2.2); c = te(x) - le(x); base = min(.055 * c, .75) * edge
        return base + (2.0 * G(x, 0, 2.6) * G(s, 6.4, 5.2) + 1.0 * G(x, 5.0, 1.7) * G(s, 9.4, 4.2)) * min(1, u * 5) * (1 - u ** 2) if up else -(base * .8 + .95 * G(x, 0, 4.6) * G(s, 8.4, 5.4) * min(1, u * 5) * (1 - u ** 2))
    for up in (1, 0): p.grid([[(x, le(x) + (te(x) - le(x)) * u, h(x, u, up)) for u in U] for x in xs], SKIN, (0, 0, 1 if up else -1))
    p.poly([(4.0, 7.6, 1.18), (6.2, 7.6, 1.12), (6.2, 7.45, .62), (4.0, 7.45, .68)], INTAKE, (0, 1, 0)); p.both(); return p.m


def marks_b2(a, f, c, d):
    a.area("top", [(3.0, 1.0), (3.9, 1.25), (4.3, 1.1), (4.3, .1), (3.4, .1)], (16, 18, 22)); a.area("top", [(3.0, -1.0), (3.9, -1.25), (4.3, -1.1), (4.3, -.1), (3.4, -.1)], (16, 18, 22))
    for v in ("top", "low"):
        for w in (1, -1): a.line(v, [(1.2, 0), (18.9, 25.2 * w)], .10, c); a.line(v, [(17.0, 0), (13.6, 5.0 * w), (16.0, 8.6 * w), (12.2, 14.2 * w), (18.2, 22.6 * w)], .08, d)


NAMES = dict(af1=(b747, paint_747), af1new=(lambda fine=True: b747(fine, True), lambda p, f: paint_747(p, f, True)), kc135=(kc135, paint_kc135),
             b52=(b52, lambda p, f: paint_dark("b52", 49, 28.5, 9.1, 12.2, 24.25, (72, 74, 74), f, marks_b52)(p, f)), b1=(b1, lambda p, f: paint_dark("b1", 44.5, 19.2, 8.3, 10.8, 22.25, (64, 67, 70), f, marks_b1)(p, f)), b2=(b2, lambda p, f: paint_dark("b2", 21., 26.4, 2.4, 3.6, 10.5, (62, 64, 70), f, marks_b2)(p, f)))
if __name__ == "__main__": [print(n, q(os.path.join(sys.argv[1], n + ".webp"), sys.argv[2])) for n, (_, q) in NAMES.items()]
