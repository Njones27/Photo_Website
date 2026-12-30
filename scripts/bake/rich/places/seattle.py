"""Seattle from the Space Needle: PLACE=seattle python3 places/seattle.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.seattle_night import *

BLUE_HOUR = dict(dome=1, sky=dict(air=[.50, .62, .80], photo=[.27, .29, .40], windows=.46, land=[.33, .35, .44]), light=dict(sun=[.06, .05, .07], sky=[.12, .15, .27]))
DARK_ = dict(dome=1, sky=dict(air=[.060, .080, .17], photo=[.10, .11, .18], windows=.62, land=[.10, .11, .16], leaf=[.5, .55, .7]), light=dict(sun=[.02, .02, .03], sky=[.05, .06, .10]))
tower_and_spheres(); lake_union(); cascades(); street_life(reach=420); port(); streets(-250, 700, 1500); horizon()
print(len(LAMPS), "lamps", len(STRINGS), "bulbs")
GROVE = [[-560.5, 706, 13, 9, 0], [-564, 716, 15, 10, 0], [-527.5, 712, 14, 9, 0], [-524, 722, 16, 10, 0], [-535, 735, 6, 5, 0]]
done(stand={"seattle-space-needle": dict(x=-545, y=690, z=round(z(-545, 690) + 1.65, 2), yaw=358, pitch=32, hfov=56), "seattle-lake-union-2024": dict(mood=BLUE_HOUR, hfov=60), "seattle-port-night": dict(mood=DARK_, yaw=175.2, pitch=-2.6, hfov=16, minLens=10, mirror=0, mirrorBelow=[400, 500], streaks=.22), "seattle-downtown-night": dict(mood=DARK_)}, plants={"rich": light(), "grove": [[x, y, h, w, round(z(x, y), 2)] for x, y, h, w, _ in GROVE]})
