"""The big tree of lights at the Indianapolis Zoo, with the timber arch to the Forests and white lights on every fence."""
from places.indy import *


def zoo(LAMPS, string):
    x, y = -1026.2, -34.8; g = z(x, y); m = Mesh(); r = random.Random(5)
    def grow(p, d, l, w, k):                                                    # one great tree, every limb wound with amber bulbs
        q = p + d * l; n = 3 if k < 2 else 2; mid = (p + q) / 2 + np.array([r.uniform(-1, 1) for _ in range(3)]) * l * .0
        for a, b, u, v in ((p, mid, w, w * .85), (mid, q, w * .85, w * .7)): limb(m, a, b, u * .5, v * .5, PAINT(8), 9 if k < 3 else 5)
        if k < 4: b = w * .355; m.lathe([(0, q[2] - b), (b * .8, q[2] - b * .6), (b, q[2]), (b * .8, q[2] + b * .6), (0, q[2] + b)], 7, PAINT(8), q[0], q[1])                # a knot where the limbs part
        turns = {0: 34, 1: 15, 2: 8, 3: 4, 4: 2}.get(k, 1)
        for j in range(turns if k < 5 else 0):
            t = TAU * j / turns + r.random(); s = np.cross(d, (.3, .2, 1)); s /= np.linalg.norm(s); c = np.cross(d, s); o = (s * math.cos(t) + c * math.sin(t)); o2 = (s * math.cos(t + .5) + c * math.sin(t + .5)); string(p + o * (w * .62 + .03), q + o2 * (w * .47 + .03), 0, .15 if k < 3 else .19, "aaoaaya", .62)
        if k >= 5: return
        for j in range((5, 3, 3, 2, 2)[k]):
            a = TAU * (j + r.random() * .6) / (5, 3, 3, 2, 2)[k]; e = (.75, .55, .55, .5, .5)[k] * r.uniform(.7, 1.25); s = np.cross(d, (.3, .2, 1)); s /= np.linalg.norm(s); c = np.cross(d, s); v = d * math.cos(e) + (s * math.cos(a) + c * math.sin(a)) * math.sin(e) + np.array((0, 0, .10)); v /= np.linalg.norm(v); grow(q, v, l * r.uniform(.66, .86), w * .60, k + 1)
        if k in (3, 4) and r.random() < .16: L_ = r.uniform(1.2, 2.2); [string(q + (dx, dy, 0), q + (dx, dy, -L_), 0, .09, "aoa", .62) for dx, dy in ((.05, 0), (-.05, .05), (0, -.07))]      # clusters that hang from the limbs
    grow(np.array((x, y, g - .2)), np.array((-.06, .03, 1.)), 3.9, 1.25, 0); world("light-tree", m, n=6, reach=3); LAMPS += [[x, y, 6, 5, 1.9, .4, 26], [x - 5, y - 3, 7, 3, 1.4, .4, 22]]
    # the arch: posts, beams and rafters of grey timber, and its sign
    m = Mesh(); px, py = -1034.2, -36.4; h = z(px, py); T = DARK_BRICK
    for sx in (-4.6, 0, 4.6):
        for sy in (0, 3.6): m.box(px + sx - .16, px + sx + .16, py + sy - .16, py + sy + .16, h - .5, h + 3.5, T)
        for s in (-1, 1): tube(m, (px + sx, py, h + 2.6), (px + sx + s * .9, py, h + 3.5), .14, .14, T)
    for sy in (-.16, .16, 3.44, 3.76): m.box(px - 6.2, px + 6.2, py + sy - .06, py + sy + .06, h + 3.4, h + 3.72, T, bottom=True)
    for k in range(24): u = px - 6 + 12 * k / 23; m.box(u - .05, u + .05, py - 1.4, py + 5.0, h + 3.72, h + 3.95, T, bottom=True)
    m.box(px + 1.2, px + 4.4, py - .32, py - .2, h + 2.75, h + 3.35, DARK_BRICK, bottom=True); n = len(m.v); t = letters("FORESTS", .34, .05); m.i += [i + n for i in t.i]; m.v += [(*p[:6], WARM) for p in t.v]; moved(m, n, math.pi, (px + 2.8, py - .35, h + 2.9))
    for u in (-4.6, 0, 4.6): p = (px + u, py - .4, h + 2.5); m.dome(.14, p[2], .2, 8, FIL, p[0], p[1], 3); LAMPS.append([round(p[0], 1), round(p[1], 1), 2.6, 3.0, 2.2, 1.3, 14])
    # rails and shrubs under white and amber lights along the paths
    F = [((-1056, -46), (-1036.5, -46.5)), ((-1036.5, -46.5), (-1035, -34.5)), ((-1024, -33.5), (-1016, -43)), ((-1016, -43), (-998, -48.5)), ((-1035.5, -29), (-1040, -14)), ((-1024, -28), (-1015, -14)), ((-1015, -14), (-1012, 4)), ((-1056, -54), (-1036, -53)), ((-1025, -53), (-1006, -56))]
    for i, (a, b) in enumerate(F):
        l = math.dist(a, b); d = np.subtract(b, a) / l; k = int(l / 2.4)
        for j in range(k + 1): q = np.array(a) + d * l * j / k; m.box(q[0] - .05, q[0] + .05, q[1] - .05, q[1] + .05, z(*q) - .2, z(*q) + 1.1, DARK_METAL)
        for hh in (.45, 1.05): tube(m, (*a, z(*a) + hh), (*b, z(*b) + hh), .05, .05, DARK_METAL)
        o = np.array((-d[1], d[0]))
        for j in range(k):
            u, v = np.array(a) + d * l * j / k, np.array(a) + d * l * (j + 1) / k
            for hh in (1.05, .75, .4): string((*u, z(*u) + hh), (*v, z(*v) + hh), .12, .16, "w" if i % 3 else "aay", .22)
        for j in range(int(l / 1.7)):
            q = np.array(a) + d * (1.0 + j * 1.7) + o * (1.1 if i % 2 else -1.1); w = r.uniform(.5, .85); bush(m, *q, z(*q) - .1, w, w * 1.3, r)
            for _ in range(5): p = np.array([*q, z(*q)]) + [r.uniform(-w, w) * .8, r.uniform(-w, w) * .8, r.uniform(.4, 1.) * w * 1.35]; p2 = np.array([*q, z(*q)]) + [r.uniform(-w, w) * .9, r.uniform(-w, w) * .9, r.uniform(.2, .8) * w]; string(p, p2, .05, .13, "w" if i % 3 else "aoy", .22)
        c = (np.array(a) + b) / 2; LAMPS.append([round(float(c[0]), 1), round(float(c[1]), 1), 2.2, *((1.7, 1.9, 2.2) if i % 3 else (2.2, 1.3, .5)), 16])
    world("zoo-arch", m, n=10, reach=3)
    for k, (tx, ty) in enumerate(((-1046, -38), (-1052, -33), (-1008, -36), (-1010, -58), (-1045, -20), (-1021, -10), (-1003, -20), (-1030, -62))): m = Mesh(); bare_tree(m, (tx, ty, z(tx, ty) - .1), 11 + k % 4, 90 + k, "w" if k % 2 else "aay", .3, 4, size=.30, wrap=3); world(f"zoo-tree-{k}", m, n=4, reach=2)
