"""Lake Union on the Fourth of July 2025, by the boats at the edge of the park: PLACE=july-4th-2025-seattle-wa python3 places/july-4th-2025-seattle-wa.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.seattle_city import *

tower_and_spheres(); lake_union(); street_life(reach=360, verge=STREETS); done(stand={"july4-2025": {"x": 305.0, "y": 1656.2, "z": 8.3, "yaw": 11.0, "pitch": 10.5, "hfov": 56.0}})
