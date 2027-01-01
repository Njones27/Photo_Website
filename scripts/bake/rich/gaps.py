"""The towers a city lacks: PLACE=seattle python3 gaps.py > places/seattle-towers.json
Where the map gives only a few parts of a tall building, or no part for its tallest piece, the bake kept its outline low. This finds those buildings and writes a block for each, at the height the map gives the whole. `towers` in a place's settings names the list for pack.py. HAND holds the ones whose true outline can be told from the parts around them, and SKIP what is no tower."""
import json, struct, sys
import numpy as np, shapely
from data import P, blocks, load
HAND = {"Amazon.com re:Invent": [[223.5, 358.8], [264.8, 358.8], [264.8, 402.2], [223.5, 402.2]]}
SKIP = {"Space Needle", "King Street Station", "Stadium Place", None}      # drawn by hand, a clock tower, a tall part that is there, and halls without a name

have = []
for r, p in blocks():
    if len(p) > 2: g = shapely.Polygon(p).buffer(0); have.append((g, *(v / 10 for v in struct.unpack("<HH", r[8:12])), r, p))
tree = shapely.STRtree([q[0] for q in have]); out = []
for b in load("building"):
    name, h, g = (b.get("names") or {}).get("primary"), b.get("height") or (b.get("num_floors") or 0) * 3.4, b["g"].buffer(0); c = g.centroid
    if h < 30 or name in SKIP or b.get("is_underground") or max(abs(c.x), abs(c.y)) > 3900: continue
    mine = [have[i] for i in tree.query(g) if have[i][0].intersection(g).area > .5 * have[i][0].area]; mass = shapely.union_all([q[0] for q in mine if q[2] > .6 * h]).area
    if mine and mass > .22 * g.area and max(q[2] for q in mine) > .6 * h: continue
    if name in HAND: body = shapely.Polygon(HAND[name])
    else:      # a tower over a wide base stands back from its edge
        body, share = g, 1 if g.area < 1500 or h < 65 else max(.42, 1500 / g.area); box = g.minimum_rotated_rectangle; s = share ** .5
        if share < 1: body = shapely.affinity.scale(box, s * (g.area / box.area) ** .5, s * (g.area / box.area) ** .5, origin=(c.x, c.y)).intersection(g)
    body = max(getattr(body.simplify(.6), "geoms", [body.simplify(.6)]), key=lambda q: q.area); ring = shapely.get_coordinates(shapely.geometry.polygon.orient(body, 1).exterior)[:-1]
    base = min((q[1] for q in mine), default=None); near = sorted(have, key=lambda q: q[0].distance(c) + (0 if q[3][3] == 4 and q[2] > 40 else 1e4))[0]
    if base is None: base = min(q[1] for q in sorted(have, key=lambda q: q[0].distance(c))[:4])
    out.append(dict(name=name, at=[[round(float(v) * 4) / 4 for v in q] for q in ring], base=base, height=round(h, 1), wall=4, colors=[near[3][1], near[3][2]], storey=max(3., min(4.4, round(h / b["num_floors"], 1))) if (b.get("num_floors") or 0) > 9 else 3.8))
print(json.dumps(out, separators=(",", ":")).replace("},{", "},\n{")); print(len(out), "towers", file=sys.stderr)
