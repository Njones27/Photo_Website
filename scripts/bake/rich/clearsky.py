"""A clear evening sky, measured in the photos of a story: python3 clearsky.py <fit .json> <output folder> [gain] [vividness] [thin clouds, 0 to 1]
The fit holds the color of the sky by height and by distance from the sun: nine numbers for red, green and blue each, a least squares fit of the logarithm of the light over all the photos with a clear sky (see `basis`).
Writes sky-hd.webp and sky.webp as site/shared/scene/dev/skies.py does. In the settings: "sky_from": ["places/<name>.json", heading of the sun, thin clouds, gain, vividness]."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def basis(e, g):
    """e: degrees above the horizon, g: radians from the sun."""
    s = np.sqrt(np.clip(e, 1.2, 40) / 45); c = np.cos(g); g = np.degrees(g); return np.stack([s * 0 + 1, s, s ** 2, s ** 3, np.exp(-g / 12), np.exp(-g / 35), c, s * c, np.exp(-g / 35) * s], -1)


def sky(fit, W, H, gain=1., vivid=1., thin=0., seed=4):
    F = json.load(open(fit)); h, a = np.radians(F["sun"]); e = ((np.arange(H)[::-1] + .5) / H) ** 2 * 90; az = 2 * np.pi - (np.arange(W) + .5) / W * 2 * np.pi; E, A = np.radians(e)[:, None], az[None]
    g = np.arccos(np.clip(np.sin(E) * np.sin(a) + np.cos(E) * np.cos(a) * np.cos(A - h), -1, 1)); L = np.minimum(np.exp(basis(np.broadcast_to(e[:, None], g.shape), g) @ np.array(F["fit"])), 3.); l = (L @ [.3, .6, .1])[..., None]; L = np.maximum(l + (L - l) * vivid, .002)
    L[..., 1] = np.maximum(L[..., 1], L[..., 2] * .34)                           # a high sky is blue, never violet
    low = np.exp(-e / 2.5)[:, None, None] * (1 - np.exp(-np.degrees(g) / 60))[..., None]; L = L * (1 - low * .6) + low * .6 * np.array([.62, .62, .66])           # opposite the sun the horizon is a pale gray
    k = (np.exp(-(e / 14) ** 2)[:, None] * np.exp(-(np.degrees(g) / 75) ** 2))[..., None] * .8; L = L * (1 - k) + k * (L @ [.3, .6, .1])[..., None] * np.array([1.13, 1., .78])                # and pale gold on its side
    if thin:                                                                    # streaks of high cloud, long and level
        r = np.random.default_rng(seed); n = gaussian_filter(r.standard_normal((H, W)), (H / 300, W / 110), mode=("nearest", "wrap")); f = gaussian_filter(r.standard_normal((H, W)), (H / 420, W / 420), mode=("nearest", "wrap")); n = n / n.std() + .55 * f / f.std(); where = gaussian_filter(r.standard_normal((H, W)), (H / 40, W / 14), mode=("nearest", "wrap")); where /= where.std()
        c = np.clip((n - .3) / 3.2, 0, 1) * np.clip(where * .7 + .1, 0, 1) * np.exp(-((e - 10) / 5.5) ** 2)[:, None] * thin; L = L * (1 - c[..., None]) + c[..., None] * (L * .35 + np.array([1.05, .92, .84]) * (.7 + .5 * np.exp(-np.degrees(g) / 50))[..., None])
    return (L * gain).astype("f4"), e


if __name__ == "__main__":
    fit, to, gain, vivid, thin = sys.argv[1], sys.argv[2], *([float(v) for v in sys.argv[3:]] + [1., 1., 0.][len(sys.argv) - 3:])
    for name, W, H, q in (("sky-hd.webp", 4096, 1024, 84), ("sky.webp", 2048, 512, 80)):
        L, e = sky(fit, W, H, gain, vivid, thin); w = (np.cos(np.radians(e)) * np.sin(np.radians(e)) * np.gradient(-e))[:, None, None]; v = np.clip(L / 6, 0, 1) ** (1 / 2.4) * 255 + np.random.default_rng(1).uniform(-.5, .5, (H, W, 1)); f = f"{to}/{name}"; Image.fromarray(np.clip(np.round(v), 0, 255).astype("u1")).save(f, quality=q, method=6); print(name, os.path.getsize(f) // 1024, "KB, light of the sky", ((L * w).sum((0, 1)) / w.sum() / W).round(3))
