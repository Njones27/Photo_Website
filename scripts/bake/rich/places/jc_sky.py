"""Makes two of Nathan's photos ready for photosky.py: the sky alone, without people, trees and hills, cut 16 to 9 with the horizon where the spot has it.
PLACE=jc python3 places/jc_sky.py <folder with jc-ad0a3939.jpg and jc-ad0a4356.jpg from his site>. Writes WORK/photos."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from data import P, WORK
to = WORK + "/photos/"; os.makedirs(to, exist_ok=True); load = lambda n: np.asarray(Image.open(f"{sys.argv[1]}/{n}.jpg").convert("RGB").resize((2000, 1334), Image.LANCZOS)).astype(float)


def bare(a, ridge):
    """Below the ridge line the lowest sky goes on, softly."""
    y = np.arange(len(a))[:, None]; low = np.stack([a[int(r) - 26:int(r), x].mean(0) for x, r in enumerate(ridge)]); low = gaussian_filter(low, (45, 0), mode="nearest"); k = np.clip((y - ridge[None] + 26) / 26, 0, 1)[..., None]; return a * (1 - k) + low[None] * k


def save(a, spot, horizon):
    s = next(s for s in P["spots"] if s["id"] == spot); f = 1000 / np.tan(np.radians(s["hfov"] / 2)); t = int(np.clip(horizon - f * np.tan(np.radians(s["pitch"])) - 562.5, 0, 209)); Image.fromarray(np.clip(a[t:t + 1125], 0, 255).astype("u1")).save(f"{to}{s['photos'][0]}.jpg", quality=95)


x = np.arange(2000); a = load("jc-ad0a3939"); a = bare(a, np.interp(x, [0, 300, 480, 900, 1240, 2000], [488, 488, 540, 600, 620, 620])); a[:, 1240:] = a[:, :1240][:, ::-1][:, :760]; save(a, "jc-point", 835)
a = load("jc-ad0a4356"); l, r = 1225, 1435; t = np.linspace(0, 1, r - l)[None, :, None]; k = slice(430, 700); L, R = a[k, l - 14:l].mean(1, keepdims=True), a[k, r:r + 14].mean(1, keepdims=True); a[k, l:r] = L * (1 - t) + R * t
save(bare(a, np.interp(x, [0, 500, 900, 1300, 1700, 2000], [535, 582, 592, 612, 640, 655])), "jc-shore", 690)
