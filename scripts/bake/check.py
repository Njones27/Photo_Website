"""Draw a baked place to see that its files are sound: python3 scripts/bake/check.py <album id> [--views overview,0,1] [--posters]

Uses its own small renderer in headless Chrome, not the site's scene, so a mistake in the files shows up here."""
import argparse, io, os, shutil, subprocess, sys, tempfile, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.normpath(os.path.join(HERE, "..", "..", "site"))
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split("?")[0].split("#")[0]; return os.path.join(HERE, "check.html") if path == "/check.html" else os.path.join(SITE, path.lstrip("/"))
    def do_POST(self):
        self.server.answer = self.path, self.rfile.read(int(self.headers["Content-Length"])); self.send_response(204); self.end_headers(); self.server.ready.set()
    def log_message(self, *a): pass


def draw(server, story, view, w, h, extra=""):
    server.ready.clear(); tmp = tempfile.mkdtemp(prefix="place-check-")
    p = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={tmp}", "--no-first-run", "--enable-unsafe-swiftshader", f"http://127.0.0.1:{server.server_port}/check.html?story={story}&view={view}&w={w}&h={h}{extra}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not server.ready.wait(90): sys.exit(f"{story} {view}: no picture after 90 s")
    finally: p.terminate(); p.wait(); shutil.rmtree(tmp, ignore_errors=True)
    path, body = server.answer
    if path == "/failed": sys.exit(f"{story} {view}: {body.decode()}")
    if not path.endswith("=0"): print("  buildings with clockwise corners:", path.split("=")[1])
    return Image.open(io.BytesIO(body)).convert("RGB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("story"); ap.add_argument("--views", default="overview,0"); ap.add_argument("--fov"); ap.add_argument("--az"); ap.add_argument("--eye", help="x_y_z_heading_pitch, to stand anywhere in view 0")
    ap.add_argument("--out", default="."); ap.add_argument("--name", default=""); ap.add_argument("--posters", action="store_true", help="also write stand-in posters into the place's folder"); o = ap.parse_args()
    s = ThreadingHTTPServer(("127.0.0.1", 0), Handler); s.ready = threading.Event(); threading.Thread(target=s.serve_forever, daemon=True).start(); extra = (f"&fov={o.fov}" if o.fov else "") + (f"&az={o.az}" if o.az else "") + (f"&eye={o.eye}" if o.eye else "")
    for v in o.views.split(","):
        f = os.path.join(o.out, f"{o.story}-{v}{o.name}.png"); draw(s, o.story, v, 1600, 1000, extra).save(f); print(f)
    if o.posters:
        for name, v, w, h in (("poster", "overview", 1600, 1000), ("poster-tall", "tall", 900, 1600)): draw(s, o.story, v, w, h, extra).save(os.path.join(SITE, "loc", o.story, name + ".webp"), quality=72, method=6)
