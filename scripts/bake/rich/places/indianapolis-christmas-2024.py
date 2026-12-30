"""Christmas lights in Indianapolis, 2024: the Circle, the theatre, the Statehouse, and the big tree of lights at the zoo."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.indy import *
from places.zoo import *

downtown(); zoo(LAMPS, string)
done(keep=[], stand={"indy-statehouse": dict(x=641.7, y=63.6, pitch=8), "indy-tree": dict(pitch=14), "indy-streets": dict(x=879.6, y=-6.2, z=round(z(879.6, -6.2) + 1.65, 2), yaw=57, pitch=11), "indy-circle": dict(z=round(z(806.9, 3.1) + 1.65, 2))}, plants={"rich": night()})
