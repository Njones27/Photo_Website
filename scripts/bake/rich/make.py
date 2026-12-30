"""Makes a place rich, start to end: python3 make.py <album id> [from: map, paths, sky, models or pack]
Settings are places/<id>.json, models and camera ways places/<id>.py. Without a script it gets streets, lawns, trees, sky, lamps, benches and cars, and keeps its format 2 landmarks."""
import math, os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); place = sys.argv[1]; at = ["map", "paths", "sky", "models", "pack"].index(sys.argv[2] if len(sys.argv) > 2 else "map"); env = {**os.environ, "PLACE": place, "PYTHONPATH": HERE}; os.environ.update(env); sys.path.insert(0, HERE)
run = lambda *a: subprocess.Popen([sys.executable, *a], cwd=HERE, env=env)


def wait(*p):
    if any([q.wait() for q in p]): sys.exit(1)


if at <= 0: wait(run("overture.py"))
from data import CFG, P, ROOM, WORK      # noqa: E402
SKY = {"day": "kloofendal_48d_partly_cloudy_puresky", "golden": "qwantani_late_afternoon_puresky", "dusk": "kloppenheim_06_puresky", "night": "qwantani_dusk_2_puresky"}.get(P["sky"], "qwantani_puresky"); CFG.setdefault("sky_from", [SKY, round(math.degrees(math.atan2(*P["light"]["dir"][:2])) % 360, 1)])      # false in the settings: no photographed sky
if at <= 1: wait(run("paths.py"), run("kind.py"))
for k, (sky, sun, *much) in enumerate([CFG["sky_from"], *CFG.get("skies", [])] if at <= 2 and CFG["sky_from"] else [], 1):      # [a pure sky on polyhaven.com, heading of the sun, how much evening color it gets]
    f = f"{ROOM}/skies/{sky}_4k.hdr"; to = f"{WORK}/sky{k}" if k > 1 else WORK; os.makedirs(f"{ROOM}/skies", exist_ok=True); os.makedirs(to, exist_ok=True)
    if sky.endswith(".json"): wait(run("clearsky.py", sky, to, *map(str, (much[1:2] or [1]) + (much[2:3] or [1]) + (much[:1] or [0])))); continue      # measured in the photos
    if sky.startswith("photo:"): wait(run("photosky.py", sky[6:], to, *map(str, much[1:3]))); continue
    if not os.path.exists(f): d = urllib.request.urlopen(urllib.request.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/{sky}_4k.hdr", headers={"User-Agent": "asset-fetch/1.0"})).read(); open(f, "wb").write(d)
    wait(run(os.path.join(HERE, "../../../site/shared/scene/dev/skies.py"), f, str(sun), to, *map(str, much)))
if at <= 3: own = f"places/{place}.py"; wait(run(own) if os.path.exists(os.path.join(HERE, own)) else run("-c", "from kit import *; street_life() if not P.get('wide') else None; done()"))
wait(run("pack.py"))
