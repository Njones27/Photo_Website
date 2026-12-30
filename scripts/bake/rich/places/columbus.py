"""The Columbus Air Show at Rickenbacker, Ohio: the crowd on the ramp beside the passenger terminal, the hangars across the field, and the two long runways behind. Where on the ramp he stood isn't known, so this is a place that fits."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.ramp import *

C, YAW = (-52., 338.), 158; at = ground(C, YAW); ids = P["spots"][0]["photos"]; B = load("building"); I = load("infrastructure")
RAMP = shapely.union_all([a["g"].buffer(0) for a in I if a.get("class") == "apron" and a["g"].area > 1 and math.hypot(*pt(a)) < 700])
if __name__ == "__main__":
    for k, a in enumerate(sorted((a for a in B if a["g"].area > 1100 and -760 < pt(a)[0] < 420 and 40 < pt(a)[1] < 780), key=lambda a: -a["g"].area)):
        n = name(a); drawn(f"cmh-{k}", a, a.get("height") or 10, "terminal" if n.startswith("Rickenbacker Pass") else "hangar")
    S = [(0, 0, 0, 9), (1, -20, 72, 10), (0, 14, -40, 12), (0, 30, 34, 12), (1, 10, -10, 10)]      # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.2) for a, b, *_ in S] + [(a, b, 3) for a in np.arange(0, 22, 2.5) for b in (-10, 24)]; showground(at, YAW, 82, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    fill(at, YAW, 82, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free, [(-5.5, b, 0) for b in (-52, -41, 45, 56)], [(-9, -72, 0), (-9, 72, 0)]); markings(RAMP, at, 95, free=free)
    many("fuel-truck", [(*at(78, 58), YAW + 86, 1, 0), (*at(74, -74), YAW - 84, 1, 0)], truck(), reach=3, n=20); many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-14, -70), (-14, 78), (150, -96))], flood(), reach=3, n=12); many("windsock", [(120., 60., 45, 1.2, 0)], windsock(), reach=2, n=12)
    street_life(420, lamps=False, benches=False, off=RAMP.buffer(15))
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); G_ = [ids[:1], ids[1:5], ids[5:6], ids[6:10], ids[10:]]
    way = lambda *L: [[*at(a, b)[:2], h, YAW + w, 6, 62] for a, b, h, w in L]; via = {2: way((12, -16, 2.8, 4), (12, 4, 2.8, -14)), 3: way((12, 18, 2.7, -20), (12, 26, 2.7, -18)), 4: way((12, 28, 2.7, 4), (12, 16, 2.7, -4))}
    SP = [dict(id=f"columbus-{n}", photos=q, x=eye(a, b)[0], y=eye(a, b)[1], z=eye(a, b)[2], yaw=(YAW + w) % 360, pitch=p, hfov=62, expose=1.18, estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(via=via[k]) if k in via else {})) for k, (n, q, (a, b, w, p)) in enumerate(zip(("ramp", "blues", "tanker", "f35", "warbirds"), G_, S))]
    done(spots=SP, plants=dict(rich=dict(paints=PAINTS)))      # no aircraft: only his photos show them
