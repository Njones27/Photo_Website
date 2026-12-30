from places.cave import *
# headings measured again, against the hills and the points of land in the photos
way = {"cr25-dji-20251017183414-0200-d": 215., "cr25-dji-20251017183702-0204-d": 251., "caverun-road": 254., "cr25-dji-20251017183801-0206-d": 303., "cr25-dji-20251017183840-0207-d": 260., "cr25-dji-20251017183239-0197-d": 231., "cr25-dji-20251017184724-0215-d": 258.}
woods.LOOK.update(way); lake(dam=False, colors={"gold": 3, "amber": 4, "rust": 4, "red": 1.6, "brown": 5, "olive": 5, "moss": 4}); done(keep=[], stand={k: dict(yaw=v) for k, v in way.items()} | {"caverun-topdown": dict(expose=2.3), "cr25-dji-20251017183801-0206-d": dict(yaw=303., expose=2.2)}, plants=dict(pools=[dict(z=204.1, ring=CANAL)]))
