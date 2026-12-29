// Reads a place folder (format 2, described in scripts/bake/README.md) into plain numbers and pictures. Nothing here touches the graphics card.
// Positions come out in metres east (x) and north (y) of the block's center, heights in metres above base_m.
import { SKIES } from './skies.js';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;

/** Heights are stored as small steps between neighbors, low bytes first, so they compress well. */
function unpack(bytes, w, h) {
  const n = w * h, out = new Float32Array(n); let row = 0;
  for (let y = 0, i = 0; y < h; y++) {
    let v = row;
    for (let x = 0; x < w; x++, i++) { const z = bytes[i] | bytes[n + i] << 8, d = (z >> 1) ^ -(z & 1); v = x ? v + d : row + d; if (!x) row = v; out[i] = v / 8 + 100; }
  }
  return out;
}

/** Building blocks, most visible first. ridge is in radians from north; taper is the size of the top outline, 0 a point. */
function readBuildings(buf, meta) {
  const [ox, oy] = meta.origin ?? [0, 0];
  const v = new DataView(buf), out = []; let o = 0;
  for (let i = 0; i < meta.count; i++) {
    const n = v.getUint8(o), flags = v.getUint8(o + 6), pts = new Float32Array(n * 2); for (let k = 0; k < n * 2; k++) pts[k] = v.getInt16(o + 16 + k * 2, true) / 4 + (k & 1 ? oy : ox);
    out.push({ pts, color: v.getUint8(o + 1), roofColor: v.getUint8(o + 2), wall: v.getUint8(o + 3), roof: v.getUint8(o + 4), ridge: v.getUint8(o + 5) / 256 * Math.PI, plain: flags & 1, flood: flags >> 1 & 1, storey: (v.getUint8(o + 7) || 36) / 10,
      bottom: v.getInt16(o + 8, true) / 10, height: v.getUint16(o + 10, true) / 10, roofH: v.getUint16(o + 12, true) / 10, taper: v.getUint8(o + 14) / 255 });
    o += 16 + n * 4;
  }
  if (o !== buf.byteLength) throw new Error(`buildings.bin: read ${o} of ${buf.byteLength} bytes`);
  return out;
}

function readTrees(view, meta, into) {
  const { origin, z0 } = meta.trees;
  for (let i = 0; i < into.n; i++) {
    const o = i * 10, form = view.getUint8(o + 8), color = view.getUint8(o + 9);
    into.x[i] = view.getInt16(o, true) / 4 + origin[0]; into.y[i] = view.getInt16(o + 2, true) / 4 + origin[1]; into.z[i] = view.getUint16(o + 4, true) / 32 + z0 - meta.base_m;
    into.h[i] = view.getUint8(o + 6) / 4; into.w[i] = view.getUint8(o + 7) / 8; into.form[i] = form >> 5; into.vary[i] = form & 31; into.color[i] = color >> 5; into.light[i] = (color & 31) / 31;
  }
}

/** A landmark modeled on its own: quarter-turn-free metres from the center of its base, x east, y north, z up, before its yaw. */
function readModel(buf) {
  const v = new DataView(buf), nv = v.getUint32(0, true), ni = v.getUint32(4, true), size = v.getFloat32(8, true) / 32767, at = 12 + nv * 10;
  if (nv > 65535 || ni > 36000 || ni % 3 || buf.byteLength !== at + ni * 2) throw new Error('a landmark file is damaged');
  const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 3), mat = new Uint8Array(nv), idx = new Uint16Array(ni);
  for (let i = 0, o = 12; i < nv; i++, o += 10) { for (let k = 0; k < 3; k++) { pos[i * 3 + k] = v.getInt16(o + k * 2, true) * size; nor[i * 3 + k] = v.getInt8(o + 6 + k); } mat[i] = v.getUint8(o + 9); }
  for (let i = 0; i < ni; i++) idx[i] = v.getUint16(at + i * 2, true);
  return { pos, nor, mat, idx };
}

/** One number a pixel, in the order the picture is stored. */
export function gray(picture) {
  const { width: w, height: h } = picture, c = new OffscreenCanvas(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(picture, 0, 0); const p = g.getImageData(0, 0, w, h).data, data = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) data[i] = p[i * 4]; return { data, w, h };
}

/** The tallest roof over each cell of a coarse grid, in metres above base. Keeps trees off roofs and the camera out of walls. */
const ROOFS = 1024; // cells along each side
function roofMap(buildings, size) {
  const N = ROOFS, cell = size / N, map = new Float32Array(N * N), at = v => clamp((v + size / 2) / cell | 0, 0, N - 1);
  for (const { pts, bottom, height } of buildings) {
    const top = bottom + height, n = pts.length / 2; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let k = 0; k < n; k++) { x0 = Math.min(x0, pts[k * 2]); x1 = Math.max(x1, pts[k * 2]); y0 = Math.min(y0, pts[k * 2 + 1]); y1 = Math.max(y1, pts[k * 2 + 1]); map[at(pts[k * 2 + 1]) * N + at(pts[k * 2])] = Math.max(map[at(pts[k * 2 + 1]) * N + at(pts[k * 2])], top); }
    for (let j = at(y0); j <= at(y1); j++) for (let i = at(x0); i <= at(x1); i++) {
      const x = (i + .5) * cell - size / 2, y = (j + .5) * cell - size / 2; let inside = false;
      for (let a = 0, b = n - 1; a < n; b = a++) { const ya = pts[a * 2 + 1], yb = pts[b * 2 + 1]; if (ya > y !== yb > y && x < (pts[b * 2] - pts[a * 2]) * (y - ya) / (yb - ya) + pts[a * 2]) inside = !inside; }
      if (inside) map[j * N + i] = Math.max(map[j * N + i], top);
    }
  }
  return map;
}

/** How high the ground and the roofs are, in metres above base, from what readPlace returns. */
export function landOf({ meta, xs, ys, H, roofs }) {
  const half = meta.size_m / 2, gw = xs.length, cell = meta.size_m / ROOFS, at = v => clamp((v + half) / cell | 0, 0, ROOFS - 1);
  // which grid cell a metre falls in, looked up in 1000 steps across the block
  const table = a => { const t = new Uint16Array(1001); for (let i = 0, k = 0; i < 1001; i++) { while (k < a.length - 2 && a[k + 1] < i * meta.size_m / 1000 - half) k++; t[i] = k; } return t; }, tx = table(xs), ty = table(ys), bin1000 = v => clamp((v + half) / meta.size_m * 1000 | 0, 0, 1000);
  const heightAt = (x, y) => {
    const i = tx[bin1000(x)], j = ty[bin1000(y)], u = clamp((x - xs[i]) / (xs[i + 1] - xs[i])), w = clamp((y - ys[j]) / (ys[j + 1] - ys[j])), k = j * gw + i;
    return Math.max(mix(mix(H[k], H[k + 1], u), mix(H[k + gw], H[k + gw + 1], u), w) - meta.base_m, 0);
  };
  const roofAt = roofs ? (x, y) => roofs[at(y) * ROOFS + at(x)] : () => 0, inside = (x, y) => Math.abs(x) <= half && Math.abs(y) <= half;
  /** The top of whatever stands here, ground or roof. */
  const topAt = (x, y) => inside(x, y) ? Math.max(heightAt(x, y), roofAt(x, y)) : 0;
  return { heightAt, roofAt, inside, topAt };
}

/** The files a place needs besides place.json. hd: the larger ground pictures, which only computers get. */
const filesOf = (meta, hd) => ({ bin: 'place.bin', ground: hd ? 'ground-hd.webp' : 'ground.webp', near: meta.near && (hd ? 'near-hd.webp' : 'near.webp'), far: meta.far && 'far.webp', kind: meta.near && 'kind.png',
  water: meta.water && 'water.png', blocks: meta.buildings && 'buildings.bin' });

/** Bring a place's files into the browser's cache, one at a time and behind everything else, so that showing it later starts at once. */
export async function fetchAhead(url, signal, hd) {
  const base = new URL(url.endsWith('/') ? url : url + '/', location.href), get = async at => { const r = await fetch(at, { signal, priority: 'low' }); if (!r.ok) throw new Error(`${at.pathname}: ${r.status}`); return r; };
  const meta = await (await get(new URL('place.json', base))).json(), home = new URL(meta.files, base);
  for (const name of [...Object.values(filesOf(meta, hd)), ...(meta.models ?? []).map(m => m.file)]) if (name) await (await get(new URL(name, home))).arrayBuffer();
}

export async function readPlace(url, signal, hd) {
  const base = new URL(url.endsWith('/') ? url : url + '/', location.href);
  let home = base;
  const get = async (name, as) => { const at = new URL(name, home), r = await fetch(at, { signal }); if (!r.ok) throw new Error(`${at.pathname}: ${r.status}`); return r[as](); };
  const picture = async name => createImageBitmap(await get(name, 'blob'), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });

  const meta = await get('place.json', 'json'), half = meta.size_m / 2;
  if (meta.version !== 2) throw new Error(`place format ${meta.version} is not supported`);
  home = new URL(meta.files, base);
  if (!SKIES[meta.sky]) throw new Error(`unknown sky "${meta.sky}"`);
  if (!meta.spots?.length) throw new Error('a place needs at least one spot');

  const wanted = { ...Object.fromEntries(Object.entries(filesOf(meta, hd)).map(([k, name]) => [k, name && (name.endsWith('.bin') ? get(name, 'arrayBuffer') : picture(name))])),
    models: Promise.all((meta.models ?? []).map(async m => ({ ...m, ...readModel(await get(m.file, 'arrayBuffer')) }))) };
  const keys = Object.keys(wanted), got = await Promise.allSettled(Object.values(wanted)), files = {};
  got.forEach((r, i) => { files[keys[i]] = r.value || null; });
  const close = () => { for (const k of ['ground', 'near', 'far', 'water', 'kind']) files[k]?.close(); };
  try {
    const failed = got.find(r => r.status === 'rejected'); if (failed) throw failed.reason;
    const { bin } = files, [gw, gh] = meta.grid, fn = meta.far?.n ?? 0, tn = meta.trees?.count ?? 0;
    const need = (gw + gh + fn) * 4 + (gw * gh + fn * fn) * 2 + tn * 10;
    if (bin.byteLength !== need) throw new Error(`place.bin: ${bin.byteLength} bytes, expected ${need}`);
    let o = 0; const f32 = n => { const a = new Float32Array(bin.slice(o, o + n * 4)); o += n * 4; return a; }, u8 = n => { const a = new Uint8Array(bin, o, n); o += n; return a; };
    const xs = f32(gw), ys = f32(gh), H = unpack(u8(gw * gh * 2), gw, gh), fx = fn ? f32(fn) : null, FH = fn ? unpack(u8(fn * fn * 2), fn, fn) : null;

    const buildings = (files.blocks ? readBuildings(files.blocks, meta.buildings) : []).filter(b => b.pts.length > 5 && b.height > 0);
    for (const b of buildings) { const n = b.pts.length / 2; b.x = b.y = 0; for (let k = 0; k < n; k++) { b.x += b.pts[k * 2] / n; b.y += b.pts[k * 2 + 1] / n; } }
    let trees = null;
    if (tn) { const f = () => new Float32Array(tn), u = () => new Uint8Array(tn); trees = { n: tn, x: f(), y: f(), z: f(), h: f(), w: f(), light: f(), form: u(), vary: u(), color: u() }; readTrees(new DataView(bin, o, tn * 10), meta, trees); }
    const kind = files.kind ? gray(files.kind) : null;
    const roofs = buildings.length ? roofMap(buildings, meta.size_m) : null;
    // does open water run off one whole side of the block, as on a coast?
    const wet = (n, at) => { let k = 0; for (let i = 0; i < n; i++) k += H[at(i)] <= meta.base_m - 2; return k / n; };
    const openWater = meta.water && Math.max(wet(gw, i => i), wet(gw, i => (gh - 1) * gw + i), wet(gh, j => j * gw), wet(gh, j => j * gw + gw - 1)) > .8;
    return { meta, half, xs, ys, H, fx, FH, trees, kind, buildings, roofs, models: files.models, ...landOf({ meta, xs, ys, H, roofs }), openWater, files, close };
  } catch (e) { close(); throw e; }
}
