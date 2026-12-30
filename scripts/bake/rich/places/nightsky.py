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
