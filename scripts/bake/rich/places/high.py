"""What a place marked `wide` gets. It is only ever seen from several hundred metres up, and nothing in it may point at the spot of a shoot, so everything here is spread evenly over the whole town:
cars on the streets, at the curbs and in the parking lots, and after dark the lamps along the streets. A place script is two lines: `from places.high import *` and `high()`."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *

EYE = P["spots"][0]; REACH = 2600                                             # metres before the camera where a car is still more than a pixel or two


def seen(x, y, spare=14):
    """Inside the widest picture any screen shows from up there."""
    dx, dy = x - EYE["x"], y - EYE["y"]; d = math.hypot(dx, dy); return d < REACH and max(abs(x), abs(y)) < P["size_m"] / 2 - 60 and abs((math.degrees(math.atan2(dx, dy)) - EYE["yaw"] + 540) % 360 - 180) < EYE["hfov"] / 2 + spare


def far_car(paint, lit=False):
    """A car as it looks from far above: a body, a cabin of glass and a painted roof."""
    m = Mesh(); m.box(-.9, .9, -2.3, 2.3, .28, .92, paint); y = [(-1.7, .92), (-1.15, 1.42), (.35, 1.42), (1.1, .92)]
    for (y0, h0), (y1, h1), mat in zip(y, y[1:], (GLASS, paint, GLASS)): m.face([(-.78, y0, h0), (.78, y0, h0), (.78, y1, h1), (-.78, y1, h1)], mat)
    for s in (-1, 1): m.face([(s * .78, -1.7, .92), (s * .78, 1.1, .92), (s * .78, .35, 1.42), (s * .78, -1.15, 1.42)][::s], GLASS)
    if lit: m.box(-.85, .85, 2.3, 3.0, .5, .95, LAMP)
    return m


def far_lamp():
    """A street lamp after dark. Its light is large enough to be seen from above."""
    m = Mesh(); m.box(-.09, .09, -.09, .09, 0, 8.4, DARK); m.box(-.6, .6, -.6, .6, 8.3, 9.1, LAMP, bottom=True); return m


def lots(I):
    """Rows of parking spaces, a third of them taken, in every mapped parking lot."""
    for a in I:
        for g in getattr(a["g"], "geoms", [a["g"]]) if a.get("class") == "parking" else ():
            if g.geom_type != "Polygon" or g.area < 260 or not seen(*g.centroid.coords[0]): continue
            q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; e = q[1] - q[0], q[3] - q[0]; u, v = (e if np.hypot(*e[0]) > np.hypot(*e[1]) else e[::-1]); L, W = np.hypot(*u), np.hypot(*v); u, v = u / L, v / W; inner = g.buffer(-2.2); shapely.prepare(inner); full = rnd.uniform(.12, .62)
            for row in np.arange(3, W - 2, 17.):
                for side, off in ((0, 0.), (180, 5.4)):
                    for s in np.arange(2, L - 1, 2.75):
                        if rnd.random() > full: continue
                        p = q[0] + u * s + v * (row + off)
                        if inner.contains(shapely.Point(p)): yield *p, (math.degrees(math.atan2(*v)) + side + rnd.uniform(-2, 2) + (180 if rnd.random() < .3 else 0)) % 360, .06


def even_fields():
    """Small spots of grass inside a bare field are a guess from the color of the soil, and drawn lawn makes them stand out. They become field again."""
    from PIL import Image; from scipy.ndimage import binary_dilation, find_objects, label; from scipy.signal import fftconvolve
    f = WORK + "/kind.png"; K = np.asarray(Image.open(f)).copy(); m = (P["near"]["size_m"] / len(K)) ** 2; lab, _ = label(K == 1); bare = np.isin(K, (4, 6))
    r = int(20 / m ** .5); y, x = np.ogrid[-r:r + 1, -r:r + 1]; wide = fftconvolve(bare.astype('f4'), (x * x + y * y <= r * r).astype('f4'), 'same') / (3.14 * r * r) > .45  # in or beside open ground, not a lawn between streets
    for k, s in enumerate(find_objects(lab), 1):
        s = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in s); a = lab[s] == k
        if a.sum() * m > 25000: continue
        rim = K[s][binary_dilation(a, iterations=2) & ~a]
        if len(rim) and np.isin(rim, (4, 6)).mean() > .85 and wide[s][a].mean() > .6: K[s][a] = 6 if (rim == 6).mean() > .5 else 4
    Image.fromarray(K).save(f, optimize=True)


def high(cars_=3000, few=900, dark=False, glow=None):
    """few: how many cars a phone draws. dark: head lights and street lamps. glow: [red, green, blue] of the light that each lamp throws on the street and the walls around it, where the evening is too bright for the drawn glow of the streets."""
    plants = {}
    even_fields()
    if CFG.get("forest"): import woods; woods.grow(); woods.reach_out(**CFG["forest"].get("hills", {})); woods.save()      # scanned crowns, also on the hills beyond the town
    I = load("infrastructure"); W = [a for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString" and not set(flags(a)) & {"is_bridge", "is_tunnel"}]; main = [a for a in W if a["class"] in ("primary", "secondary", "tertiary", "trunk", "motorway")]; side = [a for a in W if a["class"] in ("residential", "unclassified")]
    solid = shapely.union_all([g.buffer(.6) for _, p in blocks() if len(p) > 2 and seen(*p.mean(0)) for g in [Polygon(p)] if g.is_valid] + [Polygon(w["ring"]) for w in P.get("pools") or [] if len(w["ring"]) > 3 and Polygon(w["ring"]).is_valid]); shapely.prepare(solid); free = lambda p: seen(*p[:2]) and not solid.contains(shapely.Point(p[:2]))
    def lane(L, gap, off, share, h=.06):      # both ways, each on its own side
        for s in (1, -1):
            for x, y, w in along(L, gap, off * s, 1e9):
                if rnd.random() < share: x += rnd.uniform(-3, 3) * math.sin(math.radians(w)); y += rnd.uniform(-3, 3) * math.cos(math.radians(w)); yield x, y, w if s > 0 else w + 180, h
    moving = [p for p in [*lane(main, 26, 2.1, .30), *lane(side, 60, 1.8, .10)] if free(p)]; parked = [p for p in [*lots(I), *lane(side, 15, 3.6, .20)] if free(p)]; rnd.shuffle(moving); rnd.shuffle(parked)
    n = min(len(moving), cars_ // 3); S = moving[:n] + parked[:cars_ - n]; tag = lambda q: q; first = lambda p: math.hypot(p[0] - EYE["x"], p[1] - EYE["y"]); driving = set(moving[:n]); order = lambda L: [[round(x, 1), round(y, 1), round(w % 360), 1, h] for x, y, w, h in sorted(L, key=first)]
    rnd.shuffle(S); k = 0
    for j, (c, share) in enumerate(((WHITE, .32), (DARK, .30), (SILVER, .26), (RED, .12))):
        part = S[k:k + int(len(S) * share)]; k += len(part)
        for lit in (False, True) if dark else (False,):
            at = order([p for p in part if not dark or (p in driving) == lit]); m = round(few * len(at) / max(1, len(S)))
            if not at: continue
            f = finish(far_car(c, lit), f"far-car-{j}{'-lit' if lit else ''}", ground=0, n=16); OUT.extend(q for q in (dict(file=f, at=at[:m]), dict(file=f, at=at[m:], hd=True)) if q["at"])
    if dark:
        L = order([(x, y, w, 0) for x, y, w in spread([p for p in [*along(main, 48, 7, 1e9), *along(side, 62, 5.5, 1e9)] if free(p)], 30, 1500)]); f = finish(far_lamp(), "far-lamp", ground=0, n=16); OUT.extend((dict(file=f, at=L[:500]), dict(file=f, at=L[500:], hd=True)) if len(L) > 500 else (dict(file=f, at=L),))
        if glow: plants["rich"] = dict(lamps=[[round(x), round(y), 9, *glow, 34] for x, y, *_ in L])
    print(len(moving), "cars could drive,", len(parked), "could park,", len(S), "drawn"); done(plants=plants)
