"""The headshots at the engineering corner of the University of Kentucky: PLACE=uk-engineering-headshots-2025 python3 places/uk-engineering-headshots-2025.py"""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
from engineering import *
from kit import *

E = engineering(globals())
street_life(reach=260, off=E["off"])
done(plants=E["plants"])
