"""An AC-130J gunship, 29.8 m long, 40.4 m across, in the dark gray it wears. Nose to the north, its middle at 0."""
import math
import numpy as np
from aircraft import Plane, Paint, SKIN, INTAKE
from heavies import lettering
from meshes import DARK, DARK_METAL, GLASS, BLACK

L, HALF = 29.8, 20.2; ENGINES = (4.95, 10.15); ZW = lambda x: 1.95 + max(0, x - 2) * .036; LE = lambda x: 9.55 + max(0, x - 5) * .075; TE = lambda x: 14.45 - max(0, x - 5) * .098


def hercules(fine=True):
    p = Plane(L, fine); n, st = (34, 40) if fine else (14, 14)
    p.hull([(0, 0, -.62, .05, .05, .05, 2), (.35, 0, -.60, .52, .46, .50, 2), (1.1, 0, -.50, 1.0, .86, .92, 2.1), (2.0, 0, -.30, 1.42, 1.18, 1.36, 2.2), (2.7, 0, -.10, 1.72, 1.62, 1.66, 2.3), (3.4, 0, .02, 1.92, 2.02, 1.84, 2.35), (4.6, 0, .10, 2.12, 2.18, 2.02, 2.4), (6, 0, .1, 2.16, 2.20, 2.06, 2.5), (18.4, 0, .1, 2.16, 2.20, 2.06, 2.5), (20.5, 0, .28, 2.10, 2.05, 1.78, 2.5), (23.5, 0, .85, 1.75, 1.55, 1.30, 2.5), (26.5, 0, 1.42, 1.15, .98, .80, 2.4), (29.3, 0, 1.82, .42, .42, .28, 2.2), (29.8, 0, 1.88, .05, .05, .05, 2)], n=n, steps=st)
    p.right()
    p.blade([(x, ZW(x), LE(x), TE(x)) for x in ((.3, 2.0, 5, 10.2, 15, 19.6) if fine else (.3, 5, 19.6))] + [(20.15, ZW(20.1), LE(20.1) + .7, TE(20.1) - .25)], [.17, .17, .165, .15, .13, .11, .06] if fine else [.17, .165, .11, .06], steps=2)
    for x in ENGINES:
        h, f = ZW(x) - .30, LE(x) - 2.95                                               # the slim engine with its chin intake, its spinner and six curved blades
        p.hull([(f, x, h, .30, .30, .30, 2), (f + .25, x, h, .44, .42, .48, 2.1), (f + 1.0, x, h - .04, .54, .50, .72, 2.4), (f + 2.6, x, h - .02, .58, .54, .74, 2.5), (f + 4.6, x, h + .1, .50, .42, .50, 2.3), (f + 6.2, x, h + .22, .22, .14, .20, 2)], n=18 if fine else 8, steps=14 if fine else 5)
        p.poly([(x - .26, f + .16, h - .50), (x + .26, f + .16, h - .50), (x + .20, f + .10, h - .72), (x - .20, f + .10, h - .72)], INTAKE, (0, 1, 0))
        p.hull([(f - .62, x, h, .02, .02, .02, 2), (f - .35, x, h, .17, .17, .17, 2), (f + .02, x, h, .29, .29, .29, 2)], DARK_METAL, n=12 if fine else 6, steps=5 if fine else 2)
        for k in range(6):
            a = math.tau * (k + .27) / 6; c, s = math.cos(a), math.sin(a); R = lambda r, w: (x + r * c - w * s, h + r * s + w * c); q = [(.22, -.10), (.9, -.19), (1.6, -.20), (2.05, -.06), (2.05, .10), (1.5, .20), (.8, .15), (.22, .08)]
            pts = [(R(r, w)[0], f - .20 + w * .5, R(r, w)[1]) for r, w in q]; p.poly(pts, DARK, (0, 1, 0)); p.poly(pts, DARK, (0, -1, 0))
    p.hull([(8.6, 7.55, ZW(7.5) - 1.05, .03, .03, .03, 2), (9.7, 7.55, ZW(7.5) - 1.08, .44, .44, .44, 2), (13.6, 7.55, ZW(7.5) - 1.08, .44, .44, .44, 2), (16.0, 7.55, ZW(7.5) - 1.0, .03, .03, .03, 2)], n=14 if fine else 7, steps=10 if fine else 4)      # tanks under the wing
    p.poly([(7.55, 10.6, ZW(7.5) - .1), (7.55, 13.2, ZW(7.5) - .1), (7.55, 12.9, ZW(7.5) - .75), (7.55, 10.9, ZW(7.5) - .75)], SKIN, (1, 0, 0)); p.poly([(7.55, 10.6, ZW(7.5) - .1), (7.55, 13.2, ZW(7.5) - .1), (7.55, 12.9, ZW(7.5) - .75), (7.55, 10.9, ZW(7.5) - .75)], SKIN, (-1, 0, 0))
    p.hull([(9.0, 2.0, -1.35, .05, .1, .1, 2), (10.2, 2.12, -1.35, .52, .78, .70, 2.6), (15.6, 2.12, -1.35, .52, .78, .70, 2.6), (17.6, 1.95, -1.2, .05, .1, .1, 2)], n=16 if fine else 8, steps=12 if fine else 5)      # where the wheels go
    p.blade([(.3, 2.12, 24.7, 29.2), (7.9, 2.14, 26.3, 28.5), (8.1, 2.14, 26.7, 28.3)], (.11, .10, .06), steps=3); p.both()
    p.blade([(0, 1.9, 19.6, 28.4), (0, 2.7, 22.2, 28.9), (0, 3.6, 24.0, 29.2), (0, 9.05, 26.55, 30.2), (0, 9.3, 26.95, 30.2)], (.05, .08, .13, .11, .06), steps=3)
    if fine:                                                                                # the guns and the ball of cameras on its left side and under the nose
        m = p.m; from landmarks import tube
        for s, z, l, w in ((6.4, -.55, 1.0, .12), (19.7, -.35, 1.7, .20)): tube(m, p.at(-2.0, s, z), p.at(-2.0 - l, s, z - l * .28), w, w * .8, DARK_METAL)
        p.hull([(1.5, 0, -1.62, .03, .03, .03, 2), (1.75, 0, -1.62, .30, .28, .34, 2), (2.05, 0, -1.62, .30, .28, .34, 2), (2.3, 0, -1.6, .03, .03, .03, 2)], DARK_METAL, n=12, steps=7)
    return p.m


def paint(path, fonts):
    a = Paint(L, 20.6, 9.5, 12.4, (74, 79, 85), 1024, nose=L / 2); f = lettering(fonts); light, dark, line, pane = (128, 134, 141), (50, 54, 59), (55, 59, 64), (14, 18, 24)
    for v in ("left", "right"):
        a.area(v, [(0, -.1), (1.05, .15), (1.05, -1.25), (0, -1.0)], dark)                                              # the radome
        for q in ([(2.02, .72), (2.55, 1.18), (2.55, .62), (2.12, .40)], [(2.66, 1.24), (3.12, 1.50), (3.12, .66), (2.66, .63)], [(3.24, 1.52), (3.72, 1.62), (3.72, .74), (3.24, .68)], [(2.20, .26), (2.60, .48), (2.60, .02), (2.32, -.05)], [(2.72, .48), (3.14, .52), (3.14, -.02), (2.72, .0)]): a.area(v, q, pane)
        for s in (4.35, 7.6, 9.1, 12.6, 16.2, 18.3, 21.2, 24.6): a.line(v, [(s, -2.2), (s, 2.6)], .035, line)
        for h in (-.75, 1.25): a.line(v, [(4.3, h), (22 if h > 0 else 18.3, h)], .03, line)
        for s0, s1, z0, z1 in ((4.75, 5.55, -1.75, .25), (19.0, 20.1, -.95, .95)): a.line(v, [(s0, z0), (s0, z1), (s1, z1), (s1, z0), (s0, z0)], .06, dark); a.area(v, [(s0 + .25, z1 - .3), (s1 - .25, z1 - .3), (s1 - .25, z1 - .72), (s0 + .25, z1 - .72)], pane)
        for s in (6.7, 8.2, 17.4): a.area(v, [(s - .19, .72), (s + .19, .72), (s + .19, .30), (s - .19, .30)], pane)
        a.text(v, "U.S. AIR FORCE", 13.4, .02, .42, f, light, wide=5.6); star(a, v, 22.3, 1.05, .62, light)
        a.text(v, "75710", 28.0, 5.2, .52, f, light, wide=1.9); a.line(v, [(28.35, 2.9), (29.0, 8.9)], .05, line); a.area(v, [(26.8, 8.6), (30.2, 8.6), (30.2, 8.0), (26.7, 8.0)], dark)      # what the tail wears, and its rudder
        a.line(v, [(9.6, 2.0), (14.4, 2.0)], .05, line)
    for v in ("top", "low"):
        for w in (1, -1):
            a.line(v, [(TE(3) - 1.15, 2.4 * w), (TE(12.6) - 1.0, 12.6 * w)], .06, line); a.line(v, [(TE(12.9) - 1.0, 12.9 * w), (TE(19.4) - .75, 19.4 * w)], .06, line); a.line(v, [(LE(3) + .75, 2.4 * w), (LE(19.6) + .5, 19.6 * w)], .05, line)
            for x in (7.4, 12.75, 16.4): a.line(v, [(LE(x) + .1, x * w), (TE(x) - .05, x * w)], .05, line)
            a.line(v, [(27.6, .6 * w), (27.75, 7.9 * w)], .05, line)
        star(a, v, 11.9, -15.4 if v == "top" else 15.4, .9, light)
    a.area("top", [(2.2, .55), (2.75, .62), (2.75, -.62), (2.2, -.55)], pane)
    a.wear(12, .05, .13, .03, 700); return a.save(path)


def star(a, v, s, z, r, color):
    """The star between two bars, in one light gray."""
    a.area(v, [(s - 1.9 * r, z + .28 * r), (s + 1.9 * r, z + .28 * r), (s + 1.9 * r, z - .28 * r), (s - 1.9 * r, z - .28 * r)], color); a.area(v, [(s + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, math.tau, 25)[:-1]], (60, 64, 70))
    a.area(v, [(s + q * math.cos(t), z + q * math.sin(t)) for k in range(10) for q, t in ((r * (.95 if k % 2 == 0 else .38), math.pi / 2 + math.pi * k / 5),)], color)


NAMES = dict(hercules=(hercules, paint))
