"""Two visitors of the Seafair show over Lake Washington, from published sizes and the photos in the story: the PBY-5A Catalina flying boat 14-P-1 and an AH-64E Apache with its radar.
python3 lake_show.py <folder> <fonts> writes their skins there."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aircraft import CANOPY, INTAKE, NOZZLE, SKIN, Paint, Plane, curve
from warbirds import DARKEN, lettering, roundel
TIRE, RIM = 33, 24

# ---- PBY-5A Catalina, 19.46 m long, 31.7 m across. Rows: place from the nose, half width, keel, chine, height of the deck, how square the top is
HULL = [(.0, .05, -1.08, -1.05, -1.0, 2), (.12, .32, -1.30, -1.10, -.80, 2), (.45, .66, -1.62, -1.14, -.60, 2.1), (1.0, .98, -1.92, -1.18, -.40, 2.2), (2.0, 1.28, -2.15, -1.24, -.14, 2.4), (3.3, 1.47, -2.24, -1.30, .30, 2.6), (5.0, 1.55, -2.25, -1.32, .42, 2.8), (8.0, 1.52, -2.24, -1.30, .43, 2.8)]
AFT = [(8.0, 1.52, -2.03, -1.30, .43, 2.8), (9.5, 1.42, -1.86, -1.24, .43, 2.6), (11.0, 1.22, -1.66, -1.14, .42, 2.4), (12.0, 1.02, -1.52, -1.06, .42, 2.3), (12.6, .86, -1.42, -.98, .42, 2.2)]
BOOM = [(11.4, 0, -.10, .98, .52, .84, 2.2), (12.6, 0, -.02, .84, .46, .86, 2.1), (14.0, 0, .12, .62, .50, .70, 2), (15.5, 0, .32, .42, .62, .56, 2), (17.0, 0, .52, .28, .60, .42, 2), (18.6, 0, .72, .16, .40, .24, 2), (19.4, 0, .80, .06, .30, .20, 2)]


def pby(fine=True):
    p = Plane(19.46, fine); n = 22 if fine else 12
    for R, k in ((HULL, 26 if fine else 9), (AFT, 12 if fine else 5)):
        R = np.array(R); S = np.linspace(R[0, 0], R[-1, 0], k); C = curve(R[:, 0], R[:, 1:], S); up, low = [], []
        for s, (w, keel, chine, top, e) in zip(S, C):
            up.append([(-w * math.copysign(abs(math.cos(t)) ** (2 / e), math.cos(t)), s, chine + (top - chine) * math.sin(t) ** (2 / e)) for t in np.linspace(0, math.pi, n + 1)])
            low.append([(w * u, s, chine + (keel - chine) * (1 - abs(u) ** 1.25)) for u in np.linspace(-1, 1, 11 if fine else 7)])      # the planing bottom, a V with hollow sides
        p.grid(up, SKIN, ("from", 0, -.6)); p.grid(low, SKIN, (0, 0, -1)); p.poly(low[-1] + up[-1][::-1][1:-1], SKIN, (0, -1, 0))
    p.hull(BOOM, n=24 if fine else 12, steps=20 if fine else 7)
    p.hull([(1.75, 0, -.22, .10, .05, .05, 2.4), (2.2, 0, -.12, .74, .22, .2, 2.8), (2.55, 0, -.05, .88, .40, .2, 3.2), (3.2, 0, .0, .92, .47, .2, 3.4), (3.65, 0, .1, .90, .37, .2, 3.2)], CANOPY, 24 if fine else 12, 10 if fine else 5)
    if fine:
        for x in (-.55, -.18, .18, .55): p.bar((x * .9, 1.95, -.10), (x, 2.55, .345), .022, SKIN, 5); p.bar((x, 2.55, .345), (x, 3.55, .44), .022, SKIN, 5)
        for s, w in ((2.55, .87), (3.05, .92)): p.bar((-w, s, .02), (-w * .8, s, .36), .02, SKIN, 5); p.bar((w, s, .02), (w * .8, s, .36), .02, SKIN, 5); p.bar((-w * .8, s, .37), (w * .8, s, .37), .02, SKIN, 5)
    p.hull([(5.5, 0, .9, .08, .7, .7, 2), (6.0, 0, .9, .42, .75, .75, 2.2), (7.6, 0, .9, .50, .75, .75, 2.2), (9.2, 0, .9, .30, .75, .75, 2.1), (10.2, 0, .85, .04, .7, .7, 2)], n=18 if fine else 10, steps=12 if fine else 6)      # the pylon under the wing
    p.blade([(0, 1.86, 5.45, 10.05), (.01, 1.86, 5.45, 10.05), (6.9, 1.98, 5.45, 10.05), (14.9, 2.10, 6.35, 9.55)], (.155, .155, .15, .12), steps=6); a = len(p.m.v); p.mark = (0, 0)
    q = Plane(19.46, fine); q.blade([(0, 1.86, 5.45, 10.05), (6.9, 1.98, 5.45, 10.05), (14.9, 2.10, 6.35, 9.55)], (.155, .15, .12), steps=6); v = [(-x, y, z, -nx, ny, nz, k) for x, y, z, nx, ny, nz, k in q.m.v]; p.m.v += v; p.m.i += (np.array(q.m.i, int).reshape(-1, 3)[:, ::-1] + a).ravel().tolist()
    p.right()
    p.hull([(6.15, 15.28, 2.10, .06, .06, .06, 2), (6.4, 15.28, 2.10, .30, .17, .17, 2), (7.2, 15.28, 2.10, .46, .24, .26, 2.1), (8.4, 15.28, 2.10, .46, .22, .24, 2.1), (9.3, 15.28, 2.11, .34, .12, .13, 2), (9.85, 15.24, 2.11, .05, .04, .04, 2)], n=16 if fine else 10, steps=14 if fine else 6)      # the float, folded up as the tip of the wing
    N_ = [(3.72, 2.35, 1.78, .56, .56, .56, 2), (3.86, 2.35, 1.78, .68, .68, .68, 2), (4.4, 2.35, 1.78, .72, .72, .72, 2), (5.0, 2.35, 1.78, .73, .73, .73, 2), (5.04, 2.35, 1.78, .64, .64, .64, 2), (6.2, 2.35, 1.80, .56, .54, .62, 2.2), (7.8, 2.35, 1.72, .38, .34, .44, 2.1), (9.2, 2.35, 1.72, .05, .05, .10, 2)]
    F = p.hull(N_, n=26 if fine else 14, steps=22 if fine else 8); p.grid([F[0], [(2.35 + (x - 2.35) * .84, s + .10, 1.78 + (z - 1.78) * .84) for x, s, z in F[0]], [(2.35 + (x - 2.35) * .78, s + .4, 1.78 + (z - 1.78) * .78) for x, s, z in F[0]]], DARKEN, (0, 1, 0), True); p.disc(2.35, 1.78, 4.08, .55, DARKEN, 16, False)
    for t in np.linspace(0, math.tau, 8)[:-1] if fine else (): p.bar((2.35 + .15 * math.cos(t), 4.0, 1.78 + .15 * math.sin(t)), (2.35 + .5 * math.cos(t), 4.0, 1.78 + .5 * math.sin(t)), .075, NOZZLE, 7)
    p.hull([(3.18, 2.35, 1.78, .03, .03, .03, 2), (3.28, 2.35, 1.78, .12, .12, .12, 2), (3.55, 2.35, 1.78, .14, .14, .14, 2), (4.02, 2.35, 1.78, .26, .26, .26, 2)], NOZZLE, 12 if fine else 8, 6 if fine else 3); p.bar((2.35, 5.1, 2.42), (2.35, 6.0, 2.50), .10, NOZZLE, 8)
    for s0, s1 in ((6.25, 6.55), (8.15, 8.55)): p.blade([(1.48, -.55, s0, s0 + .30), (4.85, 1.72, s1, s1 + .30)], .38, steps=1, end=False)      # the struts
    p.hull([(9.95, .92, .28, .10, .05, .08, 2), (10.2, .95, .28, .42, .40, .38, 2), (10.8, .98, .26, .58, .56, .55, 2.1), (11.5, .92, .22, .50, .50, .50, 2.1), (12.15, .78, .16, .10, .14, .14, 2)], CANOPY, 20 if fine else 10, 12 if fine else 5)      # the blister he sees from the side
    if fine:
        for s, w in ((10.45, .515), (11.15, .57)): c = [(.95 + w * math.cos(t), s, .26 + w * .985 * math.sin(t)) for t in np.linspace(-1.3, 2.2, 13)]; [p.bar(a_, b_, .022, SKIN, 5) for a_, b_ in zip(c, c[1:])]
        c = [(.965 + w, s, .27) for s, w in ((10.0, .10), (10.2, .43), (10.8, .60), (11.5, .47), (12.1, .02))]; [p.bar(a_, b_, .02, SKIN, 5) for a_, b_ in zip(c, c[1:])]
        for s in (4.9, 8.75, 9.55): p.poly([(1.545, s, .02), (1.545, s + .36, .02), (1.53, s + .36, -.26), (1.53, s, -.26)], CANOPY, (1, 0, 0))
    p.wheel(1.50, 7.32, -.72, .60, .34, TIRE, RIM)
    if fine: [p.bar((1.67, 7.32, -.72), (1.67, 7.32 + .34 * math.cos(t), -.72 + .34 * math.sin(t)), .035, RIM, 5) for t in np.linspace(0, math.tau, 9)[:-1]]
    p.blade([(.10, 2.15, 16.25, 19.2), (3.7, 2.15, 16.95, 19.15), (4.65, 2.15, 17.7, 18.85)], (.11, .10, .08), steps=5)
    p.both(); p.blade([(0, .70, 14.6, 19.42), (0, 1.35, 16.0, 19.44), (0, 2.1, 16.5, 19.42), (0, 3.2, 16.95, 19.25), (0, 3.62, 17.4, 18.95), (0, 3.72, 17.8, 18.6)], (.07, .10, .10, .09, .07, .05), steps=4)
    if fine: p.bar((.0, 12.9, .42), (.0, 12.9, .85), .02, DARKEN); p.bar((0, 5.8, 2.2), (0, 5.8, 2.75), .03, SKIN); p.bar((0, 5.8, 2.7), (0, 17.6, 3.70), .008, DARKEN, 4)
    return p.m


def paint_pby(path, fonts, wide=1300):
    G, K, D = (186, 194, 206), (22, 24, 30), (118, 126, 138); a = Paint(19.46, 15.9, 3.8, 6.1, G, wide); f = lettering(fonts, 500); star = roundel(bars=False); from PIL import ImageDraw; d = ImageDraw.Draw(star); d.ellipse((178, 74, 242, 138), fill=(196, 40, 40, 255))
    for v in ("top", "low"):
        a.mirrored(v, [(5.4, 3.2), (5.85, 3.2), (5.85, 7), (6.62, 14.9), (6.3, 14.9), (5.4, 6.9)], K)                      # the black rubber along the front of the wing
        a.mirrored(v, [(16.1, .2), (16.5, .2), (17.15, 3.7), (17.9, 4.65), (17.6, 4.65), (16.8, 3.7)], K)
        for w in (1, -1):
            for x in np.arange(3.4, 14.8, .38): a.line(v, [(8.35, x * w), (10.05 - max(0, x - 6.9) * .0625, x * w)], .02, (160, 168, 180))      # cloth over ribs behind the spar
            a.line(v, [(8.3, .5 * w), (8.3, 6.9 * w), (8.15, 14.8 * w)], .03, (138, 146, 158)); a.line(v, [(8.3, 8 * w), (10, 8 * w)], .03, (110, 116, 128)); [a.line(v, [(5.9, x * w), (8.3, x * w)], .014, (166, 173, 184)) for x in np.arange(1, 14.6, 1.05)]
            a.line(v, [(18.1, .3 * w), (18.15, 4.4 * w)], .03, (120, 126, 138)); [a.line(v, [(18.1, x * w), (19.1, x * w)], .015, (164, 170, 182)) for x in np.arange(.4, 4.4, .3)]
        a.stamp(v, star, 7.75, 11.4, 2.0, 90); a.stamp(v, star, 7.75, -11.4, 2.0, 90)
    a.area("low", [(0, 1.6), (12.6, 1.6), (12.6, -1.6), (0, -1.6)], D); a.area("low", [(5.45, 1.62), (10, 1.62), (10, 2.8), (5.45, 2.8)], (170, 178, 190)); a.area("top", [(0, .75), (1.9, .6), (1.9, -.6), (0, -.75)], (54, 58, 66))
    for v in ("left", "right"):
        a.area(v, [(0, -1.04), (1, -1.20), (3.3, -1.31), (8, -1.31), (11, -1.15), (12.7, -.99), (12.7, -2.4), (0, -2.4)], D); a.line(v, [(0, -1.04), (1, -1.20), (3.3, -1.31), (8, -1.31), (11, -1.15), (12.7, -.99)], .035, (90, 96, 108)); a.area(v, [(0, -.6), (.13, -.6), (.13, -1.4), (0, -1.4)], (30, 34, 42)); a.area(v, [(.1, -.85), (1.9, -.22), (1.9, .1), (.1, -.4)], (62, 66, 74))
        a.stamp(v, star, 2.25, -.56, .62); a.text(v, "14-P-1", 5.42, -.86, .30, f, K, wide=.95); a.text(v, "N9767", 17.0, .86, .28, f, K, wide=.95); a.text(v, "PRINCESS OF THE STARS", .98, -.72, .055, f, K, wide=.95, turn=(18 if v == "left" else -18)); q = [(4.08, -.22), (4.78, -.22), (4.78, -.92), (4.08, -.92)]; a.line(v, q + q[:1], .018, (190, 60, 50))
        for s in np.arange(1.2, 16.5, .9): a.line(v, [(s, -1.2), (s, .5)], .012, (164, 172, 184))
        a.line(v, [(18.2, .75), (18.15, 3.55)], .03, (118, 124, 136)); [a.line(v, [(18.2, h), (19.4, h)], .014, (162, 170, 182)) for h in np.arange(1, 3.5, .28)]; a.line(v, [(9.6, -.05), (15.6, .30)], .014, (160, 168, 180)); a.line(v, [(.9, -.95), (12.4, -.62)], .012, (164, 172, 184))
        a.line(v, [(4.45, 1.0), (4.45, 2.5)], .03, (120, 126, 136)); a.line(v, [(5.02, 1.0), (5.02, 2.5)], .05, (96, 100, 108)); [a.line(v, [(3.7, h), (5, h)], .012, (160, 166, 176)) for h in (1.3, 1.78, 2.2)]
    a.wear(9, .03, .13, .012, 600); return a.save(path)


# ---- AH-64E Apache, 15.06 m of body, a rotor of 14.63 m
MAST = 4.95
BODY = [(.75, 0, -.12, .20, .22, .26, 3), (1.05, 0, -.10, .42, .36, .50, 3.4), (1.7, 0, -.08, .52, .42, .72, 4), (3.0, 0, -.04, .60, .48, .80, 4), (4.6, 0, 0, .66, .62, .84, 4), (6.4, 0, .04, .66, .64, .80, 3.8), (7.8, 0, .12, .56, .52, .62, 3.2), (9.0, 0, .20, .42, .38, .42, 2.8), (11.5, 0, .30, .31, .30, .30, 2.6), (13.6, 0, .38, .22, .26, .24, 2.4), (14.35, 0, .42, .10, .16, .14, 2.2)]


def apache(fine=True):
    p = Plane(15.06, fine); p.hull(BODY, n=28 if fine else 14, steps=34 if fine else 12)
    p.hull([(4.0, 0, .70, .16, .55, .3, 3), (4.4, 0, .72, .42, .70, .3, 3.4), (5.4, 0, .72, .50, .68, .3, 3.4), (6.8, 0, .66, .46, .52, .3, 3.2), (8.4, 0, .44, .24, .22, .2, 2.6), (9.2, 0, .40, .06, .10, .1, 2)], n=20 if fine else 10, steps=14 if fine else 6)      # the gearbox behind the pilots
    A, B, C, D, E = (1.18, .30, .34), (1.95, .40, .92), (2.75, .44, 1.02), (3.05, .44, 1.36), (4.15, .42, 1.46); base = lambda s: (s, .56 if s > 1.6 else .44, .36)      # the flat panes, two seats one above the other
    for a, b in ((A, B), (B, C), (C, D), (D, E)): p.poly([(-a[1], a[0], a[2]), (a[1], a[0], a[2]), (b[1], b[0], b[2]), (-b[1], b[0], b[2])], CANOPY, (0, .4, 1))
    for w in (-1, 1):
        for a, b in ((A, B), (B, C), (C, D), (D, E)): p.poly([(w * base(a[0])[1], a[0], .34), (w * a[1], a[0], a[2]), (w * b[1], b[0], b[2]), (w * base(b[0])[1], b[0], .34)], CANOPY, (w, 0, .2))
        for q in (A, B, C, D, E): p.bar((w * base(q[0])[1], q[0], .34), (w * q[1], q[0], q[2]), .035, SKIN, 5)
        for a, b in ((A, B), (B, C), (C, D), (D, E)): p.bar((w * a[1], a[0], a[2]), (w * b[1], b[0], b[2]), .035, SKIN, 5)
    for q in (B, C, D, E): p.bar((-q[1], q[0], q[2]), (q[1], q[0], q[2]), .03, SKIN, 5)
    p.poly([(-.44, 1.18, .30), (.44, 1.18, .30), (.55, 4.15, .30), (-.55, 4.15, .30)], DARKEN, (0, 0, 1))
    # the eyes in the nose: a drum for the gunner below and the pilot's smaller one on top
    p.bar((-.34, .62, -.20), (.34, .62, -.20), .26, SKIN, 18 if fine else 8); p.bar((-.13, .52, .20), (.13, .52, .20), .15, SKIN, 14 if fine else 7); p.disc(.0, .20, .365, .09, NOZZLE, 12, False)
    for x in (-.2, .2): p.disc(x, -.20, .345, .13, CANOPY, 14, False)
    p.bar((0, 2.75, -.86), (0, 2.75, -1.14), .16, DARKEN, 10); p.bar((0, 3.3, -1.12), (0, 2.45, -1.14), .11, DARKEN, 10); p.bar((0, 2.45, -1.14), (0, 1.05, -1.17), .032, DARKEN, 8); p.bar((0, 1.2, -1.17), (0, 1.02, -1.17), .05, DARKEN, 8)      # the gun
    # the head of the rotor and its radar
    p.bar((0, MAST, 1.3), (0, MAST, 2.62), .11, DARKEN, 12); p.bar((0, MAST, 1.96), (0, MAST, 2.12), .34, DARKEN, 14); p.bar((0, MAST, 1.62), (0, MAST, 1.70), .30, NOZZLE, 14)
    p.grid([[(r * math.sin(t), MAST + r * math.cos(t), h) for t in np.linspace(0, math.tau, 25 if fine else 13)] for r, h in ((.02, 2.50), (.34, 2.51), (.52, 2.58), (.60, 2.72), (.60, 2.88), (.53, 3.02), (.34, 3.10), (.02, 3.12))], SKIN, (0, 0, 1), True)
    for k in range(4):
        t = math.radians(24 + 90 * k); d = np.array((math.sin(t), math.cos(t))); e = np.array((d[1], -d[0])); at = lambda r, c, h: (float(d[0] * r + e[0] * c), float(MAST - d[1] * r - e[1] * c), float(h)); lift = lambda r: 2.06 + .040 * r + .0012 * r * r
        p.bar(at(.2, 0, 2.04), at(1.15, 0, lift(1.15)), .10, DARKEN, 8); p.bar(at(.42, .26, 1.70), at(.75, .24, 2.05), .03, NOZZLE, 6)
        R = [1.1, 1.5, 3, 4.5, 6, 6.85, 7.31]; rows = [[at(r, .10 + c - (.45 * (r - 6.85) / .46 if r > 6.85 else 0) * (1 if c > -.2 else .55), lift(r) + h - c * .06) for c, h in ((.10, 0), (.05, .035), (-.10, .04), (-.42, 0), (-.10, -.022), (.05, -.022), (.10, 0))] for r in R]; rows = rows if fine else rows[::2]; p.grid([q[:4] for q in rows], DARKEN, (0, 0, 1)); p.grid([q[3:] for q in rows], DARKEN, (0, 0, -1))
    # the tail rotor on the left, its blades crossed like scissors
    p.bar((-.10, 13.95, 1.55), (-.62, 13.95, 1.55), .10, DARKEN, 10)
    for k, t in enumerate((20, 75, 200, 255)):
        t = math.radians(t); d, e = np.array((math.cos(t), math.sin(t))), np.array((-math.sin(t), math.cos(t))); x = -.52 - .09 * (k % 2); q = [(x, 13.95 + d[0] * r + e[0] * c, 1.55 + d[1] * r + e[1] * c) for r, c in ((.12, -.06), (.4, -.13), (1.40, -.13), (1.40, .11), (.4, .12), (.12, .06))]; p.poly(q, DARKEN, (1, 0, 0)); p.poly(q, DARKEN, (-1, 0, 0))
    p.right()
    p.hull([(1.35, .62, -.36, .10, .08, .12, 4), (1.75, .74, -.36, .26, .28, .34, 5), (3.6, .78, -.34, .30, .32, .36, 5), (5.0, .74, -.32, .28, .30, .34, 5), (5.6, .60, -.30, .10, .12, .14, 4)], n=16 if fine else 8, steps=10 if fine else 5)      # the boxes along the sides
    F = p.hull([(4.35, 1.02, .78, .34, .34, .34, 2.2), (4.75, 1.04, .78, .42, .42, .42, 2.4), (5.6, 1.04, .78, .44, .43, .43, 2.8), (6.7, 1.04, .76, .42, .40, .40, 3), (7.35, 1.08, .72, .36, .32, .34, 3.4), (7.95, 1.20, .68, .34, .26, .28, 4)], n=20 if fine else 10, steps=14 if fine else 6, cap=True)
    p.grid([F[0], [(1.02 + (x - 1.02) * .72, s + .14, .78 + (z - .78) * .72) for x, s, z in F[0]]], INTAKE, (0, 1, 0), True); p.disc(1.02, .78, 4.47, .26, DARKEN, 14, False); p.poly([(1.0, 7.96, .90), (1.44, 7.96, .90), (1.44, 7.96, .46), (1.0, 7.96, .46)], INTAKE, (0, -1, 0))
    p.blade([(.62, -.10, 4.95, 6.35), (2.66, -.16, 5.15, 6.15)], .17, steps=3); p.bar((2.70, 5.0, -.16), (2.70, 6.2, -.16), .05, SKIN, 7)
    for x in (1.45, 2.30): p.blade([(x, -.18, 5.25, 6.1), (x, -.42, 5.3, 6.0)], .16, steps=1)
    p.tube(2.30, -.64, [(4.85, .17), (4.90, .215), (6.35, .215), (6.5, .16)], SKIN, 16 if fine else 9); p.disc(2.30, -.64, 4.86, .17, NOZZLE, 14, False)      # rockets
    for x, h in (((1.30, -.62), (1.60, -.62), (1.30, -.90), (1.60, -.90)) if fine else ((1.45, -.74),)): p.tube(x, h, [(4.86, .01), (4.92, .06), (5.05, .09), (6.45, .09), (6.5, .01)], DARKEN, 9 if fine else 7)      # and missiles
    p.bar((.62, 4.05, -.62), (1.00, 4.55, -1.48), .085, SKIN, 8); p.bar((.66, 4.75, -.45), (.98, 4.62, -1.15), .05, DARKEN, 6); p.wheel(1.10, 4.62, -1.56, .33, .22, TIRE, RIM)
    p.blade([(.16, .18, 14.05, 15.02), (1.72, .16, 14.12, 14.95)], .10, steps=2); p.both()
    p.blade([(0, .50, 13.05, 14.55), (0, 1.75, 13.62, 14.72), (0, 2.02, 13.75, 14.72)], (.16, .16, .12), steps=3); p.bar((0, 14.25, .25), (0, 14.65, -.42), .055, DARKEN, 7); p.wheel(0, 14.68, -.50, .19, .13, TIRE, RIM)
    if fine: p.bar((0, 14.1, 2.0), (0, 14.35, 3.0), .010, DARKEN, 4)
    return p.m


def paint_apache(path, fonts, wide=1024):
    G, L = (62, 63, 52), (44, 45, 37); a = Paint(15.06, 2.9, 3.2, 5.1, G, wide); f = lettering(fonts, 600); Y = (214, 176, 30)
    for v in ("left", "right"):
        for s in (1.7, 2.4, 3.2, 4.4, 5.3, 6.1, 7.0, 7.9, 8.8, 10.2, 11.6, 12.9): a.line(v, [(s, -.9), (s, 1.3)], .014, L)
        for h in (-.62, -.05, .40): a.line(v, [(1.2, h), (8.2, h + .12)], .014, L)
        for s, h, w, t in ((5.2, .15, .6, .4), (6.3, .2, .5, .45), (8.1, .1, .45, .3), (9.6, .25, .35, .22), (3.0, -.45, .7, .36), (4.2, -.45, .5, .36)): q = [(s, h), (s + w, h), (s + w, h - t), (s, h - t)]; a.line(v, q + q[:1], .016, L)
        for e in (1, -1): a.line(v, [(2.35 - .26 * e, .16 - .15), (2.35 + .26 * e, .16 + .15)], .055, Y)                 # crossed cannons under the panes
        for x in (13.95, 14.07): a.line(v, [(13.75, x - 12.95), (14.6, x - 12.95)], .03, Y)
        a.text(v, "164", 14.2, 1.30, .17, f, Y, wide=.42); a.text(v, "UNITED STATES ARMY", 10.6, .30, .16, f, L, wide=2.0); a.area(v, [(7.3, .95), (8.1, .85), (8.1, .4), (7.3, .45)], (40, 40, 36))
    for v in ("top", "low"):
        for s in np.arange(1.5, 14, .8): a.line(v, [(s, -.8), (s, .8)], .012, L)
        a.area(v, [(7.7, 1.0), (9.4, .5), (9.4, -.5), (7.7, -1.0)], (52, 52, 44))
    a.wear(11, .07, .16, .03, 700); return a.save(path)


NAMES = dict(pby=(pby, paint_pby), apache=(apache, paint_apache))
if __name__ == "__main__": [print(n, q(os.path.join(sys.argv[1], n + ".webp"), sys.argv[2])) for n, (_, q) in NAMES.items()]
