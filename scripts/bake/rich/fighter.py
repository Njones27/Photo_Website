"""An F-35A, drawn from its published size (15.7 m long, 10.7 m across, 4.4 m tall on its wheels), and the picture of its skin.
Run alone: python3 fighter.py skin.webp  — or import fighter() for the mesh. Nose to the north, middle of the body at 0."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LONG = 15.7
SKIN, CANOPY, NOZZLE, FIRE, INTAKE = range(29, 34)      # places in MATERIALS, see geometry.js


def curve(xs, ys, x):
    """A smooth line through points that never swings past them."""
    xs, ys = np.array(xs, float), np.array(ys, float); d = np.diff(ys, axis=0) / np.diff(xs)[:, None]; m = np.zeros_like(ys); m[0], m[-1] = d[0], d[-1]
    a, b = d[:-1], d[1:]; m[1:-1] = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0); k = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); h = np.diff(xs)[k]; t = (x - xs[k]) / h; t = t[:, None]; h = h[:, None]
    return (2 * t**3 - 3 * t**2 + 1) * ys[k] + (t**3 - 2 * t**2 + t) * h * m[k] + (3 * t**2 - 2 * t**3) * ys[k + 1] + (t**3 - t**2) * h * m[k + 1]


#   from the nose: top, shoulder x z, edge x z, belly corner x z, bottom
BODY = [(.02, .01, .01, .01, .02, 0, .01, -.01, -.01), (.5, .16, .12, .10, .20, 0, .12, -.10, -.14), (1.2, .31, .24, .21, .38, 0, .24, -.21, -.29), (2.2, .50, .40, .34, .62, .01, .42, -.37, -.48), (3.4, .66, .58, .46, .86, .03, .62, -.55, -.66),
        (4.6, .82, .74, .56, 1.12, .05, .84, -.72, -.80), (5.6, 1.02, .82, .66, 1.44, .08, 1.10, -.82, -.90), (6.6, 1.10, .92, .74, 1.74, .11, 1.36, -.86, -.96), (8.4, 1.06, 1.02, .76, 1.86, .12, 1.42, -.84, -.98), (10.2, .96, 1.00, .70, 1.84, .12, 1.34, -.74, -.92),
        (11.8, .84, .92, .60, 1.62, .11, 1.14, -.58, -.80), (13.0, .74, .72, .52, 1.10, .09, .84, -.46, -.70), (13.9, .68, .52, .46, .72, .03, .52, -.44, -.66)]
Y = lambda s: LONG / 2 - s


def sheet(m, P, mat, close=False, flip=False):
    """Triangles over a grid of points, with soft normals from the grid itself."""
    P = np.array(P, float); n, k = P.shape[:2]; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
    if close: Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1); dv = np.gradient(Q, axis=1)[:, 1:-1]
    N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; N = -N if flip else N; at = len(m.v)
    m.v += [(*P[i, j], *N[i, j], mat) for i in range(n) for j in range(k)]
    for i in range(n - 1):
        for j in range(k - 1): a, b, c, d = at + i * k + j, at + i * k + j + 1, at + (i + 1) * k + j + 1, at + (i + 1) * k + j; m.i += [a, d, c, a, c, b][::-1 if flip else 1]


def fighter(fine=True):
    from meshes import Mesh
    m = Mesh(); ns = 44 if fine else 22; nc = 7 if fine else 4; B = np.array(BODY)
    s = np.concatenate([[.02, .12, .28], np.linspace(.5, 13.9, ns)]); R = curve(B[:, 0], B[:, 1:], s); smooth = lambda a, b, c, n: [(1 - t)**2 * np.array(a) + 2 * t * (1 - t) * np.array(b) + t * t * np.array(c) for t in np.linspace(0, 1, n)]
    top, low = [], []
    for y, (zt, xs, zs, xc, zc, xl, zl, zb) in zip(Y(s), R):                     # two skins that meet in a sharp edge along the side, as on the real one
        up = smooth((0, zt), (xs * .62, zt), (xs, zs), nc) + smooth((xs, zs), (xs + (xc - xs) * .35, zs - (zs - zc) * .55), (xc, zc), nc)[1:]; dn = smooth((xc, zc), (xl + (xc - xl) * .55, zl * .55), (xl, zl), nc) + smooth((xl, zl), (xl * .72, zb), (0, zb), nc)[1:]
        top.append([(-x, y, z) for x, z in up[::-1]] + [(x, y, z) for x, z in up[1:]]); low.append([(x, y, z) for x, z in dn] + [(-x, y, z) for x, z in dn[::-1][1:]])
    sheet(m, top, SKIN); sheet(m, low, SKIN)
    # ---- the canopy, a drop of tinted glass, and the spine behind it
    n = 18 if fine else 10; c = []
    for s_ in np.linspace(2.35, 6.1, n):
        t = (s_ - 2.35) / 3.75; z0 = float(curve(B[:, 0], B[:, 1:2], np.array([s_]))[0, 0]); h = .62 * math.sin(math.pi * min(1, t * 1.02) ** .62) ** .8 if 0 < t < 1 else 0; w = .50 * math.sin(math.pi * t ** .66) ** .62 if 0 < t < 1 else .01
        c.append([(w * math.sin(a), Y(s_), z0 - .14 + (h + .14) * math.cos(a) ** .9 if math.cos(a) > 0 else z0 - .14) for a in np.linspace(-math.pi / 2, math.pi / 2, 13 if fine else 7)])
    sheet(m, c, CANOPY)
    # ---- intakes: a swept mouth on each side, dark inside
    for x in (-1, 1):
        ring = lambda s_, k, x0, x1, z0, z1, slant: [(x * p, Y(s_ + slant * (p - x0) / (x1 - x0) + .35 * (z1 - q) / (z1 - z0)), q) for p, q in ((x0, z1), (x0 + (x1 - x0) * .72, z1 + .02), (x1, z1 - .22), (x1 - .02, z0 + .30), (x0 + (x1 - x0) * .66, z0), (x0, z0 + .03), (x0, z1))]
        mouth = ring(4.55, 0, .86, 1.66, -.74, .34, .55); back = [(p[0] * k, Y(s_), p[2] * k) for p, k, s_ in zip(mouth, (1, .98, 1.02, 1, .95, .96, 1), (6.8,) * 7)]; mid = [((a[0] + b[0]) / 2 * 1.02, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2) for a, b in zip(mouth, back)]
        for a, b in ((mouth, mid), (mid, back)):
            for k in range(6): q = [a[k], a[k + 1], b[k + 1], b[k]]; m.face(q if x > 0 else q[::-1], SKIN)
        m.face([(p[0] * .985, p[1] - .28, p[2] * .97) for p in (mouth[:-1] if x < 0 else mouth[:-1][::-1])], INTAKE)
    # ---- wings, tailplanes and fins: thin blades with a round front and a sharp back
    def blade(root, tip, thick, steps, x=1, lean=None, mat=SKIN):
        prof = [(0, 0), (.02, .32), (.08, .66), (.25, .96), (.42, 1), (.7, .62), (1, .05)] if fine else [(0, 0), (.06, .6), (.4, 1), (1, .05)]; (px, pz, f0, b0), (qx, qz, f1, b1) = root, tip
        for side in (1, -1):
            P = []
            for t in np.linspace(0, 1, steps):
                f, b = f0 + (f1 - f0) * t, b0 + (b1 - b0) * t; h = thick * (b - f) / 2; X, Z = px + (qx - px) * t, pz + (qz - pz) * t; nx, nz = (-(qz - pz), qx - px); l = math.hypot(nx, nz); P.append([((X + side * nx / l * h * k) * x, Y(f + (b - f) * u), Z + side * nz / l * h * k) for u, k in prof])
            sheet(m, P, mat, flip=(side < 0) != (x < 0)); e = P[-1]; q = [e[0], *e[1:]]; m.face([p for p in (q if (side > 0) == (x > 0) else q[::-1])] , mat)
    for x in (1, -1):
        blade((1.5, .10, 6.05, 12.05), (5.35, .02, 9.05, 11.2), .048, 7 if fine else 3, x)
        blade((1.2, .06, 12.5, 15.2), (3.42, .02, 14.15, 15.7), .035, 4 if fine else 2, x)
        blade((1.12, .50, 10.6, 13.7), (2.16, 2.75, 12.7, 14.25), .045, 5 if fine else 2, x)
        bx = lambda a, b, s0, s1, z0, z1: [m.face(q if x > 0 else q[::-1], SKIN) for q in ([(x * a, Y(s1), z1), (x * b, Y(s1), z1 * .7), (x * b, Y(s0), z1 * .8), (x * a, Y(s0), z1)], [(x * a, Y(s0), z0), (x * b, Y(s0), z0 * .6), (x * b, Y(s1), z0 * .5), (x * a, Y(s1), z0 * .8)], [(x * a, Y(s1), z0 * .8), (x * b, Y(s1), z0 * .5), (x * b, Y(s1), z1 * .7), (x * a, Y(s1), z1)], [(x * b, Y(s0), z0 * .6), (x * b, Y(s0), z1 * .8), (x * b, Y(s1), z1 * .7), (x * b, Y(s1), z0 * .5)], [(x * a, Y(s0), z1), (x * a, Y(s0), z0), (x * a, Y(s1), z0 * .8), (x * a, Y(s1), z1)])]
        bx(.76, 1.42, 11.6, 14.7, -.34, .34)
    # ---- the nozzle: fifteen petals with a sawtooth end, and the fire inside
    k = 15; saw = k * 2; ang = np.linspace(0, math.tau, saw + 1); rr = lambda s_, r, z=.0, teeth=0.: [(r * math.sin(a), Y(s_ + (teeth if j % 2 else 0)), z + r * math.cos(a)) for j, a in enumerate(ang)]
    sheet(m, [rr(13.72, .2), rr(13.7, .70), rr(14.1, .70), rr(14.6, .655), rr(14.98, .585, teeth=.24)], NOZZLE, True, True); sheet(m, [rr(14.96, .56, teeth=.24), rr(14.3, .56), rr(13.9, .50)], FIRE, True, True); m.face([(p[0], p[1], p[2]) for p in rr(13.92, .50)[:-1][::-1]], FIRE)
    P = [(.26, 1.0, -.27), (-.26, 1.0, -.27), (-.20, 1.75, -.60), (.20, 1.75, -.60), (.2, 2.4, -.50), (-.2, 2.4, -.50), (.36, 1.8, -.34), (-.36, 1.8, -.34)]; P = [(a, Y(b), c) for a, b, c in P]   # the window under the chin
    for f in ((0, 3, 2, 1), (3, 4, 5, 2), (0, 6, 3), (6, 4, 3), (1, 2, 7), (7, 2, 5)): m.face([P[i] for i in f][::-1], CANOPY)
    return m


def skin(path, n=1024, q=74):
    """Three views of the skin side by side in one picture, nose to the left: from above, from below, from the side. Red: how light the paint is, green: how it shines, blue: soot and heat."""
    from PIL import Image, ImageDraw, ImageFilter
    S = 2; w = n * S; k = w / LONG; strip = int(5.35 * k); H = 1024 * S; rnd = np.random.default_rng(3); im = Image.new("L", (w, H), 128); d = ImageDraw.Draw(im); g = Image.new("L", (w, H), 110); e = ImageDraw.Draw(g); soot = Image.new("L", (w, H), 0); t = ImageDraw.Draw(soot)
    base = [0, H // 3, 2 * H // 3]; pt = lambda v, s, x: (s * k, base[v] + x * k)
    def tape(v, ps, wide=.13, tone=108): d.line([pt(v, *p) for p in ps], fill=tone, width=max(2, int(wide * k))); e.line([pt(v, *p) for p in ps], fill=80, width=max(2, int(wide * k)))
    def seam(v, ps, tone=74, wide=1): d.line([pt(v, *p) for p in ps], fill=tone, width=wide * S // 1); e.line([pt(v, *p) for p in ps], fill=60, width=wide * S)
    def saw(v, a, b, teeth, deep=.16):
        a, b = np.array(a, float), np.array(b, float); u = (b - a); o = np.array([-u[1], u[0]]) / np.hypot(*u) * deep; return [tuple(a + u * i / (teeth * 2) + (o if i % 2 else 0)) for i in range(teeth * 2 + 1)]
    def hatch(v, s0, s1, x0, x1, tone=None, tooth=.14):
        ps = saw(v, (s0, x0), (s0, x1), max(1, int((x1 - x0) / .32)), -tooth) + [(s1, x1)] + saw(v, (s1, x1), (s1, x0), max(1, int((x1 - x0) / .32)), -tooth) + [(s0, x0)]
        if tone: d.polygon([pt(v, *p) for p in ps], fill=tone)
        tape(v, ps, .07, 114); seam(v, ps)
    for v in (0, 1):                                                              # patches of slightly different paint
        for _ in range(70): s, x = rnd.uniform(0, 15.7), rnd.uniform(0, 5.2); a, b = rnd.uniform(.3, 1.5), rnd.uniform(.2, .8); d.rectangle([*pt(v, s, x), *pt(v, s + a, x + b)], fill=int(128 + rnd.normal(0, 4)))
    for v in (0, 1):
        tape(v, [(6.05, 1.5), (9.05, 5.35), (11.2, 5.35), (12.05, 1.5)], .26, 104); tape(v, [(12.5, 1.2), (14.15, 3.42), (15.7, 3.42), (15.2, 1.2)], .2, 104); seam(v, [(6.38, 1.5), (9.2, 5.2)]); seam(v, [(11.05, 1.5), (10.55, 5.2)], 60, 2); seam(v, [(11.05, 3.6), (11.75, 3.6)]); tape(v, [(8.0, 1.75), (11.4, 1.75)], .10, 114)
        for x in (2.4, 3.1, 3.9, 4.6): s0 = 6.05 + (x - 1.5) * .78; seam(v, [(s0 + .3, x), (11.0 - (x - 1.5) * .14, x)], 92)
        seam(v, [(8.3, 1.8), (9.75, 5.2)], 92); seam(v, [(9.6, 1.8), (10.2, 5.2)], 96)
    tape(0, saw(0, (2.0, 0), (2.0, .7), 2), .1); tape(0, [(2.2, .52), (3.4, .60), (6.2, .62)], .10, 112); seam(0, saw(0, (3.35, 0), (3.35, .55), 1), 60, 2)
    hatch(0, 6.6, 8.2, 0, .42); hatch(0, 6.9, 8.9, .62, 1.25); hatch(0, 9.3, 11.1, .2, .9); hatch(0, 11.6, 12.9, 0, .5); hatch(0, 4.6, 5.5, .85, 1.35); tape(0, saw(0, (13.5, 0), (13.5, .75), 3), .14, 100)
    hatch(1, 5.9, 9.9, .16, .92, 126); hatch(1, 5.9, 9.9, .98, 1.42, 126); hatch(1, 3.1, 4.9, 0, .34, 126); hatch(1, 10.3, 11.9, .12, .75); hatch(1, 12.3, 13.2, .1, .5); hatch(1, 8.8, 10.4, 1.5, 2.3, 126); tape(1, saw(1, (13.5, 0), (13.5, .75), 3), .14, 100); tape(1, saw(1, (2.6, 0), (2.6, .7), 2), .1)
    Z = lambda z: 1.9 - z                                                         # the side: height above the middle, downward
    tape(2, [(.4, Z(.02)), (6, Z(.09)), (12.5, Z(.1))], .10, 112); hatch(2, 1.9, 2.9, Z(.3), Z(-.25)); hatch(2, 3.2, 4.3, Z(-.05), Z(-.5)); tape(2, saw(2, (5.1, Z(.7)), (5.1, Z(-.7)), 4), .12); hatch(2, 6.2, 7.6, Z(.62), Z(.2)); hatch(2, 8.2, 10.2, Z(.62), Z(.2)); seam(2, [(12.55, Z(.55)), (13.85, Z(2.7))], 60, 2); tape(2, [(10.6, Z(.5)), (12.7, Z(2.7)), (14.25, Z(2.7)), (13.7, Z(.5))], .2, 104)
    for v in range(3):                                                            # soot runs back from seams, thicker toward the engine
        for _ in range(260): s = rnd.uniform(1, 15); x = rnd.uniform(.05, 5); l = rnd.uniform(.2, 1.4); t.line([pt(v, s, x), pt(v, s + l, x + rnd.normal(0, .02))], fill=int(rnd.uniform(20, 80)), width=int(rnd.uniform(1, 5)) * S)
        t.rectangle([*pt(v, 13.2, 0), *pt(v, 15.7, .75)], fill=90)
    ImageDraw.Draw(im)
    a = np.asarray(im, float); grain = np.asarray(Image.fromarray(rnd.integers(0, 255, (H // 8, w // 8), "u1")).resize((w, H), Image.BICUBIC), float) - 127; cloud = np.asarray(Image.fromarray(rnd.integers(0, 255, (10, 14), "u1")).resize((w, H), Image.BICUBIC), float) - 127
    a = np.clip(a + grain * .035 + cloud * .05, 0, 255).astype("u1"); out = Image.merge("RGB", [Image.fromarray(a).filter(ImageFilter.GaussianBlur(.6)), g.filter(ImageFilter.GaussianBlur(S)), soot.filter(ImageFilter.GaussianBlur(3 * S))]).resize((n, 1024), Image.LANCZOS); out.save(path, "webp", quality=q, method=6); print(out.size, os.path.getsize(path) // 1000, "KB")


if __name__ == "__main__": skin(sys.argv[1])
