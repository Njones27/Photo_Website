"""Make the test places in dev/fixtures/ (kept out of git).
  cave-run     the pilot's own files, rewritten in place format version 1
  city-*       a made-up 3 km town: buildings, a stepped tower, an obelisk, a hill, no water. One folder per sky; only city-day has land beyond the block,
               and only city-golden has trees
  show-*       format 2: a town that has every wall kind, roof shape, tree form, ground material and landmark material, a lake and a raised pool (show-golden, show-night),
               and a wide place seen only from above, with a smoke trail under a gray sky (show-wide)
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

# format 2
half = SIZE / 2; lake = lambda x, y: np.minimum(x - 260 - 40 * np.sin(y / 170), 900 - abs(y))          # metres inside the shore
def land(x, y): return np.where(lake(x, y) > 0, BASE - np.minimum(lake(x, y) * .1 + 2, 6), np.minimum(BASE + 3.5, BASE + .2 + np.maximum(-lake(x, y), 0) * .07)) + 60 * np.exp(-((x + 1000) ** 2 + (y - 900) ** 2) / 2 / 330 ** 2)
B2 = []; R2 = np.random.default_rng(5)
def block(pts, bottom, height, wall, roof, color, roofcolor=5, roofh=0, ridge=0, flags=0, storey=0, taper=255):
    B2.append(struct.pack('<8BhHHBB', len(pts), color, roofcolor, wall, roof, round(ridge * 256 / 180) & 255, flags, storey, round((bottom - BASE) * 10), round(height * 10), round(roofh * 10), taper, 0) + b''.join(struct.pack('<hh', round(a * 4), round(b * 4)) for a, b in pts))
ring = lambda cx, cy, r, n: [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
for w in range(7): # a street for each wall kind, a house for each roof shape
    for q in range(7):
        cx, cy = 60 - q * 34, 60 + w * 46; z = float(land(cx, cy)) - .5; pts = ring(cx, cy, 9, 24) if q >= 5 else rect(cx, cy, 14, 24)
        block(pts, z, 13 + (5 if q > 1 else 0), w, q, [2, 1, 4, 0, 3, 3, 4][w], [5, 3, 5, 1, 5, 2, 0][q], [0, 0, 5, 5, 6, 9, 9][q], 0)
for k in range(60): cx, cy = -330 - (k % 10) * 62, -40 + (k // 10) * 70; block(rect(cx, cy, 34, 40), float(land(cx, cy)) - 1, float(R2.uniform(20, 170)), int(R2.integers(1, 6)), int(R2.integers(2)), int(R2.integers(6)))
def model(parts):
    V, I = [], []
    for ps, ns, tri, m in parts: o = len(V); V += [(*p, *n, m) for p, n in zip(ps, ns)]; I += [o + t for t in tri]
    size = max(abs(c) for v in V for c in v[:3]); return struct.pack('<IIf', len(V), len(I), size) + b''.join(struct.pack('<3h3bB', *(round(c / size * 32767) for c in v[:3]), *(round(c * 127) for c in v[3:6]), v[6]) for v in V) + struct.pack(f'<{len(I)}H', *I)
def box(x0, x1, y0, y1, z0, z1, m):
    P, N, I = [], [], []
    for ax in range(3):
        for s in (0, 1):
            lo, hi = (x0, y0, z0), (x1, y1, z1); a, b = (ax + 1) % 3, (ax + 2) % 3; o = len(P)
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0, 0, 0]; p[ax] = (lo, hi)[s][ax]; p[a] = (lo, hi)[u][a]; p[b] = (lo, hi)[v][b]; P.append(p); N.append([(2 * s - 1) if c == ax else 0 for c in range(3)])
            I += [o, o + 1, o + 2, o, o + 2, o + 3] if s else [o, o + 2, o + 1, o, o + 3, o + 2]
    return P, N, I, m
def dome(cx, cy, z, r, m, n=40, k=10):
    P, N, I = [], [], []
    for i in range(k + 1):
        for j in range(n): e, a = i / k * math.pi / 2, j / n * 2 * math.pi; d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); P.append((cx + d[0] * r, cy + d[1] * r, z + d[2] * r)); N.append(d)
    for i in range(k):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; I += [a, b, a + n, b, b + n, a + n]
    return P, N, I, m
marks = [box(-60 + 11 * m, -52 + 11 * m, -6, 6, 0, 14, m) for m in range(11)] + [box(-60 + 11 * m, -52 + 11 * m, 16, 28, 0, 6, m) for m in range(11)] + [dome(-56 + 11 * m, 22, 6, 5, m) for m in range(11)]
T2 = []; tx, ty = R2.uniform(-1400, 200, 9000), R2.uniform(-1400, 1400, 9000)
def tree(x, y, h, w, form): T2.append(struct.pack('<hhHBBBB', round(x * 4), round(y * 4), round(float(land(x, y)) * 32), min(255, round(h * 4)), min(255, round(w * 8)), form << 5 | int(R2.integers(32)), int(R2.integers(6)) << 5 | 27))
TALL = [(16, 13), (22, 9), (19, 7), (20, 9), (13, 7), (15, 12), (3, 3.5)]
for f_ in range(7):
    for k in range(6): tree(120 + f_ * 14 - k * 3, -40 - k * 16, *TALL[f_], f_) # one of each in rows
for x, y in zip(tx, ty):
    if lake(x, y) < -14 and not (-990 < x < 90 and -80 < y < 420) and not (abs(x - 130) < 130 and -330 < y < 40) and R2.random() < .55: f_ = int(R2.choice(7, p=[.4, .2, .12, .12, 0, .06, .1])); s_ = R2.uniform(.75, 1.2); tree(x, y, TALL[f_][0] * s_, TALL[f_][1] * s_, f_)
def kinds(n): # the near square, 1000 m wide around (0, -100)
    c = (np.arange(n) + .5) * 1000 / n - 500; x, y = np.meshgrid(c, -c - 100); k = np.full((n, n), 1, 'u1'); s = lake(x, y); k[(x < -60) & (y < -100)] = 2; k[(s > -45)] = 3; k[s > -9] = 7; k[(s > -70) & (y > 200)] = 5; k[(y > 20) & (y < 400) & (x < 100)] = 6; k[(y < -330) & (x > -60) & (s < -45)] = 4; return k
COLORS = np.array([[110, 110, 100], [92, 108, 52], [74, 70, 44], [196, 178, 142], [128, 104, 78], [128, 124, 118], [112, 112, 114], [124, 112, 90]], float)
def paint(k, lit, s): return Image.fromarray(np.clip(COLORS[k] * lit + R2.normal(0, 4, (*k.shape, 1)), 0, 255).astype('u1'))
def whole(n): c = (np.arange(n) + .5) * SIZE / n - half; x, y = np.meshgrid(c, -c); k = np.full((n, n), 1, 'u1'); k[lake(x, y) > -45] = 3; k[(y > -60) & (y < 420) & (x < 100) & (x > -980)] = 6; k[(np.hypot(x + 1000, y - 900) < 700)] = 2; return k
gx2 = np.linspace(-half, half, 201); LX, LY = np.meshgrid(gx2, gx2); c = (np.arange(1024) + .5) * SIZE / 1024 - half; wx, wy = np.meshgrid(c, -c)
eye = lambda i, x, y, up, yaw, pitch, hfov, **k: dict(id=i, photos=[i], x=x, y=y, z=float(land(x, y)) + up, yaw=yaw, pitch=pitch, hfov=hfov, **k)
for name, sky, az, el, lit, eyes in [
    ('show-golden', 'golden', 235, 16, [1.05, .98, .84], [eye('houses', 150, 40, 9, 300, -2, 62), eye('marks', 80, -100, 3, 180, 2, 70), eye('trees', 190, -150, 2.5, 340, 6, 62), eye('sand', 215, -30, 1.7, 200, -14, 60), eye('shore', 330, 150, 40, 265, -8, 65), eye('pool', -30, -330, 4, 330, -8, 60, mirror=BASE + 5.5), eye('city', -560, -190, 40, 350, 2, 62)]),
    ('show-night', 'night', 120, 30, [.17, .17, .24], [eye('shore', 420, 160, 22, 268, 2, 62), eye('houses', 150, 40, 9, 300, -2, 62), eye('marks', 80, -100, 3, 180, 2, 70)]),
    ('show-wide', 'overcast', 200, 45, [.9, .92, .95], [dict(id='high', photos=['high'], x=-200, y=-1000, z=BASE + 330, yaw=10, pitch=-16, hfov=62, arrive='over')])]:
    d = os.path.join(OUT, name); h = os.path.join(d, 'w'); os.makedirs(h, exist_ok=True); a, e = math.radians(az), math.radians(el); lit = np.array(lit)
    for n, tail in ((2048, ''), (4096, '-hd')): paint(whole(n), lit, 0).save(f'{h}/ground{tail}.webp', quality=60); paint(kinds(n), lit, 0).save(f'{h}/near{tail}.webp', quality=60)
    Image.fromarray(kinds(1024)).save(h + '/kind.png'); Image.fromarray(np.clip(lake(wx, wy) * 2.2 + 128, 0, 255).astype('u1')).save(h + '/water.png'); open(h + '/marks.bin', 'wb').write(model(marks))
    open(h + '/place.bin', 'wb').write(gx2.astype('<f4').tobytes() * 2 + pack(land(LX, LY)) + b''.join(T2)); open(h + '/buildings.bin', 'wb').write(b''.join(B2))
    json.dump(dict(version=2, story=name, files='w/', size_m=SIZE, base_m=BASE, grid=[201, 201], far=None, near=dict(x=-500, y=400, size_m=1000), water=True, pools=[dict(z=BASE + 5.5, ring=[[-110, -290], [-110, -230], [10, -230], [10, -290]])], wide=name == 'show-wide',
        sun=[math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)], light=dict(dir=[math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)], **dict(golden=dict(sun=[5, 3.6, 2.1], sky=[.34, .36, .46]), night=dict(sun=[.05, .06, .09], sky=[.05, .06, .1]), overcast=dict(sun=[.55, .55, .54], sky=[.8, .85, .92]))[sky]), sky=sky, season='summer',
        trees=dict(count=len(T2), origin=[0, 0], z0=0, palette=[[.10, .16, .04], [.07, .12, .03], [.12, .17, .05], [.05, .10, .03], [.15, .16, .05], [.08, .13, .05]]), buildings=dict(count=len(B2), bytes=sum(map(len, B2)), palette=PAL),
        models=[dict(file='marks.bin', x=80, y=-150, z=float(land(80, -150)), yaw=0)], trail=dict(kind='smoke', points=[[-900, 200, 200], [-300, 500, 260], [200, 400, 420], [100, 0, 520], [-300, 100, 430], [-200, 600, 300], [700, 900, 260]]) if name == 'show-wide' else None,
        credit=[dict(text='Made up', url='', license='')], spots=eyes), open(d + '/place.json', 'w'), indent=1)
print(len(B), 'buildings;', *sorted(os.listdir(OUT)))
