// Reads a place folder (format version 1) into plain numbers and pictures. Nothing here touches the graphics card.
//
// place.json: version, story, size_m, base_m, grid [w,h], far {n,size_m}|null, near {x,y,size_m}|null (x,y is its north-west corner), water,
//   sun [east,north,up], sky, light {dir,sun,sky} (what was baked into the ground, linear), trees {count,origin,palette,z0}|null, buildings {count,bytes,palette}|null, credit [{text,url,license}],
//   spots [{id,photos,x,y,z,yaw,pitch,hfov}], cover first. In a place with buildings a tree's crown sits 1.25 x its size above z. x and y are metres east and north of the block's center, z is metres above sea level.
// place.bin: grid x lines, grid y lines (f32), heights; then far lines (f32), far heights; then 8 bytes a tree.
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

/** Building records: corners, color, taper, flags (1 = no windows, for memorials and the like), bottom (i16 dm above base), height (u16 dm), then corners as i16 quarter metres. */
function readBuildings(buf, meta) {
  const v = new DataView(buf), out = []; let o = 0;
  for (let i = 0; i < meta.count; i++) {
    const n = v.getUint8(o), pts = new Float32Array(n * 2);
    const b = { color: v.getUint8(o + 1), taper: v.getUint8(o + 2) / 255, plain: v.getUint8(o + 3) & 1, bottom: v.getInt16(o + 4, true) / 10, height: v.getUint16(o + 6, true) / 10, pts, x: 0, y: 0 };
    for (let k = 0; k < n * 2; k++) pts[k] = v.getInt16(o + 8 + k * 2, true) / 4;
    for (let k = 0; k < n; k++) { b.x += pts[k * 2] / n; b.y += pts[k * 2 + 1] / n; }
    o += 8 + n * 4; if (n > 2 && b.height > 0) out.push(b);
  }
  if (o !== buf.byteLength) throw new Error(`buildings.bin: read ${o} of ${buf.byteLength} bytes`);
  return out;
}

/** The tallest roof over each cell of a coarse grid, in metres above base. Keeps trees off roofs and the camera out of walls. */
function roofMap(buildings, size) {
  const N = 1024, cell = size / N, map = new Float32Array(N * N), at = v => clamp((v + size / 2) / cell | 0, 0, N - 1);
  for (const { pts, bottom, height } of buildings) {
    const top = bottom + height, n = pts.length / 2; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let k = 0; k < n; k++) { x0 = Math.min(x0, pts[k * 2]); x1 = Math.max(x1, pts[k * 2]); y0 = Math.min(y0, pts[k * 2 + 1]); y1 = Math.max(y1, pts[k * 2 + 1]); map[at(pts[k * 2 + 1]) * N + at(pts[k * 2])] = Math.max(map[at(pts[k * 2 + 1]) * N + at(pts[k * 2])], top); }
    for (let j = at(y0); j <= at(y1); j++) for (let i = at(x0); i <= at(x1); i++) {
      const x = (i + .5) * cell - size / 2, y = (j + .5) * cell - size / 2; let inside = false;
      for (let a = 0, b = n - 1; a < n; b = a++) { const ya = pts[a * 2 + 1], yb = pts[b * 2 + 1]; if (ya > y !== yb > y && x < (pts[b * 2] - pts[a * 2]) * (y - ya) / (yb - ya) + pts[a * 2]) inside = !inside; }
      if (inside) map[j * N + i] = Math.max(map[j * N + i], top);
    }
  }
  return (x, y) => map[at(y) * N + at(x)];
}

export async function readPlace(url, signal) {
  const base = new URL(url.endsWith('/') ? url : url + '/', location.href);
  const get = async (name, as) => { const r = await fetch(new URL(name, base), { signal }); if (!r.ok) throw new Error(`${base.pathname}${name}: ${r.status}`); return r[as](); };
  const picture = async name => createImageBitmap(await get(name, 'blob'), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });

  const meta = await get('place.json', 'json'), half = meta.size_m / 2;
  if (meta.version !== 1) throw new Error(`place format ${meta.version} is not supported`);
  if (!SKIES[meta.sky]) throw new Error(`unknown sky "${meta.sky}"`);
  if (!meta.spots?.length) throw new Error('a place needs at least one spot');

  const wanted = { bin: get('place.bin', 'arrayBuffer'), ground: picture('ground.webp'), near: meta.near && picture('near.webp'), far: meta.far && picture('far.webp'),
    water: meta.water && picture('water.png'), blocks: meta.buildings && get('buildings.bin', 'arrayBuffer') };
  const keys = Object.keys(wanted), got = await Promise.allSettled(Object.values(wanted)), files = {};
  got.forEach((r, i) => { files[keys[i]] = r.value || null; });
  const close = () => { for (const k of ['ground', 'near', 'far', 'water']) files[k]?.close(); };
  try {
    const failed = got.find(r => r.status === 'rejected'); if (failed) throw failed.reason;
    const { bin } = files, [gw, gh] = meta.grid, fn = meta.far?.n ?? 0, tn = meta.trees?.count ?? 0;
    const need = (gw + gh + fn) * 4 + (gw * gh + fn * fn) * 2 + tn * 8;
    if (bin.byteLength !== need) throw new Error(`place.bin: ${bin.byteLength} bytes, expected ${need}`);
    let o = 0; const f32 = n => { const a = new Float32Array(bin.slice(o, o + n * 4)); o += n * 4; return a; }, u8 = n => { const a = new Uint8Array(bin, o, n); o += n; return a; };
    const xs = f32(gw), ys = f32(gh), H = unpack(u8(gw * gh * 2), gw, gh), fx = fn ? f32(fn) : null, FH = fn ? unpack(u8(fn * fn * 2), fn, fn) : null;

    // which grid cell a metre falls in, looked up in 1000 steps across the block
    const table = a => { const t = new Uint16Array(1001); for (let i = 0, k = 0; i < 1001; i++) { while (k < a.length - 2 && a[k + 1] < i * meta.size_m / 1000 - half) k++; t[i] = k; } return t; }, tx = table(xs), ty = table(ys), bin1000 = v => clamp((v + half) / meta.size_m * 1000 | 0, 0, 1000);
    /** Ground height in metres above base. */
    const heightAt = (x, y) => {
      const i = tx[bin1000(x)], j = ty[bin1000(y)], u = clamp((x - xs[i]) / (xs[i + 1] - xs[i])), w = clamp((y - ys[j]) / (ys[j + 1] - ys[j])), k = j * gw + i;
      return Math.max(mix(mix(H[k], H[k + 1], u), mix(H[k + gw], H[k + gw + 1], u), w) - meta.base_m, 0);
    };
    const buildings = files.blocks ? readBuildings(files.blocks, meta.buildings) : [], roofAt = buildings.length ? roofMap(buildings, meta.size_m) : () => 0;
    // does open water run off one whole side of the block, as on a coast?
    const wet = (n, at) => { let k = 0; for (let i = 0; i < n; i++) k += H[at(i)] <= meta.base_m - 2; return k / n; };
    const openWater = meta.water && Math.max(wet(gw, i => i), wet(gw, i => (gh - 1) * gw + i), wet(gh, j => j * gw), wet(gh, j => j * gw + gw - 1)) > .8;
    const inside = (x, y) => Math.abs(x) <= half && Math.abs(y) <= half;
    /** The top of whatever stands here, ground or roof, in metres above base. */
    const topAt = (x, y) => inside(x, y) ? Math.max(heightAt(x, y), roofAt(x, y)) : 0;
    return { meta, half, xs, ys, H, fx, FH, trees: tn ? new DataView(bin, o, tn * 8) : null, buildings, heightAt, roofAt, topAt, inside, openWater, files, close };
  } catch (e) { close(); throw e; }
}
