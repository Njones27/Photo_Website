"""Rocco's graduation at the University of Kentucky: Memorial Hall, the Young Library, the Wildcat, Maxwell Place and the student center. The setting only, no people."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.campus import *
from kit import *
from places.engineering import engineering

E, C = engineering(globals()), campus(globals()); street_life(reach=230, off=shapely.union_all([E["off"], C["off"]]))
g = lambda x, y, up=1.65: round(z(x, y) + up, 2); st = lambda x, y, yaw, pitch, hfov, **k: dict(x=x, y=y, z=g(x, y), yaw=yaw, pitch=pitch, hfov=hfov, **k)
E["plants"]["clear"] += C["clear"]
done(keep=[], stand={"rocco-wildcat": st(154.3, 655.0, 245, 7, 48), "rocco-maxwell": st(6.4, 400.4, 173, 4, 52), "rocco-library-sign": st(-23.4, 117., 131, 7, 44), "rocco-student-center": st(-18.6, 816.8, 229, 4, 50), "rocco-memorial-hall": st(-343.6, 480.5, 140.6, 12, 48), "rocco-library-lawn": st(17.5, 77.7, 131.3, 9, 50), "rocco-commons": dict(z=g(-131.5, 155.4)), "rocco-engineering": st(-200.6, 527.4, 268, 5, 46)}, plants=E["plants"])
