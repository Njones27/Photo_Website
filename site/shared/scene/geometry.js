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

/** One mesh for every building: a ring of corners at the bottom, one at the top, walls between and a flat roof. */
export function buildingMesh(place, max) {
  let list = place.buildings;
  if (list.length > max) { // keep what shapes the skyline and what stands around the photo spots
    const worth = b => b.height / (120 + Math.min(...place.meta.spots.map(s => Math.hypot(b.x - s.x, b.y - s.y))));
    list = list.map(b => [worth(b), b]).sort((a, b) => b[0] - a[0]).slice(0, max).map(e => e[1]);
  }
  let nv = 0, ni = 0; for (const b of list) { const n = b.pts.length / 2; nv += n * 2; ni += n * 6 + (n - 2) * 3; }
  const pos = new Float32Array(nv * 3), foot = new Float32Array(nv), col = new Uint8Array(nv * 4), face = new Int16Array(nv * 2), idx = new Uint32Array(ni), palette = place.meta.buildings.palette; let v = 0, i = 0, seed = 11;
  for (const b of list) {
    const n = b.pts.length / 2, top = b.bottom + b.height, rgb = (palette[b.color] ?? [.35, .33, .31]).map(c => Math.sqrt(clamp(c)) * 255); // square root keeps dark colors apart in 8 bits
    seed = (seed * 16807) % 2147483647; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let k = 0; k < n; k++) { x0 = Math.min(x0, b.pts[k * 2]); x1 = Math.max(x1, b.pts[k * 2]); y0 = Math.min(y0, b.pts[k * 2 + 1]); y1 = Math.max(y1, b.pts[k * 2 + 1]); }
    const width = Math.min(x1 - x0, y1 - y0), pillar = width < 20 && b.height > width * 4, windows = !b.plain && !pillar && b.taper > .99 && b.height > 5 ? 1 + seed % 254 : 0; // spires, columns and obelisks have none
    for (let ring = 0; ring < 2; ring++) for (let k = 0; k < n; k++) {
      const s = ring ? b.taper : 1, o = v + ring * n + k;
      pos.set([b.x + (b.pts[k * 2] - b.x) * s, ring ? top : b.bottom, -(b.y + (b.pts[k * 2 + 1] - b.y) * s)], o * 3); foot[o] = b.bottom; col.set([...rgb, windows], o * 4);
      const m = (k + 1) % n, ex = b.pts[m * 2] - b.pts[k * 2], ey = b.pts[m * 2 + 1] - b.pts[k * 2 + 1], len = Math.hypot(ex, ey) || 1; face[o * 2] = ey / len * 32767; face[o * 2 + 1] = ex / len * 32767; // which way the wall starting at this corner looks (x, z)
    }
    for (let k = 0; k < n; k++) { const m = (k + 1) % n; idx.set([v + m, v + n + k, v + k, v + m, v + n + m, v + n + k], i); // each triangle ends on the corner that knows its wall
      i += 6; }
    for (const t of earClip(b.pts)) idx[i++] = v + n + t;
    v += n * 2;
  }
  const g = new T.BufferGeometry(); g.setIndex(new T.BufferAttribute(idx, 1)); g.setAttribute('position', f32(pos, 3)); g.setAttribute('aFoot', f32(foot, 1)); g.setAttribute('aFace', new T.BufferAttribute(face, 2, true)); g.setAttribute('aC', new T.BufferAttribute(col, 4, true));
  return g;
}

/** Trees on the farther slopes each spot looks at. They take their color, and the baked light in it, from the ground picture. */
function farTrees(place, q) {
  const { meta, half, heightAt, roofAt } = place, n = 1024, c = document.createElement('canvas'); c.width = c.height = n;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(place.files.ground, 0, 0, n, n); const px = g.getImageData(0, 0, n, n).data; c.width = c.height = 0;
  const colorAt = (x, y) => { const k = (clamp((y + half) / meta.size_m * n | 0, 0, n - 1) * n + clamp((x + half) / meta.size_m * n | 0, 0, n - 1)) * 4; return [px[k] / 255, px[k + 1] / 255, px[k + 2] / 255]; };
  const leafy = ([r, g, b]) => { const hi = Math.max(r, g, b); return (hi - Math.min(r, g, b)) / (hi + .01) >= .34 && !(blueLight && b >= g); }; // not roads, fields or rock
  const out = [], STEP = q.farTreeStep, edge = half * .98, shore = meta.water ? 3 : 0, blueLight = meta.sky === 'night' || meta.sky === 'dusk';
  // stories with many spots have baked trees around only some of them; the others get these trees up close too
  const cell = 60, planted = new Set(), { origin } = meta.trees; for (let i = 0; i < meta.trees.count; i++) planted.add(Math.floor((place.trees.getInt16(i * 8, true) / 8 + origin[0]) / cell) + ',' + Math.floor((place.trees.getInt16(i * 8 + 2, true) / 8 + origin[1]) / cell));
  const spots = meta.spots.map(s => {
    let land = 0, has = 0;
    for (let d = 90; d < 860; d += 45) for (let a = -55; a <= 55; a += 10) {
      const x = s.x + Math.sin((s.yaw + a) / 180 * Math.PI) * d, y = s.y + Math.cos((s.yaw + a) / 180 * Math.PI) * d; if (!place.inside(x, y) || heightAt(x, y) < shore || !leafy(colorAt(x, y))) continue;
      land++; if (planted.has(Math.floor(x / cell) + ',' + Math.floor(y / cell))) has++;
    }
    return { ...s, baked: has >= land * .6 };
  });
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let gy = -edge; gy < edge; gy += STEP) for (let gx = -edge; gx < edge; gx += STEP) {
    const x = gx + rnd() * STEP, y = gy + rnd() * STEP, thin = rnd(); let want = false, taken = false;
    for (const s of spots) {
      const dx = x - s.x, dy = y - s.y, d = Math.hypot(dx, dy); if (d > 4200) continue;
      const turn = Math.abs(((Math.atan2(dx, dy) / Math.PI * 180 - s.yaw + 540) % 360) - 180);
      if (s.baked && (d < 330 || (d < 890 && turn < 61))) { taken = true; break; } // the baked trees stand here
      if (turn < 50 && thin < 2000 / d) want = true;
    }
    if (taken || !want) continue;
    const h = heightAt(x, y); if (h < shore || roofAt(x, y) > 0) continue;
    const c = colorAt(x, y); if (!leafy(c)) continue; const [r, gr, b] = c;
    out.push([x, h, -y, q.farTreeSize + rnd() * 5, r, gr, b, -1, thin]);
  }
  return out.length > q.farTrees ? out.sort((a, b) => a[8] - b[8]).slice(0, q.farTrees) : out;
}

/** Tree cards: the baked ones first, nearest to the spots first, so weak devices can draw only those. */
export function treeMesh(place, q) {
  const { meta: { trees: t, base_m }, trees: rec } = place, ids = []; for (let i = 0; i < t.count; i += i > q.nearTreesFull ? q.nearTreesStep : 1) ids.push(i);
  const far = place.buildings.length ? [] : farTrees(place, q), // in a town the baked trees already cover the whole block
    near = ids.length, tp = new Float32Array((near + far.length) * 4), tc = new Float32Array((near + far.length) * 4), z0 = t.z0 ?? 100;
  ids.forEach((id, i) => {
    const c = rec.getUint8(id * 8 + 7), p = t.palette[c >> 5] ?? t.palette[0];
    tp.set([rec.getInt16(id * 8, true) / 8 + t.origin[0], rec.getUint16(id * 8 + 4, true) / 32 + z0 - base_m, -(rec.getInt16(id * 8 + 2, true) / 8 + t.origin[1]), rec.getUint8(id * 8 + 6) / 16 * (id > q.nearTreesFull ? q.nearTreesGrow : 1)], i * 4);
    tc.set([...p, (c & 31) / 31], i * 4);
  });
  far.forEach((f, i) => { for (let k = 0; k < 4; k++) { tp[(near + i) * 4 + k] = f[k]; tc[(near + i) * 4 + k] = f[k + 4]; } });
  const g = new T.InstancedBufferGeometry(); g.setAttribute('position', f32([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('aP', new T.InstancedBufferAttribute(tp, 4)); g.setAttribute('aC', new T.InstancedBufferAttribute(tc, 4)); g.instanceCount = near + far.length;
  return { geometry: g, near, all: near + far.length };
}

/** Where the photographer stood: a stem of light at each spot, and the dotted trail that joins them. */
export function markers({ meta: { spots: all, base_m }, topAt }, scale) {
  const rise = 260 * scale, mp = [], ms = [], sv = [], spots = [];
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
