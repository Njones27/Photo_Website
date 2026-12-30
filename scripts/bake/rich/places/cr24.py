from places.cave import *
# headings measured again, against the tower, the dock and the points of land in the photos
way = {"cr24-0077": 307.5, "cr24-0067": 159.5, "cr24-0069": 281., "cr24-0076": 214., "cr24-0081": 170.5, "cr24-0109": 133., "cr24-0097": 86.}
# two photos are from an evening in December: its sky, and hills without the sun
dusk = dict(dome=1, light=dict(sun=[.05, .03, .03], sky=[.42, .36, .40]), sky=dict(photo=[.62, .52, .52], leaf=[.62, .50, .72], deep=[.03, .055, .065], deep2=[.035, .06, .07], hazeKm=6, tint=[.30, .41, .56]))
stand = {k: dict(yaw=v) for k, v in way.items()} | {k: dict(mood=dusk) for k in ("caverun-pink", "caverun-dusk")}
woods.LOOK.update(way); lake(); done(keep=[], stand=stand, plants=dict(pools=[dict(z=204.1, ring=CANAL)]))
