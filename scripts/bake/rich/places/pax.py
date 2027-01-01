"""The air expo at Naval Air Station Patuxent River, Maryland: the ramp by the big hangar, the crowd line, and the field with its three runways. Which part of the field he stood on isn't known, so this is a place that fits."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.ramp import *

C, YAW = (272., 474.), 200; at = ground(C, YAW); RAMP = next(a for a in load("infrastructure") if a.get("class") == "apron" and a["g"].contains(shapely.Point(C)))["g"]; ids = P["spots"][0]["photos"]
if __name__ == "__main__":
    big = next(a for a in load("building") if a["g"].area > 14000 and abs(pt(a)[1] - 533) < 20); drawn("hangar", big, 17, "hangar")
    S = [(0, 0, 0, 9), (0, -19, 40, 10), (0, 17, -58, 9), (19, -36, 56, 9), (0, 30, -14, 11)]      # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.2) for a, b, *_ in S] + [(a, b, 3) for a in np.arange(0, 22, 2.5) for b in (-27,)]; showground(at, YAW, 88, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    fill(at, YAW, 88, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free, [(-5.5, b, 0) for b in (-58, -47, 46, 57)], [(-9, -78, 0), (-9, 76, 0)]); markings(RAMP, at, 95, free=free)
    many("fuel-truck", [(*at(74, 30), YAW + 88, 1, 0), (*at(78, -40), YAW - 84, 1, 0)], truck(), reach=3, n=20); many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-12, -98), (-12, 96), (86, -100), (86, 100))], flood(), reach=3, n=12); many("windsock", [(-40., 330., 40, 1.2, 0), (420., 330., 40, 1.2, 0)], windsock(), reach=2, n=12)
    street_life(500, lamps=False, benches=False, off=RAMP.buffer(20)); GONE.append([272, 535, 10])
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); G_ = [ids[:1], ids[1:5], ids[5:7], ids[7:11], ids[11:]]; via = {3: [[*at(4, -24)[:2], 2.9, YAW - 2, 6, 62], [*at(13, -30)[:2], 2.6, YAW + 30, 6, 62]], 4: [[*at(13, -20)[:2], 2.8, YAW + 32, 6, 62], [*at(3, 8)[:2], 2.8, YAW + 8, 8, 62]]}
    SP = [dict(id=f"pax-{n}", photos=q, x=eye(a, b)[0], y=eye(a, b)[1], z=eye(a, b)[2], yaw=(YAW + w) % 360, pitch=p, hfov=62, expose=1.18, estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(via=via[k]) if k in via else {})) for k, (n, q, (a, b, w, p)) in enumerate(zip(("ramp", "f16", "warbirds", "blues", "delta"), G_, S))]
    done(spots=SP, plants=dict(rich=dict(paints=PAINTS)))      # no aircraft: only his photos show them
