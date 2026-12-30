"""Lexington: PLACE=lex python3 places/lex.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from lexington import *
from kit import *
from places import nightsky
from places.nightsky import painted
nightsky.PUNCH = .3 * CFG["rich"]["film"]
# The four skies are the ones in his photos: night over Broadway, the rails at sunset, the avenue at dusk and the blue hour behind Memorial Hall.
painted(1, [(0, 26, 30, 32), (5, 10, 25, 29), (15, 2, 19, 24), (90, 0, 15, 19)], 230, side=1)
painted(2, [(0, 214, 142, 104), (3, 226, 160, 118), (8, 250, 208, 162), (13, 248, 218, 184), (17, 222, 204, 184), (21, 190, 184, 178), (26, 168, 174, 175), (36, 148, 168, 177), (55, 108, 132, 148), (90, 74, 98, 118)], 206, side=.5, bands=[(6.4, 3.4, 96, 104, 108, 1.05), (11.5, 2.0, 176, 148, 134, .62), (3.0, 1.0, 170, 122, 104, .6)], streaks=.25)
painted(3, [(0, 112, 78, 68), (2.5, 146, 108, 86), (5.5, 176, 139, 96), (8, 170, 138, 100), (10.5, 150, 130, 107), (12.5, 126, 119, 109), (14.5, 104, 111, 107), (18, 82, 100, 106), (28, 58, 88, 99), (90, 34, 62, 76)], 196, side=.45, bands=[(2.6, 1.3, 104, 80, 78, .8)], streaks=.35, seed=8)
painted(4, [(0, 14, 104, 136), (10, 8, 96, 130), (22, 2, 82, 118), (34, 1, 72, 105), (44, 0, 58, 88), (54, 1, 45, 68), (64, 0, 36, 53), (90, 0, 28, 42)], 227, side=.8, bands=[(9, 3.5, 70, 128, 150, .7), (17, 1.2, 50, 116, 146, .55)], streaks=.5, seed=11)
F = lexington(); street_life(reach=60, traffic=False, lamps=False, benches=False); done(plants=F)
