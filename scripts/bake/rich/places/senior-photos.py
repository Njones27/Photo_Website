"""The hills around the lake, only ever seen from high above. Nothing here marks a spot: the woods are drawn the same everywhere, and there are no models."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import woods

woods.grow(); woods.reach_out(near=900., reach=5200.); woods.save(); done(keep=[])
