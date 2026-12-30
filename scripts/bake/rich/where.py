"""Finds the middle of a place whose center is not written down, by laying its buildings over the map: PLACE=<id> python3 where.py <lat> <lng>, any point within 4 km of it.
Leaves it in WORK/center.json. A place marked `wide` is private: never write its center into a file that goes to git."""
import json, math, os, sys
import numpy as np, pyarrow.parquet as pq, shapely
from scipy.spatial import cKDTree
import data; from data import P, WORK, HALF, ROOM, blocks, scale
from overture import get

lat, lng = map(float, sys.argv[1:3]); mx, my = scale(lat); h = HALF + 4000; to = f"{ROOM}/map/find_{lat}_{lng}_{HALF:.0f}.parquet"; os.makedirs(os.path.dirname(to), exist_ok=True)
os.path.exists(to) or get("buildings", "building", [lng - h / mx, lat - h / my, lng + h / mx, lat + h / my], to)
G = shapely.from_wkb(pq.read_table(to, columns=["geometry"])["geometry"].to_pylist()); G = shapely.transform(G, lambda c: np.column_stack([(c[:, 0] - lng) * mx, (c[:, 1] - lat) * my])); c = shapely.centroid(G); A = np.column_stack([shapely.get_x(c), shapely.get_y(c), shapely.area(G)])
Q = [shapely.Polygon(p) for _, p in blocks() if len(p) > 2]; R = np.array([(g.centroid.x, g.centroid.y, g.area) for g in Q]); R = R[np.argsort(-R[:, 2])][:900]; votes = []
for x, y, a in R: k = A[abs(A[:, 2] / a - 1) < .04]; votes.append(k[:, :2] - (x, y))
V = np.concatenate(votes); V = V[abs(V).max(1) < 4600]; t = cKDTree(V); most = t.query_ball_point(V, 4, return_length=True); best = V[most.argmax()]; near = V[t.query_ball_point(best, 4)]; off = np.median(near, 0); print("matched", most.max(), "of", len(R), "buildings; next best", most[np.hypot(*(V - off).T) > 30].max(), " middle is", np.round(off, 1), "m from the given point")
assert most.max() > max(12, 1.6 * most[np.hypot(*(V - off).T) > 30].max()), "not found: give a point nearer to it"
for _ in range(3): out = [lat + off[1] / my, lng + off[0] / scale(lat + off[1] / my)[0]]      # the scale east to west is that of the middle itself
json.dump([round(v, 6) for v in out], open(WORK + "/center.json", "w")); print("written to", WORK + "/center.json")
