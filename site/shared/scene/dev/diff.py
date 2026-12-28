"""Numbers and contact sheets for compare.mjs: python3 diff.py <folder>"""
import glob, os, sys
import numpy as np
from PIL import Image
d = sys.argv[1]
for screen in ('desktop', 'portrait', 'landscape'):
    rows = []
    for f in sorted(glob.glob(f'{d}/{screen}-*-pilot.png'), key=os.path.getmtime):
        a, b = (Image.open(p).convert('RGB') for p in (f, f.replace('-pilot', '-module'))); e = np.abs(np.asarray(a, 'i2') - np.asarray(b, 'i2')).max(2)
        print(f'{os.path.basename(f)[:-10]:24} mean {e.mean():6.3f}  off by more than 8 of 255: {(e > 8).mean() * 100:6.2f}%')
        w = 360 if screen != 'portrait' else 180; s = Image.new('RGB', (w * 2 + 4, w * a.height // a.width)); s.paste(a.resize((w, s.height)), (0, 0)); s.paste(b.resize((w, s.height)), (w + 4, 0)); rows.append(s)
    n = 4; h = rows[0].height + 6; sheet = Image.new('RGB', ((rows[0].width + 14) * n, h * -(-len(rows) // n)), 'white')
    for i, s in enumerate(rows): sheet.paste(s, (i % n * (s.width + 14), i // n * h))
    sheet.save(f'{d}/sheet-{screen}.png')
