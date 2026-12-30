"""Flag football on October 21: PLACE=ic-flag-football-10-21-2025 python3 places/ic-flag-football-10-21-2025.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from turf import *
from kit import *
from places.nightsky import dark_sky
from turf import at                             # places on the pitches, not on the map

dark_sky(); F = turf(globals()); street_life(reach=300, off=F["off"], benches=False); done(plants=F["plants"] | lit(9, z))
