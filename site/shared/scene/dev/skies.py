"""Make a photographed sky for a rich place: python3 skies.py <a pure sky from Poly Haven, .hdr, 4k> <heading of the sun, degrees from north> <output folder> [how much evening color, 0 to 1] [gain] [vividness] [degrees above the horizon where the source is clean, 13 when left out] [WebP quality, 84 when left out] [how much of the light is left overhead, 1 when left out, for a night that is darker toward the top] [how far the haze above the horizon goes to a pale blue, 0 to 1]
Writes sky-hd.webp and sky.webp: the upper half of the sky, south in the middle and east on the right, and its height drawn out near the horizon (v squared), as the clouds of the other places are. Values are (light / 6) ^ (1 / 2.4).
The disc of the sun is taken out, the scene has its own. Prints the light the sky gives, for `light` in the settings of the place."""
import sys, os, math, numpy as np
from PIL import Image

def read(f):
    """A Radiance picture as numbers."""
    b = open(f, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); h, w = int(b[i:j].split()[1]), int(b[i:j].split()[3]); d = np.frombuffer(b, 'u1', offset=j + 1); p = 0; out = np.zeros((h, w, 4), 'u1')
    for y in range(h):
        p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = int(d[p]); p += 1
                if n > 128: out[y, x:x + n - 128, c] = d[p]; p += 1; x += n - 128
                else: out[y, x:x + n, c] = d[p:p + n]; p += n; x += n
    return out[..., :3].astype('f4') * np.exp2(out[..., 3:].astype('f4') - 136)

src, heading, to = sys.argv[1], 180 - float(sys.argv[2]), sys.argv[3];      # the scene has south in the middle and headings running to the left
a = read(src); h, w = a.shape[:2]; lum = a @ np.array([.2, .7, .1], 'f4'); y, x = np.unravel_index(lum[:h // 2].argmax(), (h // 2, w)); print('sun at', 90 - y / h * 180, 'degrees up')
a = np.roll(a, int(round(w / 2 + heading / 360 * w - x)), 1); up = a[:h // 2]; up = up / np.median(up @ np.array([.2, .7, .1], 'f4')) * .25
el = (90 - (np.arange(h // 2) + .5) / h * 180); cosw = np.cos(np.radians(el))[:, None, None] * np.sin(np.radians(el))[:, None, None]; print('light of the sky', (np.minimum(up, 6) * cosw).sum((0, 1)) / cosw.sum() / w)
# near the horizon the source has streaks where its maker took the land out, so there it is drawn out sideways until only soft color is left
def wide(x, s): F = np.fft.rfft(x, axis=1); return np.fft.irfft(F * np.exp(-2 * (np.pi * np.arange(F.shape[1]) * s / w) ** 2)[None, :, None], w, axis=1).astype('f4')
CLEAN = float(sys.argv[7]) if len(sys.argv) > 7 else 13; low = np.clip((CLEAN - el) / (CLEAN * 8 / 13), 0, 1)[:, None, None].astype('f4'); low = low * low * (3 - 2 * low); up = up * (1 - low) + low * wide(up, w * .035)
# the colors of the evening: a warm band low in the sky, stronger under the sun, mauve above it and blue at the top
if len(sys.argv) > 4 and float(sys.argv[4]):
    az = (np.arange(w) + .5) / w * 2 * np.pi - np.pi - math.radians((heading + 180) % 360 - 180); toward = (.5 + .5 * np.cos(az))[None, :, None]; e = el[:, None, None]; W_ = float(sys.argv[4]); mixin = lambda x: 1 + (np.array(x) - 1) * W_
    up = up * (mixin([1.45, .98, .92]) + (np.array(mixin([1.06, .95, 1.16])) - mixin([1.45, .98, .92])) * np.clip(e / 38, 0, 1) ** .8) + W_ * (np.array([.50, .205, .098]) * np.exp(-e / 7) * (.5 + .8 * toward) + np.array([.125, .043, .070]) * np.exp(-((e - 14) / 11) ** 2))
    up = up.astype('f4'); print('evening light of the sky', (np.minimum(up, 6) * cosw).sum((0, 1)) / cosw.sum() / w, 'horizon', up[(el < 4)].mean((0, 1)))
if len(sys.argv) > 5:
    v_ = float(sys.argv[6]) if len(sys.argv) > 6 else 1; g_ = up @ np.array([.3, .6, .1], 'f4'); up = (np.maximum(g_[..., None] + (up - g_[..., None]) * v_, .0005) * float(sys.argv[5])).astype('f4'); print('light after gain', (np.minimum(up, 6) * cosw).sum((0, 1)) / cosw.sum() / w)
if len(sys.argv) > 9: s_ = np.clip(el / 40, 0, 1)[:, None, None].astype('f4'); up = up * (1 - (1 - float(sys.argv[9])) * s_ * (2 - s_))
if len(sys.argv) > 10:      # the haze of a clear summer day: pale blue, a little brighter, and the clouds in it keep their light
    g_ = (up @ np.array([.3, .6, .1], 'f4'))[..., None]; m_ = float(sys.argv[10]) * (np.clip(1 - el / 34, 0, 1) ** .7)[:, None, None]; up = (up * (1 - m_) + m_ * g_ * np.array([.84, 1.06, 1.34], 'f4') * 1.3).astype('f4')
def write(name, W, H, q):
    e = ((np.arange(H)[::-1] + .5) / H) ** 2 * 90; ys = np.clip((90 - e) / 180 * h - .5, 0, h // 2 - 1); y0 = np.floor(ys).astype(int); f = (ys - y0)[:, None, None].astype('f4'); v = up[y0] * (1 - f) + up[np.minimum(y0 + 1, h // 2 - 1)] * f
    k = w // W; v = v.reshape(H, W, k, 3).mean(2); v = np.clip(v / 6, 0, 1) ** (1 / 2.4) * 255 + np.random.default_rng(1).uniform(-.5, .5, (H, W, 1)); f = f'{to}/{name}'; Image.fromarray(np.clip(np.round(v), 0, 255).astype('u1')).save(f, quality=q, method=6); print(name, os.path.getsize(f) // 1024, 'KB')
best = int(sys.argv[8]) if len(sys.argv) > 8 else 84; write('sky-hd.webp', 4096, 1024, best); write('sky.webp', 2048, 512, best - 4)
