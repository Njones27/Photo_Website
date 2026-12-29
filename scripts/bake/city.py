"""Buildings as blocks with walls and roofs of a kind, and what the ground is made of, from Overture Maps outlines."""
import math, zlib
from dataclasses import dataclass
import numpy as np
import shapely
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

PLAIN, BRICK, STONE, CONCRETE, GLASS, METAL, WOOD = range(7)
FLAT, EDGED, GABLED, HIPPED, PYRAMID, DOME, CONE = range(7)
WALLS = {"brick": BRICK, "stone": STONE, "sandstone": STONE, "limestone": STONE, "marble": STONE, "concrete": CONCRETE, "cement_block": CONCRETE, "plaster": PLAIN, "stucco": PLAIN, "glass": GLASS, "metal": METAL, "wood": WOOD, "timber_framing": WOOD, "clapboard": WOOD, "vinyl": WOOD}
ROOFS = {"flat": EDGED, "gabled": GABLED, "saltbox": GABLED, "gambrel": GABLED, "hipped": HIPPED, "half_hipped": HIPPED, "mansard": HIPPED, "pyramidal": PYRAMID, "dome": DOME, "onion": DOME, "round": DOME, "conical": CONE, "cone": CONE, "spire": CONE}
PAINT = {PLAIN: [(196, 188, 172), (182, 176, 164), (206, 200, 188)], BRICK: [(138, 94, 76), (122, 82, 68), (154, 114, 94), (108, 78, 68), (168, 134, 112), (146, 104, 84)], STONE: [(194, 184, 164), (180, 170, 150), (204, 197, 182)],
         CONCRETE: [(170, 166, 158), (154, 150, 143), (186, 180, 170)], GLASS: [(88, 104, 116), (72, 88, 102), (108, 120, 128), (82, 94, 98)], METAL: [(148, 152, 156), (124, 130, 136)], WOOD: [(212, 206, 194), (184, 178, 160), (148, 156, 160), (160, 124, 100), (198, 188, 164)]}
HOUSES = ("house", "detached", "semidetached_house", "bungalow", "cabin", "farm", "terrace", "residential"); SHEDS = ("garage", "garages", "shed", "carport", "roof", "shelter", "kiosk", "hut")
WIDTH = dict(motorway=13, trunk=12, primary=13, secondary=11, tertiary=10, residential=8.5, unclassified=7, living_street=7, service=4.5, pedestrian=6, footway=2.2, steps=3, cycleway=2.6, path=1.8, track=2.8, bridleway=1.8, unknown=4)


@dataclass
class Block:
    shape: object           # outline in metres from the center, no holes
    bottom: float           # metres above sea level
    top: float              # with the roof
    wall: int = PLAIN
    roof: int = EDGED
    rise: float = 0.        # height of the roof alone
    ridge: float = 0.       # degrees from north
    paint: tuple = None     # wall and roof colors, 0..1 as on a screen
    cover: tuple = None
    plain: bool = False     # no windows to light at dusk
    lit: bool = False       # floodlit after dark
    storey: float = 0.


def polygons(wkb, area):
    g = shapely.transform(shapely.from_wkb(bytes(wkb)), lambda c: np.column_stack(area.xy(c[:, 1], c[:, 0])))
    return [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == "Polygon"]


def water(rows, area): return [p for r in rows for p in polygons(r["shape"], area)]


def solid(p):
    """Outlines without holes: courtyards worth seeing are kept by cutting the building in two through them."""
    hole = max((shapely.Polygon(i) for i in p.interiors), key=lambda h: h.area, default=None)
    if hole is None or hole.area < 300: return [shapely.Polygon(p.exterior)]
    x, (a, b, c, d) = hole.centroid.x, p.bounds; p = shapely.Polygon(p.exterior, [i for i in p.interiors if shapely.Polygon(i).area >= 300])
    return [q for side in (shapely.box(a - 1, b - 1, x, d + 1), shapely.box(x, b - 1, c + 1, d + 1)) for g in shapely.get_parts(p.intersection(side)) if g.geom_type == "Polygon" and g.area > 5 for q in solid(g)]


def dice(p, salt=0):        # 0..1, always the same for the same building
    c = p.centroid; return zlib.crc32(f"{c.x:.0f},{c.y:.0f},{salt}".encode()) / 2 ** 32


def tint(text):
    if not text: return None
    from PIL import ImageColor
    try: c = np.array(ImageColor.getrgb(text)[:3], float); return c * .75 + c.mean() * .25      # tags name pure colors, paint is duller
    except ValueError: return None


def guess_wall(p, h, r, near):
    """Wall kind where the map does not say: by use, size and height, then like the neighbors that are known."""
    kind, d = r.get("class"), dice(p, 1)
    if kind in SHEDS: return METAL if d < .3 else PLAIN
    if h > 90: return GLASS if d < .55 else CONCRETE if d < .8 else STONE
    if near and d < .6: return near[int(dice(p, 2) * len(near))]
    if kind in ("church", "cathedral", "government", "library", "museum", "courthouse", "monument", "university"): return STONE if d < .65 else BRICK
    if kind in ("warehouse", "industrial", "hangar", "factory") or p.area > 4000 and h < 14: return METAL if d < .5 else CONCRETE
    if h > 32: return GLASS if d < .36 else CONCRETE if d < .66 else STONE if d < .84 else BRICK
    if h > 15: return BRICK if d < .3 else STONE if d < .62 else CONCRETE if d < .84 else GLASS
    if kind in HOUSES or p.area < 350: return BRICK if d < .62 else WOOD if d < .9 else PLAIN
    return BRICK if d < .5 else CONCRETE if d < .75 else PLAIN


def blocks(b):
    """b is the running bake. -> list of Block, the most visible first."""
    A, half = b.a, b.half; o = b.origin; frame = shapely.box(max(-half, o[0] - 8190), max(-half, o[1] - 8190), min(half, o[0] + 8190), min(half, o[1] + 8190)); parts = {}
    for r in b.ov["part"]: parts.setdefault(r["building_id"], []).append(r)
    stood = [shapely.Point(s["x"], s["y"]).buffer(4) for s in b.spots if s["_up"] < 5]
    marks = [(shapely.Point(*map(float, A.xy(m["lat"], m["lng"]))), m["clear_m"]) for m in b.models]        # these are drawn from their own files
    rows = []        # (outline, height, underside, source row, 0 no height, 1 has one, 2 part of a larger building)
    for r in b.ov["building"]:
        shape = max(polygons(r["shape"], A), key=lambda p: p.area, default=None)
        if shape is None or any(shape.distance(p) <= d and (shape.contains(p) or shape.centroid.distance(p) < d) for p, d in marks): continue
        mine = parts.get(r["id"], []); cover = 0
        for p in mine:
            for g in polygons(p["shape"], A):
                h = p["height"] or (p["num_floors"] and p["num_floors"] * 3.5); cover += g.area * (not p["min_height"])
                if h: rows.append((g, h, p["min_height"] or 0, {**p, "class": r["class"], **{k: p[k] or r[k] for k in ("facade_material", "facade_color")}}, 2))
        if cover > shape.area * .6: continue      # fully described by its parts
        h = r["height"] or (r["num_floors"] and r["num_floors"] * 3.4)
        if not h and any(shape.intersects(q) for q in stood): continue      # an outline with no height where the camera stood: a memorial, not a building
        if mine: h = min([p["height"] for p in mine if p["height"] and not p["min_height"]] + [h or 12, 20]); r = {**r, "roof_shape": None, "roof_height": None}
        rows.append((shape, h, r["min_height"] or 0, r, 1 if h else 0))
    known = [r for r in rows if r[4] == 1 and r[1] < 40]; tree = known and cKDTree([r[0].centroid.coords[0] for r in known])
    clad = [r for r in rows if r[3]["facade_material"] in WALLS]; clads = clad and cKDTree([r[0].centroid.coords[0] for r in clad])
    out, low = [], []
    for g, h, under, r, real in rows:
        at = g.centroid.coords[0]
        if not real:            # like its neighbors; one that stands alone in a park is a low pavilion
            near = [known[i][1] for d, i in zip(*tree.query(at, k=min(9, len(known)))) if d < 150] if len(known) > 1 else []
            h = float(np.median(near)) if near and g.area > 60 else 4.5
        least = 1 if real == 2 else 25      # parts of landmarks matter even when small, such as columns
        if not frame.intersects(g) or g.area < least: continue
        g = max((p for p in shapely.get_parts(g.intersection(frame)) if p.geom_type == "Polygon"), key=lambda p: p.area, default=None)
        if g is None or g.area < least: continue
        near = [WALLS[clad[i][3]["facade_material"]] for d, i in zip(*clads.query(at, k=min(6, len(clad)))) if d < 120] if len(clad) > 1 and real < 2 else []
        wall = WALLS.get(r["facade_material"]); wall = guess_wall(g, h, r, near) if wall is None else wall
        (low if h < 25 and real < 2 and not under and r["roof_shape"] in (None, "flat", "gabled", "hipped", "skillion", "gambrel") else out).append((g, h, under, r, real, wall))
    # rowhouses and other touching low buildings of like height become one block; those that stand free keep their own roof
    bins = {}
    for q in low: bins.setdefault(round(q[1] / 3), []).append(q)
    for v in bins.values():
        joined = shapely.get_parts(shapely.union_all([q[0].buffer(.6, join_style="mitre") for q in v])); home = shapely.STRtree(joined).query([q[0].representative_point() for q in v], predicate="within"); inside = {}
        for i, j in home.T: inside.setdefault(j, []).append(v[i])
        for j, qs in inside.items():
            if len(qs) == 1: out.append(qs[0]); continue
            big = max(qs, key=lambda q: q[0].area); walls = np.bincount([q[5] for q in qs], weights=[q[0].area for q in qs]); out.append((joined[j].buffer(-.6, join_style="mitre"), float(np.median([q[1] for q in qs])), 0, {**big[3], "roof_shape": "flat", "roof_height": None}, 1, int(walls.argmax())))
    res = []
    for g, h, under, r, real, wall in out:
        want = ROOFS.get(r["roof_shape"])
        for p in [s for p in shapely.get_parts(g) if p.geom_type == "Polygon" for s in solid(p)]:
            if p.area < 40 and h < 30 and real < 2 or h - under < .6: continue
            p = p.simplify(.3 if real == 2 else .5 if h > 60 or want in (DOME, CONE, PYRAMID) else 1.2)
            if p.geom_type != "Polygon" or p.is_empty or len(p.exterior.coords) < 4: continue
            roof, rise, ridge, box = want, r["roof_height"] or 0, 0., p.minimum_rotated_rectangle
            if box.geom_type != "Polygon": continue
            boxy = p.area / max(box.area, 1); c = np.array(box.exterior.coords); e = [np.hypot(*(c[k + 1] - c[k])) for k in (0, 1)]; long, short = max(e), min(e); v = (c[1] - c[0]) if e[0] >= e[1] else (c[2] - c[1])
            if roof is None: roof = (GABLED if dice(p, 3) < .58 else HIPPED) if real < 2 and boxy > .74 and h < 12 and p.area < 420 and short > 4 and r.get("class") not in ("roof", "carport", "garages", "kiosk") else EDGED if h > 5 and real < 2 else FLAT
            if roof in (GABLED, HIPPED):
                if boxy < .72 or real == 2 and boxy < .9: roof, rise = EDGED, 0
                else:
                    p = box; rise = min(rise or min(max(short * .27, 1.4), 4.5), h * .6); ridge = math.degrees(math.atan2(*v)) % 180
                    if (r.get("roof_direction") is not None) and long / short < 1.6: ridge = (r["roof_direction"] + 90) % 180
            elif roof in (PYRAMID, CONE, DOME): rise = min(rise or min(short / 2, h - under), h - under)
            else: rise = 0
            p = shapely.geometry.polygon.orient(p); c = np.array(p.exterior.coords)
            if len(c) > 256: p = p.simplify(2); c = np.array(p.exterior.coords)
            land = float(np.min(b.at(b.A, c[:, 0], c[:, 1]))); q = Block(p, land + under - (0 if under else 1.5), land + h, wall, roof, rise, ridge)
            q.plain = roof in (PYRAMID, DOME, CONE) and rise > .8 * (h - under) or 2 * p.area / p.length < 3 or r.get("class") in SHEDS or h < 2.6       # spires, walls, columns and sheds
            q.lit = r.get("class") in ("government", "cathedral", "monument", "capitol") and h > 15
            if r["num_floors"] and not under: q.storey = float(np.clip((h - rise) / r["num_floors"], 2.5, 6))
            shades = PAINT[wall]; own = tint(r["facade_color"]); q.paint = tuple((shades[int(dice(p, 4) * len(shades))] if own is None else np.clip(own, 40, 225)) * np.array(.92 + .16 * dice(p, 5)) / 255); q.cover = tint(r["roof_color"]); res.append(q)
    img = b.photo(-b.half, b.half, b.size, 4096); n = len(img)
    for q in res:           # roof color from the aerial photo; towers lean in it, so they stay closer to a plain gray
        x, y = q.shape.representative_point().coords[0]; j, i = int((x + b.half) / b.size * n), int((b.half - y) / b.size * n); c = np.median(img[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2].reshape(-1, 3), 0).astype(float)
        if q.cover is not None: c = q.cover
        lum = max(c.mean(), 1); c = c * (np.clip(lum, 62, 190) / lum); c = (c * .8 + c.mean() * .2) * [1.02, 1., .95]; t = np.clip((q.top - q.bottom - 25) / 60, 0, .75) * (q.cover is None); q.cover = tuple((c * (1 - t) + np.array([146, 143, 138]) * t) / 255)
    res.sort(key=lambda q: -(q.top - q.bottom + 4) * math.sqrt(q.shape.area)); print(f"buildings: {len(rows)} outlines, {sum(r[4] > 0 for r in rows) / max(len(rows), 1):.0%} with a real height, {len(clad)} with known walls, {len(res)} blocks, roofs {np.bincount([q.roof for q in res], minlength=7)}"); return res


def pack(blocks, b):
    colors = np.array([q.paint for q in blocks] + [q.cover for q in blocks]); k = min(200, len(colors)); centers, idx = kmeans2(colors, k, seed=3, minit="++"); out = bytearray(); N = len(blocks); short = lambda v, t: np.array([v], t).tobytes()
    for i, q in enumerate(blocks):
        c = np.round((np.array(q.shape.exterior.coords)[:-1] - b.origin) * 4).astype("<i2")
        if len(c) != 4 and q.roof in (GABLED, HIPPED): q.roof, q.rise = EDGED, 0
        if q.roof >= GABLED and q.rise < .1: q.roof, q.rise = FLAT, 0
        assert 3 <= len(c) <= 255
        out += bytes([len(c), int(idx[i]), int(idx[N + i]), q.wall, q.roof, round(q.ridge * 256 / 180) % 256 if q.roof in (GABLED, HIPPED) else 0, q.plain | q.lit << 1, round(q.storey * 10)])
        out += short(round((q.bottom - b.base) * 10), "<i2") + short(max(round((q.top - q.bottom) * 10), 1), "<u2") + short(round(q.rise * 10), "<u2") + bytes([255, 0]) + c.tobytes()
    return bytes(out), dict(count=N, bytes=len(out), **(dict(origin=b.origin) if any(b.origin) else {}), palette=[[round(float(v), 4) for v in np.clip(c, 0, 1) ** 2.2] for c in centers])


def surfaces(b):
    """Outlines with what they are made of: 1 grass, 3 sand, 4 bare soil, 5 rock, 6 pavement. Forest and most grass come from the aerial photos."""
    A, res = b.a, []; say = {"sand": 3, "beach": 3, "shingle": 5, "bare_rock": 5, "rock": 5, "stone": 5, "scree": 5}; ground = {"sand": 3, "dirt": 4, "earth": 4, "unpaved": 4, "gravel": 4, "asphalt": 6, "concrete": 6, "paved": 6, "paving_stones": 6}
    for r in b.ov["land"]:
        k = say.get(r["class"]) or say.get(r["subtype"])
        if k: res += [(p, k) for p in polygons(r["shape"], A)]
    for r in b.ov["use"]:
        k = {"bunker": 3, "beach": 3, "pedestrian": 6, "plaza": 6, "parking": 6, "runway": 6, "taxiway": 6, "apron": 6, "helipad": 6}.get(r["class"]) or (ground.get(r["surface"]) if r["class"] not in ("park", "residential", "commercial", "retail") else None)
        if k is None and (r["class"] in ("grass", "park", "fairway", "green", "tee", "rough", "golf_course", "cemetery", "meadow", "garden", "airport", "airfield", "grassland") or r["class"] == "pitch" and r["surface"] in (None, "grass")): k = 1
        if k: res += [(p, k) for p in polygons(r["shape"], A)]
    roads = [r for r in b.ov["road"] if not r["tunnel"]]
    if roads:
        g = shapely.transform(shapely.from_wkb([bytes(r["shape"]) for r in roads]), lambda c: np.column_stack(A.xy(c[:, 1], c[:, 0])))
        for p, r in zip(shapely.buffer(g, [(4 if r["subtype"] == "rail" else WIDTH.get(r["class"], 6)) / 2 for r in roads], quad_segs=2, cap_style="flat"), roads):
            soft = r["subtype"] == "rail" or r["surface"] in ("unpaved", "gravel", "dirt") or r["class"] in ("path", "track", "bridleway") and r["surface"] is None; res += [(q, 4 if soft else 6) for q in shapely.get_parts(p) if q.geom_type == "Polygon" and not q.is_empty]
    return res
