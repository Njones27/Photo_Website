"""UK Engineering Takes Flight, 2026: PLACE=uk-engineering-takes-flight-2026 python3 places/uk-engineering-takes-flight-2026.py
The field, the wall of fall trees behind it and the sky. By Nathan's choice no aircraft is drawn, only the photos show the helicopter."""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from landing import *
from kit import *
from places.nightsky import painted

painted(1, [(0, 222, 228, 232), (6, 212, 224, 234), (14, 184, 208, 230), (24, 150, 184, 218), (36, 118, 160, 206), (55, 86, 132, 188), (90, 64, 108, 168)], 90, side=.92, streaks=1.1, seed=3)
F = field(globals()); street_life(reach=260, benches=False, lamps=False); done(plants=F)
