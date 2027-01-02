// Everything about a place that can be worked out without the graphics card: downloading, unpacking, building meshes, cutting pictures into tiles.
// Runs in a worker (worker.js), or on the page where workers are not to be had. Results are plain numbers and pictures, so they can be handed over without copying.
import { readPlace, gray } from './place.js';
import { gridMesh, linesOf, coarser, skirt, solidMesh, treeMesh, poolMesh, trailMesh, markers } from './geometry.js';
import { grassMesh, heroTrees, scannedTree } from './near.js';
import { bulbMesh, lightMap } from './night.js';
const rest = () => new Promise(r => setTimeout(r)), PLAIN = { colorSpaceConversion: 'none', premultiplyAlpha: 'none' };
const TILE = 1024; // pixels: a picture goes to the graphics card in squares of this size, one a frame

/** Cut a picture into tiles. Closes the picture. */
async function tiles(p) {
  if (!p) return null; const { width, height } = p, list = [];
  if (width <= TILE && height <= TILE) return { width, height, list: [{ x: 0, y: 0, p }] };
  for (let y = 0; y < height; y += TILE) for (let x = 0; x < width; x += TILE) list.push({ x, y, p: await createImageBitmap(p, x, y, Math.min(TILE, width - x), Math.min(TILE, height - y), PLAIN) });
  p.close(); return { width, height, list };
}
const pack = g => ({ index: g.index?.array, instances: g.instanceCount, attributes: Object.fromEntries(Object.entries(g.attributes).map(([k, a]) => [k, { array: a.array, size: a.itemSize, normalized: a.normalized, each: !!a.isInstancedBufferAttribute }])) });

async function place({ url, quality }, signal) {
  const step = async () => { await rest(); signal.throwIfAborted(); };
  const at = await readPlace(url, signal, quality.hd), { meta, half, files } = at, scale = meta.size_m / 10000, geo = {}, reach = {};
  try {
    const walked = meta.rich?.sharp?.at, fine = walked && [x => walked.some(r => x > r[0] && x < r[0] + r[2]), y => walked.some(r => y < r[1] && y > r[1] - r[3])], count = (a, k) => linesOf(a, quality.gridStep, fine?.[k]).length, ground = gridMesh(at.xs, at.ys, at.H, meta.base_m, quality.gridStep, undefined, fine); geo.ground = pack(ground); await step();
    geo.groundLow = { index: coarser(ground, count(at.xs, 0), count(at.ys, 1), quality.mirror.step).index.array }; geo.cut = pack(skirt(at, 470 * scale)); await step();
    if (meta.far) { const cell = meta.far.size_m / (meta.far.n - 1) * quality.farStep; geo.far = pack(gridMesh(at.fx, at.fx, at.FH, meta.base_m + 3, quality.farStep, (x, y) => Math.max(Math.abs(x), Math.abs(y)) > half - cell / 2 + .5)); }
    const { dots, stems } = markers(at, scale); geo.dots = pack(dots); geo.stems = pack(stems); await step();
    let solid = null; if (at.buildings.length || at.models.length) { solid = solidMesh(at, quality.buildings, quality.roofGear); geo.solid = pack(solid.geometry); await step(); }
    if (meta.pools?.length) geo.pools = pack(poolMesh(at)); if (meta.trail) geo.trail = pack(trailMesh(at));
    let trees = null; if (at.trees) { trees = await treeMesh(at, quality, step); geo.trees = pack(trees.geometry); await step(); }
    if (meta.rich && quality.hero) at.tree = await scannedTree(quality.crown).catch(e => { console.warn('no whole trees:', e.message); return null; }); // the flat pictures stand in for them
    if (meta.rich) for (const [i, s] of meta.spots.entries()) { const g = grassMesh(at, s, quality), h = heroTrees(at, s, quality); if (g) geo['grass' + i] = pack(g); if (h) { geo['hero' + i] = pack(h); reach[i] = h.reach; } await step(); }
    const night = meta.rich ? lightMap(at, quality.hd ? 1024 : 512) : null, bulbs = meta.rich && bulbMesh(at); if (bulbs) geo.bulbs = bulbs; if (night) await step();
    const pictures = {}; for (const k of ['ground', 'near', 'far', 'water', 'dome', 'dome2', 'dome3', 'dome4']) if (files[k]) { pictures[k] = await tiles(files[k]); files[k] = null; await step(); }
    return { meta, geo, reach, pictures, night, feet: meta.rich?.floods?.map(([x, y]) => at.heightAt(x, y)), kind: at.kind, paths: at.paths, land: { meta, xs: at.xs, ys: at.ys, H: at.H, roofs: at.roofs }, blocks: at.buildings.length, openWater: at.openWater, highest: at.H.reduce((a, b) => Math.max(a, b), 0) - meta.base_m,
      trees: trees && { near: trees.near, all: trees.all }, solid: solid && { share: solid.share } };
  } catch (e) { at.close(); throw e; }
}

/** Tiling value noise, a different octave in each channel. */
function noise() {
  const n = 256, d = new Uint8Array(n * n * 4), mix = (a, b, t) => a + (b - a) * t; let s = 9;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, ease = t => t * t * (3 - 2 * t);
  [8, 16, 64, 128].forEach((cells, ch) => {
    const g = Float32Array.from({ length: cells * cells }, rnd), k = cells / n;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const fx = x * k, fy = y * k, ix = fx | 0, iy = fy | 0, u = ease(fx - ix), v = ease(fy - iy), jx = (ix + 1) % cells, jy = (iy + 1) % cells;
      d[(y * n + x) * 4 + ch] = 255 * mix(mix(g[iy * cells + ix], g[iy * cells + jx], u), mix(g[jy * cells + ix], g[jy * cells + jx], u), v);
    }
  });
  return { data: d, w: n, h: n };
}
/** A picture made of gray columns side by side, one for each channel, as numbers. */
async function columns(name, n, imageOrientation) {
    const r = await fetch(new URL('tex/' + name, import.meta.url)); if (!r.ok) throw new Error(`${name}: ${r.status}`); const p = await createImageBitmap(await r.blob(), { imageOrientation, colorSpaceConversion: 'none' });
    const w = p.width / 4, h = p.height, c = new OffscreenCanvas(p.width, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(p, 0, 0); p.close(); const out = new Uint32Array(w * h);
    for (let top = 0; top < h; top += 512) { // a strip at a time, for pages that have to do this themselves
      const tall = Math.min(512, h - top), from = new Uint32Array(g.getImageData(0, top, w * 4, tall).data.buffer);
      for (let y = 0, i = 0, o = top * w; y < tall; y++, i += w * 3) for (let x = 0; x < w; x++, i++, o++) out[o] = from[i] & 255 | (from[i + w] & 255) << 8 | (from[i + w * 2] & 255) << 16 | (from[i + w * 3] & 255) << 24;
      await rest();
    }
    return { data: new Uint8Array(out.buffer), w, h: h / n, n };
}
/** What every place shares: ground materials, at half the size for phones, and noise. */
async function shared({ hd }) {
  return { stones: await columns(hd ? 'ground.webp' : 'ground-lite.webp', 7, 'none'), noise: noise() };
}
/** Drawn trees, for places without a rich part. */
const drawn = async () => columns('trees.webp', 1, 'flipY');

/** The home page's map: its pictures in tiles (the heights of each layer, the distances of each, the ground's shape), and its heights as numbers. */
async function map({ url, small }, signal) {
  const get = async (f, as) => { const r = await fetch(new URL(f, url), { signal }); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r[as](); }, meta = await get('atlas.json', 'json');
  const pictures = await Promise.all([...meta.layers.map(l => l.height), ...meta.layers.map(l => small && l.small || l.lines), meta.height.file].map(async f => tiles(await createImageBitmap(await get(f, 'blob'), { imageOrientation: 'flipY', ...PLAIN }))));
  const p = await createImageBitmap(await get(meta.height.file, 'blob'), PLAIN), heights = gray(p); p.close(); return { meta, pictures, heights };
}
/** Stone, concrete, bronze and brick, and pictures of scanned trees, for places with a rich part. */
const scans = async ({ hd }) => { const [stone, trees] = await Promise.all([columns('scans.webp', 7, 'none'), columns(hd ? 'trees-real-hd.webp' : 'trees-real.webp', 1, 'flipY')]); return { stone, trees }; };
/** The same trees and more kinds of them from the side, at an angle and from above, for places with `rich.forest`. */
const crowns = async ({ hd }) => columns(hd ? 'forest-hd.webp' : 'forest.webp', 1, 'flipY');
export const jobs = { place, shared, drawn, scans, crowns, map };
