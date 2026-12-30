"""A town seen from high above: PLACE=rcshs-homecoming-football-game-2024 python3 places/rcshs-homecoming-football-game-2024.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.high import *

high(dark=True, glow=[13, 6.6, 2.2])
