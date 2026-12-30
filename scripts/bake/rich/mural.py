"""Draws the etched faces of the mural wall at the Korean War Veterans Memorial: python3 mural.py <out.png>
They are the figures of figure.py from many sides, not real people. dev/scans.py puts the picture with the other scans."""
import math, os, random, sys, tempfile
import bpy, numpy as np
from PIL import Image, ImageFilter
from data import WORK
W, H, rnd = 1024, 512, random.Random(5)


def faces(size=230):
    """Heads and shoulders with light from one side, cut out."""
    out = []; sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = "Standard"
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.type = "ORTHO"; cam.data.ortho_scale = .74; sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 2.3; sun.data.angle = .3; sc.collection.objects.link(sun)
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .75; mats = {}
    for name, c in (("skin", .46), ("cloth", .20), ("hat", .20)):
        q = mats[name] = bpy.data.materials.new(name); q.use_nodes = True; b = q.node_tree.nodes["Principled BSDF"].inputs; b["Base Color"].default_value = (c, c, c, 1); b["Roughness"].default_value = .75
    for who in ("patrol0", "patrol1", "patrol2", "infantry0", "infantry1", "infantry2"):
        with bpy.data.libraries.load(f"{WORK}/{who}.blend") as (src, dst): dst.objects = src.objects
        mine = [o for o in dst.objects if o.type == "MESH"]; head = next(o for o in mine if o.name.startswith("head")); mid = np.mean([head.matrix_world @ v.co for v in head.data.vertices], 0)
        for o in mine: sc.collection.objects.link(o); o.data.materials.clear(); o.data.materials.append(mats["skin" if o.name[:4] in ("head", "hand") else "hat" if o.name[:3] in ("hel", "hat", "hai", "gun") else "cloth"]); [setattr(p, "use_smooth", True) for p in o.data.polygons]
        for o in mine:
            if o.name.startswith("helmet"): lo = min((o.matrix_world @ v.co).z for v in o.data.vertices); o.scale.z *= .74; o.location.z = lo - (lo - o.location.z) * .74 - .015                                # seen from the front, a real one is wider than high
        bpy.context.view_layer.update()
        for k in range(4):
            a = [-.95, -.35, .3, .9][k] + rnd.uniform(-.15, .15); f = np.array([math.sin(a), -math.cos(a), .04 + rnd.uniform(-.1, .1)]) * 3      # figures face -y in Blender
            cam.location = mid + f + np.array([0, 0, .03]); cam.rotation_euler = (math.pi / 2 - .02, 0, a); sun.rotation_euler = (.9, rnd.choice([-1, 1]) * .6, a + rnd.choice([-1, 1]) * .8)
            p = tempfile.mktemp(".png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True); out.append(Image.open(p).convert("LA").copy()); os.remove(p)
        for o in dst.objects: bpy.data.objects.remove(o)
    seen = lambda c: (np.asarray(c.split()[1], "f4")[size // 3:size // 2, size * 2 // 5:size * 3 // 5] > 128).mean()
    return [c for c in out if seen(c) > .95]


def etch(cuts):
    """Faces of every size, crossing the picture's sides so that it repeats. They rise and fall in the wall like a line of hills."""
    im = np.zeros((H, W), "f4"); spots = []
    for k in range(4000):
        if len(spots) > 120: break
        s = rnd.choice([170, 210, 140, 115, 250, 100]); x, y = rnd.uniform(0, W), 95 + 60 * math.sin(k * 1.7) + rnd.uniform(0, 330)
        if any(min(abs(x - a), W - abs(x - a)) < (s + b) * .20 and abs(y - c) < (s + b) * .27 for a, c, b in spots): continue
        spots.append((x, y, s))
    for x, y, s in sorted(spots, key=lambda q: q[2]):
        c = rnd.choice(cuts); c = c.transpose(Image.FLIP_LEFT_RIGHT) if rnd.random() < .5 else c; c = c.resize((s, s), Image.LANCZOS); l, a = (np.asarray(q, "f4") / 255 for q in c.split()); l = np.clip((l - np.percentile(l[a > .5], 4)) / (np.ptp(np.percentile(l[a > .5], [2, 99.7])) + .01), 0, 1) ** .9
        v, u = np.mgrid[0:s, 0:s] / (s - 1) - .5; a = a * np.clip((.47 - np.abs(u)) / .12, 0, 1) * np.clip((.30 - v) / .26, 0, 1)                         # shoulders fade into the stone
        ys, xs = np.mgrid[0:s, 0:s]; ys = ys + int(y - s / 2); xs = (xs + int(x - s / 2)) % W; ok = (ys >= 0) & (ys < H); im[ys[ok], xs[ok]] = im[ys[ok], xs[ok]] * (1 - a[ok]) + (l * a)[ok]
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype("u1"))


if __name__ == "__main__": im = etch(faces()); im.save(sys.argv[1]); print(im.size, "mean", np.asarray(im).mean())
