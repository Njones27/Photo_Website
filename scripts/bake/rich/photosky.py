"""The sky of a spot from his own photos there: python3 photosky.py <album>:<spot id>,<spot id>... <output folder> [gain] [vividness]
Each photo's sky is put where the camera pointed. Beside it the sky goes on mirrored and fades into the average color at each height, so nothing is made up and nothing repeats in view.
The photos are read from WORK/photos/<photo id>.jpg. The setting `sky_dark` is how bright the hills in it can be, `sky_clear` the share of its height at the top that has none, `sky_smooth` how even the sky right above them gets, `sky_inside` how much of its width is used, `sky_spread` how far round it goes on, in halves of the photo, `sky_top` how much of it is mirrored above its upper edge (0 lets the color there go on), `sky_high` the [red, green, blue] it is multiplied by straight above, and `sky_contrast` above 1 makes dark clouds darker and light ones lighter. In the settings: ["photo:<spot id>,<spot id>", 0, 0, gain, vividness]."""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter1d
from data import CFG, P, WORK

ids, to, gain, vivid = sys.argv[1].split(","), sys.argv[2], *([float(v) for v in sys.argv[3:5]] + [1., 1.][len(sys.argv) - 3:]); W, H = 4096, 1024; e = np.radians(((np.arange(H)[::-1] + .5) / H) ** 2 * 90)[:, None]; az = 360 - (np.arange(W) + .5)[None] / W * 360
total, weight = np.zeros((H, W, 3)), np.full((H, W, 1), 1e-6); means = []
for i in ids:
    s = next(s for s in P["spots"] if s["id"] == i); yaw = CFG.get("sky_at", {}).get(i, s["yaw"]); a = Image.open(f"{WORK}/photos/{s['photos'][0]}.jpg").convert("RGB"); a = np.asarray(a.resize((1600, round(1600 * a.height / a.width / 2) * 2), Image.LANCZOS)).astype(float) / 255; h, w = a.shape[:2]; a = a ** 2.2; f = .5 / np.tan(np.radians(s["hfov"] / 2)); half = s["hfov"] / 2 * CFG.get("sky_inside", .985)
    lum = gaussian_filter(a @ [.3, .6, .1], 1.5); dark = lum < CFG.get("sky_dark", .075); dark[:int(h * CFG.get("sky_clear", 0))] = False; ridge = np.where(dark.any(0), dark.argmax(0), h - 1); ridge = np.maximum(ridge, np.median(ridge) - .05 * h).astype(int) if CFG.get("sky_clear") else ridge; ridge = np.maximum(minimum_filter1d(ridge, 9) - 14, 8)      # where the hills begin
    under = gaussian_filter(np.stack([a[max(0, r - 8):r, x].mean(0) for x, r in enumerate(ridge)]), (CFG.get("sky_smooth", 60), 0), mode="nearest"); under *= np.where(under.max(1, keepdims=True) > .5, np.array([[.90, .74, .74]]), 1.); y_ = np.arange(h)[:, None]; k = np.clip((y_ - ridge[None] + 40) / 40, 0, 1)[..., None]; a = a * (1 - k) + under[None] * k      # below them the lowest sky goes on
    d = (az - yaw + 540) % 360 - 180; m = np.abs((d / half + 1) % 4 - 2) - 1; q = np.radians(-m * half); p = np.radians(s["pitch"])                       # mirrored at the sides of the photo
    X, Y, Z = np.sin(q) * np.cos(e), np.cos(q) * np.cos(e), np.sin(e) * np.ones_like(q); fw = Y * np.cos(p) + Z * np.sin(p); up = -Y * np.sin(p) + Z * np.cos(p); u = (X / fw * f + .5) * w - .5; v = h / 2 - up / np.maximum(fw, .05) * f * w - .5
    top = v < 0; g = np.stack([map_coordinates(a[..., c], [np.clip(np.where(top, -v * CFG.get("sky_top", .35), v), 0, h - 1), np.clip(u, 0, w - 1)], order=1, mode="nearest") for c in range(3)], -1); mean = g.mean(1, keepdims=True); means.append(mean); high = np.clip(-v / h / .3, 0, 1)[..., None]; g = g * (1 - high) + mean * high
    k = np.clip(CFG.get("sky_spread", 1.9) - np.abs(d) / half, 0, 1)[..., None]; k = k * k * (3 - 2 * k); k = np.broadcast_to(k, (H, W, 1)); total += g * k; weight += k
base = sum(means) / len(means); base = gaussian_filter(base, (30, 0, 0)); k = np.clip(weight, 0, 1); L = total / weight * k + base * (1 - k); L = np.stack([gaussian_filter(L[..., c], (0, 1.2), mode=("nearest", "wrap")) for c in range(3)], -1); l = (L @ [.3, .6, .1])[..., None]; L = np.maximum(l + (L - l) * vivid, .002) * gain * np.clip(l / .45, .3, 1.6) ** (CFG.get("sky_contrast", 1) - 1)
if CFG.get("sky_high"): k = np.clip((np.degrees(e) - 8) / 42, 0, 1)[..., None]; k = k * k * (3 - 2 * k); L = L * (1 - k + k * np.array(CFG["sky_high"]))      # deeper blue overhead
for name, n, q in (("sky-hd.webp", 1, 84), ("sky.webp", 2, 78)):
    A = L.reshape(H // n, n, W // n, n, 3).mean((1, 3)); v = np.clip(A / 6, 0, 1) ** (1 / 2.4) * 255 + np.random.default_rng(1).uniform(-.5, .5, (*A.shape[:2], 1)); Image.fromarray(np.clip(np.round(v), 0, 255).astype("u1")).save(f"{to}/{name}", quality=q, method=6); print(name, os.path.getsize(f"{to}/{name}") // 1024, "KB, light", L.mean((0, 1)).round(3))
