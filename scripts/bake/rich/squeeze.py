"""Writes a landmark file so that it compresses to a third: every number as the step from the one before, low and high bytes apart. Read by readModel in site/shared/scene/place.js."""
import numpy as np


def squeeze(b, fine=.002):
    """fine: metres a corner may be off."""
    nv, ni = (int(v) for v in np.frombuffer(b, "<u4", 2)); size = float(np.frombuffer(b, "<f4", 1, 8)[0]); at = 12 + nv * 10; rec = np.frombuffer(b, dtype=[("p", "<i2", 3), ("n", "i1", 3), ("m", "u1")], count=nv, offset=12); T = np.frombuffer(b, "<u2", ni, at).astype(int)
    baked = len(b) == at + ni * 2 + nv; bits = 16
    while bits > 10 and size / 2 ** (bits - 2) <= fine: bits -= 1
    p = np.round(rec["p"] / 2 ** (16 - bits)).astype(int); step = lambda v: np.diff(v.astype(int), prepend=0); low = lambda v: (v & 255).astype("u1").tobytes(); high = lambda v: (v >> 8 & 255).astype("u1").tobytes(); out = [np.array([nv | 1 << 31, ni | bits << 24 | int(baked) << 31], "<u4").tobytes(), b[8:12]]
    for c in range(3): d = step(p[:, c]) & 0xffff; d = np.where(d > 32767, d - 65536, d); d = np.where(d < 0, -2 * d - 1, 2 * d); out += [low(d), high(d)]      # steps wrap around at 16 bits, small ones stay small either way
    out += [low(step(rec["n"][:, c])) for c in range(3)] + [low(step(rec["m"]))]
    top = np.maximum.accumulate(np.concatenate([[-1], T[:-1]])) + 1; d = top - T; out += [low(d), high(d)]       # corners come in the order they are first used, so most are the next new one
    if baked: out.append(low(step(np.frombuffer(b, "u1", nv, at + ni * 2))))
    return b"".join(out)
