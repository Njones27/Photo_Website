"""UK Engineering Takes Flight, 2026: PLACE=uk-engineering-takes-flight-2026 python3 places/uk-engineering-takes-flight-2026.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from landing import *
from kit import *

F = landing(globals(), "644"); street_life(reach=260, benches=False, lamps=False); g = F["ground"]; last = len(CFG.get("spots") or P["spots"]) - 1
way = lambda pts, at: [[leg + at, x, y, round(g + up, 1), bank, 1] for leg, x, y, up, bank in pts]
done(flights=[dict(F["up"], nose=4, path=way([(-1.2, 340, -1990, 70, 0), (-.45, 392, -1890, 28, 4), (0, 431, -1822, 13, 3), (.25, 452, -1818, 14, 0), (.5, 478, -1806, 18, -3), (.75, 505, -1770, 26, -3), (.95, 520, -1720, 36, 0)], 0)),
              dict(F["up"], nose=-4, path=way([(-.6, 448, -1778, 6, 0), (-.45, 440, -1790, 8, 2), (-.2, 432, -1802, 11, 4), (0, 425, -1814, 15, 5), (.4, 396, -1880, 32, 0), (.9, 350, -1980, 64, 0)], last))], plants=F["plants"])
