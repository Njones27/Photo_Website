"""The Columbus Air Show at Rickenbacker, Ohio: the crowd on the ramp beside the passenger terminal, warbirds and the Blue Angels parked in front, and the two long runways behind. Where on the ramp he stood isn't known, so this is a place that fits."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from places.airshow import *

C, YAW = (-52., 338.), 158; at = ground(C, YAW); ids = P["spots"][0]["photos"]; B = load("building"); I = load("infrastructure")
RAMP = shapely.union_all([a["g"].buffer(0) for a in I if a.get("class") == "apron" and a["g"].area > 1 and math.hypot(*pt(a)) < 700])
if __name__ == "__main__":
    for k, a in enumerate(sorted((a for a in B if a["g"].area > 1100 and -760 < pt(a)[0] < 420 and 40 < pt(a)[1] < 780), key=lambda a: -a["g"].area)):
        n = name(a); drawn(f"cmh-{k}", a, a.get("height") or 10, "terminal" if n.startswith("Rickenbacker Pass") else "hangar")
    S = [(0, 0, 0, 9), (1, -20, 24, 10), (0, 14, -26, 12), (0, 30, -14, 12), (1, 10, -8, 10)]      # metres ahead and to the right, how far it is turned, and up
    free = [(a, b, 3.2) for a, b, *_ in S] + [(a, b, 3) for a in np.arange(0, 22, 2.5) for b in (-10, 24)]; showground(at, YAW, 82, -15, lambda x, y: RAMP.buffer(-1).contains(shapely.Point(x, y)), free)
    shade = Mesh(); PARK = [parked("b25_olive", [(*at(40, 26), YAW - 62)], shade), parked("p51", [(*at(34, -2), YAW + 58)], shade), parked("f16", [(*at(38, -30), YAW + 62)], shade), parked("blues", [(*at(96, -60 + 15.5 * k), YAW + 64) for k in range(6)], shade)]; world("shadows", shade, reach=.2, n=6)
    many("jet-0", [(-216., 225., 178, 1, .05), (-262., 418., 40, 1, .05)], jet(BLUE), jet(BLUE, False)); many("jet-1", [(-405., 560., 300, 1, .05)], jet(DARK_METAL), jet(DARK_METAL, False))
    many("fuel-truck", [(*at(78, 58), YAW + 86, 1, 0), (*at(74, -74), YAW - 84, 1, 0)], truck(), reach=3, n=20); many("floodlight", [(*at(a, b), YAW, 1, 0) for a, b in ((-14, -70), (-14, 78), (150, -96))], flood(), reach=3, n=12); many("windsock", [(120., 60., 45, 1.2, 0)], windsock(), reach=2, n=12)
    street_life(420, lamps=False, benches=False, off=RAMP.buffer(15))
    eye = lambda a, b, h=1.75: (*(round(v, 2) for v in at(a, b)), round(z(*at(a, b)) + h, 2)); G_ = [ids[:1], ids[1:5], ids[5:6], ids[6:10], ids[10:]]
    way = lambda *L: [[*at(a, b)[:2], h, YAW + w, 6, 62] for a, b, h, w in L]; via = {2: way((12, -16, 2.8, 4), (12, 4, 2.8, -14)), 3: way((12, 18, 2.7, -20), (12, 26, 2.7, -18)), 4: way((12, 28, 2.7, 4), (12, 16, 2.7, -4))}
    SP = [dict(id=f"columbus-{n}", photos=q, x=eye(a, b)[0], y=eye(a, b)[1], z=eye(a, b)[2], yaw=(YAW + w) % 360, pitch=p, hfov=62, expose=1.18, estimated=["x", "y", "yaw", "pitch", "hfov"], **(dict(early=.34) if k else {}), **(dict(via=via[k]) if k in via else {})) for k, (n, q, (a, b, w, p)) in enumerate(zip(("ramp", "blues", "tanker", "f35", "warbirds"), G_, S))]
    DIAMOND = [[0, 0, 0], [-8.5, -9.5, -1], [8.5, -9.5, -1], [0, -19, -2.2]]; TANK = [[1.30, 620, 330, 104, 0], [1.52, 270, 130, 92, 0], [1.70, 172, 20, 88, 0], [1.86, 200, -120, 90, 0], [2.04, 480, -420, 100, 0]]
    F = [fly("blues", [[.30, 480, -440, 74, 0], [.54, 180, -150, 44, -22], [.67, 90, -30, 36, -62], [.82, 140, 130, 62, -60], [1.03, 420, 420, 170, -30]], group=DIAMOND),
         fly("kc135", TANK), f35(TANK, group=[[5, -40, -13]]),
         f35([[2.32, 420, -330, 50, 0], [2.54, 150, -120, 26, -40], [2.68, 66, -22, 24, -84], [2.82, 110, 90, 84, -80], [3.02, 260, 260, 300, -40]], trails=dict(vapor=1.3)),
         fly("b25_olive", [[3.36, 280, 300, 46, 0], [3.55, 100, 96, 30, 14], [3.68, 66, 30, 25, 24], [3.84, 90, -90, 28, 16], [4.02, 260, -330, 50, 0]], slow=4),
         fly("p51", [[3.62, 300, -330, 56, 0], [3.76, 110, -110, 30, -30], [3.86, 54, -34, 20, -48], [3.96, 80, 80, 28, -40], [4.10, 240, 300, 60, -10]], slow=4)]
    done(flights=F + PARK, files=skins(), spots=SP, plants=dict(rich=dict(paints=PAINTS)))
