"""Rocco's graduation at the University of Kentucky: Memorial Hall, the Young Library, the Wildcat, Maxwell Place and the student center. The setting only, no people."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from places.campus import *
from kit import *
from places.engineering import engineering

E, C = engineering(globals()), campus(globals()); cars += parked(globals()); street_life(reach=230, off=shapely.union_all([E["off"], C["off"], shapely.Point(6, 380).buffer(48)]))      # the drive at Maxwell Place has a flush border, which the ground draws
g = lambda x, y, up=1.65: round(z(x, y) + up, 2); st = lambda x, y, yaw, pitch, hfov, **k: dict(x=x, y=y, z=g(x, y), yaw=yaw, pitch=pitch, hfov=hfov, **k)
E["plants"]["clear"] += C["clear"]; E["plants"]["grove"] += C["grove"]
# the ways between the stops: x, y, metres above the ground, heading, tilt, degrees across the lens
MAXWELL = [[120, 600, 28, 228, -10, 56], [70, 500, 42, 205, -14, 56], [20, 425, 20, 185, -12, 54]]
LIBRARY_SIGN = [[2, 396, 16, 176, -4, 54], [-5, 330, 48, 182, -12, 56], [-15, 220, 50, 170, -10, 56], [-24, 140, 16, 145, -4, 50]]
STUDENT_CENTER = [[-40, 145, 30, 135, -8, 54], [-60, 260, 75, 150, -12, 56], [-40, 480, 90, 170, -14, 56], [10, 700, 70, 190, -16, 56], [2, 822, 18, 215, -10, 56]]
MEMORIAL_HALL = [[-8, 826, 20, 229, -6, 56], [-90, 760, 55, 222, -12, 56], [-230, 620, 60, 195, -12, 56], [-350, 520, 26, 155, -4, 52]]
LIBRARY_LAWN = [[-368, 480, 40, 138, -6, 54], [-350, 400, 66, 126, -12, 56], [-200, 300, 70, 128, -10, 56], [-40, 150, 40, 130, -4, 54], [8, 87, 10, 131, 3, 50]]
COMMONS = [[10, 95, 25, 120, -8, 54], [-60, 150, 40, 90, -10, 56], [-125, 150, 22, 60, -8, 54]]
ENGINEERING = [[-125, 175, 25, 30, -6, 54], [-150, 300, 55, 345, -12, 56], [-175, 440, 45, 310, -12, 56], [-192, 520, 14, 280, -3, 50]]
done(keep=[], stand={"rocco-wildcat": st(152.8, 654.3, 245, 8, 50), "rocco-maxwell": st(6.4, 400.4, 173, 4, 52, via=MAXWELL), "rocco-library-sign": st(-19.5, 121.5, 132, 6, 46, via=LIBRARY_SIGN), "rocco-student-center": st(-17.6, 817.7, 229, 0, 56, via=STUDENT_CENTER), "rocco-memorial-hall": st(-343.6, 480.5, 140.6, 12, 48, via=MEMORIAL_HALL), "rocco-library-lawn": st(17.5, 77.7, 131.3, 9, 50, via=LIBRARY_LAWN), "rocco-commons": st(-131.5, 155.4, 48, 4, 50, via=COMMONS), "rocco-engineering": st(-200.6, 527.4, 268, 5, 46, via=ENGINEERING)}, plants=E["plants"])
