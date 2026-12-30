"""Flag football on October 21: PLACE=ic-flag-football-10-21-2025 python3 places/ic-flag-football-10-21-2025.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from turf import *
from kit import *
from places import nightsky
from places.nightsky import painted
from turf import at                             # places on the pitches, not on the map

nightsky.PUNCH = .9; painted(1, [(0, 40, 32, 38), (4, 26, 22, 32), (12, 14, 14, 24), (30, 8, 9, 17), (90, 5, 6, 12)], 120, side=1)
painted(2, [(0, 150, 66, 78), (3, 118, 48, 82), (7, 82, 34, 78), (13, 54, 26, 68), (22, 34, 20, 54), (40, 20, 15, 38), (90, 11, 10, 24)], 262, side=.5, bands=[(5, 1.6, 66, 30, 62, .6)], seed=24)
F = turf(globals()); grown(globals(), F); street_life(reach=300, off=F["off"], benches=False); done(plants=F["plants"] | lit(9, z))
