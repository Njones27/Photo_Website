"""Christmas lights in Indianapolis, 2024: the Circle, the theatre, the Statehouse, and the big tree of lights at the zoo."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.indy import *
from places.zoo import *

downtown(); zoo(LAMPS, string)
done(keep=[], stand={"indy-statehouse": dict(via=[ALONG(30), [812, 2, 2.6, 8, 14, 58], *WEST], x=641.7, y=63.6, pitch=8), "indy-tree": dict(pitch=14), "indy-streets": dict(via=[ALONG(48)], x=879.6, y=-6.2, z=round(z(879.6, -6.2) + 1.65, 2), yaw=57, pitch=11), "indy-circle": dict(via=[[-985, -40, 26, 62, -6, 60], [-640, 10, 120, 84, -11, 60], [60, 50, 175, 88, -13, 58], [540, 40, 140, 86, -13, 56], [745, 18, 45, 66, 2, 56]], z=round(z(806.9, 3.1) + 1.65, 2))}, plants={"rich": night()})
