"""Lake Union on the Fourth of July, from the edge of Lake Union Park: PLACE=july4 python3 places/july4.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.seattle_city import *

tower_and_spheres(); lake_union(); street_life(reach=360); done(stand={"july4-2024": {"x": 335.0, "y": 1656.9, "z": 8.3, "yaw": 15.0, "pitch": 10.5, "hfov": 58.0}})
