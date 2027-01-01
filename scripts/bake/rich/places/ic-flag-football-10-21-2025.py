"""Flag football on October 21: PLACE=ic-flag-football-10-21-2025 python3 places/ic-flag-football-10-21-2025.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from turf import *
from kit import *
from places import nightsky
from places.nightsky import painted
from turf import at                             # places on the pitches, not on the map

nightsky.PUNCH = .9; painted(1, [(0, 40, 32, 38), (4, 26, 22, 32), (12, 14, 14, 24), (30, 8, 9, 17), (90, 5, 6, 12)], 120, side=1)
painted(2, [(0, 86, 40, 44), (2, 62, 29, 40), (5, 38, 20, 33), (9, 24, 15, 26), (15, 15, 12, 21), (25, 11, 10, 17), (90, 6, 6, 12)], 262, side=.5, bands=[(3.4, 1.2, 30, 17, 27, .6)], seed=24)
F = turf(globals()); grown(globals(), F); street_life(reach=300, off=F["off"], benches=False); done(plants=F["plants"] | lit(15, z))
