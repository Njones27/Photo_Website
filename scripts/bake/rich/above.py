"""How a rebuilt place looks from high up: python3 above.py <album id> ... Writes rich.above into site/loc/<id>/place.json.
The colors of the photo from the air, the light and the sky go back to those before the rebuild (base/<id>.json).
`was` turns the colors of the new ground picture into those of the old one: three rows for red, green and blue, and what is added."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).parent; SITE = HERE.parents[2] / 'site'
def look(f): return np.asarray(Image.open(f).convert('RGB').resize((512, 512), Image.BOX), float).reshape(-1, 3) / 255
for i in sys.argv[1:]:
    f = SITE / 'loc' / i / 'place.json'; raw = f.read_text(); new = json.loads(raw); old = json.loads((HERE / 'base' / f'{i}.json').read_text())
    files = [(SITE / old['files'].strip('/') / f'{k}.webp', SITE / new['files'].strip('/') / f'{k}.webp') for k in ('ground', 'near')]; a, b = (np.concatenate([look(p[k]) for p in files if p[0].exists() and p[1].exists()]) for k in (0, 1))
    X = np.c_[b, np.ones(len(b))]; k = 3e-4 * len(b); M = np.linalg.solve(X.T @ X + k * np.diag([1, 1, 1, 0]), X.T @ a + k * np.eye(4)[:, :3] * np.array([[1], [1], [1], [0]])).T; left = np.sqrt(((X @ M.T - a) ** 2).mean()) / a.std() # stays near the colors as they are where the picture does not say left = np.sqrt(((X @ M.T - a) ** 2).mean()) / a.std()
    keep = new['rich'].get('above') or {}
    new['rich']['above'] = {**{k: keep[k] for k in keep if k in ('from', 'down')}, 'was': [[round(float(v), 3) for v in r[:3]] for r in M] + [[round(float(r[3]), 4) for r in M]], 'light': {k: old['light'][k] for k in ('sun', 'sky')}, **({'sky': old['sky']} if old['sky'] != new['sky'] else {})}
    f.write_text(json.dumps(new, separators=(',', ':'), ensure_ascii=False) + ('\n' if raw.endswith('\n') else '')); print(i, 'left over', round(left, 2), new['rich']['above'])
