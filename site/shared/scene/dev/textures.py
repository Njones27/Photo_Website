"""Make tex/ground.webp, the close-up ground materials: python3 textures.py <folder with the downloads>
Seven CC0 photo textures from polyhaven.com (1k jpg, diffuse and OpenGL normal), saved as <name>_d.jpg and <name>_n.jpg. Rows follow the kinds in kind.png, 1 to 7.
Four gray columns, 512 px each: brightness against the picture's own average, red against green, normal x, normal y. The aerial picture gives the color, these only add what it is too coarse to show."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
KINDS = ['leafy_grass', 'forrest_ground_01', 'sandy_gravel_02', 'brown_mud_02', 'aerial_rocks_02', 'asphalt_02', 'coast_sand_01']
N, src = 512, sys.argv[1]; rows = []
def soft(a, r): # blur that wraps, so the tile still repeats
    p = np.pad(a, 3 * r, 'wrap'); f = np.fft.rfft2(p); y = np.fft.fftfreq(p.shape[0])[:, None]; x = np.fft.rfftfreq(p.shape[1])[None]
    return np.fft.irfft2(f * np.exp(-2 * (np.pi * r) ** 2 * (x * x + y * y)), p.shape)[3 * r:-3 * r, 3 * r:-3 * r]
for name in KINDS:
    d = np.asarray(Image.open(f'{src}/{name}_d.jpg').convert('RGB').resize((N, N), Image.LANCZOS), 'f4') / 255; n = np.asarray(Image.open(f'{src}/{name}_n.jpg').convert('RGB').resize((N, N), Image.LANCZOS), 'f4') / 255
    l = d @ [.3, .6, .1]; l = l / soft(l, 90); c = (d[..., 0] - d[..., 1]) / (d.sum(2) / 3 + .02); c = c - soft(c, 90) # no blotches larger than a third of the tile, which would show it repeating
    k = min(1.6, .16 / l.std()); rows.append(np.hstack([.5 + (l - 1) * .5 * k, .5 + c * .8, n[..., 0], n[..., 1]]))
out = Image.fromarray((np.clip(np.vstack(rows), 0, 1) * 255).astype('u1')); f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/ground.webp')
out.convert('RGB').save(f, quality=30, method=6); print(out.size, os.path.getsize(f) // 1024, 'KB')
