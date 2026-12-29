"""Pack what trees.mjs drew into tex/trees.webp: python3 trees.py <folder>. Four gray columns, 1024 px each: shade (bark below .25, leaves above .30), normal x, normal y, cover.
Rows: round x4 / tall x3, shrub / spruce x2, pine x2 / palm x2, bare x2."""
import os, sys
import numpy as np
from PIL import Image
c, n = (np.asarray(Image.open(f'{sys.argv[1]}/{f}.png').convert('RGBA'), 'f4') / 255 for f in ('color', 'normal'))
half = lambda x: (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4
a = c[..., 3:]; v = np.dstack([c[..., :1], n[..., :2]]) * a; v, a = half(half(v)), half(half(a)) # colors count only where there is a tree
levels = [(v, a)]
while levels[-1][0].shape[0] > 4: levels.append(tuple(half(x) for x in levels[-1]))
fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-4)
for x, w in levels[-2::-1]: fill = fill.repeat(2, 0).repeat(2, 1); fill = x + fill * (1 - np.minimum(w, 1)) # carry the nearest color out past the edges, so shrinking the picture brings in no dark rim
out = np.hstack([fill[..., 0], fill[..., 1], fill[..., 2], a[..., 0]]); f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tex/trees.webp')
Image.fromarray((np.clip(out, 0, 1) * 255).astype('u1')).convert('RGB').save(f, quality=58, method=6); print(out.shape, os.path.getsize(f) // 1024, 'KB')
