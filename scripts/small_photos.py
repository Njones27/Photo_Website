"""Make the phone sized copies of the photos (WebP) and list them in site/portfolio.js.

Run it after scripts/build_site_set.py, or whenever site/p or site/k changed, then release the copies and commit the lists:
    python3 scripts/small_photos.py [folder that holds p/ and k/, default site]
    node scripts/places.mjs pack

They are made from the published files, so the originals are not needed. Each album gets a folder named after its content,
site/w/photos-<album>/<hash>/, so the copies are cached for a year, and reach the site the way the 3D places do (scripts/places.mjs).
In portfolio.js, `small` gives each album's folder, and a photo with copies has
  sm  the width of <id>.webp             any photo as wide as a phone's screen
  md  the width of <id>-cover.webp       covers only, for where one fills the whole height of a phone
  fw  the width of its full file, so the browser can choose between them
"""
import hashlib, io, json, os, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SITE = os.path.join(ROOT, "site")
SMALL, SMALL_Q = 1320, 76     # the widest phones are 440 points across at 3 pixels each
COVER, COVER_Q = 2000, 72

def webp(im, width, quality):
    out = io.BytesIO()
    im.resize((width, round(width * im.height / im.width)), Image.LANCZOS).save(out, "WEBP", quality=quality, method=6, icc_profile=im.info.get("icc_profile"))
    return out.getvalue()

def copies(photo, cover, source, packs):
    """The files for one photo, by name, and what portfolio.js says about them."""
    if photo.get("src"): im = Image.open(os.path.join(source, photo["src"].split("?")[0]))
    else:
        n, x, y, w, h = photo["pack"]; im = Image.open(os.path.join(source, packs[n])).crop((x, y, x + w, y + h))
    im.load(); info = im.info; im = im.convert("RGB"); im.info = info
    if photo.get("src") and im.width <= SMALL: return {}, {}
    files, says = {f"{photo['id']}.webp": webp(im, min(SMALL, im.width), SMALL_Q)}, dict(sm=min(SMALL, im.width), fw=im.width)
    if cover and im.width > COVER: files[f"{photo['id']}-cover.webp"] = webp(im, COVER, COVER_Q); says["md"] = COVER
    return files, says

def main():
    source = sys.argv[1] if len(sys.argv) > 1 else SITE
    path = os.path.join(SITE, "portfolio.js"); text = open(path).read()
    data = json.loads(text[text.index("{"):text.rindex("}") + 1])
    covers = {s["cover"] for s in data["stories"].values()}
    tiles = set(re.findall(r"tile: '([^']+)'", open(os.path.join(SITE, "gallery.html")).read()))   # some come from an album without stories
    photos = [p for p in data["photos"] if p.get("src") or p["id"] in tiles]
    with ThreadPoolExecutor(os.cpu_count()) as pool: made = list(pool.map(lambda p: copies(p, p["id"] in covers, source, data["packs"]), photos))
    for p in data["photos"]:
        for k in ("sm", "md", "fw"): p.pop(k, None)
    albums = {}
    for p, (files, says) in zip(photos, made): p.update(says); albums.setdefault(p["album"], {}).update(files)
    data["small"], total = {}, 0
    for album, files in sorted(albums.items()):
        if not files: continue
        digest = hashlib.sha256(b"".join(name.encode() + files[name] for name in sorted(files))).hexdigest()[:8]
        parent = os.path.join(SITE, "w", f"photos-{album}"); folder = os.path.join(parent, digest)
        shutil.rmtree(parent, ignore_errors=True); os.makedirs(folder)
        for name, body in files.items(): total += len(body); open(os.path.join(folder, name), "wb").write(body)
        data["small"][album] = f"w/photos-{album}/{digest}/"
    open(path, "w").write("window.PORTFOLIO = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print(f"{sum(len(f) for f, _ in made)} copies in {len(data['small'])} albums, {total / 1e6:.0f} MB")

if __name__ == "__main__": main()
