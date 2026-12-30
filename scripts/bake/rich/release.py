"""Makes the .tar files of finished places and lists them in content/places.json: python3 release.py <folder for the .tar files> <album id> [<album id> ...]"""
import hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..", ".."); LIST = ROOT + "/content/places.json"; to = sys.argv[1]; os.makedirs(to, exist_ok=True); names = json.load(open(LIST))
for place in sys.argv[2:]:
    text = open(f"{ROOT}/site/loc/{place}/place.json").read()
    for folder in sorted(set(re.findall(r"/w/([\w-]+/[0-9a-f]{8})/", text))):
        if folder in names: continue
        file = folder.replace("/", "-") + ".tar"; subprocess.run(["tar", "--owner=0", "--group=0", "--mtime=@0", "--sort=name", "-C", ROOT + "/site/w", "-cf", f"{to}/{file}", folder], check=True); d = open(f"{to}/{file}", "rb").read()
        names[folder] = dict(file=file, bytes=len(d), sha256=hashlib.sha256(d).hexdigest()); print(file, len(d) // 1000, "KB")
open(LIST, "w").write(json.dumps(dict(sorted(names.items())), indent=1) + "\n")
