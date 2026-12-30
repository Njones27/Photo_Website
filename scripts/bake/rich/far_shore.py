"""What stands on the far land past the surveyed houses: blocks of houses under trees that thin out with distance. Draws with the seven paints of HILL, from the place's own first free paint on."""
from kit import *
import data
from io import BytesIO
from PIL import Image

TAU = 2 * math.pi
HILL = [[.50, .47, .42, 0], [.34, .33, .31, 0], [.36, .20, .15, 0], [.16, .155, .15, 0], [.050, .085, .034, 0], [.075, .110, .042, 0], [.036, .066, .036, 0]]
_n = P["far"]["n"]; _o = data.o + 2 * data.n; _fx = np.frombuffer(data.b, "<f4", _n, _o).astype(float); _lo = np.frombuffer(data.b, "u1", _n * _n, _o + 4 * _n).astype(int); _hi = np.frombuffer(data.b, "u1", _n * _n, _o + 4 * _n + _n * _n).astype(int)
_z = _lo | _hi << 8; _dd = ((_z >> 1) ^ -(_z & 1)).reshape(_n, _n); _dd[:, 0] = np.cumsum(_dd[:, 0]); _FH = np.cumsum(_dd, 1) / 8 + 100


def land(x, y):
    """The ground also beyond the place itself, as the far hills are drawn."""
    if max(abs(x), abs(y)) < P["size_m"] / 2 - 50: return z(x, y)
    i, j = (int(np.clip(np.searchsorted(_fx, v) - 1, 0, _n - 2)) for v in (x, y)); u, v = (x - _fx[i]) / (_fx[i + 1] - _fx[i]), (y - _fx[j]) / (_fx[j + 1] - _fx[j])
    return float((_FH[j, i] * (1 - u) + _FH[j, i + 1] * u) * (1 - v) + (_FH[j + 1, i] * (1 - u) + _FH[j + 1, i + 1] * u) * v)


def suburbs(eye, between, xs, ys, paint, most=760, near=1500, thin=2600, cell=118):
    """Houses and trees on the land seen from `eye` between two compass bearings, `most` blocks of them, the nearest first."""
    A = np.asarray(Image.open(data.S + "far.webp").convert("RGB"), float); n = A.shape[0]; F = P["far"]["size_m"]; px = lambda x, y: A[int(np.clip((.5 - y / F) * n, 0, n - 1)), int(np.clip((x / F + .5) * n, 0, n - 1))]; r = random.Random(3); spots = []; edge = P["size_m"] / 2 - 40
    HOUSE, ROOF, LEAF = [PAINT(paint + k) for k in (0, 1, 2)], PAINT(paint + 3), [PAINT(paint + k) for k in (4, 5, 6)]
    for y in np.arange(*ys, cell):
        for x in np.arange(*xs, cell):
            X, Y = x + r.uniform(-50, 50), y + r.uniform(-50, 50); d = math.hypot(X - eye[0], Y - eye[1]); w = (math.degrees(math.atan2(X - eye[0], Y - eye[1])) + 180) % 360 - 180
            if max(abs(X), abs(Y)) < edge or not between[0] < w < between[1] or r.random() > math.exp(-max(0, d - near) / thin): continue
            c = [px(X + a, Y + b) for a in (-60, 60) for b in (-60, 60)]
            if any(q[2] > q[1] * 1.04 and q.sum() < 210 or q.sum() < 90 for q in c): continue                          # water
            spots.append((d, [round(X, 1), round(Y, 1), r.choice((0, 90, 180, 270)), round(r.uniform(.9, 1.2), 2), round(land(X, Y) - 1, 1)]))
    spots = [q for _, q in sorted(spots)][:most]

    def tile(k, fine):
        r = random.Random(k); m = Mesh(); H = [(-42, -34), (-14, -36), (16, -33), (43, -35), (-40, 12), (-12, 14), (18, 10), (44, 13)]
        for i, (x, y) in enumerate(H if fine else H[::2]):
            w, d, h = r.uniform(5, 7), r.uniform(5, 8), r.uniform(5.5, 8); x += r.uniform(-4, 4); y += r.uniform(-4, 4); q = [(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)]; m.prism(q, -4, h, HOUSE[i % 3]); m.prism(q, h, h + 2.8, ROOF, scale=.35)
        for i in range(17 if fine else 9):
            x, y, a, h = r.uniform(-58, 58), r.uniform(-58, 58), r.uniform(4, 7.5), r.uniform(9, 17); t = r.uniform(0, 6); q = [(a * r.uniform(.7, 1.15) * math.cos(t + TAU * j / 6), a * r.uniform(.7, 1.15) * math.sin(t + TAU * j / 6)) for j in range(6)]; rows = [[(x + u * s, y + v * s, h * f) for u, v in q] for s, f in ((.45, .08), (1, .42), (.72, .80), (.12, 1))]
            P_ = [p for R_ in rows for p in R_]; c_ = np.array((x, y, h * .45)); N_ = [tuple((np.array(p) - c_) / np.linalg.norm(np.array(p) - c_)) for p in P_]; m.add(P_, N_, [t_ for j in range(3) for i_ in range(6) for t_ in ((j * 6 + i_, j * 6 + (i_ + 1) % 6, j * 6 + 6 + (i_ + 1) % 6), (j * 6 + i_, j * 6 + 6 + (i_ + 1) % 6, j * 6 + 6 + i_))], LEAF[i % 3])
        return m
    for k in range(3): OUT.append(dict(file=finish(tile(k, True), f"suburb-{k}", ground=0, reach=6, n=12), lite=finish(tile(k, False), f"suburb-{k}-lite", ground=0, reach=6, n=8), at=spots[k::3], level=True))
    print("suburbs", len(spots))
