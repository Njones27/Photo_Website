// Turns a place's numbers into meshes. All positions are metres: x east, y up from the place's base, z south.
import * as T from './three.r187.min.js';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const f32 = (a, n) => new T.BufferAttribute(a instanceof Float32Array ? a : new Float32Array(a), n);

export function gridMesh(xs, ys, h, base, step = 1, keep) {
  const pick = a => [...a.keys()].filter(i => i % step === 0 || i === a.length - 1), X = pick(xs), Y = pick(ys), w = X.length;
  const pos = new Float32Array(w * Y.length * 3), idx = [];
  Y.forEach((yi, j) => X.forEach((xi, i) => { const o = (j * w + i) * 3; pos[o] = xs[xi]; pos[o + 1] = h[yi * xs.length + xi] - base; pos[o + 2] = -ys[yi]; }));
  for (let j = 0; j < Y.length - 1; j++) for (let i = 0; i < w - 1; i++) {
    if (keep && !keep((xs[X[i]] + xs[X[i + 1]]) / 2, (ys[Y[j]] + ys[Y[j + 1]]) / 2)) continue;
    const a = j * w + i; idx.push(a, a + 1, a + w, a + 1, a + w + 1, a + w);
  }
  const g = new T.BufferGeometry(); g.setAttribute('position', f32(pos, 3)); g.setIndex(new T.BufferAttribute(new Uint32Array(idx), 1));
  return g;
}

/** The same land with fewer triangles: only the order of the corners changes. */
export function coarser(g, w, h, step) {
  const pick = n => [...Array(n).keys()].filter(i => i % step === 0 || i === n - 1), X = pick(w), Y = pick(h), idx = []; for (let j = 0; j < Y.length - 1; j++) for (let i = 0; i < X.length - 1; i++) { const a = Y[j] * w + X[i], b = Y[j] * w + X[i + 1], c = Y[j + 1] * w + X[i], d = Y[j + 1] * w + X[i + 1]; idx.push(a, b, c, b, d, c); }
  const out = new T.BufferGeometry(); for (const k in g.attributes) out.setAttribute(k, g.attributes[k]); out.setIndex(new T.BufferAttribute(new Uint32Array(idx), 1)); return out;
}

/** The cut faces of the block. `wet` marks where they cut through water. */
export function skirt({ xs, ys, H, meta }, depth) {
  const w = xs.length, last = ys.length - 1, base = meta.base_m, pos = [], nor = [], top = [], idx = [];
  const side = (pts, nx, nz) => pts.forEach(([x, y, z], i) => {
    const t = Math.max(z - base, 0), n = pos.length / 3; pos.push(x, t, -y, x, -depth, -y); nor.push(nx, 0, nz, nx, 0, nz);
    const wet = meta.water && z <= base - 2 ? 1 : 0; top.push(t, wet, t, wet);
    if (i) idx.push(n - 2, n - 1, n, n - 1, n + 1, n);
  });
  const xi = [...xs.keys()], yi = [...ys.keys()];
  side(xi.map(i => [xs[i], ys[0], H[i]]), 0, 1); side(xi.map(i => [xs[i], ys[last], H[last * w + i]]), 0, -1);
  side(yi.map(j => [xs[0], ys[j], H[j * w]]), -1, 0); side(yi.map(j => [xs[w - 1], ys[j], H[j * w + w - 1]]), 1, 0);
  const g = new T.BufferGeometry(); g.setIndex(idx); g.setAttribute('position', f32(pos, 3)); g.setAttribute('aN', f32(nor, 3)); g.setAttribute('aTop', f32(top, 2));
  return g;
}

/** Cut a simple counterclockwise outline into triangles, one ear at a time. */
export function earClip(p) {
  const left = [...Array(p.length / 2).keys()], out = [];
  const cross = (a, b, c) => (p[b * 2] - p[a * 2]) * (p[c * 2 + 1] - p[a * 2 + 1]) - (p[b * 2 + 1] - p[a * 2 + 1]) * (p[c * 2] - p[a * 2]);
  while (left.length > 3) {
    let cut = -1;
    for (let i = 0, n = left.length; i < n && cut < 0; i++) {
      const a = left[(i + n - 1) % n], b = left[i], c = left[(i + 1) % n];
      if (cross(a, b, c) <= 0) continue;
      if (!left.some(q => q !== a && q !== b && q !== c && cross(a, b, q) >= 0 && cross(b, c, q) >= 0 && cross(c, a, q) >= 0)) cut = i;
    }
    if (cut < 0) cut = Math.max(0, left.findIndex((b, i) => Math.abs(cross(left[(i + left.length - 1) % left.length], b, left[(i + 1) % left.length])) < 1e-6)); // straight or tangled: drop a corner and carry on
    const n = left.length; out.push(left[(cut + n - 1) % n], left[cut], left[(cut + 1) % n]); left.splice(cut, 1);
  }
  out.push(...left); return out;
}

/** Paints and stones of modeled landmarks, by material number: linear color, then the surface it is drawn as (see SURFACE in shaders.js). */
const MATERIALS = [[.78, .75, .69, 11], [.55, .51, .43, 11], [.42, .41, .39, 3], [.10, .13, .16, 12], [.62, .63, .65, 13], [.16, .165, .18, 13], [.72, .73, .73, 14], [.045, .048, .055, 14], [.30, .13, .09, 1], [.17, .34, .28, 14], [1, .82, .55, 15]];
export const ROOF = 10;

/** Everything built, in one mesh: walls that know which way they face and how long they are, roofs of every shape, and the modeled landmarks.
    Surfaces: 0 to 6 the wall kinds of the place format, 10 a roof, 11 to 15 landmark materials. Returns the geometry, and `upTo(share)`: how much of it to draw for the first share of the blocks. */
export function solidMesh(place, max) {
  const palette = place.meta.buildings?.palette ?? [], root = c => Math.sqrt(clamp(c)) * 255, list = []; // square root keeps dark colors apart in 8 bits
  if (place.buildings.length <= max) list.push(...place.buildings);
  else { // keep what shapes the skyline and what stands around the photo spots
    const worth = b => b.height / (120 + Math.min(...place.meta.spots.map(s => Math.hypot(b.x - s.x, b.y - s.y))));
    list.push(...place.buildings.map(b => [worth(b), b]).sort((a, b) => b[0] - a[0]).slice(0, max).map(e => e[1]));
  }
  let cap = 0, most = 0; for (const b of list) { const n = b.pts.length / 2; cap += n * (b.roof === 5 ? 8 : 4) + 24; most += n * (b.roof === 5 ? 42 : 18) + 36; } for (const m of place.models) { cap += m.mat.length; most += m.idx.length; }
  let pos = new Float32Array(cap * 3), foot = new Float32Array(cap), nor = new Int8Array(cap * 4), col = new Uint8Array(cap * 4), face = new Int16Array(cap * 4), info = new Uint8Array(cap * 4), idx = new Uint32Array(most), v = 0, i = 0, seed = 11;
  let rgb, kind, facts; // of the block being built
  const put = (x, y, z, n, base) => { pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = -z; foot[v] = base; if (n) { nor[v * 4] = n[0] * 127; nor[v * 4 + 1] = n[1] * 127; nor[v * 4 + 2] = -n[2] * 127; } col.set(rgb, v * 4); col[v * 4 + 3] = kind; info.set(facts, v * 4); return v++; };
  const tri = (a, b, c) => { idx[i++] = a; idx[i++] = b; idx[i++] = c; }, unit = (x, y, z) => { const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]; };
  /** A flat piece of roof or gable from its corners, counterclockwise from outside. Heights come second, as in the scene. */
  const flat = (ps, base) => { const [a, b, c] = ps, n = unit((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])); const m = n[1] < 0 ? n.map(q => -q) : n, vs = ps.map(p => put(p[0], p[1], p[2], m, base)); for (let k = 2; k < vs.length; k++) tri(vs[0], vs[k - 1], vs[k]); };
  const share = [0];
  for (const b of list) {
    const p = b.pts, n = p.length / 2, base = b.bottom, top = base + b.height, eave = b.roof > 1 ? top - Math.min(b.roofH, b.height) : top, wallC = (palette[b.color] ?? [.35, .33, .31]).map(root), roofC = (palette[b.roofColor] ?? palette[b.color] ?? [.2, .2, .2]).map(root);
    seed = (seed * 16807) % 2147483647; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, turn = 0;
    for (let k = 0; k < n; k++) { x0 = Math.min(x0, p[k * 2]); x1 = Math.max(x1, p[k * 2]); y0 = Math.min(y0, p[k * 2 + 1]); y1 = Math.max(y1, p[k * 2 + 1]); }
    const edge = k => { const m = (k + 1) % n, ex = p[m * 2] - p[k * 2], ey = p[m * 2 + 1] - p[k * 2 + 1], len = Math.hypot(ex, ey) || 1; return [ey / len, -ex / len, len]; }, sides = Array.from({ length: n }, (_, k) => edge(k)); // which way the wall from corner k looks (east, north), and its length
    for (let k = 0; k < n; k++) { const q = sides[(k + n - 1) % n], s = sides[k]; turn = Math.max(turn, Math.acos(clamp(q[0] * s[0] + q[1] * s[1], -1))); }
    const round = n >= 10 && turn < .62, width = Math.min(x1 - x0, y1 - y0), pillar = width < 20 && b.height > width * 4, glazed = !b.plain && !pillar && b.taper > .99 && eave - base > 2.6;
    rgb = wallC; kind = b.wall; facts = [1 + seed % 254, Math.round(b.storey * 10), (glazed ? 1 : 0) | (b.flood ? 2 : 0) | (round ? 4 : 0), 0];
    const slope = b.taper < .99 ? width / 2 * (1 - b.taper) / b.height : 0, ring = v;
    for (let r = 0; r < 2; r++) for (let k = 0; k < n; k++) {
      const s = r ? b.taper : 1, q = sides[(k + n - 1) % n], e = sides[k], m = unit(q[0] + e[0], slope * 2, q[1] + e[1]), o = put(b.x + (p[k * 2] - b.x) * s, r ? eave : base, b.y + (p[k * 2 + 1] - b.y) * s, m, base);
      face[o * 4] = e[0] * 32767; face[o * 4 + 1] = -e[1] * 32767; face[o * 4 + 2] = Math.min(e[2] * 10, 32767); face[o * 4 + 3] = Math.min((eave - base) * 10, 32767);
    }
    for (let k = 0; k < n; k++) { const m = (k + 1) % n; tri(ring + m, ring + n + k, ring + k); tri(ring + m, ring + n + m, ring + n + k); } // each triangle ends on the corner that knows its wall
    if (b.taper > .02) {
      const wall = kind; rgb = b.taper < .99 || b.plain ? wallC : roofC; kind = b.taper < .99 || b.plain ? wall : ROOF; facts = [facts[0], b.roof, facts[2] & 2, 0]; const at = (k, h) => [p[k * 2], h, p[k * 2 + 1]];
      if (b.roof <= 1) { // flat, with the wall standing a little above it when the edge is raised
        const low = b.roof === 1 ? Math.min(1, b.height * .12) : 0, r = v; for (let k = 0; k < n; k++) put(b.x + (p[k * 2] - b.x) * b.taper, eave - low, b.y + (p[k * 2 + 1] - b.y) * b.taper, [0, 1, 0], base); for (const t of earClip(p)) idx[i++] = r + t;
        if (low) for (let k = 0; k < n; k++) { const m = (k + 1) % n; face[(r + k) * 4] = -sides[k][0] * 32767; face[(r + k) * 4 + 1] = sides[k][1] * 32767; tri(ring + n + k, ring + n + m, r + k); tri(ring + n + m, r + m, r + k); info[(r + k) * 4 + 3] = 1; }
      } else if (b.roof === 2 || b.roof === 3) { // the ridge runs between the middles of the two sides that lie across it
        const across = Math.abs(sides[0][0] * Math.sin(b.ridge) + sides[0][1] * Math.cos(b.ridge)) > .7 ? 0 : 1, [c0, c1, c2, c3] = [0, 1, 2, 3].map(k => (k + across) % 4), mid = (a, c) => [(p[a * 2] + p[c * 2]) / 2, top, (p[a * 2 + 1] + p[c * 2 + 1]) / 2]; let r0 = mid(c0, c1), r1 = mid(c2, c3);
        if (b.roof === 3) { const cut = Math.min(.48, sides[c0][2] / 2 / Math.max(sides[c1][2], .1)); [r0, r1] = [r0.map((q, k) => q + (r1[k] - q) * cut), r1.map((q, k) => q + (r0[k] - q) * cut)]; }
        flat([at(c1, eave), at(c2, eave), r1, r0], base); flat([at(c3, eave), at(c0, eave), r0, r1], base); if (b.roof === 2) { rgb = wallC; kind = wall; } flat([at(c0, eave), at(c1, eave), r0], base); flat([at(c2, eave), at(c3, eave), r1], base);
      } else if (b.roof === 4) for (let k = 0; k < n; k++) flat([at(k, eave), at((k + 1) % n, eave), [b.x, top, b.y]], base);
      else { // a dome or a cone: rings that share smooth normals
        const steps = b.roof === 5 ? 6 : 1, R = width / 2 || 1, H = top - eave, first = v;
        for (let r = 0; r <= steps; r++) for (let k = 0; k < n; k++) { const a = r / steps * Math.PI / 2, s = b.roof === 5 ? Math.cos(a) : 1 - r, q = sides[(k + n - 1) % n], e = sides[k], d = unit(q[0] + e[0], 0, q[1] + e[1]); put(b.x + (p[k * 2] - b.x) * s, eave + (b.roof === 5 ? Math.sin(a) : r) * H, b.y + (p[k * 2 + 1] - b.y) * s, b.roof === 5 ? unit(d[0] * Math.cos(a) / R, Math.sin(a) / H, d[2] * Math.cos(a) / R) : unit(d[0] * H, R, d[2] * H), base); }
        for (let r = 0; r < steps; r++) for (let k = 0; k < n; k++) { const m = (k + 1) % n, a = first + r * n; tri(a + k, a + m, a + n + k); tri(a + m, a + n + m, a + n + k); }
      }
    }
    share.push(i);
  }
  for (const m of place.models) {
    const a = m.yaw / 180 * Math.PI, c = Math.cos(a), s = Math.sin(a), h = m.z - place.meta.base_m, first = v;
    for (let k = 0; k < m.mat.length; k++) {
      const [r, g, b, look] = MATERIALS[m.mat[k]] ?? MATERIALS[2], [x, y, z] = m.pos.subarray(k * 3, k * 3 + 3), [nx, ny, nz] = m.nor.subarray(k * 3, k * 3 + 3); rgb = [r, g, b].map(root); kind = look; facts = [60, 0, 2, 0];
      put(m.x + x * c + y * s, h + z, m.y - x * s + y * c, [(nx * c + ny * s) / 127, nz / 127, (-nx * s + ny * c) / 127], h);
    }
    for (const t of m.idx) idx[i++] = first + t;
  }
  const g = new T.BufferGeometry(), put4 = (name, a, n, norm) => g.setAttribute(name, new T.BufferAttribute(a.slice(0, v * n), n, norm));
  g.setIndex(new T.BufferAttribute(idx.slice(0, i), 1)); put4('position', pos, 3); put4('aFoot', foot, 1); put4('aN', nor, 4, true); put4('aC', col, 4); put4('aFace', face, 4); put4('aInfo', info, 4);
  return { geometry: g, all: i, upTo: part => share[Math.round(clamp(part) * (share.length - 1))] };
}

/** Trees that fill the farther slopes the baked ones do not reach. They take their color, and the baked light in it, from the ground picture. */
async function farTrees(place, q, step) {
  const { meta, half, heightAt, roofAt, trees } = place, n = 1024, c = new OffscreenCanvas(n, n), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(place.files.ground, 0, 0, n, n); const px = g.getImageData(0, 0, n, n).data;
  const colorAt = (x, y) => { const k = (clamp((y + half) / meta.size_m * n | 0, 0, n - 1) * n + clamp((x + half) / meta.size_m * n | 0, 0, n - 1)) * 4; return [px[k] / 255, px[k + 1] / 255, px[k + 2] / 255]; };
  const blueLight = meta.sky === 'night' || meta.sky === 'dusk', leafy = ([r, g, b]) => { const hi = Math.max(r, g, b); return (hi - Math.min(r, g, b)) / (hi + .01) >= (hi < .34 ? .24 : .34) && !(blueLight && b >= g) && b < g * 1.15; }; // not roads, fields, rock or water
  const out = [], STEP = q.farTreeStep, edge = half * .98, shore = meta.water ? 3 : 0, cell = 220, planted = new Set(), key = (x, y) => Math.floor(x / cell) * 4096 + Math.floor(y / cell);
  for (let i = 0; i < Math.min(trees.n, q.trees); i++) for (const a of [-1, 1]) for (const b of [-1, 1]) planted.add(key(trees.x[i] + a * cell / 2, trees.y[i] + b * cell / 2)); // near real ones, an empty spot is a real clearing
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  let row = 0; for (let gy = -edge; gy < edge; gy += STEP) { if (++row % 24 === 0) await step(); for (let gx = -edge; gx < edge; gx += STEP) {
    const x = gx + rnd() * STEP, y = gy + rnd() * STEP, thin = rnd(); let want = 0; if (planted.has(key(x, y))) continue;
    for (const s of meta.spots) { const dx = x - s.x, dy = y - s.y, d = Math.hypot(dx, dy); if (d > 4600) continue; const turn = Math.abs(((Math.atan2(dx, dy) / Math.PI * 180 - s.yaw + 540) % 360) - 180); if (turn < 55) want = Math.max(want, 2600 / d); }
    if (thin > want) continue;
    const h = heightAt(x, y); if (h < shore || roofAt(x, y) > 0) continue;
    const c = colorAt(x, y); if (!leafy(c)) continue;
    out.push([x, h, y, q.farTreeSize * (.75 + rnd() * .5), c, thin / want]);
  } }
  return out.length > q.farTrees ? out.sort((a, b) => a[5] - b[5]).slice(0, q.farTrees) : out;
}

/** Which pictures in tex/trees.webp show each form: the first, and how many. */
const PICTURES = [[0, 4], [4, 3], [8, 2], [10, 2], [12, 2], [14, 2], [7, 1], [0, 4]];
/** Tree cards, the baked ones first and most important first, so weak devices can draw only those. */
export async function treeMesh(place, q, step) {
  const { trees: t, meta: { trees: { palette } } } = place, far = place.buildings.length > 2000 ? [] : await farTrees(place, q, step), near = Math.min(t.n, q.trees), all = near + far.length; // in a town the baked trees already cover the whole block
  const at = new Float32Array(all * 4), size = new Float32Array(all * 4), col = new Float32Array(all * 4), grow = t.n > near ? Math.min(1.25, (t.n / near) ** .25) : 1;
  for (let i = 0; i < near; i++) { const [first, n] = PICTURES[t.form[i]], v = t.vary[i]; at.set([t.x[i], t.z[i], -t.y[i], t.h[i] * (1 + (grow - 1) * .4)], i * 4); size.set([t.w[i] * grow, first + v % n, v, v & 16 ? -1 : 1], i * 4); col.set([...(palette[t.color[i]] ?? palette[0]), t.light[i]], i * 4); }
  far.forEach(([x, h, y, tall, c], k) => { const i = near + k, v = k * 7 & 31, warm = c[0] > c[1]; at.set([x, h, -y, tall], i * 4); size.set([tall * (warm || v & 1 ? .88 : .5), warm || v & 1 ? v % 7 : 10 + v % 2, v, v & 16 ? -1 : 1], i * 4); col.set([...c, -1], i * 4); });
  const g = new T.InstancedBufferGeometry(); g.setAttribute('position', f32([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (const [n, a] of [['aP', at], ['aS', size], ['aC', col]]) g.setAttribute(n, new T.InstancedBufferAttribute(a, 4)); g.instanceCount = all;
  return { geometry: g, near, all };
}

/** Ponds and pools that sit at their own height. */
export function poolMesh({ meta: { pools, base_m } }) {
  const pos = [], idx = [];
  for (const { z, ring } of pools ?? []) { let p = ring.flat(), a = 0; for (let k = 0; k < ring.length; k++) { const [x, y] = ring[k], [u, w] = ring[(k + 1) % ring.length]; a += x * w - u * y; } if (a < 0) p = [...ring].reverse().flat(); const o = pos.length / 3; for (let k = 0; k < p.length; k += 2) pos.push(p[k], z - base_m + .06, -p[k + 1]); for (const t of earClip(p)) idx.push(o + t); }
  const g = new T.BufferGeometry(); g.setAttribute('position', f32(pos, 3)); g.setIndex(idx); return g;
}

/** Smoke or exhaust along a line in the air: a ribbon that always turns to the camera. */
export function trailMesh({ meta: { trail, base_m } }) {
  const P = trail.points.map(([x, y, z]) => new T.Vector3(x, z - base_m, -y)), pos = [], dir = [], side = [], idx = [], N = 90, len = [0]; for (let k = 1; k < P.length; k++) len.push(len[k - 1] + P[k].distanceTo(P[k - 1]));
  const on = d => { let k = 1; while (k < P.length - 1 && len[k] < d) k++; const t = clamp((d - len[k - 1]) / (len[k] - len[k - 1] || 1)), a = P[Math.max(0, k - 2)], b = P[k - 1], c = P[k], e = P[Math.min(P.length - 1, k + 1)]; return new T.Vector3(...['x', 'y', 'z'].map(q => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - e[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + e[q]) * t * t * t))); }, all = len.at(-1); // a smooth curve through the points
  for (let k = 0; k <= N; k++) { const d = k / N * all, p = on(d), t = on(Math.min(all, d + all / N)).sub(on(Math.max(0, d - all / N))).normalize(); for (const s of [-1, 1]) { pos.push(p.x, p.y, p.z); dir.push(t.x, t.y, t.z); side.push(s, d, all); } if (k) { const o = k * 2; idx.push(o - 2, o - 1, o, o - 1, o + 1, o); } }
  const g = new T.BufferGeometry(); g.setAttribute('position', f32(pos, 3)); g.setAttribute('aDir', f32(dir, 3)); g.setAttribute('aSide', f32(side, 3)); g.setIndex(idx); return g;
}

/** Where the photographer stood: a stem of light at each spot, and the dotted trail that joins them. */
export function markers({ meta: { spots: known, base_m, wide }, topAt }, scale) {
  const rise = 260 * scale, mp = [], ms = [], sv = [], spots = [], all = wide ? [] : known; // a wide place never says where the photographer stood
  for (const s of all) if (!spots.some(o => Math.hypot(o.x - s.x, o.y - s.y) < 250 * scale)) spots.push(s); // one stem where several photos were taken
  spots.forEach((s, i) => { const h = s.z - base_m; mp.push(s.x, h + rise, -s.y); ms.push(i ? 7 : 13); sv.push(s.x, topAt(s.x, s.y), -s.y, s.x, h + rise, -s.y); });
  if (spots.length <= 6) for (let i = 0; i < spots.length - 1; i++) { // with more spots, or far apart, a trail is only a tangle
    const a = spots[i], b = spots[i + 1]; if (Math.hypot(b.x - a.x, b.y - a.y) > 1500 * scale) continue;
    const n = Math.round(Math.hypot(b.x - a.x, b.y - a.y) / (62 * scale));
    for (let k = 1; k < n; k++) { const t = k / n, x = a.x + (b.x - a.x) * t + Math.sin(t * Math.PI) * 90 * scale, y = a.y + (b.y - a.y) * t; mp.push(x, topAt(x, y) + 16 * scale, -y); ms.push(2.6); }
  }
  const dots = new T.BufferGeometry(); dots.setAttribute('position', f32(mp, 3)); dots.setAttribute('aS', f32(ms, 1));
  const stems = new T.BufferGeometry(); stems.setAttribute('position', f32(sv, 3));
  return { dots, stems };
}
