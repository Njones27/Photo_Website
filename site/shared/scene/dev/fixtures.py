"""Make the test places in dev/fixtures/ (kept out of git).
  cave-run     the pilot's own files, rewritten in place format version 1
  city-*       a made-up 3 km town: buildings, a stepped tower, an obelisk, a hill, no water. One folder per sky; only city-day has land beyond the block,
               and only city-golden has trees
Run: python3 fixtures.py [path to the folder that holds the pilot's place files]"""
import json, math, os, shutil, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'fixtures')
PILOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../../3d-pilot/place')

d = os.path.join(OUT, 'cave-run'); os.makedirs(d, exist_ok=True)
for f in os.listdir(PILOT): shutil.copy(os.path.join(PILOT, f), d)
m = json.load(open(os.path.join(PILOT, 'place.json'))); x, y, s = m['near']
json.dump(dict(version=1, story='cave-run', size_m=10000, base_m=m['lake'], grid=m['grid'], far=dict(n=m['far'], size_m=30000), near=dict(x=x, y=y, size_m=s), water=True,
    sun=m['sun'], sky='golden', trees=dict(count=m['trees'], origin=[-1100, 2300], z0=100, palette=m['palette']), buildings=None,
    credit=[dict(text='U.S. Geological Survey', url='https://www.usgs.gov/', license='public domain')], spots=[dict(s, photos=[s['id']]) for s in m['spots']]), open(os.path.join(d, 'place.json'), 'w'), indent=1)

rng = np.random.default_rng(3); SIZE, BASE = 3000, 12.0
def ground(x, y): return 14 + 45 * np.exp(-((x + 900) ** 2 + (y - 900) ** 2) / 2 / 300 ** 2) + 1.5 * np.sin(x / 200) + 1.5 * np.cos(y / 260)
def pack(h):
    q = np.round((h - 100) * 8).astype('i4'); e = np.diff(q, axis=1, prepend=0); e[1:, 0] = np.diff(q[:, 0]); z = ((e << 1) ^ (e >> 31)).astype('u2').ravel()
    return np.r_[(z & 255).astype('u1'), (z >> 8).astype('u1')].tobytes()
g = np.linspace(-1500, 1500, 151); X, Y = np.meshgrid(g, g); f = np.linspace(-6000, 6000, 97); FX, FY = np.meshgrid(f, f)
PAL = [[.42, .38, .33], [.30, .16, .11], [.55, .53, .50], [.16, .19, .23], [.62, .58, .50], [.24, .22, .21]]
B = []
def add(pts, bottom, height, color, taper=255): B.append(struct.pack('<4BhH', len(pts), color, taper, 0, round((bottom - BASE) * 10), round(height * 10)) + b''.join(struct.pack('<hh', round(a * 4), round(b * 4)) for a, b in pts))
def rect(cx, cy, w, h): return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
taken = lambda x, y: math.hypot(x + 900, y - 900) < 420 or (abs(x) < 130 and abs(y) < 130) or (abs(x - 25) < 20) # hill, square, avenue
for bx in np.arange(-1450, 1450, 100):
    for by in np.arange(-1450, 1450, 80):
        if taken(bx + 45, by + 35): continue
        r = math.hypot(bx, by); z = float(ground(bx + 40, by + 30)) - 2
        for k in range(2):
            cx, cy = bx + 22 + 42 * k, by + 32; w, h = rng.uniform(28, 38), rng.uniform(36, 56); tall = 8 + rng.exponential(14) + max(0, 1 - r / 700) * rng.uniform(10, 150)
            if rng.random() < .2: add([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy), (cx, cy), (cx, cy + h / 2), (cx - w / 2, cy + h / 2)], z, tall, int(rng.integers(6))) # L shape
            else: add(rect(cx, cy, w, h), z, tall, int(rng.integers(6)))
for i, w in enumerate([70, 52, 36, 20]): add(rect(290, 190, w, w), 12 + 70 * i, 70, 3)
add(rect(290, 190, 8, 8), 292, 50, 2, 0); add(rect(0, 0, 17, 17), 12, 152, 4, 160); add(rect(0, 0, 10.7, 10.7), 164, 17, 4, 0)

def picture(size, n, dark):
    c = (np.arange(n) + .5) * size / n - size / 2; x, y = np.meshgrid(c, -c); road = ((x % 100) > 86) | ((y % 80) > 68); lawn = (np.hypot(x + 900, y - 900) < 430) | ((abs(x) < 125) & (abs(y) < 125))
    a = np.where(road[..., None], [92, 92, 96], [126, 120, 110]); a = np.where(lawn[..., None], [86, 104, 52], a) + rng.normal(0, 5, (n, n, 1)); path = lawn & ((abs(x) < 5) | (abs(y) < 5)); a[path] = [176, 168, 150]
    if dark: a = a * [.16, .17, .24] + np.where(road[..., None], [38, 27, 12], [0, 0, 0])
    return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
spots = [dict(id='square', photos=['a'], x=0, y=-620, z=float(ground(0, -620)) + 1.7, yaw=0, pitch=9, hfov=60), dict(id='street', photos=['b', 'c'], x=530, y=-40, z=float(ground(530, -40)) + 1.7, yaw=310, pitch=12, hfov=66),
    dict(id='hill', photos=['d'], x=-900, y=900, z=float(ground(-900, 900)) + 2, yaw=135, pitch=-1, hfov=40)]
for sky, az, el in [('day', 200, 48), ('golden', 262, 8), ('dusk', 285, -3), ('night', 120, 30)]:
    d = os.path.join(OUT, 'city-' + sky); os.makedirs(d, exist_ok=True); a, e = math.radians(az), math.radians(el); far = sky == 'day'; tree = sky == 'golden'; T = b''
    picture(SIZE, 1024, sky in ('night', 'dusk')).save(d + '/ground.webp', quality=80)
    if far: picture(12000, 1024, False).save(d + '/far.webp', quality=70)
    if tree:
        px, py = rng.uniform(-125, 125, 260), rng.uniform(-125, 125, 260); hx, hy = rng.normal(-900, 170, 900), rng.normal(900, 170, 900); px, py = np.r_[px, hx], np.r_[py, hy]; ok = (abs(px) > 9) & (np.hypot(px + 900, py - 900) > 25); px, py = px[ok], py[ok]
        T = b''.join(struct.pack('<hhHBB', round((i + 400) * 8), round((j - 400) * 8), round((float(ground(i, j)) - 0) * 32), int(rng.uniform(5, 9) * 16), int(rng.integers(3)) * 32 + 26) for i, j in zip(px, py))
    raw = [g.astype('<f4').tobytes(), g.astype('<f4').tobytes(), pack(ground(X, Y))] + ([f.astype('<f4').tobytes(), pack(ground(FX, FY))] if far else []) + [T]
    open(d + '/place.bin', 'wb').write(b''.join(raw)); open(d + '/buildings.bin', 'wb').write(b''.join(B))
    json.dump(dict(version=1, story='city-' + sky, size_m=SIZE, base_m=BASE, grid=[151, 151], far=dict(n=97, size_m=12000) if far else None, near=None, water=False, sun=[math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)], sky=sky,
        trees=dict(count=len(T) // 8, origin=[-400, 400], z0=0, palette=[[.05, .09, .02], [.07, .11, .03], [.04, .07, .03]]) if tree else None, buildings=dict(count=len(B), bytes=sum(map(len, B)), palette=PAL), credit=[dict(text='Made up', url='', license='')], spots=spots), open(d + '/place.json', 'w'), indent=1)
print(len(B), 'buildings;', *sorted(os.listdir(OUT)))
