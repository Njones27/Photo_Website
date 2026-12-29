"""Buildings as simple blocks with heights, from Overture Maps outlines."""
import math
from dataclasses import dataclass
import numpy as np
import shapely
from shapely import affinity
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree


@dataclass
class Block:
    shape: object           # outline in metres from the center, no holes
    bottom: float           # metres above sea level
    top: float
    taper: int = 255        # size of the top outline: 255 straight walls, 0 a point
    color: tuple = None
    plain: bool = False     # no windows to light at dusk


def polygons(wkb, area):
    g = shapely.transform(shapely.from_wkb(bytes(wkb)), lambda c: np.column_stack(area.xy(c[:, 1], c[:, 0])))
    return [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == "Polygon"]


def water(rows, area): return [p for r in rows for p in polygons(r[4], area)]


def solid(p):
    """Outlines without holes: courtyards worth seeing are kept by cutting the building in two through them."""
    hole = max((shapely.Polygon(i) for i in p.interiors), key=lambda h: h.area, default=None)
    if hole is None or hole.area < 300: return [shapely.Polygon(p.exterior)]
    x, (a, b, c, d) = hole.centroid.x, p.bounds; p = shapely.Polygon(p.exterior, [i for i in p.interiors if shapely.Polygon(i).area >= 300])
    return [q for side in (shapely.box(a - 1, b - 1, x, d + 1), shapely.box(x, b - 1, c + 1, d + 1)) for g in shapely.get_parts(p.intersection(side)) if g.geom_type == "Polygon" and g.area > 5 for q in solid(g)]


def blocks(b):
    """b is the running bake. -> list of Block, the most visible first."""
    A, half = b.a, b.half; frame = shapely.box(-half, -half, half, half); parts = {}
    for r in b.ov["part"]: parts.setdefault(r[1], []).append(r)
    stood = [shapely.Point(s["x"], s["y"]).buffer(4) for s in b.spots if s["_up"] < 5]
    rows = []        # (outline, height, underside, roof height, roof shape, has a real height)
    for r in b.ov["building"]:
        shape = max(polygons(r[-2], A), key=lambda p: p.area, default=None)
        if shape is None: continue
        mine = parts.get(r[0], []); cover = 0
        for p in mine:
            for g in polygons(p[-2], A):
                h = p[3] or (p[5] and p[5] * 3.5); cover += g.area * (not p[4])
                if h: rows.append((g, h, p[4] or 0, p[7] or 0, p[8], 2))
        if cover > shape.area * .6: continue      # fully described by its parts
        h = r[3] or (r[5] and r[5] * 3.4)
        if not h and any(shape.intersects(q) for q in stood): continue      # an outline with no height where the camera stood: a memorial, not a building
        if mine: h = min([p[3] for p in mine if p[3] and not p[4]] + [h or 12, 20])
        rows.append((shape, h, r[4] or 0, 0 if mine else r[7] or 0, None if mine else r[8], bool(h)))
    known = [r for r in rows if r[5] == 1 and r[1] < 40]; tree = cKDTree([r[0].centroid.coords[0] for r in known])
    out, low = [], []
    for g, h, under, roof, kind, real in rows:
        if not real:            # like its neighbors; one that stands alone in a park is a low pavilion
            near = [known[i][1] for d, i in zip(*tree.query(g.centroid.coords[0], k=min(9, len(known)))) if d < 150]
            h = float(np.median(near)) if near and g.area > 60 else 4.5
        least = 1 if real == 2 else 25      # parts of landmarks matter even when small, such as columns
        if not frame.intersects(g) or g.area < least: continue
        g = max((p for p in shapely.get_parts(g.intersection(frame)) if p.geom_type == "Polygon"), key=lambda p: p.area, default=None)
        if g is None or g.area < least: continue
        (low if h < 25 and real < 2 and not under and kind in (None, "flat", "gabled", "hipped", "skillion", "gambrel") else out).append((g, h, under, roof, kind, real))
    # rowhouses and other touching low buildings of like height become one block
    bins = {}
    for g, h, *_ in low: bins.setdefault(round(h / 3), []).append((g, h))
    for k, v in bins.items():
        for g in shapely.get_parts(shapely.union_all([p.buffer(.6, join_style="mitre") for p, _ in v])): out.append((g.buffer(-.6, join_style="mitre"), float(np.median([h for _, h in v])), 0, 0, None, 1))
    res = []
    for g, h, under, roof, kind, real in out:
        for p in [s for p in shapely.get_parts(g) if p.geom_type == "Polygon" for s in solid(p)]:
            if p.area < 40 and h < 30 and real < 2: continue
            p = p.simplify(.3 if real == 2 else .5 if h > 60 or kind else 1.2)
            if p.geom_type != "Polygon" or p.is_empty or len(p.exterior.coords) < 4: continue
            p = shapely.geometry.polygon.orient(p); c = np.array(p.exterior.coords); land = float(np.min(b.at(b.A, c[:, 0], c[:, 1]))); foot = land + under - (0 if under else 1.5); top = land + h
            if kind in ("dome", "onion") :
                r = min(roof or h - under, h - under); straight = top - r; last = 1.
                if straight > foot + .5: res.append(Block(p, foot, straight))
                for i in range(4):          # a dome in four rings
                    a0, a1 = math.pi / 8 * i, math.pi / 8 * (i + 1); s0, s1 = math.cos(a0), math.cos(a1)
                    res.append(Block(affinity.scale(p, s0, s0, origin="centroid"), max(straight, foot) + r * math.sin(a0), max(straight, foot) + r * math.sin(a1), round(s1 / s0 * 255) if i < 3 else 60))
            elif kind in ("pyramidal", "cone", "spire", "conical"):
                r = min(roof or h - under, h - under)
                if top - r > foot + .5: res.append(Block(p, foot, top - r))
                res.append(Block(p, max(top - r, foot), top, 0))
            else: res.append(Block(p, foot, top))
    img = np.array(b.img.resize((4096, 4096), 3)).astype(float); n = len(img)
    for q in res:           # roof color from the aerial picture; towers lean in it, so they stay closer to a plain stone gray
        x, y = q.shape.representative_point().coords[0]; j, i = int((x + b.data / 2) / b.data * n), int((b.data / 2 - y) / b.data * n); c = np.median(img[max(i - 2, 0):i + 3, max(j - 2, 0):j + 3].reshape(-1, 3), 0)
        lum = max(c.mean(), 1); c = c * (np.clip(lum, 80, 190) / lum); c = (c * .55 + c.mean() * .45) * [1.03, 1., .94]; t = np.clip((q.top - q.bottom - 25) / 60, 0, .75); q.color = tuple((c * (1 - t) + np.array([150, 147, 141]) * t) / 255)
    stone = [shapely.Point(*map(float, b.a.xy(m["lat"], m["lng"]))) for m in b.marks.values() if m.get("plain")]
    for q in res: q.plain = q.taper < 255 or 2 * q.shape.area / q.shape.length < 3 or any(q.shape.distance(p) < 45 for p in stone)     # domes and spires, walls and columns, monuments
    res.sort(key=lambda q: -(q.top - q.bottom + 4) * math.sqrt(q.shape.area)); print(f"buildings: {len(rows)} outlines, {sum(r[5] > 0 for r in rows) / max(len(rows), 1):.0%} with a real height, {len(res)} blocks"); return res


def pack(blocks, b):
    centers, idx = kmeans2(np.array([q.color for q in blocks]) , 24, seed=3, minit="++"); out = bytearray()
    for q, k in zip(blocks, idx):
        c = np.round(np.array(q.shape.exterior.coords)[:-1] * 4).astype("<i2"); c = c[:255]
        out += bytes([len(c), int(k), q.taper, int(q.plain)]) + np.array([round((q.bottom - b.base) * 10)], "<i2").tobytes() + np.array([max(round((q.top - q.bottom) * 10), 1)], "<u2").tobytes() + c.tobytes()
    return bytes(out), dict(count=len(blocks), bytes=len(out), palette=[[round(float(v), 4) for v in np.clip(c, 0, 1) ** 2.2] for c in centers])
