// Reads the parts of a place that format 2 stores differently, from the older format 1, and guesses what that format did not know: wall kinds, roofs, tree forms, ground materials.
// Delete this file, and the two lines in place.js that use it, once every place is baked in format 2.
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/** Records of 8 bytes: crown size and one color byte. In a town z is the ground and the crown sits 1.25 sizes above it. */
export function trees1(view, meta, into) {
  const { origin, z0 = 100, palette } = meta.trees, town = !!meta.buildings, dark = palette.map(([r, g]) => g > r * 1.3 && g < .06);
  for (let i = 0; i < into.n; i++) {
    const o = i * 8, size = view.getUint8(o + 6) / 16, c = view.getUint8(o + 7), mix = (i * 2654435761 >>> 0) / 4294967296, evergreen = !town && dark[c >> 5];
    into.x[i] = view.getInt16(o, true) / 8 + origin[0]; into.y[i] = view.getInt16(o + 2, true) / 8 + origin[1]; into.z[i] = view.getUint16(o + 4, true) / 32 + z0 - meta.base_m;
    into.h[i] = town ? size * 2.25 : 11 + size * 1.25; into.w[i] = evergreen ? size * 1.15 : size * 1.75; into.form[i] = evergreen ? 3 : town ? mix < .8 ? 0 : 1 : mix < .62 ? 0 : 1; into.vary[i] = i * 7 & 31; into.color[i] = c >> 5; into.light[i] = (c & 31) / 31;
  }
}

/** Records of 8 bytes and corners: one color, a flat or tapered top. */
export function buildings1(buf, meta) {
  const v = new DataView(buf), out = [], pal = meta.palette, luma = pal.map(c => c[0] * .3 + c[1] * .6 + c[2] * .1), dull = pal.map((_, i) => i).filter(i => luma[i] < .24 && luma[i] > .08); let o = 0;
  for (let i = 0; i < meta.count; i++) {
    const n = v.getUint8(o), pts = new Float32Array(n * 2), color = v.getUint8(o + 1), taper = v.getUint8(o + 2) / 255, plain = v.getUint8(o + 3) & 1, height = v.getUint16(o + 6, true) / 10, mix = (i * 2654435761 >>> 0) / 4294967296; let area = 0;
    for (let k = 0; k < n * 2; k++) pts[k] = v.getInt16(o + 8 + k * 2, true) / 4;
    for (let k = 0; k < n; k++) { const m = (k + 1) % n; area += (pts[k * 2] * pts[m * 2 + 1] - pts[m * 2] * pts[k * 2 + 1]) / 2; }
    const ex = pts[2] - pts[0], ey = pts[3] - pts[1], fx = pts[4] - pts[2], fy = pts[5] - pts[3], long = Math.hypot(ex, ey) > Math.hypot(fx, fy) ? [ex, ey] : [fx, fy], [r, g] = pal[color] ?? [.3, .3], home = n === 4 && height < 13 && area < 420 && area > 40 && taper > .99 && !plain;
    const wall = plain ? 2 : height > 45 ? mix < .45 ? 4 : mix < .8 ? 3 : 2 : home ? mix < .5 ? 1 : 6 : r > g * 1.12 || mix < .35 ? 1 : mix < .6 ? 2 : 3;
    const b = { pts, color, roofColor: dull[Math.floor(mix * 97) % (dull.length || 1)] ?? color, wall, roof: home ? mix * 7 % 1 < .6 ? 2 : 3 : taper > .99 && !plain && area > 90 ? 1 : 0, ridge: Math.atan2(long[0], long[1]), plain, flood: plain && height > 9 ? 1 : 0, storey: 3.6, bottom: v.getInt16(o + 4, true) / 10, height, roofH: 0, taper };
    if (b.roof > 1) b.roofH = Math.min(4.2, Math.sqrt(area) * .22, height * .45);
    o += 8 + n * 4; out.push(b);
  }
  if (o !== buf.byteLength) throw new Error(`buildings.bin: read ${o} of ${buf.byteLength} bytes`);
  return out;
}

/** Ground materials by the picture's color alone. Row 0 is the north edge, as in kind.png. */
export function kind1(picture, water) {
  const N = 512, c = new OffscreenCanvas(N, N), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(picture, 0, 0, N, N); const p = g.getImageData(0, 0, N, N).data, out = new Uint8Array(N * N);
  for (let i = 0; i < N * N; i++) {
    const r = p[i * 4], gr = p[i * 4 + 1], b = p[i * 4 + 2], hi = Math.max(r, gr, b), sat = (hi - Math.min(r, gr, b)) / (hi + 1);
    out[i] = gr >= r * .98 && gr > b * 1.08 ? hi < 74 ? 2 : 1 : sat < .13 ? 6 : r > gr && r > 118 && sat < .42 ? 3 : 4; // the picture is stored north side down
  }
  return { data: out, n: N };
}
