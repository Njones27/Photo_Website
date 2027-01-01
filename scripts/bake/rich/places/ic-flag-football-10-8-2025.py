"""Flag football on October 8: PLACE=ic-flag-football-10-8-2025 python3 places/ic-flag-football-10-8-2025.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from turf import *
from kit import *
from turf import at                             # places on the pitches, not on the map
from places.nightsky import painted

painted(1, [(0, 226, 196, 168), (5, 206, 188, 176), (10, 178, 178, 184), (17, 146, 163, 189), (27, 118, 145, 188), (45, 88, 118, 168), (90, 64, 92, 144)], 255, side=.86, streaks=.3, seed=21)
painted(2, [(0, 255, 176, 52), (3, 250, 172, 72), (7, 234, 152, 92), (12, 206, 138, 112), (18, 172, 122, 126), (26, 136, 108, 130), (38, 98, 90, 124), (90, 52, 56, 92)], 262, side=.42, bands=[(9, 1.6, 178, 104, 96, .55)], streaks=.35, seed=22)
FIELD_PAINTS[0] = [.058, .092, .020, 0, 39]      # olive in the evening sun
F = turf(globals()); grown(globals(), F); street_life(reach=300, off=F["off"], benches=False); done(plants=F["plants"] | lit(1.2, z))
