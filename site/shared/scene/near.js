// What stands close around a photo spot, in places with a rich part: grass with blades and trees with leaves. The grass grows here from numbers, the tree is a scan.
import * as T from './three.r187.min.js';
import { LOOK } from './settings.js';
const TAU = Math.PI * 2, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const random = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const inside = (ring, x, y) => { let q = false; for (let a = 0, c = ring.length - 1; a < ring.length; c = a++) if (ring[a][1] > y !== ring[c][1] > y && x < (ring[c][0] - ring[a][0]) * (y - ring[a][1]) / (ring[c][1] - ring[a][1]) + ring[a][0]) q = !q; return q; };

/** Is there open lawn here? Also tells how far it is to the nearest road or walk. */
function lawn({ meta: { near, pools, rich }, kind, paths, roofAt }) {
  const box = [near.x, near.y, near.size_m, near.size_m], get = (p, each, ch, x, y, [x0, y0, wide, tall]) => { const u = (x - x0) / wide, v = (y - (y0 - tall)) / tall; return u <= 0 || v <= 0 || u >= 1 || v >= 1 ? 0 : p.data[((v * p.h | 0) * p.w + (u * p.w | 0)) * each + ch]; };
  const [wx, wy, ww, wh] = rich.ways || box, sharp = rich.sharp, sheet = [wx, wy, ww, sharp?.total ?? wh]; // the same larger drawings as in the ground shader
  const read = (p, each, ch, x, y) => { if (p !== paths) return get(p, each, ch, x, y, box); const r = sharp?.at.find(([x0, y0, w, h]) => x > x0 + 1 && x < x0 + w - 1 && y < y0 - 1 && y > y0 - h + 1); return r ? get(p, each, ch, r[4] + (x - r[0]) * sharp.zoom, r[5] + (y - r[1]) * sharp.zoom, sheet) : get(p, each, ch, x, y, sheet); };
  return (x, y) => { if (rich.country > 1 || read(kind, 1, 0, x, y) > 2 || roofAt(x, y) > 0 || rich.brick?.some(r => inside(r, x, y))) return -1; const edge = -(Math.max(read(paths, 2, 0, x, y), read(paths, 2, 1, x, y)) - 128) / 20; return edge < .12 || pools?.some(p => inside(p.ring, x, y)) ? -1 : edge; };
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

/** A scanned tree, 1 high and about 1 wide, see dev/scantrees.py: its wood, and squares that the shader fills with sprays of leaves. share: how much of the crown to use.
    position: a corner of the wood, or the middle of a square. aN: the way the wood faces, or the way out of the crown. aK: 0 wood or 1 leaves, a number of its own, how far out in the crown, size. aQ: which corner. */
export async function scannedTree(share) {
  const r = await fetch(new URL('tex/tree.bin', import.meta.url)); if (!r.ok) throw new Error(`tree.bin: ${r.status}`); const b = await r.arrayBuffer(), [n, m, all] = new Uint32Array(b, 0, 3), kept = Math.round(all * share); let o = 12;
  const take = (Kind, count) => { const a = new Kind(b, o, count); o += a.byteLength; return a; }, wood = take(Int16Array, n * 3), at = take(Int16Array, all * 3), tri = take(Uint16Array, m), face = take(Int8Array, n * 3), out = take(Int8Array, all * 3), size = take(Uint8Array, all), deep = take(Uint8Array, all), rnd = random(29);
  const corners = n + kept * 4, pos = new Float32Array(corners * 3), nor = new Float32Array(corners * 3), own = new Float32Array(corners * 4), corner = new Float32Array(corners * 2), idx = new Uint16Array(m + kept * 6); idx.set(tri);
  for (let i = 0; i < n * 3; i++) { pos[i] = wood[i] / 32767 * 1.5; nor[i] = face[i] / 127; }
  for (let i = 0; i < kept; i++) { const v = n + i * 4, seed = rnd(), grow = Math.min(1.35, share ** -.35);
    for (let k = 0; k < 4; k++) { for (let j = 0; j < 3; j++) { pos[(v + k) * 3 + j] = at[i * 3 + j] / 32767 * 1.5; nor[(v + k) * 3 + j] = out[i * 3 + j] / 127; } own.set([1, seed, deep[i] / 255, size[i] / 2550 * grow], (v + k) * 4); corner.set([k === 1 || k === 2 ? 1 : -1, k > 1 ? 1 : -1], (v + k) * 2); }
    idx.set([v, v + 1, v + 2, v, v + 2, v + 3], m + i * 6); }
  const f = (a, s) => new T.BufferAttribute(a, s); return { position: f(pos, 3), aN: f(nor, 3), aK: f(own, 4), aQ: f(corner, 2), index: new T.BufferAttribute(idx, 1) };
}

/** The broad trees nearest to the spot, in front of it, whole. The flat pictures of the same trees step aside, see uHero. */
export function heroTrees(at, spot, q) {
  const { trees: t, meta } = at; if (!t || !at.tree || spot.sky && spot.pitch > 14) return null; const list = [];
  for (let i = 0; i < Math.min(t.n, q.trees); i++) { const dx = t.x[i] - spot.x, dy = t.y[i] - spot.y, d = Math.hypot(dx, dy); if (d < LOOK.heroReach && whole(t, i) && dx * Math.sin(spot.yaw / 180 * Math.PI) + dy * Math.cos(spot.yaw / 180 * Math.PI) > d * FRONT) list.push([d, i]); }
  if (!list.length) return null; list.sort((a, b) => a[0] - b[0]); const kept = list.slice(0, q.hero); const { tree } = at; // one shape for the whole place, turned and stretched
  const place = new Float32Array(kept.length * 4), size = new Float32Array(kept.length * 4), color = new Float32Array(kept.length * 4), palette = meta.trees.palette, turn = random(3);
  kept.forEach(([, i], k) => { place.set([t.x[i], t.z[i], -t.y[i], t.h[i]], k * 4); size.set([t.w[i] * 1.03, (t.vary[i] / 31 + turn()) * TAU, t.vary[i] / 31, 1], k * 4); color.set([...(palette[t.color[i]] ?? palette[0]), t.light[i]], k * 4); });
  const g = new T.InstancedBufferGeometry(); for (const k of ['position', 'aN', 'aK', 'aQ']) g.setAttribute(k, tree[k]); g.setIndex(tree.index); for (const [k, a] of [['aP', place], ['aS', size], ['aC', color]]) g.setAttribute(k, new T.InstancedBufferAttribute(a, 4)); g.instanceCount = kept.length;
  g.reach = list.length > q.hero ? list[q.hero][0] - .01 : LOOK.heroReach; return g;
}
/** Only broad trees of some size are drawn whole. The shader of the flat pictures has the same rule, and FRONT too: the cosine of how far to the side they may stand. */
const whole = (t, i) => (t.form[i] <= 1 || t.form[i] === 7) && t.h[i] > 4, FRONT = .42;
