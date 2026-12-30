"""The tables of a terrace: umbrellas of sewn cloth on wooden ribs, metal chairs and round tables."""
from places.airshow import *
LIT_RED, LIT_BLUE, LIT_WHITE, LIT_SAND, LIT_TEAL = (PAINT(k) for k in range(7, 12))      # the same cloth from below, with the sun shining through
PAINTS = PAINTS + [[.74, .10, .07, 0], [.07, .20, .62, 0], [.95, .92, .84, 0], [.92, .66, .16, 0], [.08, .52, .56, 0]]
LIT = {RED: LIT_RED, BLUE: LIT_BLUE, WHITE: LIT_WHITE, CLOTH: LIT_WHITE, YELLOW: LIT_SAND, TEAL: LIT_TEAL}


def smooth(m, G, mat, under=None):
    """A soft sheet over a grid of points, seen from above, and from below in another paint."""
    G = np.array(G, float); N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); a, b = G.shape[:2]; N = N if N[..., 2].mean() + 1e-3 * (N * G).sum(2).mean() >= 0 else -N
    P_ = [tuple(p) for p in G.reshape(-1, 3)]; n = N.reshape(-1, 3); F = []
    for i in range(a - 1):
        for j in range(b - 1):
            k = i * b + j
            for f in ((k, k + b, k + b + 1), (k, k + b + 1, k + 1)): c = np.cross(np.subtract(P_[f[1]], P_[f[0]]), np.subtract(P_[f[2]], P_[f[0]])); np.linalg.norm(c) > 1e-9 and F.append(f if c @ n[f[0]] + c @ n[f[2]] > 0 else f[::-1])
    m.add(P_, [tuple(v) for v in n], F, mat); m.add([tuple(np.array(p) - q * .004) for p, q in zip(P_, n)], [tuple(-v) for v in n], [f[::-1] for f in F], mat if under is None else under)


def shade_(m, a, b, r, h, fine=1, ribs=8, drop=.56):
    """fine: 2 close to the camera, 1 further off, 0 on a phone."""
    U, T_ = np.linspace(.07, 1, (4, 6, 9)[fine]), np.linspace(0, 1, (4, 6, 9)[fine]); lie = lambda u: h - drop * (.38 * u + .62 * u ** 2.2); tip = lambda k, u: np.array((r * u * math.cos(TAU * k / ribs), r * u * math.sin(TAU * k / ribs), lie(u)))
    def cloth(k, u, t): p = tip(k, u) * (1 - t) + tip(k + 1, u) * t; s = 4 * t * (1 - t); p[:2] *= 1 - .055 * s * u ** 2; p[2] += .022 * s * u - .050 * s * math.sin(math.pi * u); return p      # it sags between the ribs and its edge is drawn in
    for k in range(ribs):
        mat = a if k % 2 else b; smooth(m, [[cloth(k, u, t) for t in T_] for u in U], mat, LIT[mat]); e = np.linspace(0, 1, (5, 9, 17)[fine]); hang = lambda t: .10 + .085 * abs(math.sin(math.pi * t * 2)) ** .6; out = lambda t: 1 + .010 * math.sin(math.pi * 4 * t)
        rows = [[cloth(k, 1, t) * (1, 1, 1) for t in e], [cloth(k, 1, t) * (out(t), out(t), 1) - (0, 0, hang(t) * .5) for t in e], [cloth(k, 1, t) * (1.004, 1.004, 1) - (0, 0, hang(t)) for t in e]]; smooth(m, rows, mat, LIT[mat])      # the scalloped edge
        if fine:
            q = [tip(k, u) for u in np.linspace(.05, 1, 5 + 2 * fine)]
            for p, s in zip(q, q[1:]): bar(m, p - (0, 0, .022), s - (0, 0, .022), .020, WARM)      # a rib of wood, and the seam above it
            if fine > 1: [bar(m, p + (0, 0, .004), s + (0, 0, .004), .012, WHITE, .004) for p, s in zip(q, q[1:])]
            bar(m, (0, 0, h - .62), tip(k, .52) - (0, 0, .03), .016, WARM); m.lathe([(.018, -.03), (.022, 0), (0, .03)], 6, BRIGHT, *tip(k, 1.01)[:2]) if False else None
    n = 16 if fine else 8; m.lathe([(r * .15, h - .055), (r * .10, h - .005), (.035, h + .035), (.03, h + .06), (.042, h + .09), (.03, h + .13), (0, h + .145)], n, WHITE); m.lathe([(.045, h - .68), (.055, h - .66), (.055, h - .58), (.045, h - .56)], n, WARM); tube(m, (0, 0, 0), (0, 0, h), .024, .024, WARM)


def seat_(m, x, y, turn, fine=1):
    """A garden chair of bent tube with slats, looking toward the table."""
    c, s = math.cos(turn), math.sin(turn); P_ = lambda a, b, h: (x + c * a - s * b, y + s * a + c * b, h); w = .235
    back = lambda t: P_(.21 + .10 * t ** 1.3, 0, .45 + .45 * t); at = lambda b, t: (lambda q: (q[0] - s * b, q[1] + c * b, q[2]))(back(t)); L = [0, .35, .7, 1] if fine else [0, 1]
    for b in (-w, w):
        bar(m, P_(-.21, b, 0), P_(-.19, b, .44), .026, WHITE); bar(m, P_(.27, b, 0), P_(.21, b, .45), .026, WHITE); bar(m, P_(-.21, b, .44), P_(.21, b, .45), .026, WHITE); [bar(m, at(b, p), at(b, q), .026, WHITE) for p, q in zip(L, L[1:])]
        if fine: bar(m, P_(-.19, b * 1.08, .44), P_(-.17, b * 1.08, .64), .022, WHITE); bar(m, P_(-.18, b * 1.08, .65), P_(.24, b * 1.08, .68), .034, WHITE, .02)
    for a in np.linspace(-.20, .20, 7) if fine else (-.13, 0, .13): bar(m, P_(a, -w, .455 - .06 * (.2 - abs(a)) ** 1.2), P_(a, w, .455 - .06 * (.2 - abs(a)) ** 1.2), .05 if fine else .11, WHITE, .012)
    for t in np.linspace(.28, 1, 6) if fine else (.45, .9): bar(m, at(-w, t), at(w, t), .012, WHITE, .05 if fine else .14)


def table(a=RED, b=WHITE, fine=1, chairs=4, r=1.38, h=2.42):
    m = Mesh(); shade_(m, a, b, r, h, fine); n = (12, 20, 32)[fine]; m.lathe([(.30, 0), (.30, .035), (.10, .07), (.045, .10), (.035, .68), (.12, .70)], n, DARK_METAL); m.lathe([(.46, .705), (.515, .712), (.52, .728), (.515, .744), (.50, .748), (0, .748)], n, WHITE)
    for k in range(chairs): t = TAU * k / chairs + .42; seat_(m, .80 * math.cos(t), .80 * math.sin(t), t, fine)
    return m


def parasol(a=BLUE, b=CLOTH, fine=1, r=1.08, h=2.05): m = Mesh(); shade_(m, a, b, r, h, fine, drop=.46); return m
