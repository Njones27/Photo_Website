"""Seattle from the Space Needle: PLACE=seattle python3 places/seattle.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.seattle_night import *

BLUE_HOUR = dict(dome=1, sky=dict(air=[1, 1, 1], photo=[.075, .085, .14], windows=.30, dusk=.6, bank=[.02, .055, .13], deep=[.01, .035, .085], deep2=[.015, .045, .10], land=[.10, .12, .20], leaf=[.30, .34, .40]), light=dict(sun=[.03, .02, .03], sky=[.030, .042, .095]))
DARK_ = dict(dome=1, sky=dict(hazeKm=22, air=[.05, .105, .24], photo=[.075, .10, .21], windows=.5, dusk=1, land=[.05, .06, .12], leaf=[.35, .4, .5]), light=dict(sun=[.012, .012, .02], sky=[.020, .025, .040]))
NIGHT_ = DARK_ | dict(sky=DARK_["sky"] | dict(hazeKm=26, air=[.030, .030, .034], windows=.21, dusk=1, photo=[.05, .045, .04], land=[.05, .05, .05]), light=dict(sun=[.014, .012, .010], sky=[.020, .018, .018]))


both = S.both


def fifth_avenue():
    """The street his photo from the Needle follows into downtown: 5th Avenue under close amber lamps, and the two beams of the monorail over it."""
    line = [a["g"] for a in load("segment") if a["subtype"] == "road" and a["g"].geom_type == "LineString" and (a.get("names") or {}).get("primary") == "5th Avenue"]; r = random.Random(12); rail = [a["g"] for a in load("segment") if a["subtype"] == "rail" and a["class"] == "monorail" and a["g"].geom_type == "LineString" and a["g"].bounds[3] > -1000]
    for g in line:
        for s in np.arange(5, g.length, 15):
            p, q = g.interpolate(s), g.interpolate(min(s + 1, g.length)); w = math.atan2(q.x - p.x, q.y - p.y); d = math.hypot(p.x + 535, p.y - 854)
            if not 260 < d < 1750: continue
            for e in (-6.5, 6.5): bulb(p.x + e * math.cos(w), p.y - e * math.sin(w), z(p.x, p.y) + 7, "a" if r.random() < .75 else "y", 3.6)
            e = r.choice((-5, 5)); lamp(p.x + e * math.cos(w), p.y - e * math.sin(w), 8, (16, 9.0, 1.4), 27)
            if r.random() < .5: bulb(p.x + 2.4 * math.cos(w), p.y - 2.4 * math.sin(w), z(p.x, p.y) + 1, "r", 1.4)
    for k, g in enumerate(rail):
        g = shapely.segmentize(g, 12.); P_ = [c[:2] for c in g.coords]; m = Mesh(); h = [z(*p) + 7.2 for p in P_]; h = np.convolve(np.pad(h, 4, mode="edge"), np.ones(9) / 9, "valid")
        for i, (a, b) in enumerate(zip(P_, P_[1:])):
            u = np.array(b) - a; u = u / (np.hypot(*u) + 1e-9); n = np.array((u[1], -u[0])) * .45; A, B = [np.array(a) - n, np.array(a) + n], [np.array(b) - n, np.array(b) + n]
            for (p, zp), (q, zq) in ((( A[0], h[i]), (B[0], h[i + 1])), ((A[1], h[i]), (B[1], h[i + 1]))): both(m, [(*p, zp - 1.5), (*q, zq - 1.5), (*q, zq), (*p, zp)], PALE)
            both(m, [(*A[0], h[i]), (*B[0], h[i + 1]), (*B[1], h[i + 1]), (*A[1], h[i])], PALE); both(m, [(*A[0], h[i] - 1.5), (*B[0], h[i + 1] - 1.5), (*B[1], h[i + 1] - 1.5), (*A[1], h[i] - 1.5)], PALE)
            if i % 2 == 0: m.box(a[0] - .6, a[0] + .6, a[1] - .6, a[1] + .6, z(*a) - .5, h[i] - 1.5, PALE)
        world(f"monorail-{k}", m, reach=1, n=6)
    print("5th Avenue", round(sum(g.length for g in line)), "monorail", [round(g.length) for g in rail])


tower_and_spheres(); lake_union(); cascades(); street_life(reach=420, verge=STREETS); port(); streets(-250, 700, 1500); horizon(); porches(); fifth_avenue()
print(len(LAMPS), "lamps", len(STRINGS), "bulbs")
GROVE = [[-560.5, 706, 13, 9, 0], [-564, 716, 15, 10, 0], [-527.5, 712, 14, 9, 0], [-524, 722, 16, 10, 0], [-535, 735, 6, 5, 0]]
done(stand={"seattle-space-needle": dict(x=-545, y=690, z=round(z(-545, 690) + 1.65, 2), yaw=358, pitch=32, hfov=56), "seattle-lake-union-2024": dict(mood=BLUE_HOUR, hfov=60, mirrorBelow=[40, 150]), "seattle-port-night": dict(mood=DARK_, yaw=174.8, pitch=-2.62, hfov=10.5, minLens=8, mirror=0, mirrorBelow=[400, 500], streaks=.22), "seattle-downtown-night": dict(mood=NIGHT_, yaw=135.9, pitch=-10.6, hfov=21, minLens=8)}, plants={"rich": light(), "grove": [[x, y, h, w, round(z(x, y), 2)] for x, y, h, w, _ in GROVE]})
