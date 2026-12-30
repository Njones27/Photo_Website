"""An F-22A Raptor, from its published size (18.9 m long, 13.6 m across, 5.1 m tall) and the photos in the Chicago story.
python3 raptor.py <folder> <fonts>  writes raptor.webp there; import raptor() for the mesh."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aircraft import CANOPY, FIRE, INTAKE, NOZZLE, SKIN, Paint, Plane, curve
LONG = 18.92
BODY = [(.0, 0, 0, .01, .01, .01, 2), (.5, 0, .0, .15, .14, .12, 1.9), (1.5, 0, .0, .40, .34, .29, 1.8), (2.8, 0, .02, .66, .56, .46, 1.75), (4.2, 0, .04, .88, .76, .60, 1.75), (5.6, 0, .05, 1.0, .92, .74, 1.9), (7.4, 0, .05, 1.02, .95, .88, 2.2), (9.5, 0, .04, 1.0, .86, .92, 2.4), (12, 0, .02, .95, .72, .84, 2.4), (14.2, 0, 0, .72, .52, .62, 2.4), (16.2, 0, -.02, .30, .26, .34, 2.2), (17.5, 0, -.02, .05, .05, .06, 2)]
NACELLE = [(4.75, 1.50, -.42, .57, .50, .52, 10), (6.5, 1.45, -.40, .62, .50, .58, 8), (9.5, 1.30, -.34, .74, .52, .62, 6), (12.5, 1.08, -.22, .82, .60, .62, 5), (14.8, .84, -.10, .76, .52, .54, 5), (16.2, .64, -.04, .54, .42, .42, 8)]
EDGE = [(4.2, .84), (4.6, 1.06), (5.55, 2.02), (5.9, 2.08), (8.1, 2.12), (12, 2.2), (15.9, 2.0)]


def raptor(fine=True):
    p = Plane(LONG, fine); p.hull(BODY, n=32 if fine else 16, steps=38 if fine else 13); n = 20 if fine else 9; C = []
    for t in np.linspace(0, 1, n):                                                       # one piece of gold glass
        s = 2.75 + 3.35 * t; b = curve([r[0] for r in BODY], [r[1:] for r in BODY], np.array([s]))[0]; top = b[1] + b[3]; h = .52 * math.sin(math.pi * t ** .70) ** .85 if 0 < t < 1 else 0; w = min(.52, b[2] * .84) * math.sin(math.pi * t ** .72) ** .5 if 0 < t < 1 else .01; base = b[1] + b[3] * .55
        C.append([(w * -math.cos(a), s, base + (top - base + h) * math.sin(a) ** .85) for a in np.linspace(0, math.pi, 15 if fine else 7)])
    p.grid(C, CANOPY, (0, 0, 1)); p.right(); S = np.concatenate([np.linspace(4.2, 5.9, 9 if fine else 4), np.linspace(6.3, 15.9, 18 if fine else 6)]); E = curve([e[0] for e in EDGE], [e[1:] for e in EDGE], S)[:, 0]
    # the wide back between body and wing: a sheet that falls to a sharp edge
    Q = [(0, .74), (.25, .62), (.5, .42), (.75, .20), (.92, .06), (1, .0)]; low = lambda s: min(1, (s - 3.6) / 2.6); fade = lambda s: 1 - .42 * max(0, (s - 9) / 6.9); inner = .45
    p.grid([[(inner + (e - inner) * u, s, .08 + h * low(s) * fade(s)) for u, h in Q] for s, e in zip(S, E)], SKIN, (0, 0, 1)); p.grid([[(inner + (e - inner) * u, s, .08 - .10 * (1 - u)) for u, h in Q] for s, e in zip(S, E)], SKIN, (0, 0, -1))
    p.poly([(.45, 15.9, .60), (1.2, 15.9, .36), (2.0, 15.9, .08), (.45, 15.9, -.1)], SKIN, (0, -1, 0))
    rake = lambda x, z: .98 * (x - .93) - .50 * (z + .92) + .25; F = p.hull(NACELLE, n=36 if fine else 16, steps=28 if fine else 8, rake=rake); lip = [(1.5 + (x - 1.5) * .92, s + .03, -.42 + (z + .42) * .92) for x, s, z in F[0]]; back = [(1.36 + (x - 1.5) * .7, s * .3 + 5.6 * .7 + .9, -.38 + (z + .42) * .7) for x, s, z in F[0]]
    p.grid([F[0], lip], SKIN, (0, 1, 0), True); i0 = len(p.m.i); p.grid([lip, back], INTAKE, ("from", 1.45, -.4), True); p.m.i[i0:] = np.array(p.m.i[i0:]).reshape(-1, 3)[:, ::-1].ravel().tolist(); p.poly(back[:-1], INTAKE, (0, 1, 0))
    zw = lambda x: .08 - (x - 2.1) * .05
    p.blade([(1.9, zw(1.9), 7.95, 15.25), (6.05, zw(6.05), 11.72, 14.02), (6.74, zw(6.74), 12.34, 13.30)], (.042, .040, .02), steps=7)
    p.blade([(1.72, .32, 11.85, 15.95), (1.95, .76, 12.35, 15.95), (3.18, 3.02, 14.60, 15.92)], (.05, .045, .035), steps=4)      # fins that lean out 28 degrees
    p.hull([(14.4, 1.86, .10, .30, .16, .22, 4), (16.0, 1.92, .06, .30, .13, .20, 4), (17.35, 2.02, .04, .16, .05, .08, 4)], n=12 if fine else 8, steps=5 if fine else 2, cap=True)
    p.blade([(1.75, .03, 15.45, 17.6), (2.75, .0, 16.15, 18.86), (4.32, -.04, 17.05, 18.45), (4.42, -.04, 17.3, 18.2)], (.045, .035, .035, .03), steps=3)
    for up in (1, -1):                                                                   # flat nozzles that end in a point above and below
        zz = lambda s: -.04 + up * (.42 - .22 * (s - 16.1) / .85); A = [(x, s, zz(s)) for x, s in ((.12, 16.1), (1.18, 16.1), (1.10, 16.95), (.65, 17.32), (.20, 16.95))]
        p.poly(A, SKIN, (0, 0, up)); B = [(x, s, z - up * .05) for x, s, z in A]; p.poly(B, FIRE, (0, 0, -up)); p.poly([A[2], A[3], B[3], B[2]], NOZZLE, (1, -1, 0)); p.poly([A[3], A[4], B[4], B[3]], NOZZLE, (-1, -1, 0))
    for x0, x1, w in ((1.18, 1.10, 1), (.12, .20, -1)): q = [(x0, 16.1, -.46), (x0, 16.1, .38), (x1, 16.95, .16), (x1, 16.95, -.24)]; p.poly(q, SKIN, (w, 0, 0)); p.poly([(x - .03 * w, s, z) for x, s, z in q], FIRE, (-w, 0, 0))
    p.poly([(.15, 16.15, -.44), (1.15, 16.15, -.44), (1.15, 16.15, .36), (.15, 16.15, .36)], FIRE, (0, -1, 0)); p.both(); return p.m


def livery(path, fonts, wide=1024):
    """Two grays with a metal sheen, pale edges and toothed panels."""
    from PIL import ImageFont
    B, DK, LT, SEAM = (121, 118, 114), (94, 92, 92), (150, 142, 128), (74, 73, 74); a = Paint(19.0, 6.85, 3.2, 4.6, B, wide, nose=LONG / 2); f = ImageFont.truetype(f"{fonts}/Oswald.ttf", 200); f.set_variation_by_axes([600])
    r = np.random.default_rng(5)
    def blob(v, c, size, color, seed, turn=0):
        q = np.random.default_rng(seed); n = 26; R = 1 + .22 * np.sin(np.arange(n) * math.tau / n * 2 + q.uniform(0, 6)) + .16 * np.sin(np.arange(n) * math.tau / n * 3 + q.uniform(0, 6)) + .07 * np.sin(np.arange(n) * math.tau / n * 5 + q.uniform(0, 6)); t = math.radians(turn)
        ps = [(size[0] * k * math.cos(g), size[1] * k * math.sin(g)) for k, g in zip(R, np.arange(n) * math.tau / n)]; a.area(v, [(c[0] + x * math.cos(t) - y * math.sin(t), c[1] + x * math.sin(t) + y * math.cos(t)) for x, y in ps], color)
    WING = [(7.95, 1.9), (11.72, 6.05), (12.34, 6.74), (13.3, 6.74), (14.02, 6.05), (15.25, 1.9)]; TAIL = [(15.45, 1.75), (17.05, 4.32), (17.3, 4.42), (18.2, 4.42), (18.45, 4.32), (18.86, 2.75), (17.6, 1.75)]
    shrink = lambda ps, d: (lambda g: list(g.exterior.coords))(__import__("shapely").Polygon(ps).buffer(-d, join_style=2))
    for v in ("top", "low"):
        for w in (1, -1):
            side = lambda ps: [(s, x * w) for s, x in ps]; pale = LT if v == "top" else (108, 107, 106)
            a.area(v, side(WING), (100, 99, 100)); a.area(v, side(shrink(WING, .14)), pale); a.area(v, side(shrink(WING, .55)), B if v == "top" else (96, 95, 96)); a.area(v, side(TAIL), (100, 99, 100)); a.area(v, side(shrink(TAIL, .12)), pale); a.area(v, side(shrink(TAIL, .46)), DK)
            if v == "top": blob(v, (12.1, 4.1 * w), (1.15, 1.35), DK, 3, 30 * w); blob(v, (9.8, 1.55 * w), (1.2, .42), DK, 7); blob(v, (13.4, 1.2 * w), (1.0, .5), (108, 112, 104), 9); blob(v, (6.8, 1.35 * w), (.8, .5), (108, 105, 102), 11)
            for q in ([(14.95, 2.3), (13.35, 6.1)], [(13.9, 2.3), (12.95, 5.2), (13.7, 5.55)], [(8.7, 2.3), (12.25, 6.3)]): a.line(v, side(q), .035, SEAM)
            for s0 in (9.4, 10.6, 11.8): a.line(v, side([(s0, 2.1), (s0 + 2.0, 4.4)]), .012, (104, 102, 100))
            for s0, x0, s1, x1 in ((6.3, .35, 7.6, .9), (8.0, .5, 9.6, 1.3), (10.2, .3, 11.4, 1.0), (12.0, .8, 13.4, 1.6), (14.0, .2, 15.4, 1.1)): a.saw(v, side([(s0, x0), (s1, x0), (s1, x1), (s0, x1), (s0, x0)]), .022, SEAM)
    a.area("top", [(0, 1), (1.7, 1), (1.9, 0), (1.7, -1), (0, -1)], DK); a.area("low", [(0, 1), (1.7, 1), (1.9, 0), (1.7, -1), (0, -1)], DK)
    for w in (1, -1): a.area("low", [(6.6, .05 * w), (10.9, .05 * w), (11.15, .5 * w), (10.9, .93 * w), (6.6, .93 * w)], (104, 103, 103)); a.saw("low", [(6.6, .05 * w), (10.9, .05 * w), (10.9, .93 * w), (6.6, .93 * w), (6.6, .05 * w)], .03, SEAM); a.area("top", [(8.6, 1.15 * w), (9.0, 1.05 * w), (9.0, 1.45 * w), (8.6, 1.55 * w)], (60, 60, 62)); a.area("top", [(9.7, .12 * w), (10.6, .16 * w), (10.6, .42 * w), (9.7, .24 * w)], (66, 66, 68))
    a.area("top", [(12.5, .16), (13.0, .16), (13.0, -.16), (12.5, -.16)], (40, 40, 42))
    for v in ("left", "right"):
        a.area(v, [(0, 1), (1.7, 1), (1.9, 0), (1.7, -1), (0, -1)], DK); FIN = [(11.85, .32), (12.35, .76), (14.60, 3.02), (15.92, 3.02), (15.95, .32)]; a.area(v, FIN, (100, 99, 100)); a.area(v, shrink(FIN, .12), LT); a.area(v, shrink(FIN, .42), B); blob(v, (14.7, 1.45), (.62, .75), DK, 21, 40); a.line(v, [(15.15, .5), (15.3, 2.9)], .03, SEAM)
        a.text(v, "FF", 14.75, 1.55, .52, f, (62, 62, 65), wide=.72); a.text(v, "AF 08", 14.75, 1.02, .16, f, (62, 62, 65), wide=.55); a.saw(v, [(2.4, .5), (2.4, -.5)], .025, SEAM); a.saw(v, [(5.9, .1), (5.9, -.9)], .025, SEAM); a.saw(v, [(8.2, .1), (8.2, -.95)], .025, SEAM); a.line(v, [(2.0, .04), (5.0, .06)], .025, SEAM)
        a.area(v, [(9.2, -.2), (10.6, -.2), (10.8, -.5), (10.6, -.75), (9.2, -.75)], (108, 107, 106))
    a.wear(4, .07, .22, .045, 700); return a.save(path)


if __name__ == "__main__": print(livery(os.path.join(sys.argv[1], "raptor.webp"), sys.argv[2]))
