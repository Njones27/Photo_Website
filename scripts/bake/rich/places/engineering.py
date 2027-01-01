"""The engineering corner of the University of Kentucky, after Nathan's headshots: the pergola and the sign of the Stanley and Karen Pigman College of
Engineering, Anderson Tower, the Ralph G. Anderson Building with its arcade, the Raymond Building and the brick court between them.
Drawing functions in metres on the map (middle at 38.033, -84.503). z: height of the ground at a point, floor: of the brick court."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from facades import *

TOWER = [(-225.2, 522.4), (-270.1, 481.6), (-254.3, 463.7), (-245.6, 472), (-241.1, 466.9), (-225.3, 480.6), (-222.6, 477.3), (-225, 475.5), (-221.4, 471.9), (-208.9, 482.3), (-212.5, 486.6), (-208.4, 489.8), (-211.7, 493.2), (-204.1, 499.3)]
RALPH = [(-182.4, 545.3), (-199.3, 530.4), (-180, 508.6), (-171.1, 516.4), (-128, 467.7), (-113.8, 480.1), (-151.5, 522.9), (-157.7, 517.5)]
RAYMOND = [(-165.9, 457.3), (-196.5, 492.8), (-222.8, 470.7), (-191.9, 435)]
WALKS = [[(-105, 488.8), (-111.5, 483.3), (-115.8, 487.8), (-151, 526.4)]]                      # low walls of brick along the lawn behind the arcade
BEDS = [[(-182.6, 483.5), (-181, 481.7), (-177.3, 485.1), (-179, 486.9)], [(-166, 489.1), (-164.3, 487.4), (-160.7, 490.8), (-162.3, 492.5)], [(-178.5, 478.5), (-176.9, 476.8), (-173.2, 480.2), (-174.9, 481.9)], [(-168.3, 473.4), (-173.4, 469), (-167.1, 461.8), (-162, 466.3)], [(-157.6, 479.7), (-156, 477.9), (-152.3, 481.3), (-154, 483)], [(-161.5, 484.3), (-159.8, 482.6), (-156.2, 486), (-157.8, 487.7)], [(-170.3, 494.2), (-168.7, 492.4), (-165, 495.8), (-166.7, 497.6)], [(-174.7, 499.3), (-173, 497.5), (-169.4, 500.9), (-171, 502.7)], [(-191.9, 501), (-197, 496.6), (-190.7, 489.4), (-185.6, 493.9)]]
DEEP = 5.                                      # how far walls go down, since the ground falls away to the west


def tower(z0, fine=True):
    """Anderson Tower: a frame of concrete with panels of brick between its uprights, and narrow windows beside them."""
    m = Mesh(); H, storey = 27.4, 3.9
    for w in walls(m, TOWER, z0):
        n = max(1, round(w.L / 3.7)); bay = w.L / n
        if w.L < 3: w.quad(0, w.L, -DEEP, H, UK_BRICK); continue
        w.quad(0, w.L, -DEEP, 1.0, CONCRETE, .12); w.quad(0, w.L, 1., H - 1.3, DARK, -.25)
        for k in range(n + 1): s = min(max(k * bay, .22), w.L - .22); w.block(s - .22, s + .22, -DEEP, H - .9, .55, CONCRETE, -.25)
        for f in range(int((H - 1.3) / storey)):
            b = 1.0 + f * storey; w.block(0, w.L, b + storey - .42, b + storey - .12, .16, CONCRETE, -.25)
            for k in range(n):
                c = (k + .5) * bay; half = bay / 2 - .22 - .52; w.block(c - half, c + half, b + .02, b + storey - .55, .20, UK_BRICK, -.25)
                if fine:
                    for x in (-1, 1):
                        u = c + x * (half + .26); w.quad(u - .21, u + .21, b + .5, b + storey - 1.0, GLASS, -.20); w.block(u - .26, u + .26, b + .02, b + .42, .06, CONCRETE, -.25); w.quad(u - .21, u + .21, b + 1.9, b + 1.96, DARK_METAL, -.18)
        w.block(0, w.L, H - 1.3, H, .35, CONCRETE, 0)
    roof(m, TOWER, z0 + H, WEATHERED); x, y = -240, 492; m.box(x - 6, x + 6, y - 4, y + 4, z0 + H - .9, z0 + H + 3.4, CONCRETE, WEATHERED); return m


def vault_(w, g, deep, spring):
    """The sides of an arch: brick below, pale stone where it curves."""
    r = list(shapely.geometry.polygon.orient(g).exterior.coords)
    for (u, v), (x, y) in zip(r, r[1:]): w.m.face([w.at(u, v), w.at(u, v, -deep), w.at(x, y, -deep), w.at(x, y)][::-1], PALE if (v + y) / 2 > spring - .01 else UK_BRICK)


def brick_hall(ring, z0, H, storeys, fine=True, doors=(), arcade=(), sill=PALE, mat=UK_BRICK):
    """A brick building. doors, arcade: which of its walls have tall glass doors, or a walk behind arches, along the ground."""
    m = Mesh(); W = walls(m, ring, z0); st = H / (storeys + .25)
    for i, w in enumerate(W):
        if w.L < 3.5: w.quad(0, w.L, -DEEP, H, UK_BRICK); continue
        holes = []
        if i in arcade:                                # round arches with rims of pale stone, dark brick below a band
            bay = w.L / max(1, round(w.L / 4.4)); n = round(w.L / bay); spring, r = 3.0, 1.45
            for k in range(n):
                g = arched((k + .5) * bay, 0, r * 2, spring, r, 14 if fine else 7); holes.append(g); vault_(w, g, 1.0, spring); w.ring(g, .34, .07, PALE, spring)
                if fine: w.block((k + .5) * bay + r + .02, (k + 1.5) * bay - r - .02 if k < n - 1 else w.L, 1.05, 1.17, .05, DARK_METAL, -1.); w.block((k + .5) * bay + r - .07, (k + 1.5) * bay - r + .07 if k < n - 1 else w.L, -DEEP, 1.05, .09, UK_BRICK, -1.05)
            w.quad(0, w.L, -2, st * 1.25, UK_BRICK, -3.6); [w.shape(shapely.box((k + .5) * bay - 1.0, 0, (k + .5) * bay + 1.0, 2.7), GLASS, -3.55) for k in range(0, n, 2)]; w.m.face([w.at(0, spring + r + .15, -3.6), w.at(w.L, spring + r + .15, -3.6), w.at(w.L, spring + r + .15, -1), w.at(0, spring + r + .15, -1)][::-1], PALE); w.m.face([w.at(0, .03, -3.6), w.at(0, .03, 0), w.at(w.L, .03, 0), w.at(w.L, .03, -3.6)], RED_WALK)
            w.pierced([], spring + r + .15, spring + r + .16, UK_BRICK, out=-1); first = 1
        elif i in doors:                                # a row of dark doors as tall as the floor
            bay = w.L / max(1, round(w.L / 3.0)); n = round(w.L / bay); first = 1
            for k in range(n): holes.append(w.window((k + .5) * bay, .12, 1.7, 3.5, DARK_METAL, GLASS, .38, (2, 3), sill=UK_BRICK, wide=.09))
        else: first = 0
        bay = w.L / max(1, round(w.L / 4.2)); n = round(w.L / bay)
        for f in range(first, storeys):
            for k in range(n):
                if fine is None: c = (k + .5) * bay; w.quad(c - .9, c + .9, f * st + 1.2, f * st + 3.25, GLASS, .03); w.quad(c - 1., c + 1., f * st + 1.05, f * st + 1.2, sill, .05); w.quad(c - .04, c + .04, f * st + 1.2, f * st + 3.25, DARK_METAL, .04); continue
                c = (k + .5) * bay; holes.append(w.window(c, f * st + 1.25, 1.75, 1.95, FRAME, GLASS, .26 if fine else .12, (2, 2) if fine else (1, 1), sill=sill, wide=.10)); w.block(c - 1.12, c + 1.12, f * st + 3.20, f * st + 3.48, .06, sill)
        if fine is not None:                           # uprights of brick between the windows, on a base of stone
            low = first * st + (.42 if first else 0)
            for k in range(n + 1): c = min(max(k * bay, .34), w.L - .34); w.block(c - .34, c + .34, low, H - .75, .17, mat)
            if not first: w.block(0, w.L, -DEEP, .72, .24, PALE)
        else:
            for k in range(n + 1): c = min(max(k * bay, .34), w.L - .34); w.block(c - .34, c + .34, 0, H - .75, .15, mat)
            w.quad(0, w.L, -DEEP, .7, PALE, .19)
        w.pierced(holes, -DEEP, H, mat); w.block(0, w.L, H - .75, H - .45, .26, PALE)
        for f in range(1, storeys) if fine is not None else (): w.block(0, w.L, f * st + .18, f * st + .38, .21, PALE)
    roof(m, ring, z0 + H, WEATHERED); r = random.Random(len(ring)); p = shapely.Polygon(ring).buffer(-4)
    for _ in range(14):
        q = np.array([r.uniform(p.bounds[0], p.bounds[2]), r.uniform(p.bounds[1], p.bounds[3])])
        if p.contains(shapely.Point(q)): a, b = r.uniform(.8, 2.2), r.uniform(.8, 1.8); m.box(q[0] - a, q[0] + a, q[1] - b, q[1] + b, z0 + H - .9, z0 + H + r.uniform(.3, 1.4), r.choice((PALE, DARK_METAL)))
    return m


def vault(m, x, y, z0, turn, wide=3.5, deep=4.8, tall=3.35, pairs=3, rise=1.75, fine=True):
    """One bay of the pergola: tapering concrete pillars under curved beams of dark steel, with slats across them. turn: heading of the way through."""
    t = math.radians(turn); f = np.array([math.sin(t), math.cos(t)]); r = np.array([f[1], -f[0]]); P = lambda u, v, h: (*(np.array([x, y]) + r * u + f * v), z0 + h); half = wide / 2 + .38; reach = half + .95; R = (reach * reach + rise * rise) / 2 / rise; top = tall + .62; base = math.sqrt(R * R - half * half)
    arc = lambda n, over=0.: [(u, top - base + math.sqrt((R + over) ** 2 - u * u)) for u in np.linspace(-reach, reach, n + 1)]
    for v in np.linspace(-deep / 2, deep / 2, pairs):
        for s in (-1, 1):
            lo, hi = (.46, .40), (.36, .30); c = s * half; q = lambda e, h: [P(c + a * e[0], v + b * e[1], h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A, B, C = q(lo, -.4), q(hi, tall), q((.30, .24), tall + .06)
            for k in range(4): j = (k + 1) % 4; m.face([A[k], A[j], B[j], B[k]], CONCRETE); m.face([B[k], B[j], C[j], C[k]], CONCRETE)
            m.face(C, CONCRETE)
            for w in (-.12, .12) if fine else (0,): tube(m, P(c + w, v, tall - .05), P(c + w * 1.6, v, top + .15), .10, .10, FRAME)           # the steel that carries the beam
            if fine: tube(m, P(c, v - .33 if v > 0 else v + .33, tall - .55), P(c, v - .42 if v > 0 else v + .42, tall - .55), .16, .16, FRAME)
        a = arc(18 if fine else 8); [tube(m, P(p[0], v, p[1]), P(q_[0], v, q_[1]), .17, .17, FRAME) for p, q_ in zip(a, a[1:])]
        if fine: b = [(u, h - .30) for u, h in a[2:-2]]; [tube(m, P(p[0], v, p[1]), P(q_[0], v, q_[1]), .07, .07, FRAME) for p, q_ in zip(b, b[1:])]; [tube(m, P(p[0], v, p[1] - .30), P(p[0], v, p[1]), .05, .05, FRAME) for p in a[2:-2:2]]
    e = deep / 2 + .55
    for u, h in arc(13 if fine else 7, .14): tube(m, P(u, -e, h), P(u, e, h), .09, .09, SLAT)
    for s in (-1, 1): u, h = arc(2)[0 if s < 0 else -1]; tube(m, P(u, -e, h + .02), P(u, e, h + .02), .20, .20, FRAME)


def pergola(z0, at=(-216.5, 526.5), fine=True):
    """The pergola and, before it, the wall with the name of the college."""
    m = Mesh(); x, y = at; vault(m, x, y, z0, 268, fine=fine); vault(m, x - 3.2, y - 8.6, z0 - .1, 232, wide=3.2, deep=5.2, tall=2.9, fine=fine); vault(m, x - 11, y + 2.8, z0 - .1, 288, wide=3.1, deep=4.6, tall=2.9, fine=fine)
    return m


def sign(z0, a=(-211.2, 520.6), b=(-209.2, 526.0 - 1.2), fine=True):
    """The brick wall with a panel of pale stone and the name cut into it. Its front looks to the right of a -> b."""
    m = Mesh(); a, b = np.array(a), np.array(b); d = (b - a) / np.hypot(*(b - a)); L = 5.4; mid = (a + b) / 2; a, b = mid - d * L / 2, mid + d * L / 2; o = np.array([d[1], -d[0]]); ring = [tuple(p) for p in (a, b, b - o * .5, a - o * .5)]; m.prism(ring, z0 - .5, z0 + 1.22, UK_BRICK)
    w = Wall(m, a, b, z0); q = [tuple(p) for p in (a - d * .08 + o * .08, b + d * .08 + o * .08, b + d * .08 - o * .58, a - d * .08 - o * .58)]; m.prism(q, z0 + 1.22, z0 + 1.34, PALE, bottom=True); w.block(.35, L - .35, .22, 1.05, .05, PALE); F = "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf"
    w.text("STANLEY and KAREN PIGMAN", L / 2, .72, .19, DARK, .058, F, 1.05); w.text("COLLEGE OF ENGINEERING", L / 2, .42, .125, DARK, .058, F, 1.1)
    if fine:                                           # hoops for bicycles before it
        for k in range(4):
            c = a + d * (.6 + k * .75) + o * 1.5; P = [(*(c + d * .28 * u), z0 + h) for u, h in [(-1, 0), (-1, .55)] + [(-math.cos(t), .55 + .28 * math.sin(t)) for t in np.linspace(.4, math.pi - .4, 5)] + [(1, .55), (1, 0)]]; [tube(m, p, r, .045, .045, DARK) for p, r in zip(P, P[1:])]
    return m


def beds(z0, fine=True):
    """Raised beds of brick with stone caps in the court."""
    m = Mesh()
    for ring in BEDS:
        p = shapely.geometry.polygon.orient(shapely.Polygon(ring)); i = p.buffer(-.32, join_style=2); R = list(p.exterior.coords); I = list(shapely.geometry.polygon.orient(i).exterior.coords)
        for a, b in zip(R, R[1:]): m.face([(*a, z0 - .3), (*b, z0 - .3), (*b, z0 + .50), (*a, z0 + .50)], UK_BRICK)
        for h, mat, g in ((.58, WARM, p.buffer(.04, join_style=2).difference(i)), (.42, TURF, i)):
            for t in triangles(g): f = [(*q, z0 + h) for q in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)
        O = list(shapely.geometry.polygon.orient(p.buffer(.04, join_style=2)).exterior.coords); [m.face([(*a, z0 + .48), (*b, z0 + .48), (*b, z0 + .58), (*a, z0 + .58)], WARM) for a, b in zip(O, O[1:])]
    return m


def green(z0):
    """Where low evergreens grow in the beds: [(x, y, yaw, size, height)]."""
    r = random.Random(3); out = []
    for ring in BEDS:
        i = shapely.Polygon(ring).buffer(-.55, join_style=2); x0, y0, x1, y1 = i.bounds
        for _ in range(int(i.area * 9)):
            q = shapely.Point(r.uniform(x0, x1), r.uniform(y0, y1))
            if i.contains(q): out.append((q.x, q.y, r.uniform(0, 360), r.uniform(.55, 1.15), z0 + .36))
    return out


def yew(k, n=52):
    """A low evergreen made of many small sprays of leaves around a dark heart."""
    m = Mesh(); r = random.Random(k); bush(m, 0, 0, 0, .27, .25, r)
    for _ in range(n):
        t, e = r.uniform(0, TAU), math.asin(r.uniform(.05, 1)); o = np.array((math.cos(t) * math.cos(e), math.sin(t) * math.cos(e), math.sin(e))); p = o * (.30, .30, .31) * r.uniform(.8, 1.1); s = np.cross(o, (0, 0, 1.)) + np.array([r.uniform(-.4, .4) for _ in range(3)]); s /= np.linalg.norm(s); u = o + np.array([r.uniform(-.5, .5) for _ in range(3)]); u /= np.linalg.norm(u); l, w = r.uniform(.10, .17), r.uniform(.035, .055)
        m.add([tuple(p - s * w), tuple(p + s * w), tuple(p + u * l)], [tuple(o)] * 3, [(0, 1, 2), (0, 2, 1)], HEDGE)
    return m


def paved(m, shape, z, lift, mat, cell=3.):
    """A pavement that follows the ground. z: its height at a place."""
    x0, y0, x1, y1 = shape.bounds
    for i in np.arange(x0, x1, cell):
        for j in np.arange(y0, y1, cell):
            c = shape.intersection(shapely.box(i, j, i + cell, j + cell))
            for g in getattr(c, "geoms", [c]):
                if g.geom_type != "Polygon" or g.area < .01: continue
                for t in triangles(g): f = [(*p, z(*p) + lift) for p in t]; m.face(f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))[2] > 0 else f[::-1], mat)
    return m


def bare(shape):
    """No blades of grass grow here: marks the place in the map of ground kinds, which make.py's step `paths` has drawn."""
    from data import P, WORK
    from PIL import Image, ImageDraw
    q = P["near"]; im = Image.open(WORK + "/kind.png"); k = im.width / q["size_m"]; d = ImageDraw.Draw(im)
    for g in getattr(shape, "geoms", [shape]): d.polygon([((x - q["x"]) * k, (q["y"] - y) * k) for x, y in g.exterior.coords], fill=6)
    im.save(WORK + "/kind.png", optimize=True)


def bin_(fine=True): m = Mesh(); m.lathe([(.28, 0), (.30, .85), (.32, .86), (.32, .95), (.22, 1.05), (0, 1.07)], 12, DARK); return m


NEAR = {"CRMS": (13, 3), "ASTeCC": (15, 4), "Grehan Journalism Building": (11, 3), "Miller Hall": (12.5, 3), "Engineering Annex": (12.5, 3), "Ezra Gillis Building": (8, 2), "Gatton College of Business": (14, 3), "McVey Hall": (13.5, 3), "White Hall Classroom Building": (12.8, 3), "Pence Hall": (12.7, 3)}


def engineering(kit):
    """Puts the engineering corner where it stands, with `kit`, the names a place script has. Returns the trees around it."""
    k = kit; world, many, z, load, name, rail, sheet = (k[n] for n in ("world", "many", "z", "load", "name", "rail", "sheet")); B = load("building"); floor = 297.55
    def building(file, ring, big, small, g=floor): world(file, big, reach=8, n=16, ground=g); k["AREAS"].append([[round(v, 1) for v in p] for p in ring]); k["OUT"][-1]["lite"] = k["finish"](k_center(small, k["OUT"][-1]["at"][0]), file + "-lite", reach=8, n=12, ground=g)
    def k_center(m, at): m.v = [(x - at[0], y - at[1], *r) for x, y, *r in m.v]; return m
    building("anderson-tower", TOWER, tower(296.7), tower(296.7, False), 293.5); building("anderson-hall", RALPH, brick_hall(RALPH, floor, 14.3, 3, doors=(1, 3), arcade=(5,)), brick_hall(RALPH, floor, 14.3, 3, False, doors=(1, 3), arcade=(5,)))
    building("raymond-hall", RAYMOND, brick_hall(RAYMOND, floor, 12.5, 3, doors=(0,)), brick_hall(RAYMOND, floor, 12.5, 3, False, doors=(0,)))
    halls = [Mesh(), Mesh()]
    for a in B:
        if name(a) not in NEAR or a["g"].geom_type != "Polygon": continue
        H, st = NEAR[name(a)]; ring = list(a["g"].simplify(.8).exterior.coords)[:-1]; ring = [(p[0], p[1]) for p in ring]; low = float(np.percentile([z(*p) for p in ring], 40)); q = brick_hall(ring, low, H, st, False if (close := math.hypot(a["g"].centroid.x + 170, a["g"].centroid.y - 490) < 100) else None, mat=DARK_BRICK if name(a) in ("ASTeCC", "Gatton College of Business") else UK_BRICK); m = halls[0 if close else 1]; m.i += [i + len(m.v) for i in q.i]; m.v += q.v; k["AREAS"].append([[round(v, 1) for v in p] for p in ring])
    world("halls-near", halls[0], longest=30, reach=6, n=8); world("halls-far", halls[1], reach=6, n=8)
    m = pergola(z(-216.5, 526.5) + .12); s = sign(z(-210.2, 522.7) + .05); m.i += [i + len(m.v) for i in s.i]; m.v += s.v; world("pergola", m, n=32, reach=4)
    court = next(a["g"] for a in load("land_use") if a["class"] == "pedestrian" and name(a) == "" and a["g"].area > 2500 and a["g"].contains(shapely.Point(-190, 488)) or a["class"] == "pedestrian" and a["g"].distance(shapely.Point(-203, 500)) < 5)
    solid = shapely.union_all([shapely.Polygon(r) for r in (TOWER, RALPH, RAYMOND, *BEDS)]); plaza = shapely.Polygon([(-204, 499.5), (-217, 513.6), (-226.5, 524), (-224, 536), (-216, 540), (-206, 541), (-199, 533), (-199.2, 530.4), (-190, 519)]); floor_ = court.union(plaza).buffer(.3, join_style=2).difference(solid.buffer(-.1))
    m = paved(Mesh(), floor_, z, .07, RED_WALK); world("brick-court", m, n=12, reach=5, longest=9, yaw=-41.5)
    strip_ = shapely.Polygon([(-151.5, 522.9), (-113.8, 480.1), (-111.7, 483.4), (-115.8, 487.6), (-150.8, 526.2), (-153.5, 527.5)]).difference(solid); m = paved(Mesh(), strip_, z, .12, PALE); world("arcade-walk", m, n=12, reach=4, longest=9)
    bare(floor_.union(strip_).buffer(1.2)); m = beds(floor); world("court-beds", m, n=20, reach=4)
    m = Mesh()
    for w in WALKS:
        for a, b in zip(w, w[1:]):
            L = math.dist(a, b); n = max(1, round(L / 4.5))
            for i in range(n): p, q = (tuple(a[c] + (b[c] - a[c]) * t for c in (0, 1)) for t in (i / n, (i + 1) / n)); h = max(z(*p), z(*q)) + .52; rail(m, p, q, h - 1.6, h, .46, UK_BRICK); rail(m, p, q, h, h + .07, .56, PALE)
    world("lawn-walls", m, n=16, reach=4)
    G = [(x, y, w, s, h - z(x, y)) for x, y, w, s, h in green(floor)]
    for i in range(3): many(f"yew-{i}", G[i::3], yew(i), n=16, reach=2)
    many("litter-bin", [(-168.8, 510.4, 0, 1, .07), (-143.2, 482.6, 0, 1, .07)], bin_(), n=16, reach=2)
    T = [(-233, 531, 15, 13), (-238, 547, 12, 10), (-227, 549, 10, 8), (-248, 527, 13, 11), (-128, 521, 15, 13), (-114, 505, 13, 11), (-103, 492, 12, 10), (-142, 540, 12, 10)]
    mid = lambda r: tuple(np.mean(r, 0)); locust = [(*mid(r), 7.4, 5.2) for r in BEDS if shapely.Polygon(r).area < 20] + [(-170.4, 466, 7, 5), (-165.4, 468.6, 7, 5), (-193.6, 496.6, 7.6, 5.4), (-188.6, 493.3, 7.2, 5)]
    return dict(floor=floor, off=floor_.union(strip_).buffer(1), plants=dict(grove=[[round(x, 2), round(y, 2), h, w, round(z(x, y), 2)] for x, y, h, w in T] + [[round(x, 2), round(y, 2), h, w, floor + .3] for x, y, h, w in locust], clear=[[[round(a, 1), round(b, 1)] for a, b in g.exterior.coords[:-1]] for g in (floor_.buffer(2).convex_hull.simplify(1), strip_.buffer(1.5).simplify(.3))]))
