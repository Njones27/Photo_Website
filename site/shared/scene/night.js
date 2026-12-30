// Light after dark, for places whose rich part names lamps, floodlights, strings of bulbs or brick streets. Runs in the worker; scene.js and shaders.js do the rest.
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
/** Colors of bulbs by letter: violet, amber, white, red, green, blue, magenta, orange, and the warm white of a filament. */
const BULBS = { v: [.52, .16, 1], a: [1, .44, .085], w: [.86, .92, 1], r: [1, .07, .05], g: [.10, 1, .28], b: [.10, .26, 1], m: [1, .12, .72], o: [1, .24, .05], y: [1, .78, .46] };
/** How bright the light picture can get. The same number is in shaders.js. */
const FULL = 12;

/** The light of every lamp on the ground and on the walls, drawn once into a small map of the place, and where streets are brick. However many lamps there are, a shader looks here once.
    Two layers. First: light on level ground (the root of red, green and blue), and brick. Second: the way to where most of the light comes from, how high it hangs, and how much of it falls on a wall. */
export function lightMap({ meta, heightAt, inside }, finest) {
  const { lamps = [], brick = [] } = meta.rich ?? {}; if (!lamps.length && !brick.length) return null;
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const take = (x, y, r) => { x0 = Math.min(x0, x - r); y0 = Math.min(y0, y - r); x1 = Math.max(x1, x + r); y1 = Math.max(y1, y + r); };
  for (const [x, y, , , , , reach] of lamps) take(x, y, reach + 2); for (const ring of brick) for (const [x, y] of ring) take(x, y, 4);
  const cell = Math.max(.5, (x1 - x0) / finest, (y1 - y0) / finest), w = Math.ceil((x1 - x0) / cell), h = Math.ceil((y1 - y0) / cell), n = w * h, sum = new Float32Array(n * 7), data = new Uint8Array(n * 8), near = [];
  for (const [x, y, up, r, g, b, reach] of lamps) {
    if (inside(x, y)) near.push(x, heightAt(x, y) + up, -y, r, g, b);
    const i0 = Math.max(0, (x - reach - x0) / cell | 0), i1 = Math.min(w - 1, (x + reach - x0) / cell | 0), j0 = Math.max(0, (y - reach - y0) / cell | 0), j1 = Math.min(h - 1, (y + reach - y0) / cell | 0), soft = (reach * .28) ** 2;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const dx = x - x0 - (i + .5) * cell, dy = y - y0 - (j + .5) * cell, r2 = dx * dx + dy * dy, d = Math.sqrt(r2 + up * up), end = clamp(1 - r2 / (reach * reach)); if (!end) continue;
      const e = end * end / (1 + (r2 + up * up) / soft), level = e * up / d, flat = Math.sqrt(r2), wall = e * (flat + .6) / (d + .6), l = (r + g + b) / 3, k = (j * w + i) * 7;
      sum[k] += r * level; sum[k + 1] += g * level; sum[k + 2] += b * level; sum[k + 3] += wall * l; sum[k + 4] += dx / (flat + .5) * wall * l; sum[k + 5] += dy / (flat + .5) * wall * l; sum[k + 6] += up * wall * l;
    }
  }
  const root = v => 255 * Math.sqrt(clamp(v / FULL));
  for (let k = 0; k < n; k++) { const s = k * 7, a = k * 4, b = (n + k) * 4, wall = sum[s + 3] || 1e-6;
    data[a] = root(sum[s]); data[a + 1] = root(sum[s + 1]); data[a + 2] = root(sum[s + 2]);
    data[b] = 127.5 + 127 * sum[s + 4] / wall; data[b + 1] = 127.5 + 127 * sum[s + 5] / wall; data[b + 2] = clamp(sum[s + 6] / wall / 25) * 255; data[b + 3] = root(sum[s + 3]); }
  for (const ring of brick) { // row by row, between the edges it crosses
    for (let j = 0; j < h; j++) { const y = y0 + (j + .5) * cell, at = []; for (let k = 0, m = ring.length - 1; k < ring.length; m = k++) { const [ax, ay] = ring[k], [bx, by] = ring[m]; if (ay > y !== by > y) at.push(ax + (y - ay) / (by - ay) * (bx - ax)); }
      at.sort((p, q) => p - q); for (let k = 0; k + 1 < at.length; k += 2) for (let i = Math.max(0, Math.ceil((at[k] - x0) / cell - .5)); i < Math.min(w, (at[k + 1] - x0) / cell - .5); i++) data[(j * w + i) * 4 + 3] = 255; }
  }
  return { data, w, h, box: [x0, y0, w * cell, h * cell], lamps: Float32Array.from(near) };
}

/** Strings of bulbs, hanging between two points: [x1, y1, z1, x2, y2, z2, sag, spacing, colors, size]. Heights above sea level. Returns a point for each bulb. */
export function bulbMesh({ meta }) {
  const strings = meta.rich?.strings; if (!strings?.length) return null; const at = [], color = []; let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (const [x1, y1, z1, x2, y2, z2, sag = 0, gap = .3, colors = 'y', size = 1] of strings) {
    const n = Math.max(1, Math.round(Math.hypot(x2 - x1, y2 - y1, z2 - z1) / gap));
    for (let k = 0; k < n; k++) { const t = (k + .5) / n, letter = colors[colors.length > 3 ? rnd() * colors.length | 0 : k % colors.length], [r, g, b] = BULBS[letter] ?? BULBS.y; at.push(x1 + (x2 - x1) * t, z1 + (z2 - z1) * t - sag * 4 * t * (1 - t) - meta.base_m, -(y1 + (y2 - y1) * t)); color.push(r, g, b, size * (.8 + .4 * rnd())); }
  }
  const a = (array, size) => ({ array: Float32Array.from(array), size, normalized: false, each: false }); return { index: undefined, instances: undefined, attributes: { position: a(at, 3), aB: a(color, 4) } };
}
