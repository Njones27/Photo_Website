"""Christmas lights in Indianapolis, 2025: the theatre, the Circle and the Statehouse. The same models as in 2024, the zoo too, so that they are downloaded once."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.indy import *
from places.zoo import *

downtown(); zoo(LAMPS, string)
done(keep=[], stand={"christmas-2025-statehouse": dict(via=WEST, x=641.7, y=63.6, pitch=8), "christmas-2025-theatre": dict(x=879.6, y=-6.2, z=round(z(879.6, -6.2) + 1.65, 2), yaw=57, pitch=11), "christmas-2025-circle": dict(via=[ALONG(48)], z=round(z(806.9, 3.1) + 1.65, 2))}, plants={"rich": night(foot=(.62, .42, 1.0))})
