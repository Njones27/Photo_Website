"""Lexington: PLACE=lex python3 places/lex.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from lexington import *
from kit import *

F = lexington(); street_life(reach=60, traffic=False, lamps=False, benches=False); done(plants=F)
