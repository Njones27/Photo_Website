// What stands close around a photo spot, in places with a rich part: grass with blades and trees with leaves. Grown here from numbers, so none of it is downloaded.
import * as T from './three.r187.min.js';
import { LOOK } from './settings.js';
const TAU = Math.PI * 2, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const random = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const inside = (ring, x, y) => { let q = false; for (let a = 0, c = ring.length - 1; a < ring.length; c = a++) if (ring[a][1] > y !== ring[c][1] > y && x < (ring[c][0] - ring[a][0]) * (y - ring[a][1]) / (ring[c][1] - ring[a][1]) + ring[a][0]) q = !q; return q; };

/** Is there open lawn here? Also tells how far it is to the nearest road or walk. */
function lawn({ meta: { near, pools }, kind, paths, roofAt }) {
  const read = (p, each, ch, x, y) => { const u = (x - near.x) / near.size_m, v = (y - (near.y - near.size_m)) / near.size_m; if (u <= 0 || v <= 0 || u >= 1 || v >= 1) return 0; return p.data[((v * p.h | 0) * p.w + (u * p.w | 0)) * each + ch]; };
  return (x, y) => { if (read(kind, 1, 0, x, y) > 2 || roofAt(x, y) > 0) return -1; const edge = -(Math.max(read(paths, 2, 0, x, y), read(paths, 2, 1, x, y)) - 128) / 20; return edge < .12 || pools?.some(p => inside(p.ring, x, y)) ? -1 : edge; };
}
/** The ground as it is drawn, which on a phone skips lines of the terrain. */
function drawn({ xs, ys, H, meta }, step) {
  const pick = a => [...a.keys()].filter(i => i % step === 0 || i === a.length - 1), X = pick(xs), Y = pick(ys), w = xs.length, find = (a, P, v) => { let lo = 0, hi = P.length - 2; while (lo < hi) { const m = lo + hi + 1 >> 1; if (a[P[m]] <= v) lo = m; else hi = m - 1; } return lo; };
  return (x, y) => { const i = find(xs, X, x), j = find(ys, Y, y), a = X[i], b = X[i + 1], c = Y[j], d = Y[j + 1], u = clamp((x - xs[a]) / (xs[b] - xs[a])), v = clamp((y - ys[c]) / (ys[d] - ys[c])), h = (p, q) => H[q * w + p]; // two triangles to a cell, cut from the lower right to the upper left
    return (u + v < 1 ? h(a, c) + (h(b, c) - h(a, c)) * u + (h(a, d) - h(a, c)) * v : h(b, d) + (h(a, d) - h(b, d)) * (1 - u) + (h(b, c) - h(b, d)) * (1 - v)) - meta.base_m; };
}

const BLADES = 7;
/** Tufts in front of the spot, closer together near it. Each instance: x, height, z, and a number that makes it its own. `rich.beds` are planted with low bushes instead. */
export function grassMesh(at, spot, q) {
  const { meta } = at; if (!meta.near || !at.kind || !at.paths || spot.sky && !spot.mirror && spot.pitch > 14) return null;
  const open = lawn(at), ground = drawn(at, q.gridStep), beds = meta.rich.beds ?? [], rnd = random(17 + Math.round(Math.abs(spot.x * 13 + spot.y))), out = [], reach = LOOK.grassReach, half = 62 / 180 * Math.PI, yaw = spot.yaw / 180 * Math.PI;
  for (let i = 0; i < q.grass * 1.6 && out.length < q.grass * 4; i++) {
    const r = 1.1 + (reach - 1.1) * Math.pow(rnd(), 1.25), a = yaw + (rnd() * 2 - 1) * half, x = spot.x + Math.sin(a) * r, y = spot.y + Math.cos(a) * r, one = rnd(); if (Math.abs(x) > at.half || Math.abs(y) > at.half) continue;
    const bed = beds.some(b => inside(b, x, y)), edge = open(x, y); if (edge < 0 && !bed) continue; out.push(x, ground(x, y) - .012, -y, one * .98 + (bed ? 1 : 0));
  }
  if (out.length < 400) return null;
  const pos = [], idx = []; for (let b = 0; b < BLADES; b++) { const o = pos.length / 3; pos.push(-1, 0, b, 1, 0, b, -.8, .55, b, .8, .55, b, 0, 1, b); idx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4); }
  const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(pos), 3)); g.setIndex(new T.BufferAttribute(new Uint16Array(idx), 1)); g.setAttribute('aG', new T.InstancedBufferAttribute(new Float32Array(out), 4)); g.instanceCount = out.length / 4; return g;
}

/** One broad tree, about 1 high and 1 wide: a trunk, limbs that fork toward every clump of the crown, and squares that the shader fills with leaves.
    position: a corner of the wood, or the middle of a square. aN: the way the wood faces, or the way out of the crown. aK: 0 wood or 1 leaf, a number of its own, how deep in the crown, size. aQ: which corner. */
function grow(leaves) {
  const rnd = random(29), span = (a, b) => a + (b - a) * rnd(), gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-9)) * Math.cos(TAU * rnd()), pos = [], nor = [], own = [], corner = [], idx = []; let n = 0;
  const put = (p, d, k, c) => { pos.push(...p); nor.push(...d); own.push(...k); corner.push(...c); return n++; };
  const tube = (pts, r0, r1, sides) => pts.forEach((p, i) => {
    const q = pts[Math.min(i + 1, pts.length - 1)], o = pts[Math.max(i - 1, 0)], d = [q[0] - o[0], q[1] - o[1], q[2] - o[2]], l = Math.hypot(...d) || 1, [dx, dy, dz] = d.map(v => v / l), flat = Math.hypot(dy, dz) || 1, u = [0, dz / flat, -dy / flat], w = [dy * u[2] - dz * u[1], dz * u[0] - dx * u[2], dx * u[1] - dy * u[0]], r = r0 + (r1 - r0) * i / (pts.length - 1), flare = i === 0 && r0 > .015 ? 1.45 : 1;
    for (let k = 0; k <= sides; k++) { const a = k / sides * TAU, c = [0, 1, 2].map(j => u[j] * Math.cos(a) + w[j] * Math.sin(a)); put(p.map((v, j) => v + c[j] * r * flare), c, [0, k / sides, i / pts.length, r], [0, 0]); if (i && k) idx.push(n - sides - 3, n - 2, n - sides - 2, n - sides - 2, n - 2, n - 1); }
  });
  const bend = (a, b, sag, m) => Array.from({ length: m + 1 }, (_, i) => { const t = i / m; return a.map((v, j) => v + (b[j] - v) * t + (j === 1 ? Math.sin(t * Math.PI) * sag : (rnd() - .5) * .012 * Math.sin(t * Math.PI))); });
  const bole = .29, top = .97, mid = (bole + top) / 2, high = (top - bole) / 2, count = 34, each = Math.round(leaves / count), core = [0, mid - high * .3, 0], trunk = [[0, -.02, 0], [.001, .025, 0], [.006, bole * .5, .004], [.012, bole, -.004], [.02, mid, .008], [.012, mid + high * .55, -.004]]; tube(trunk, .021, .005, 9);
  for (let i = 0; i < count; i++) {
    const v = 1 - 2 * (i + .5) / count, a = i * 2.39996 + span(-.35, .35), ring = Math.sqrt(1 - v * v), r = span(.66, 1) * (rnd() < .22 ? .55 : 1), c = [Math.cos(a) * ring * .43 * r, mid + v * high * Math.min(1, r + .08) + (v < -.5 ? high * .14 : 0), Math.sin(a) * ring * .43 * r];
    const from = [.014, bole + (mid + high * .3 - bole) * clamp((c[1] - bole) / high / 2) * span(.35, .85), 0], line = bend(from, c, -.025, 5); tube(line, .0085, .0018, 5);
    for (let k = 0; k < 3; k++) tube(bend(line[2 + k], c.map(q => q + gauss() * .06), .01, 3), .0032, .0008, 4);
    const fat = span(.085, .135);
    for (let k = 0; k < each; k++) {
      let d = [gauss(), gauss() * .8, gauss()]; const l = Math.hypot(...d) || 1; d = d.map(q => q / l); const e = fat * Math.pow(rnd(), .42) * 1.1, p = c.map((q, j) => q + d[j] * e), o = p.map((q, j) => q - core[j]), m = Math.hypot(...o) || 1, out = o.map((q, j) => q / m * .6 + d[j] * .4), deep = clamp(Math.hypot(p[0] / .5, (p[1] - mid) / high * .95, p[2] / .5) * .75 + e / fat * .3), size = span(.034, .052), seed = rnd(), b = n;
      for (const q of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) put(p, out, [1, seed, deep, size], q); idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
    }
  }
  const f = (a, s) => new T.BufferAttribute(new Float32Array(a), s); return { position: f(pos, 3), aN: f(nor, 3), aK: f(own, 4), aQ: f(corner, 2), index: new T.BufferAttribute(new Uint32Array(idx), 1) };
}

/** The broad trees nearest to the spot, in front of it, whole. The flat pictures of the same trees step aside, see uHero. */
export function heroTrees(at, spot, q) {
  const { trees: t, meta } = at; if (!t || spot.sky && spot.pitch > 14) return null; const list = [];
  for (let i = 0; i < Math.min(t.n, q.trees); i++) { const dx = t.x[i] - spot.x, dy = t.y[i] - spot.y, d = Math.hypot(dx, dy); if (d < LOOK.heroReach && whole(t, i) && dx * Math.sin(spot.yaw / 180 * Math.PI) + dy * Math.cos(spot.yaw / 180 * Math.PI) > d * FRONT) list.push([d, i]); }
  if (!list.length) return null; list.sort((a, b) => a[0] - b[0]); const kept = list.slice(0, q.hero); const tree = at.tree ??= grow(q.hero > 20 ? 3400 : 1500); // one shape for the whole place, turned and stretched
  const place = new Float32Array(kept.length * 4), size = new Float32Array(kept.length * 4), color = new Float32Array(kept.length * 4), palette = meta.trees.palette, turn = random(3);
  kept.forEach(([, i], k) => { place.set([t.x[i], t.z[i], -t.y[i], t.h[i]], k * 4); size.set([t.w[i] * 1.03, (t.vary[i] / 31 + turn()) * TAU, t.vary[i] / 31, 1], k * 4); color.set([...(palette[t.color[i]] ?? palette[0]), t.light[i]], k * 4); });
  const g = new T.InstancedBufferGeometry(); for (const k of ['position', 'aN', 'aK', 'aQ']) g.setAttribute(k, tree[k]); g.setIndex(tree.index); for (const [k, a] of [['aP', place], ['aS', size], ['aC', color]]) g.setAttribute(k, new T.InstancedBufferAttribute(a, 4)); g.instanceCount = kept.length;
  g.reach = list.length > q.hero ? list[q.hero][0] - .01 : LOOK.heroReach; return g;
}
/** Only broad trees of some size are drawn whole. The shader of the flat pictures has the same rule, and FRONT too: the cosine of how far to the side they may stand. */
const whole = (t, i) => (t.form[i] <= 1 || t.form[i] === 7) && t.h[i] > 4, FRONT = .42;
