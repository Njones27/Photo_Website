"""The night sky over a city, for places whose stops look up after dark."""
import math, numpy as np
from kit import WORK

TAU = 2 * math.pi


def dark_sky():
    """A city's own night: deep blue overhead, and a warm haze of street light low in the sky. Twenty times as bright as it is shown, `air` in the settings takes that back."""
    from PIL import Image
    for n, W_, H_ in (("sky", 2048, 512), ("sky-hd", 4096, 1024)):
        e = (((np.arange(H_)[::-1] + .5) / H_) ** 2 * 90)[:, None, None]; az = (np.arange(W_) / W_ * TAU)[None, :, None]; uneven = 1 + .16 * np.sin(az * 2 + .7) + .10 * np.sin(az * 3 + 2.1) + .06 * np.sin(az * 7)
        a = 20 * (np.array([.0017, .0027, .0088]) + np.array([.0016, .0022, .0050]) * np.exp(-e / 26) + np.array([.034, .0195, .0105]) * np.exp(-e / 7.5) * uneven); a = (a / 6) ** (1 / 2.4) * 255 + np.random.default_rng(3).uniform(-.5, .5, (H_, W_, 1))
        Image.fromarray(np.clip(np.round(a), 0, 255).astype("u1")).save(f"{WORK}/{n}.webp", quality=94, method=6)


PUNCH = 1.      # how much of the photo edit the last pass gives, `film` in the settings, and at night .3 of it


def film(L):
    """What the last pass of the scene makes of light, from 0 to 1 (`develop` and the lines after it in shaders.js)."""
    c = np.maximum(L, 0) * 2.05 @ np.array([[.842479062, .042328242, .042375655], [.0784336, .878468636, .0784336], [.079223745, .079166127, .879142974]])
    x = (np.clip(np.log2(np.maximum(c, 1e-6)), -12.47393, 4.026069) + 12.47393) / 16.5; y = x * x; z = y * y; c = 15.5 * z * y - 40.14 * z * x + 31.96 * z - 6.868 * y * x + .4298 * y + .1191 * x - .00232
    c = np.maximum(c, 0) ** 1.3; l = (c @ [.2126, .7152, .0722])[..., None]; c = l + (c - l) * 1.48; c = np.clip(c @ np.array([[1.196879005, -.052896852, -.052971636], [-.098020881, 1.15190313, -.09804345], [-.099029744, -.098961177, 1.151073673]]), 0, 1)
    s = (c @ [.2126, .7152, .0722])[..., None]; k = np.clip((np.maximum(c[..., :1], c[..., 1:2]) - c[..., 2:3] - .08) / .47, 0, 1); k = k * k * (3 - 2 * k); m = (.10 + .26 * k) * (1 - .55 * PUNCH); c = c * (1 - m) + s * m + np.array([.020, .026, .034]) * (1 - s) ** 2 * (1 - .75 * PUNCH)
    k = np.clip(c, 0, 1); k = k * .66 + k * k * (3 - 2 * k) * .34; t = (k @ [.2126, .7152, .0722])[..., None]; b = np.clip((k[..., 2:3] - np.maximum(k[..., :1], k[..., 1:2])) / .25, 0, 1); b = b * b * (3 - 2 * b); return c * (1 - PUNCH) + np.maximum(t + (k - t) * (1.05 + .30 * b), 0) * PUNCH


def light_of(rgb):
    """The light that the last pass turns into this color of a photo, 0 to 255."""
    from scipy.optimize import least_squares
    return np.exp(least_squares(lambda q: film(np.exp(q)[None])[0] - np.array(rgb) / 255, np.log(np.maximum((np.array(rgb) / 255) ** 2.2, 1e-4)), bounds=(-11, 2)).x)


def painted(k, stops, heading, side=.55, bands=(), streaks=0, seed=5):
    """Sky k (1 is the first) in the colors of a photo. stops: (degrees above the horizon, red, green, blue as in the photo). heading: where the camera pointed, away from it the low glow fades to `side` of its light.
    bands: (height, thickness in degrees, red, green, blue, how closed) layers of long flat cloud. streaks: thin high cloud, 0 to 1."""
    import os
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    W_, H_ = 4096, 1024; e = ((np.arange(H_)[::-1] + .5) / H_) ** 2 * 90; az = 360 - (np.arange(W_) + .5) / W_ * 360; r = np.random.default_rng(seed); at = np.array([s[0] for s in stops], float); lg = np.log(np.array([light_of(s[1:]) for s in stops])); L = np.exp(np.stack([np.interp(e, at, lg[:, c]) for c in range(3)], -1)); L = np.stack([gaussian_filter(L[:, c], 9, mode="nearest") for c in range(3)], -1)[:, None] * np.ones((1, W_, 1))
    d = np.abs((az - heading + 540) % 360 - 180); away = np.clip((d - 35) / 110, 0, 1); away = away * away * (3 - 2 * away); L *= 1 - (away[None] * np.exp(-e / 40)[:, None] * (1 - side))[..., None]
    def noise(up, along): n = gaussian_filter(r.standard_normal((H_, W_)), (up, along), mode=("nearest", "wrap")); return n / n.std()
    wisp = .6 * noise(3, 34) + .5 * noise(7, 90) + .28 * noise(1.6, 9); wisp /= wisp.std()
    for h, thick, *c, much in bands:
        edge = h + thick * .30 * gaussian_filter(r.standard_normal(W_), 60, mode="wrap") * 15; a = np.exp(-(np.abs(e[:, None] - edge[None]) / (thick * .5)) ** 2.4); a = np.clip(a * 1.5 + wisp * .30 - (1.18 - much), 0, 1); a = a * a * (3 - 2 * a) * min(much, 1); L = L * (1 - a[..., None]) + light_of(c) * a[..., None]
    if streaks: a = np.clip(.5 * noise(16, 150) + .5 * noise(5, 60) + .2 * noise(2, 14) - .25, 0, 1.4) * np.exp(-((e - 26) / 20) ** 2)[:, None] * streaks; L *= 1 + (a * .55)[..., None] * np.array([1.15, 1., .92])
    to = WORK if k == 1 else f"{WORK}/sky{k}"; os.makedirs(to, exist_ok=True)
    for name, n in (("sky-hd", 1), ("sky", 2)):
        A = L.reshape(H_ // n, n, W_ // n, n, 3).mean((1, 3)); v = np.clip(A / 6, 0, 1) ** (1 / 2.4) * 255 + np.random.default_rng(1).uniform(-.5, .5, (*A.shape[:2], 1)); Image.fromarray(np.clip(np.round(v), 0, 255).astype("u1")).save(f"{to}/{name}.webp", quality=88, method=6)
