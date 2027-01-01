"""Tools for drawing aircraft and painting them. Lengths are metres; s runs back from the tip of the nose, x to the right wing, z up. In the finished mesh the nose points north.

A painted aircraft has one picture for its whole skin, four views in rows under each other, each as you would see it standing there:
from above and from below (nose to the left), its left side (nose to the left) and its right side (nose to the right), so that no lettering is mirrored."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fighter import CANOPY, FIRE, INTAKE, NOZZLE, SKIN, curve


class Plane:
    """long: metres from nose to tail. Drawn on the right side, `both()` adds the left one."""

    def __init__(self, long, fine=True):
        from meshes import Mesh
        self.m, self.long, self.fine, self.mark = Mesh(), long, fine, (0, 0)

    def at(self, x, s, z): return (float(x), self.long / 2 - float(s), float(z))

    def right(self): self.mark = (len(self.m.v), len(self.m.i))

    def both(self):
        """Mirror everything drawn since right()."""
        v0, i0 = self.mark; m = self.m; n = len(m.v); m.v += [(-x, y, z, -nx, ny, nz, k) for x, y, z, nx, ny, nz, k in m.v[v0:]]
        tri = np.array(m.i[i0:], int).reshape(-1, 3)[:, ::-1] + n - v0; m.i += tri.ravel().tolist()

    def grid(self, P, mat, out, close=False):
        """A smooth sheet over rows of points (x, s, z). out: a direction it faces, or a point (x, z) it turns away from, as ("from", x, z)."""
        P = np.array(P, float); Q = P.copy(); Q[..., 1] = self.long / 2 - P[..., 1]; du = np.gradient(Q, axis=0)
        if close: R = np.concatenate([Q[:, -2:-1], Q, Q[:, 1:2]], 1); dv = np.gradient(R, axis=1)[:, 1:-1]
        else: dv = np.gradient(Q, axis=1)
        N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
        way = Q - np.array([out[1], 0, out[2]]) if out[0] == "from" else np.array(out, float); way = way * [1, 0, 1] if out[0] == "from" else way
        flip = (N * way).sum() < 0; N = -N if flip else N; n, k = Q.shape[:2]; a0 = len(self.m.v); self.m.v += [(*map(float, Q[i, j]), *map(float, N[i, j]), mat) for i in range(n) for j in range(k)]
        for i in range(n - 1):
            for j in range(k - 1):
                a, b, c, d = a0 + i * k + j, a0 + i * k + j + 1, a0 + (i + 1) * k + j + 1, a0 + (i + 1) * k + j; self.m.i += [a, c, d, a, b, c] if flip else [a, d, c, a, c, b]

    def poly(self, ps, mat, out=None):
        q = [self.at(*p) for p in ps]
        if out is not None and np.dot(np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])), out) < 0: q = q[::-1]
        self.m.face(q, mat)

    def hull(self, rows, mat=SKIN, n=None, steps=None, rake=None, cap=False, first=None):
        """A body from rows (s, x, z, half width, up, down, squareness): 2 is round, 6 nearly a box. rake(x, z): metres its front is cut back there, fading out over the first quarter."""
        n = n or (28 if self.fine else 14); R = np.array(rows, float); steps = steps or (len(rows) * (3 if self.fine else 1) + 1); a, b = R[0, 0], R[-1, 0]
        S = np.unique(np.concatenate([np.linspace(a, b, steps), R[:, 0] if self.fine else []])); C = curve(R[:, 0], R[:, 1:], S); P = []
        for s, (x, z, w, up, down, e) in zip(S, C):
            row = []
            for t in np.linspace(0, math.tau, n + 1):
                c, q = -math.cos(t), math.sin(t); X = x + w * math.copysign(abs(c) ** (2 / e), c); Z = z + (up if q > 0 else down) * math.copysign(abs(q) ** (2 / e), q)
                row.append((X, s + (rake(X, Z) * max(0, 1 - (s - a) / ((b - a) * .25)) if rake else 0), Z))
            P.append(row)
        x, z = R[:, 1].mean(), R[:, 2].mean()
        Q = np.array(P); G = Q.copy(); G[..., 0] -= C[:, None, 0]; G[..., 2] -= C[:, None, 1]; self.grid(P, mat, ("from", x, z), True)
        if cap: self.poly(P[-1][:-1], mat, (0, -1, 0))
        return P

    def blade(self, cuts, thick=.05, mat=SKIN, steps=5, twist=None, end=True):
        """A wing or a fin from cuts (x, z, front s, back s), root first, with a round front and a thin back. thick: part of its depth, one number or one a cut."""
        C = np.array(cuts, float); T = np.broadcast_to(thick, len(C)); U = [(0, 0), (.012, .26), (.05, .55), (.14, .85), (.32, 1), (.6, .78), (.85, .33), (1, .03)] if self.fine else [(0, 0), (.06, .6), (.35, 1), (1, .04)]; A, B = [], []
        steps = steps if self.fine else 1; K = [k + i / steps for k in range(len(C) - 1) for i in range(steps)] + [len(C) - 1]
        d = C[-1, :2] - C[0, :2]; nx, nz = -d[1], d[0]; l = math.hypot(nx, nz); nx, nz = nx / l, nz / l
        if nz < 0 or nz == 0 and nx < 0: nx, nz = -nx, -nz
        for k in K:
            i = min(int(k), len(C) - 2); f = k - i; x, z, a, b = C[i] * (1 - f) + C[i + 1] * f; h = (T[i] * (1 - f) + T[i + 1] * f) * (b - a) / 2
            A.append([(x + nx * h * w, a + (b - a) * u, z + nz * h * w) for u, w in U]); B.append([(x - nx * h * w, a + (b - a) * u, z - nz * h * w) for u, w in U])
        self.grid(A, mat, (nx, 0, nz)); self.grid(B, mat, (-nx, 0, -nz))
        if end: self.poly(A[-1] + B[-1][::-1][1:-1], mat, (d[0], 0, d[1]))

    def tube(self, x, z, prof, mat, n=None, inside=False):
        """A round body along the aircraft, from (s, radius)."""
        n = n or (24 if self.fine else 12); P = [[(x + r * math.sin(t), s, z + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)] for s, r in prof]; self.grid(P, mat, ("from", x, z), True)
        if inside:                                                                     # the side seen from within
            self.m.i[-(len(prof) - 1) * n * 6:] = np.array(self.m.i[-(len(prof) - 1) * n * 6:]).reshape(-1, 3)[:, ::-1].ravel().tolist()
            for k in range(len(self.m.v) - len(prof) * (n + 1), len(self.m.v)): v = self.m.v[k]; self.m.v[k] = (*v[:3], -v[3], -v[4], -v[5], v[6])

    def disc(self, x, z, s, r, mat, n=24, back=True): self.poly([(x + r * math.sin(t), s, z + r * math.cos(t)) for t in np.linspace(0, math.tau, n + 1)[:-1]], mat, (0, -1 if back else 1, 0))

    def nozzle(self, x, z, s0, s1, r0, r1, petals=12, deep=1.1):
        """A jet pipe of overlapping petals, with the fire inside."""
        k = petals * 2 if self.fine else petals; ang = np.linspace(0, math.tau, k + 1); ring = lambda s, r, teeth=0.: [(x + r * math.sin(a), s + (teeth if j % 2 else 0), z + r * math.cos(a)) for j, a in enumerate(ang)]; mid = (s0 + s1) / 2
        self.grid([ring(s0, r0), ring(mid, (r0 * .55 + r1 * .45) * 1.02), ring(s1, r1, .07 if self.fine else 0)], NOZZLE, ("from", x, z), True)
        P = [ring(s1 - .01, r1 * .97, .07 if self.fine else 0), ring(s1 - deep * .45, r1 * .92), ring(s1 - deep, r1 * .8)]; n0, i0 = len(self.m.v), len(self.m.i); self.grid(P, FIRE, ("from", x, z), True)
        self.m.i[i0:] = np.array(self.m.i[i0:]).reshape(-1, 3)[:, ::-1].ravel().tolist(); self.m.v[n0:] = [(*v[:3], -v[3], -v[4], -v[5], v[6]) for v in self.m.v[n0:]]; self.disc(x, z, s1 - deep, r1 * .8, FIRE)

    def bar(self, a, b, r, mat, n=6, r1=None):
        """A round rod between two points (x, s, z)."""
        A, B = np.array(self.at(*a)), np.array(self.at(*b)); d = B - A; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); r1 = r if r1 is None else r1; P, N = [], []
        for k in range(n + 1): t = math.tau * k / n; o = u * math.cos(t) + w * math.sin(t); P += [tuple(A + o * r), tuple(B + o * r1)]; N += [tuple(o)] * 2
        self.m.add(P, N, [f for k in range(n) for f in ((2 * k, 2 * k + 2, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 1))], mat)
        for c, r_, w_ in ((A, r, -1), (B, r1, 1)): self.m.add([tuple(c + (u * math.cos(math.tau * k / n) + w * math.sin(math.tau * k / n)) * r_) for k in range(n)], [tuple(d * w_)] * n, [(0, k, k + 1) if w_ > 0 else (0, k + 1, k) for k in range(1, n - 1)], mat)

    def wheel(self, x, s, z, r, wide, tire, rim):
        """A wheel with its axle across."""
        n = 20 if self.fine else 10; e = wide / 2; ang = np.linspace(0, math.tau, n + 1); P = [[(x + dx, s + q * math.cos(t), z + q * math.sin(t)) for t in ang] for dx, q in ((-e, r * .62), (-e, r * .88), (-e * .6, r), (e * .6, r), (e, r * .88), (e, r * .62))]
        P = np.array(P); Q = P.copy(); Q[..., 1] = self.long / 2 - P[..., 1]; o = len(self.m.v); du, dv = np.gradient(Q, axis=0), np.gradient(Q, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; f = ((Q - [x, self.long / 2 - s, z]) * N).sum() < 0; N = -N if f else N; k = n + 1
        self.m.v += [(*map(float, Q[i, j]), *map(float, N[i, j]), tire) for i in range(6) for j in range(k)]
        for i in range(5):
            for j in range(n): a, b, c, d = o + i * k + j, o + i * k + j + 1, o + (i + 1) * k + j + 1, o + (i + 1) * k + j; self.m.i += [a, c, d, a, b, c] if f else [a, d, c, a, c, b]
        for w in (-1, 1): self.poly([(x + w * e * .8, s + r * .63 * math.cos(t), z + r * .63 * math.sin(t)) for t in ang[:-1]], rim, (w, 0, 0))


class Paint:
    """The picture of a skin. half: metres from the middle to the wingtip, up: height of the highest point over the middle, tall: metres from there down to the lowest.
    nose: how far ahead of the middle of the mesh its nose is."""

    def __init__(self, long, half, up, tall, base, wide=1024, digits=0, over=2, nose=0):
        from PIL import Image, ImageDraw
        self.long, self.half, self.up, self.tall, self.digits, self.nose = long, half, up, tall, digits, nose or long / 2; self.k = wide * over / long; self.over, self.wide = over, wide; self.high = 4 * half + 2 * tall + digits
        self.im = Image.new("RGB", (wide * over, round(self.high * self.k)), base); self.d = ImageDraw.Draw(self.im)

    def px(self, view, s, v):
        """v is x for the views from above and below, z for the sides."""
        k, h, t = self.k, self.half, self.tall
        return {"top": lambda: (s * k, (h - v) * k), "low": lambda: (s * k, (3 * h + v) * k), "left": lambda: (s * k, (4 * h + self.up - v) * k), "right": lambda: ((self.long - s) * k, (4 * h + t + self.up - v) * k)}[view]()

    def area(self, view, ps, color): self.d.polygon([self.px(view, *p) for p in ps], fill=color)

    def both(self, ps, color, views=("left", "right")): [self.area(v, ps, color) for v in views]

    def mirrored(self, view, ps, color): self.area(view, ps, color); self.area(view, [(s, -x) for s, x in ps], color)

    def line(self, view, ps, wide, color): self.d.line([self.px(view, *p) for p in ps], fill=color, width=max(1, round(wide * self.k)), joint="curve")

    def text(self, view, words, s, v, tall, font, color, turn=0, wide=None, lean=0, outline=None):
        """Words around a middle point. tall: height of a capital in metres; wide: metres they should fill; turn: degrees to the left; lean: degrees a line on the body rises toward the tail."""
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(font, 200) if isinstance(font, str) else font; b = f.getbbox(words); a = Image.new("L", (b[2] - b[0] + 40, b[3] - b[1] + 40)); ImageDraw.Draw(a).text((20 - b[0], 20 - b[1]), words, font=f, fill=255); cap = f.getbbox("H"); q = tall * self.k / (cap[3] - cap[1])
        a = a.resize((max(1, round(wide * self.k * a.width / (b[2] - b[0]) if wide else a.width * q)), max(1, round(a.height * q))), Image.LANCZOS).rotate(turn, expand=True, resample=Image.BICUBIC); x, y = self.px(view, s, v); at = (round(x - a.width / 2), round(y - a.height / 2)); self.im.paste(Image.new("RGB", a.size, color), at, a)

    def stamp(self, view, im, s, v, tall, turn=0):
        """Paste a picture with transparency, `tall` metres high."""
        from PIL import Image
        a = im.resize((round(im.width * tall * self.k / im.height), round(tall * self.k)), Image.LANCZOS).rotate(turn, expand=True, resample=Image.BICUBIC); x, y = self.px(view, s, v); self.im.paste(a, (round(x - a.width / 2), round(y - a.height / 2)), a)

    def saw(self, view, ps, wide, color, tooth=.13, step=.34):
        """A seam with the teeth that stealthy panels have."""
        for a, b in zip(ps, ps[1:]):
            a, b = np.array(a, float), np.array(b, float); u = b - a; l = np.hypot(*u); n = max(1, round(l / step)); o = np.array([-u[1], u[0]]) / l * tooth; self.line(view, [tuple(a + u * i / (n * 2) + (o if i % 2 else 0)) for i in range(n * 2 + 1)], wide, color)

    def wear(self, seed=1, grain=.05, streaks=.10, patches=.0, count=500):
        """Uneven paint: soft blotches, a fine grain, and dirt that runs back along the airflow."""
        from PIL import Image, ImageDraw, ImageFilter
        r = np.random.default_rng(seed); w, h = self.im.size; soft = lambda a, b: np.asarray(Image.fromarray(r.integers(0, 255, (b, a), "u1")).resize((w, h), Image.BICUBIC), float) / 127.5 - 1
        t = Image.new("L", (w, h), 0); d = ImageDraw.Draw(t)
        for _ in range(count): x, y, l = r.uniform(0, w), r.uniform(0, h), r.uniform(.2, 2.2) * self.k; d.line([(x, y), (x + l, y + r.normal(0, .02) * self.k)], fill=int(r.uniform(20, 120)), width=max(1, int(r.uniform(.01, .09) * self.k)))
        g = 1 + soft(w // 6, h // 6) * grain * .5 + soft(40, 80) * grain - np.asarray(t.filter(ImageFilter.GaussianBlur(self.over * 1.5)), float) / 255 * streaks
        if patches:
            q = Image.new("L", (w, h), 128); d = ImageDraw.Draw(q)
            for _ in range(420): x, y = r.uniform(0, w), r.uniform(0, h); d.rectangle([x, y, x + r.uniform(.2, 1.3) * self.k, y + r.uniform(.12, .7) * self.k], fill=int(128 + r.normal(0, 40)))
            g += (np.asarray(q, float) / 128 - 1) * patches
        a = np.asarray(self.im, float); y1 = round((4 * self.half + 2 * self.tall) * self.k); a[:y1] *= g[:y1, :, None]; self.im = Image.fromarray(np.clip(a, 0, 255).astype("u1")); self.d = ImageDraw.Draw(self.im)

    def save(self, path, q=82):
        from PIL import Image
        im = self.im.resize((self.wide, round(self.im.height / self.over)), Image.LANCZOS); im.save(path, "webp", quality=q, method=6); print(os.path.basename(path), im.size, os.path.getsize(path) // 1000, "KB")
        return dict(long=round(self.long, 3), half=round(self.half, 3), up=round(self.up, 3), tall=round(self.tall, 3), nose=round(self.nose, 3), digits=round(self.digits, 3))
