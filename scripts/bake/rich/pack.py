"""Puts the rich place together from the format 2 one and what the other scripts made, and prints what a phone and a computer download: PLACE=<id> python3 pack.py"""
import glob, gzip, hashlib, io, json, os, shutil, struct
import numpy as np, shapely
from PIL import Image
from data import BASE, CFG, P as old, PLACE, S as src, SITE as R, WORK as W, blocks, heights
from squeeze import squeeze

have = lambda n: os.path.exists(f"{W}/{n}"); get = lambda p: open(p, "rb").read(); saved = lambda n, other: json.load(open(f"{W}/{n}")) if have(n) else other
EXTRA = saved("extras.json", dict(flights=[], stand={}, plants={}, files=[])); FLIGHTS, PLANTS = EXTRA["flights"], EXTRA["plants"]; GONE = saved("gone.json", dict(near=[], areas=[])); GONE, AREAS = GONE["near"], [shapely.Polygon(a).buffer(0) for a in GONE["areas"]]; MODELS = saved("models.json", old.get("models") or []); lite = CFG.get("phone") or dict(trees=26000, buildings=6800)
Q = {"ground-hd.webp": 23, "ground.webp": 0, "far.webp": 50, "near-hd.webp": 44, "near.webp": 54, **CFG.get("quality", {})}      # of the pictures from the air; ground.webp stays as it is when 0


def webp(im, q): b = io.BytesIO(); im.save(b, "webp", quality=q, method=6); return b.getvalue()




def graded(im, n):      # `grade` in the settings: [red, green, blue, how vivid, contrast], the same of `far.webp` in `grade_far`
    g = CFG.get("grade_far" if n == "far.webp" else "grade") or CFG.get("grade")
    if not g: return im
    if len(g) == 4: g = [*g[1:], 1 - g[0], 1]      # the short form: [how much color goes, red, green, blue]
    c = np.asarray(im).astype("f4") / 255; l = (c @ np.array([.3, .6, .1], "f4"))[..., None]; c = (l + (c - l) * g[3]) * np.array(g[:3], "f4"); m = c.mean(); c = m + (c - m) * g[4]; return Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("u1"))


out = {n: get(f"{W}/own-{n}" if n == "water.png" and have("own-water.png") else src + n) for n in os.listdir(src)}; photo = lambda n, size=None: (lambda im: im.resize((size, size), Image.LANCZOS) if size else im)(graded(Image.open(f"{W}/own-{n}" if have(f"own-{n}") else src + n).convert("RGB"), n))
out["paths.webp"], out["paths-hd.webp"], out["kind.png"] = get(W + "/paths-phone.webp"), get(W + "/paths-hd.webp"), get(W + "/kind.png"); dome = have("sky.webp")
if dome: out["sky.webp"], out["sky-hd.webp"] = get(W + "/sky.webp"), get(W + "/sky-hd.webp")      # from site/shared/scene/dev/skies.py
DOMES = 1 + len(CFG.get("skies", [])) if dome else 0
for k in range(2, DOMES + 1): out[f"sky{k}.webp"], out[f"sky{k}-hd.webp"] = get(f"{W}/sky{k}/sky.webp"), get(f"{W}/sky{k}/sky-hd.webp")
if Q["ground.webp"]: out["ground.webp"] = webp(photo("ground-hd.webp", 2048), Q["ground.webp"])
out["ground-hd.webp"] = webp(photo("ground-hd.webp"), Q["ground-hd.webp"])
if "far.webp" in out: out["far.webp"] = webp(photo("far.webp"), Q["far.webp"])                    # ten kilometres off, in the haze
PX = {"near-hd.webp": 2048, "near.webp": 1024, **CFG.get("pixels", {})}
for n, size in PX.items(): out[n] = webp(photo("near-hd.webp", size), Q[n])      # under clean lawns and streets it only gives the color

# trees planted by hand come first, so that a phone has them too
tn = old["trees"]["count"]; b = heights(); b += out["place.bin"][len(b):]; body = len(b) - tn * 10; ox, oy = old["trees"]["origin"]; GROVE = PLANTS.get("grove", []); GARDEN = shapely.union_all([shapely.Polygon(q) for q in PLANTS.get("clear", [])])
PER = 4 if all(abs(g[0] - ox) < 8190 and abs(g[1] - oy) < 8190 for g in GROVE) else 2      # steps in a meter: half meters where the planted trees reach further than 8 km from the middle of the list
if PER != 4: t_ = np.frombuffer(b[body:], np.dtype([("x", "<i2"), ("y", "<i2"), ("r", "u1", 6)])).copy(); t_["x"] = np.round((t_["x"] / 4 + ox) * PER); t_["y"] = np.round((t_["y"] / 4 + oy) * PER); ox, oy = old["trees"]["origin"] = [0, 0]; b = b[:body] + t_.tobytes(); old["trees"]["per"] = PER


SPOT = shapely.STRtree([shapely.Point(g[0], g[1]) for g in GROVE])
def clear(r): x, y = np.frombuffer(r[:4], "<i2") / PER + [ox, oy]; return not GARDEN.contains(shapely.Point(x, y)) and not len(SPOT.query(shapely.Point(x, y), "dwithin", 5))


T = [struct.pack("<hhHBBBB", round((x - ox) * PER), round((y - oy) * PER), round((z - old["trees"]["z0"]) * 32), round(h * 4), round(w * 8), (k * 7) & 31, (2 if k % 3 else 4) << 5 | 24) for k, (x, y, h, w, z) in enumerate(GROVE)] + [r for r in (b[body + k * 10:body + k * 10 + 10] for k in range(tn)) if clear(r)]
if have("trees.bin"): t_ = get(W + "/trees.bin"); T = [t_[k:k + 10] for k in range(0, len(t_), 10)]; tn = len(T); old["trees"].update(dict(per=PER) if (PER := saved("per.json", 4)) != 4 else {}); old["trees"]["palette"] = saved("palette.json", old["trees"]["palette"])      # a forest from woods.py
T = T[:tn]; T += T[len(T) - tn:] if len(T) < tn else []                         # the count stays as it was: where more were cleared than planted, the last few are listed twice
if CFG.get("crowns"):      # [width, height] of the trees in a wood and [width, height] of the others, against what the survey says: scanned trees are thinner than drawn ones, and from high above the ground shows between them
    A = np.frombuffer(b"".join(T), np.dtype([("x", "<i2"), ("y", "<i2"), ("z", "<u2"), ("h", "u1"), ("w", "u1"), ("k", "u1", 2)])).copy(); K = np.asarray(Image.open(io.BytesIO(out["kind.png"]))); e = old["near"]; i, j = ((A["x"] / PER + ox - e["x"]) / e["size_m"] * len(K)).astype(int), ((e["y"] - A["y"] / PER - oy) / e["size_m"] * len(K)).astype(int); inside = (i >= 0) & (j >= 0) & (i < len(K)) & (j < len(K)); wood = ~inside; wood[inside] = K[j[inside], i[inside]] == 2
    for k, m in (("w", 0), ("h", 1)): A[k] = np.clip(A[k] * np.where(wood, *(c[m] for c in CFG["crowns"])), 8, 255)
    T = [A.tobytes()]
out["place.bin"] = b[:body] + b"".join(T); lite["trees"] = min(lite["trees"], tn); out["place-lite.bin"] = out["place.bin"][:body + lite["trees"] * 10]


# plain buildings: drop those a model replaces, and keep the order (most visible first)
def keep(p):
    c = p.mean(0)
    if any(np.hypot(c[0] - x, c[1] - y) < far for x, y, far in GONE): return False
    q = shapely.Polygon(p).buffer(0) if len(p) > 2 and AREAS else None; return q is None or not any(q.intersection(a).area > .5 * q.area for a in AREAS)


def wall(r, p):      # `walls` in the settings: [x0, y0, x1, y1, kind of wall], the last one that fits counts
    for x0, y0, x1, y1, k in CFG.get("walls", []):
        if x0 < p.mean(0)[0] < x1 and y0 < p.mean(0)[1] < y1: r = r[:3] + bytes([k]) + r[4:]
    return r


recs = [(wall(r, p), p) for r, p in blocks() if keep(p)]
if CFG.get("towers"):      # the name of a list from gaps.py: towers the map has no body for
    for t in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "places", CFG["towers"] + ".json"))): p = np.array(t["at"]); recs.append((bytes([len(p), *t["colors"], t["wall"], 1, 0, 0, round(t["storey"] * 10)]) + struct.pack("<hHHBB", round(t["base"] * 10), round(t["height"] * 10), 0, 255, 0) + np.round(p * 4).astype("<i2").tobytes(), p))
SPOTS = old["spots"]
if recs:
    worth = lambda r, p: struct.unpack("<H", r[10:12])[0] / 10 / (120 + min(np.hypot(p.mean(0)[0] - s["x"], p.mean(0)[1] - s["y"]) for s in SPOTS))
    out["buildings.bin"] = b"".join(r for r, _ in recs); L = sorted(sorted(range(len(recs)), key=lambda i: -worth(*recs[i]))[:lite["buildings"]]); out["buildings-lite.bin"] = b"".join(recs[i][0] for i in L); lite["buildings"] = len(L)
h = hashlib.sha256()
for n in sorted(out): h.update(out[n])
f = f"/w/{PLACE}/{h.hexdigest()[:8]}/"; os.makedirs(R + f, exist_ok=True)
for n, v in out.items(): open(R + f + n, "wb").write(v)

# every new model in one folder, named after what is in it. `models` in the settings: a name that places with the same models share
OLD = {m["file"] for m in old.get("models") or []}; ALL = MODELS + FLIGHTS; fresh = sorted({m[k] for m in ALL for k in ("file", "lite") if k in m and m[k] not in OLD}, key=lambda x: x.split("/")[-1]); mh = hashlib.sha256(b"squeezed 1"); names = [x.split("/")[-1] for x in fresh]; assert len(names) == len(set(names)), "two different models share a name"
for x in [R + x for x in fresh] + [f"{W}/{n}" for n in EXTRA["files"]]: mh.update(get(x))
box = f"/w/{CFG.get('models', PLACE)}-models/{mh.hexdigest()[:8]}/"
if fresh: os.makedirs(R + box, exist_ok=True)
for x in fresh: open(R + box + x.split("/")[-1], "wb").write(squeeze(get(R + x)))
for n in EXTRA["files"]: shutil.copyfile(f"{W}/{n}", R + box + n)
for m in ALL:
    for k in ("file", "lite"):
        if m.get(k) in fresh: m[k] = box + m[k].split("/")[-1]
    if "skin" in m: m["skin"] = box + m["skin"]
    if "paint" in m: m["paint"] = box + m["paint"]

new = json.loads(json.dumps(old)); new["files"] = f
for s in new["spots"]: s.update(EXTRA["stand"].get(s["id"], {}))
unknown = set(EXTRA["stand"]) - {s["id"] for s in new["spots"]}; new["spots"] = CFG.get("spots") or EXTRA.get("spots") or new["spots"]; assert not unknown, f"no such spots: {unknown}"
for s in new["spots"]: s.update(CFG.get("approach", {}).get(s["id"], {}))      # `approach`: {spot id: {steep, beside}}, where the way down would cross a building or a model behind the photographer
mute = lambda c: [round(sum(c) / 3 + (v - sum(c) / 3) * min(1, .16 / (max(c) - min(c) + 1e-6)), 3) if max(c) - min(c) > .16 and not c[0] > c[1] > c[2] * .9 else v for v in c] if "mute" not in CFG else [round(sum(c) / 3 + (v - sum(c) / 3) * min(1, CFG["mute"] * (2.2 if c[0] > c[1] > c[2] * .9 else 1) / (max(c) - min(c) + 1e-6)), 3) for v in c]      # `mute` in the settings: the most color a wall may have. Otherwise only paint that no real roof has, such as the pink one on the Mall
if recs: new["buildings"] = {**old["buildings"], "palette": [mute(c) for c in old["buildings"]["palette"]], "count": len(recs), "bytes": len(out["buildings.bin"])}
if recs and CFG.get("lightness"): new["buildings"]["palette"] = [[round(v * CFG["lightness"], 4) for v in c] for c in new["buildings"]["palette"]]      # how light walls and roofs are, 1 as measured
new["models"] = MODELS; new["credit"] = old["credit"] + CFG.get("credit", []); new["trees"]["count"] = tn
if CFG.get("palette"): new["trees"]["palette"] = CFG["palette"]      # the seven colors of its trees, where the survey from the air saw winter or shade
if CFG.get("leaves"): s_, g_ = CFG["leaves"]; new["trees"]["palette"] = [[round(max(.004, (m_ + (v - m_) * s_) * g_), 4) for v in c] for c in old["trees"]["palette"] for m_ in [c[0] * .3 + c[1] * .6 + c[2] * .1]]      # [how vivid, how light]: a camera's curve pales strong colors
if PLANTS.get("pools"): new["pools"] = (old.get("pools") or []) + PLANTS["pools"]
sharp = saved("sharp.json", None); rich = {"lite": lite, "mural": PLANTS.get("mural"), "sky": CFG.get("sky"), "beds": PLANTS.get("beds"), "dome": dome, "domes": DOMES if DOMES > 1 else None, "flights": FLIGHTS, "sharp": sharp, **{k: CFG.get(k) for k in ("ways", "runways", "airfield", "wild", "scrub", "film")}, **CFG.get("rich", {}), **PLANTS.get("rich", {})}      # `rich` in the settings, or in what a script passes as plants: anything else the scene knows
new["rich"] = {k: v for k, v in rich.items() if v not in (None, [], {}, False)}; new["light"] = {**old["light"], **CFG.get("light", {})}; new.update(CFG.get("place", {}))
if os.path.exists(f"{R}/loc/{PLACE}/place.json"): new["rich"].update({k: v for k, v in (json.load(open(f"{R}/loc/{PLACE}/place.json")).get("rich") or {}).items() if k == "above"})      # above.py measured it, and a new pack keeps it
json.dump(new, open(f"{R}/loc/{PLACE}/place.json", "w"), separators=(",", ":"))

# what is downloaded, with the scene's own pictures of trees and stone
TEX = R + "/shared/scene/tex/"; gz = lambda p: len(gzip.compress(get(p), 9)) if p.endswith(".bin") else os.path.getsize(p); files = lambda *n: sum(gz(R + f + x) for x in n if x in out); extra = sum(gz(R + box + n) for n in EXTRA["files"])
hd = files("place.bin", "buildings.bin", "ground-hd.webp", "near-hd.webp", "kind.png", "far.webp", "water.png", "paths-hd.webp", *(f"sky{k or ''}-hd.webp" for k in (0, 2, 3, 4))) + sum(gz(R + x) for x in {m["file"] for m in ALL}) + extra + sum(gz(TEX + n) for n in ("scans.webp", "trees-real-hd.webp", "tree.bin", "ground.webp", *(["forest-hd.webp"] if CFG.get("rich", {}).get("forest") else [])))
ph = files("place-lite.bin", "buildings-lite.bin", "ground.webp", "near.webp", "kind.png", "far.webp", "water.png", "paths.webp", *(f"sky{k or ''}.webp" for k in (0, 2, 3, 4))) + sum(gz(R + x) for x in {m.get("lite") or m["file"] for m in ALL if not m.get("hd")}) + extra + sum(gz(TEX + n) for n in ("scans.webp", "trees-real.webp", "ground-lite.webp", *(["forest.webp"] if CFG.get("rich", {}).get("forest") else [])))
print(f"{PLACE}: phone {ph / 1e6:.2f} MB of 3.5, computer {hd / 1e6:.2f} MB of 8", f, box if fresh else "", {n: gz(R + f + n) // 1000 for n in sorted(out)}); assert ph < 3.5e6 and hd < 8e6, "too heavy: see `quality` and `phone` in the README"
