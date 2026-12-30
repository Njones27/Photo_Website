"""Make tex/scans.webp, what the walls and statues of a rich place are made of: python3 scans.py <folder with the downloads>
Six CC0 photo scans from polyhaven.com (1k jpg: diffuse, OpenGL normal), saved as <name>_d.jpg and <name>_n.jpg, and mural.png from scripts/bake/rich/mural.py. Rows are the layers of uScan in shaders.js:
0 weathered stone, 1 cast concrete, 2 streaked metal, 3 brick, 4 speckled granite, 5 rows of granite blocks, a walk, 6 the etched faces of the Korean War mural. Four gray columns, 512 px each: brightness against the picture's own average, how worn (streaks, stains), normal x, normal y.
The walk has its height in place of how worn it is, from <name>_h.jpg: its joints are low. The mural is 1024 px wide: its left half in the first column, its right half in the second."""
import os, sys
import numpy as np
from PIL import Image
KINDS = [('grey_plaster_02', 60, 1.), ('concrete_wall_008', 60, 1.), ('rusty_metal_02', 90, 1.), ('red_brick_03', 90, 1.), ('granular_concrete', 30, 1.), ('square_cobblestone', 90, 1.)]
N, src = 512, sys.argv[1]; rows = []
def soft(a, r): # blur that wraps, so the tile still repeats
    p = np.pad(a, 3 * r, 'wrap'); f = np.fft.rfft2(p); y = np.fft.fftfreq(p.shape[0])[:, None]; x = np.fft.rfftfreq(p.shape[1])[None]
    return np.fft.irfft2(f * np.exp(-2 * (np.pi * r) ** 2 * (x * x + y * y)), p.shape)[3 * r:-3 * r, 3 * r:-3 * r]
def read(f): return np.asarray(Image.open(f'{src}/{f}.jpg').convert('RGB').resize((N, N), Image.LANCZOS), 'f4') / 255
for name, r, k in KINDS:
    d, n = read(name + '_d'), read(name + '_n'); l = d @ [.3, .6, .1]; worn = (d[..., 0] - d[..., 2]) / (d.sum(2) / 3 + .05); worn = np.clip(.5 + (worn - np.median(worn)) / (worn.std() + 1e-3) * .16, 0, 1)
    l = l / soft(l, r); l = np.clip(.5 + (l - 1) * .5 * min(1.6, .17 / l.std()) * k, 0, 1)
    if name == 'square_cobblestone': worn = read(name + '_h')[..., 0]; lo, hi = np.percentile(worn, [2, 80]); worn = np.clip((worn - lo) / (hi - lo), 0, 1)
    rows.append(np.hstack([l, worn, n[..., 0], n[..., 1]]))
m = np.asarray(Image.open(f'{src}/mural.png').convert('L'), 'f4') / 255; rows.append(np.hstack([m[:, :N], m[:, N:], np.full((N, 2 * N), .5)]))
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/scans.webp'); im = Image.fromarray((np.clip(np.vstack(rows), 0, 1) * 255).astype('u1')).convert('RGB'); im.save(f, quality=26, method=6); print(im.size, os.path.getsize(f) // 1024, 'KB')
