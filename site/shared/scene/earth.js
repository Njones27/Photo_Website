// Where a place on Earth sits on the home page's map. Used by the 3D (atlas.js) and by the still map, so both put a light on exactly the same spot.
// The map is centered on the Cave Run block: scripts/bake/atlas.py draws it with the same two formulas, on a round Earth.
export const R = 6371, KM = 10; // km; scene units in a km
const rad = d => d * Math.PI / 180, clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/** Degrees to km east and north of the map's center (Lambert azimuthal equal-area). */
export function toKm(lat, lng, [lat0, lng0]) {
  const p = rad(lat), l = rad(lng - lng0), p0 = rad(lat0), k = Math.sqrt(2 / (1 + Math.sin(p0) * Math.sin(p) + Math.cos(p0) * Math.cos(p) * Math.cos(l)));
  return [R * k * Math.cos(p) * Math.sin(l), R * k * (Math.cos(p0) * Math.sin(p) - Math.sin(p0) * Math.cos(p) * Math.cos(l))];
}
/** Km on the map to the scene: the map is wrapped onto the round Earth, h km above the sea. The map's shader does the same. */
export function onEarth(x, y, h = 0) {
  const rho = Math.hypot(x, y), c = 2 * Math.asin(rho / 2 / R), s = rho ? Math.sin(c) / rho : 1 / R, r = R + h;
  return [x * s * r * KM, (Math.cos(c) * r - R) * KM, -y * s * r * KM];
}
/** Reads the map's own ground heights (height.png), so that a light in the mountains stands on them. Returns (x, y) => km. */
export function heights(picture, box) {
  const { width: w, height: h } = picture, c = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(picture, 0, 0);
  return heightsIn({ data: g.getImageData(0, 0, w, h).data, w, h }, box, 4);
}
/** The same from numbers, one every `each`. */
export function heightsIn({ data: d, w, h }, [x0, y0, x1, y1], each = 1) {
  const px = (i, j) => d[(clamp(j, 0, h - 1) * w + clamp(i, 0, w - 1)) * each];
  return (x, y) => { const u = (x - x0) / (x1 - x0) * w - .5, v = (y1 - y) / (y1 - y0) * h - .5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
    return (((px(i, j) * (1 - a) + px(i + 1, j) * a) * (1 - b) + (px(i, j + 1) * (1 - a) + px(i + 1, j + 1) * a) * b) / 4) ** 2 / 1000; };
}

const GAP = 20, HALF = 10, UP = 26; // from the light to its name beside it, half a name's height, from the light to the middle of a name above or below it
const COST = { r: 0, l: 40, t: 90, b: 90 };
/** The room a name takes on a side of its light: left, top, right, bottom. */
export const nameBox = ({ x, y, w }, side) => side === 'r' ? [x + GAP, y - HALF, x + GAP + w, y + HALF] : side === 'l' ? [x - GAP - w, y - HALF, x - GAP, y + HALF] : side === 't' ? [x - w / 2, y - UP - HALF, x + w / 2, y - UP + HALF] : [x - w / 2, y + UP - HALF, x + w / 2, y + UP + HALF];
/** Which side of its light each name goes on (r, l, t, b), so that no name covers another or a light. items: [{ x, y, w }] in pixels, room: [left, top, right, bottom].
    Of all the ways to place them it finds the best one, leaving a way as soon as it costs more than the best so far. */
export function placeNames(items, room) {
  const ALL = ['r', 'l', 't', 'b'], over = (a, b, m) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]) + m) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]) + m);
  const gap = (a, q) => Math.hypot(Math.max(a[0] - q.x, 0, q.x - a[2]), Math.max(a[1] - q.y, 0, q.y - a[3])); // a name must not sit closer to another light than to its own
  const boxes = items.map(p => ALL.map(side => nameBox(p, side))), own = items.map((p, i) => boxes[i].map((a, k) => COST[ALL[k]] + 30 * (Math.max(0, room[0] - a[0]) + Math.max(0, a[2] - room[2]) + Math.max(0, room[1] - a[1]) + Math.max(0, a[3] - room[3]))
    + items.reduce((c, q, j) => j === i ? c : c + 6 * over(a, [q.x - 9, q.y - 9, q.x + 9, q.y + 9], 2) + (gap(a, q) < gap(a, p) + 6 ? 400 : 0), 0)));
  const rest = own.map((_, i) => own.slice(i).reduce((c, o) => c + Math.min(...o), 0)).concat(0), now = []; let best = items.map(() => 0), low = Infinity;
  (function next(i, c) {
    if (c + rest[i] >= low) return; if (i === items.length) { low = c; best = [...now]; return; }
    const tries = ALL.map((_, k) => [now.slice(0, i).reduce((sum, was, j) => sum + 8 * over(boxes[i][k], boxes[j][was], 6), own[i][k]), k]).sort((a, b) => a[0] - b[0]);
    for (const [more, k] of tries) { now[i] = k; next(i + 1, c + more); }
  })(0, 0);
  return best.map(k => ALL[k]);
}

/** The names of the military grid zones over the country (16S and so on), each in the north-west corner of its zone: [{ name, x, y }], km on the map. */
export const zones = center => [...'RSTU'].flatMap((band, i) => Array.from({ length: 11 }, (_, n) => { const [x, y] = toKm(31.25 + i * 8, -125.4 + n * 6, center); return { name: `${n + 10}${band}`, x, y }; }));
/** Which of them have room: marks and lights are [{ x, y, w }] in pixels, sides come from placeNames, taken is more boxes to stay out of. Returns a list of true and false. */
export function zonesWithRoom(marks, lights, sides, [l, t, r, b], taken = []) {
  const full = [...taken, ...lights.flatMap((p, i) => [nameBox(p, sides[i]), [p.x - 14, p.y - 14, p.x + 14, p.y + 14]])], kept = [];
  return marks.map(({ x, y, w }) => { const a = [x - 4, y - 9, x + w + 4, y + 9], ok = a[0] > l && a[1] > t && a[2] < r && a[3] < b && !full.some(c => a[0] < c[2] && a[2] > c[0] && a[1] < c[3] && a[3] > c[1]) && !kept.some(k => Math.hypot(k[0] - x, k[1] - y) < 46); if (ok) kept.push([x, y]); return ok; });
}
