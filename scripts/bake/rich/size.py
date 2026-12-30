"""What a visitor downloads for places, with the scene's shared pictures: python3 size.py [<album id> ...]. Limits: 3.5 MB on a phone, 8 MB on a computer."""
import gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "../../../site"); TEX = "/shared/scene/tex/"
def gz(p): return 0 if not os.path.exists(SITE + p) else len(gzip.compress(open(SITE + p, "rb").read(), 9)) if p.endswith(".bin") else os.path.getsize(SITE + p)
def sizes(place):
    m = json.load(open(f"{SITE}/loc/{place}/place.json")); r = m.get("rich") or {}; f = m["files"]; M = m["models"] + r.get("flights", []); skins = {x["skin"] for x in M if "skin" in x}; domes = [f"sky{k or ''}" for k in (0, 2, 3, 4)]; wood = bool(r.get("forest"))
    pc = [f + n for n in ("place.bin", "buildings.bin", "ground-hd.webp", "near-hd.webp", "kind.png", "far.webp", "water.png", "paths-hd.webp", *(d + "-hd.webp" for d in domes))] + [TEX + n for n in ("ground.webp", "scans.webp", "trees-real-hd.webp", "tree.bin")] + [TEX + "forest-hd.webp"] * wood
    ph = [f + n for n in ("place-lite.bin", "buildings-lite.bin", "ground.webp", "near.webp", "kind.png", "far.webp", "water.png", "paths.webp", *(d + ".webp" for d in domes))] + [TEX + n for n in ("ground-lite.webp", "scans.webp", "trees-real.webp")] + [TEX + "forest.webp"] * wood
    return sum(map(gz, {*ph, *skins, *(x.get("lite") or x["file"] for x in M if not x.get("hd"))})) / 1e6, sum(map(gz, {*pc, *skins, *(x["file"] for x in M)})) / 1e6
if __name__ == "__main__":
    for place in sys.argv[1:] or [d for d in sorted(os.listdir(SITE + "/loc")) if os.path.exists(f"{SITE}/loc/{d}/place.json") and '"rich"' in open(f"{SITE}/loc/{d}/place.json").read()]:
        a, b = sizes(place); have = os.path.isdir(SITE + json.load(open(f"{SITE}/loc/{place}/place.json"))["files"]); print(f"{place}: phone {a:.2f} MB, computer {b:.2f} MB", "" if have else "(files are not here)", "TOO HEAVY" if a > 3.5 or b > 8 else "")
