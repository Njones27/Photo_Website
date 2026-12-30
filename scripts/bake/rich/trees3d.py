"""Whole trees with a leaf for every leaf, for the few that stand right beside the camera, where a picture of a tree turns soft. They are drawn on phones too.
Normals point out of the crown instead of off each leaf, so a crown is lit as one round thing."""
import math
import numpy as np

UP = np.array([0., 0., 1.]); unit = lambda v: v / (np.linalg.norm(v) + 1e-9)


def limb(m, a, b, r0, r1, mat, n=5):
    d = unit(b - a); u = np.cross(d, UP if abs(d[2]) < .95 else (1., 0, 0)); u = unit(u); v = np.cross(u, d); N = [u * math.cos(6.2832 * k / n) + v * math.sin(6.2832 * k / n) for k in range(n)]
    m.add([tuple(a + q * r0) for q in N] + [tuple(b + q * r1) for q in N], [tuple(q) for q in N] * 2, [t for k in range(n) for t in ((k, k + n, (k + 1) % n + n), (k, (k + 1) % n + n, (k + 1) % n))], mat)


def leaf(m, r, at, out, size, mat):
    """One leaf: a kite folded a little along its middle, turned any way."""
    a = unit(r.normal(0, 1, 3) + (0, 0, -.35)); b = unit(np.cross(a, r.normal(0, 1, 3))); l, w = size * r.uniform(.8, 1.3), size * r.uniform(.32, .5); n = tuple(unit(out + r.normal(0, .38, 3)))
    m.add([tuple(at), tuple(at + a * l * .45 + b * w), tuple(at + a * l), tuple(at + a * l * .45 - b * w)], [n] * 4, [(0, 1, 2), (0, 2, 3)], mat)


def broad(m, seed, bark, leaves, H=22., low=.34, wide=5.2, lean=1.8, trunk=.24, twigs=290, per=17, size=.17):
    """A tall tree from a dense wood: a thin trunk, bare for its lower third, and a crown that leans to +y, toward the light over a road. leaves: [(material, share)]."""
    r = np.random.default_rng(seed); M, S = zip(*leaves); S = np.array(S) / sum(S); p = [np.array([0., 0, -1.5])]; k = 9
    for i in range(1, k + 1): t = i / k; p.append(np.array([r.normal(0, .16), lean * t ** 2 + r.normal(0, .14), H * .93 * t]))
    R = lambda t: trunk * (1 - .85 * t) + .10 * max(0, .06 - t) / .06
    for i in range(k): limb(m, p[i], p[i + 1], R(i / k), R((i + 1) / k), bark, 7)
    stem = lambda t: np.array([np.interp(t, np.linspace(0, 1, k + 1), [q[c] for q in p]) for c in range(3)])
    tips, mid = [], np.array([0, lean * .9, H * (low + 1) / 2]); n = 19
    for i in range(n):                                                        # big limbs, longest a third of the way up the crown
        t = low + (.99 - low) * (i + r.uniform(0, .8)) / n; f = (t - low) / (1 - low); long = wide * (.50 + 1.1 * f) * (1 if f < .4 else ((1.03 - f) / .63) ** .6 * 1.0 / 1.0) * r.uniform(.75, 1.15); a = i * 2.4 + r.uniform(-.5, .5); d = unit(np.array([math.cos(a), math.sin(a) + .28, r.uniform(.25, .75)])); o = stem(t / .93 if t < .93 else 1.); e = o + d * long * .55; g = e + unit(d + (0, 0, -.25)) * long * .5
        limb(m, o, e, .30 * R(t) + .035, .045, bark, 4); limb(m, e, g, .045, .018, bark, 3)
        for j in range(5):
            u = r.uniform(.28, 1); q = o + (e - o) * (u / .55) if u < .55 else e + (g - e) * ((u - .55) / .45); z = q + unit(d * .5 + r.normal(0, .8, 3) + (0, 0, .15)) * long * r.uniform(.16, .40); limb(m, q, z, .02, .008, bark, 3); tips += [z, q + (z - q) * .5, *(z + r.normal(0, .5, 3) for _ in range(1))]
        tips.append(g)
    tips = np.array(tips); tips = tips[r.permutation(len(tips))][:twigs]
    for c in tips:
        col = r.choice(len(M), p=S)
        for _ in range(per):
            v = r.normal(0, 1, 3) * (.46, .46, .30); leaf(m, r, c + v, unit((c + v - mid) / (wide, wide, H * .33)) + (0, 0, .25), size, M[col if r.random() < .8 else r.choice(len(M), p=S)])
    return m


def spruce(m, seed, bark, needles, H=16., wide=5., fine=1.):
    """A red spruce: whorls of branches that sweep down and up again, every one fringed with twigs."""
    r = np.random.default_rng(seed); limb(m, np.array([0, 0, -3.]), np.array([0, 0, H * .97]), .24, .015, bark, 7); t = .06
    while t < .985:
        f = 1 - t; reach = wide * f ** .82 * r.uniform(.60, 1.18) + .14; n = 7 if t < .55 else 6; off = r.uniform(0, 6.28)
        for k in range(n):
            a = off + 6.2832 * (k + r.uniform(-.25, .25)) / n; L = reach * r.uniform(.62, 1.12); s = np.array([math.cos(a), math.sin(a), 0]); side = np.array([-s[1], s[0], 0]); o = np.array([0, 0, H * t]); at = lambda u: o + s * L * u + UP * L * ((-.42 + 1.0 * max(0, t - .6) / .4) * u + .27 * u * u)
            limb(m, at(0), at(.98), .012 + .03 * f, .006, bark, 3); q = max(3, int(L * 6 * fine))
            for i in range(q):
                u = (i + .6) / q; b = at(u); w = (L * .20 * (1.15 - u) + .12) / fine ** .5
                for sg in (-1, 1):
                    e = b + side * sg * w * r.uniform(.75, 1.2) + s * w * r.uniform(.5, .95) - UP * w * r.uniform(.12, .5); c = b + s * .10 / fine; nn = tuple(unit(s * .6 + UP * .7 + r.normal(0, .15, 3))); m.add([tuple(b), tuple(c), tuple(e)], [nn] * 3, [(0, 1, 2)], needles); g = (b + e) / 2; m.add([tuple(b), tuple(e), tuple(g - UP * w * .4 + s * .06)], [nn] * 3, [(0, 1, 2)], needles)
            e = at(1.); m.add([tuple(e - s * .22 + side * .07), tuple(e - s * .22 - side * .07), tuple(e + s * .16)], [tuple(UP)] * 3, [(0, 1, 2)], needles)
        t += (.021 + .028 * f) * r.uniform(.8, 1.2) * 16 / H
    return m


def maple_leaf(m, r, x, y, h, w, size, mat):
    """A fallen leaf with five points, lying flat with its edge curled up."""
    R = (1., .46, .88, .40, .62, .30, .50, .12, .50, .30, .62, .40, .88, .46); n = len(R); tilt = r.uniform(-.35, .35, 2); P = [(x, y, h + size * .06)] + [(x + math.cos(w + 6.2832 * k / n) * size * q, y + math.sin(w + 6.2832 * k / n) * size * q * .9, h + size * max(0, .10 + tilt[0] * math.cos(6.2832 * k / n) + tilt[1] * math.sin(6.2832 * k / n)) * q) for k, q in enumerate(R)]
    m.add(P, [(0, 0, 1.)] * (n + 1), [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)], mat)
