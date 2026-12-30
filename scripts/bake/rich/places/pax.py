"""The air expo at Naval Air Station Patuxent River, Maryland: the ramp by the big hangar with the Blue Angels in a row, the crowd line, and the field with its three runways. Which part of the field he stood on isn't known, so this is a place that fits."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *

C, YAW = (272., 474.), 200; at = ground(C, YAW); RAMP = next(a for a in load("infrastructure") if a.get("class") == "apron" and a["g"].contains(shapely.Point(C)))["g"]; ids = P["spots"][0]["photos"]
if __name__ == "__main__":
    big = next(a for a in load("building") if a["g"].area > 14000 and abs(pt(a)[1] - 533) < 20); drawn("hangar", big, 17, "hangar")
    S = [(0, 0, 0, 9), (0, -19, 33, 10), (0, 17, -30, 9), (21, -36, 52, 9), (0, 30, -8, 11)]      # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.2) for a, b, *_ in S] + [(a, b, 3) for a in np.arange(0, 22, 2.5) for b in (-27,)]; showground(at, YAW, 88, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    shade = Mesh(); PARK = [parked("blues", [(*at(43 + 3 * abs(k - 2.5) * .0, -52 + 15.5 * k), YAW + 60) for k in range(6)], shade), parked("f16", [(*at(38, 52), YAW - 60)], shade), parked("b25", [(*at(48, 78), YAW - 50)], shade)]; world("shadows", shade, reach=.2, n=6)
    many("fuel-truck", [(*at(74, 30), YAW + 88, 1, 0), (*at(78, -40), YAW - 84, 1, 0)], truck(), reach=3, n=20); many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-12, -98), (-12, 96), (86, -100), (86, 100))], flood(), reach=3, n=12); many("windsock", [(-40., 330., 40, 1.2, 0), (420., 330., 40, 1.2, 0)], windsock(), reach=2, n=12)
    street_life(500, lamps=False, benches=False, off=RAMP.buffer(20)); GONE.append([272, 535, 10])
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); G_ = [ids[:1], ids[1:5], ids[5:7], ids[7:11], ids[11:]]; via = {3: [[*at(4, -24)[:2], 2.9, YAW - 2, 6, 62], [*at(13, -30)[:2], 2.6, YAW + 30, 6, 62]], 4: [[*at(13, -20)[:2], 2.8, YAW + 32, 6, 62], [*at(3, 8)[:2], 2.8, YAW + 8, 8, 62]]}
    SP = [dict(id=f"pax-{n}", photos=q, x=eye(a, b)[0], y=eye(a, b)[1], z=eye(a, b)[2], yaw=(YAW + w) % 360, pitch=p, hfov=62, expose=1.18, estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(via=via[k]) if k in via else {})) for k, (n, q, (a, b, w, p)) in enumerate(zip(("ramp", "f16", "warbirds", "blues", "delta"), G_, S))]
    DIAMOND = [[0, 0, 0], [-8.5, -9.5, -1], [8.5, -9.5, -1], [0, -19, -2.2]]; DELTA = DIAMOND + [[-17, -19, -2], [17, -19, -2]]
    F = [fly("f16", [[.30, 420, -360, 80, 0], [.52, 150, -120, 32, -30], [.67, 62, -26, 22, -70], [.82, 120, 150, 70, -70], [1.02, 330, 400, 230, -40]], trails=dict(over=[0, 1, .5, 9, 1.3, 2.4, .8])),
         fly("b25", [[1.36, 260, 300, 46, 0], [1.56, 95, 90, 30, 14], [1.70, 66, 32, 24, 22], [1.86, 84, -90, 28, 16], [2.02, 240, -330, 50, 0]], slow=4), fly("f4u", [[1.62, 300, -330, 60, 0], [1.76, 110, -110, 30, -30], [1.86, 58, -36, 20, -46], [1.96, 80, 80, 28, -40], [2.10, 240, 300, 60, -10]], slow=4),
         fly("blues", [[2.30, 480, -420, 70, 0], [2.55, 190, -150, 42, -20], [2.68, 92, -24, 36, -58], [2.82, 150, 140, 60, -58], [3.03, 420, 420, 160, -30]], group=DIAMOND),
         fly("blues", [[3.30, 560, 420, 60, 0], [3.52, 260, 160, 62, 10], [3.68, 130, 14, 62, 30], [3.84, 180, -150, 110, 36], [4.04, 430, -420, 300, 20]], group=DELTA)]
    done(flights=F + PARK, files=skins(), spots=SP, plants=dict(rich=dict(paints=PAINTS)))
