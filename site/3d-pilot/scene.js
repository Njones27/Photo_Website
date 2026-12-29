// The 3D side of the Cave Run pilot: a block of real terrain, the lake, trees near the drone's spots, a sky, and one camera.
// Ground light is baked for the sun's true position during the shoot, so the scene itself is cheap to draw.
import * as T from './three.r187.min.js';
T.ColorManagement.enabled = false;

const U = .01;                 // 1 scene unit = 100 m
const { PI } = Math, rad = d => d * PI / 180;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };

/* ---------- shared shader code ---------- */
const COMMON = /* glsl */`
  precision highp float;
  uniform vec3 uSun; uniform float uSky; uniform sampler2D uNoise;
  vec3 skyAt(vec3 d) {
    float y = max(d.y, 0.);
    vec3 c = mix(vec3(.80, .84, .88), vec3(.50, .68, .90), smoothstep(0., .16, y));
    c = mix(c, vec3(.17, .43, .80), smoothstep(.10, .62, y));
    vec2 a = normalize(d.xz + 1e-5), s = normalize(uSun.xz);
    float toward = max(dot(a, s), 0.);
    return mix(c, vec3(1., .86, .68), pow(toward, 3.) * exp(-y * 5.) * .75);
  }
  vec3 room(vec3 d) { float g = exp(-abs(d.y + .52) * 3.2); return mix(vec3(.034, .042, .056), vec3(.135, .112, .092), g); }  // dark gallery light around the block
  vec3 backdrop(vec3 d) { return mix(room(d), skyAt(d), uSky); }
  vec3 haze(vec3 c, vec3 rel) { float m = length(rel) * 100.; vec3 d = normalize(rel); return mix(c, skyAt(vec3(d.x, .05, d.z)) * vec3(.80, .88, .98), uSky * (1. - exp(-m / 9500.)) * .80); }
  vec3 tone(vec3 c) { c = c / (1. + c * .28); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
`;
const VERT = /* glsl */`
  uniform float uEx; out vec3 vM; out vec3 vRel;
  void main() { vM = position; vec3 w = vec3(position.x, position.y * uEx, position.z) * ${U}; vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }
`;

const load = async (name, as = 'blob') => { const r = await fetch(new URL('place/' + name, import.meta.url)); if (!r.ok) throw new Error(`${name}: ${r.status}`); return r[as](); };
async function texture(name, aniso) {
  const bmp = await createImageBitmap(await load(name), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const t = new T.Texture(bmp); t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = aniso;
  t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}
/** Read a texture's pixels, south row first, to color things that stand on it. */
function pixels(t, n) {
  const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(t.image, 0, 0, n, n); return g.getImageData(0, 0, n, n).data;
}
function noiseTexture() { // tiling value noise, a different octave in each channel
  const n = 256, d = new Uint8Array(n * n * 4); let s = 9;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  [8, 16, 64, 128].forEach((cells, ch) => {
    const g = Float32Array.from({ length: cells * cells }, rnd), k = cells / n;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const fx = x * k, fy = y * k, ix = fx | 0, iy = fy | 0, u = smooth(0, 1, fx - ix), v = smooth(0, 1, fy - iy), jx = (ix + 1) % cells, jy = (iy + 1) % cells;
      d[(y * n + x) * 4 + ch] = 255 * mix(mix(g[iy * cells + ix], g[iy * cells + jx], u), mix(g[jy * cells + ix], g[jy * cells + jx], u), v);
    }
  });
  const t = new T.DataTexture(d, n, n, T.RGBAFormat, T.UnsignedByteType);
  t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

/** Heights are stored as small steps between neighbors, low bytes first, so they compress well. */
function unpack(bytes, w, h) {
  const n = w * h, out = new Float32Array(n); let row = 0;
  for (let y = 0, i = 0; y < h; y++) {
    let v = row;
    for (let x = 0; x < w; x++, i++) { const z = bytes[i] | bytes[n + i] << 8, d = (z >> 1) ^ -(z & 1); v = x ? v + d : row + d; if (!x) row = v; out[i] = v / 8 + 100; }
  }
  return out;
}
function gridMesh(xs, ys, h, lake, step, keep) {
  const pick = a => a.filter((_, i) => i % step === 0), X = pick([...xs.keys()]), Y = pick([...ys.keys()]), w = X.length;
  const pos = new Float32Array(w * Y.length * 3), idx = [];
  Y.forEach((yi, j) => X.forEach((xi, i) => pos.set([xs[xi], h[yi * xs.length + xi] - lake, -ys[yi]], (j * w + i) * 3)));
  for (let j = 0; j < Y.length - 1; j++) for (let i = 0; i < w - 1; i++) {
    if (keep && !keep((xs[X[i]] + xs[X[i + 1]]) / 2, (ys[Y[j]] + ys[Y[j + 1]]) / 2)) continue;
    const a = j * w + i; idx.push(a, a + 1, a + w, a + 1, a + w + 1, a + w);
  }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setIndex(new T.BufferAttribute(new Uint32Array(idx), 1));
  return g;
}
/** The cut faces of the block. */
function skirt(xs, ys, h, lake) {
  const w = xs.length, last = ys.length - 1, pos = [], nor = [], top = [], idx = [], DEPTH = -470;
  const side = (pts, nx, nz) => pts.forEach(([x, y, z], i) => {
    const t = Math.max(z - lake, 0), n = pos.length / 3; pos.push(x, t, -y, x, DEPTH, -y); nor.push(nx, 0, nz, nx, 0, nz);
    const wet = z <= lake - 2 ? 1 : 0; top.push(t, wet, t, wet);
    if (i) idx.push(n - 2, n - 1, n, n - 1, n + 1, n);
  });
  const xi = [...xs.keys()], yi = [...ys.keys()];
  side(xi.map(i => [xs[i], ys[0], h[i]]), 0, 1); side(xi.map(i => [xs[i], ys[last], h[last * w + i]]), 0, -1);
  side(yi.map(j => [xs[0], ys[j], h[j * w]]), -1, 0); side(yi.map(j => [xs[w - 1], ys[j], h[j * w + w - 1]]), 1, 0);
  const g = new T.BufferGeometry(); g.setIndex(idx);
  g.setAttribute('position', new T.BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('aN', new T.BufferAttribute(new Float32Array(nor), 3)); g.setAttribute('aTop', new T.BufferAttribute(new Float32Array(top), 2));
  return g;
}

export async function createScene(canvas, box) {
  const small = matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 700; // a phone
  const renderer = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.outputColorSpace = T.LinearSRGBColorSpace; renderer.autoClear = true; // shaders write display values themselves
  const aniso = Math.min(small ? 4 : 8, renderer.capabilities.getMaxAnisotropy());

  const [meta, bin, ground, near, far, water] = await Promise.all([load('place.json', 'json'), load('place.bin', 'arrayBuffer'),
    texture('ground.webp', aniso), texture('near.webp', aniso), texture('far.webp', aniso), texture('water.png', aniso)]);
  const { lake, grid: [gw, gh], far: fn, trees: tn } = meta;
  let o = 0; const f32 = n => { const a = new Float32Array(bin.slice(o, o + n * 4)); o += n * 4; return a; }, u8 = n => { const a = new Uint8Array(bin, o, n); o += n; return a; };
  const xs = f32(gw), ys = f32(gh), H = unpack(u8(gw * gh * 2), gw, gh), fx = f32(fn), FH = unpack(u8(fn * fn * 2), fn, fn), rec = new DataView(bin, o, tn * 8);

  const sun = new T.Vector3(meta.sun[0], meta.sun[2], -meta.sun[1]);
  const shared = { uSun: { value: sun }, uSky: { value: 0 }, uEx: { value: 1.7 }, uNoise: { value: noiseTexture() } };
  const mat = (o) => new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VERT, ...o, uniforms: { ...shared, ...o.uniforms }, fragmentShader: COMMON + 'out vec4 outC;\n' + o.fragmentShader });
  const scene = new T.Scene(), add = (g, m, order = 0) => { const x = new T.Mesh(g, m); x.frustumCulled = false; x.renderOrder = order; scene.add(x); return x; };

  /* sky or dark room */
  const sky = add(new T.SphereGeometry(300, 32, 20), mat({ side: T.BackSide, depthWrite: false, depthTest: false,
    vertexShader: `out vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); }`,
    fragmentShader: `in vec3 vD; void main() { vec3 d = normalize(vD); vec3 c = backdrop(d);
      float cl = texture(uNoise, vec2(atan(d.x, d.z) * .9, d.y * 9.)).r * texture(uNoise, vec2(atan(d.x, d.z) * 2.3, d.y * 31.)).g; // thin cloud streaks low in the sky
      c = mix(c, vec3(.93, .92, .93), uSky * smoothstep(.30, .62, cl) * smoothstep(.03, .10, d.y) * smoothstep(.30, .15, d.y) * .28); outC = vec4(c, 1.); }` }), -10);

  /* land beyond the block: only there once the camera is down in the scene */
  const farMesh = add(gridMesh(fx, fx, FH, lake + 3, 1, (x, y) => Math.max(Math.abs(x), Math.abs(y)) > 4950), mat({ uniforms: { uMap: { value: far } }, transparent: true,
    fragmentShader: `in vec3 vM; in vec3 vRel; uniform sampler2D uMap; void main() { vec3 c = texture(uMap, vec2(vM.x, -vM.z) / 30000. + .5).rgb; outC = vec4(haze(c, vRel), smoothstep(.35, .9, uSky)); }` }), -5);

  const treeU = { uGrow: { value: 0 } };

  /* the block */
  add(gridMesh(xs, ys, H, lake, small ? 2 : 1), mat({ uniforms: { uMap: { value: ground }, uNear: { value: near }, uBox: { value: new T.Vector3(...meta.near) }, uGrow: treeU.uGrow },
    fragmentShader: `in vec3 vM; in vec3 vRel; uniform sampler2D uMap, uNear; uniform vec3 uBox; uniform float uGrow;
      void main() { vec2 m = vec2(vM.x, -vM.z); vec3 c = texture(uMap, m / 10000. + .5).rgb;
        vec2 n = vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / uBox.z, e = min(n, 1. - n);
        c = mix(c, texture(uNear, clamp(n, 0., 1.)).rgb, smoothstep(0., .06, min(e.x, e.y)));
        float d = length(vRel) * 100.; // crown-sized shading; darker under the trees once they stand
        float crown = texture(uNoise, m / 820.).b * .55 + texture(uNoise, m / 1050. + .4).a * .45; c *= mix(1., .62 + crown * .76, smoothstep(9000., 2500., d)); c = mix(c, c * vec3(.66, .56, .50), uGrow * smoothstep(3600., 1200., d));
        outC = vec4(haze(c, vRel), 1.); }` }));

  add(skirt(xs, ys, H, lake), mat({ side: T.DoubleSide,
    vertexShader: `in vec3 aN; in vec2 aTop; uniform float uEx; out vec3 vM; out vec3 vN; out vec2 vTop; void main() { vM = position; vN = aN; vTop = aTop; gl_Position = projectionMatrix * viewMatrix * vec4(vec3(position.x, position.y * uEx, position.z) * ${U}, 1.); }`,
    fragmentShader: `in vec3 vM; in vec3 vN; in vec2 vTop;
      void main() { if (uSky > .5) discard; float d = vTop.x - vM.y, a = vM.x + vM.z;
        float bend = texture(uNoise, vec2(a / 5200., .3)).r * 46. + texture(uNoise, vec2(a / 1300., .7)).g * 12.;
        float layer = texture(uNoise, vec2(.13, (d + bend) / 420.)).b, fine = texture(uNoise, vec2(a / 900., (d + bend) / 90.)).b;
        vec3 c = mix(vec3(.25, .17, .12), vec3(.56, .43, .31), smoothstep(.25, .75, layer)) * (.72 + .5 * fine);
        c = mix(vec3(.12, .085, .055), c, smoothstep(6., 26., d));                       // soil under the trees
        c = mix(c, vec3(.07, .17, .27), vTop.y * smoothstep(34., 26., d));               // the lake, cut through
        float l = .42 + .75 * max(dot(vN, normalize(vec3(uSun.x, 0., uSun.z))), 0.);
        outC = vec4(c * l * vec3(1.05, .97, .88) * (1. - smoothstep(80., 620., d) * .75), 1.); }` }));

  /* the lake */
  const lakeGeo = new T.PlaneGeometry(10000, 10000); lakeGeo.rotateX(-PI / 2);
  add(lakeGeo, mat({ uniforms: { uMask: { value: water } }, transparent: true,
    fragmentShader: `in vec3 vM; in vec3 vRel; uniform sampler2D uMask;
      void main() { vec2 m = vec2(vM.x, -vM.z); float s = (texture(uMask, m / 10000. + .5).r * 255. - 128.) / 2.2; if (s < -2.) discard;
        float d = length(vRel) * 100.; vec3 v = normalize(vRel);
        vec2 r = (texture(uNoise, m / vec2(260., 150.)).rg - .5) * .5 + (texture(uNoise, m / vec2(58., 34.) + .37).gb - .5) + (texture(uNoise, m / vec2(17., 11.)).ba - .5) * .7;
        vec3 n = normalize(vec3(r.x * .05, 1., r.y * .05) * vec3(mix(1., .25, smoothstep(300., 5000., d)), 1., mix(1., .25, smoothstep(300., 5000., d))));
        vec3 R = reflect(v, n); R.y = abs(R.y); float f = .03 + .97 * pow(1. - max(dot(-v, n), 0.), 5.);
        vec3 sk = skyAt(R); sk = mix(sk, vec3(.15, .11, .07), smoothstep(.13, .03, R.y) * mix(.72, .12, smoothstep(700., 2400., d)));            // ridges mirrored along the far shore
        vec3 deep = mix(vec3(.035, .10, .19), vec3(.05, .15, .27), texture(uNoise, m / 2600.).r);
        vec3 c = mix(deep, sk, f * mix(.62, .9, uSky)); c += vec3(1., .78, .5) * pow(max(dot(R, uSun), 0.), 220.) * .5;
        c = mix(vec3(.13, .15, .15), c, smoothstep(-1., 5., s));                                          // shallows
        outC = vec4(haze(c, vRel), smoothstep(-1., 1., s)); }` }), 1);

  /* trees: soft round crowns, nearest to the drone's spots first, so phones can draw fewer */
  const E = p => new T.Vector3(p.x, p.z - lake, -p.y), spots = meta.spots.map(s => ({ ...s, pos: E(s) }));
  const table = a => { const t = new Uint16Array(1001); for (let i = 0, k = 0; i < 1001; i++) { while (k < a.length - 2 && a[k + 1] < i * 10 - 5000) k++; t[i] = k; } return t; }, tx = table(xs), ty = table(ys);
  const heightAt = (x, y) => { // metres above the lake
    const i = tx[clamp((x + 5000) / 10 | 0, 0, 1000)], j = ty[clamp((y + 5000) / 10 | 0, 0, 1000)], u = clamp((x - xs[i]) / (xs[i + 1] - xs[i])), w = clamp((y - ys[j]) / (ys[j + 1] - ys[j])), k = j * gw + i;
    return Math.max(mix(mix(H[k], H[k + 1], u), mix(H[k + gw], H[k + gw + 1], u), w) - lake, 0);
  };
  /** Trees on the farther slopes each spot looks at. They take their color, and the baked light in it, from the ground picture. */
  function farTrees(max) {
    const n = 1024, px = pixels(ground, n), out = [], STEP = small ? 18 : 12.5; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let gy = -4900; gy < 4900; gy += STEP) for (let gx = -4900; gx < 4900; gx += STEP) {
      const x = gx + rnd() * STEP, y = gy + rnd() * STEP, thin = rnd(); let want = false, taken = false;
      for (const s of spots) {
        const dx = x - s.x, dy = y - s.y, d = Math.hypot(dx, dy); if (d > 4200) continue;
        const turn = Math.abs(((Math.atan2(dx, dy) / PI * 180 - s.yaw + 540) % 360) - 180);
        if (d < 330 || (d < 890 && turn < 61)) { taken = true; break; }
        if (turn < 50 && thin < 2000 / d) want = true;
      }
      if (taken || !want) continue;
      const h = heightAt(x, y); if (h < 3) continue;
      const k = (((y + 5000) / 10000 * n | 0) * n + ((x + 5000) / 10000 * n | 0)) * 4, r = px[k] / 255, g = px[k + 1] / 255, b = px[k + 2] / 255, hi = Math.max(r, g, b);
      if ((hi - Math.min(r, g, b)) / (hi + .01) < .34) continue; // roads, fields, rock
      out.push([x, h, -y, (small ? 10.5 : 8) + rnd() * 5, r, g, b, -1, thin]);
    }
    return out.length > max ? out.sort((a, b) => a[8] - b[8]).slice(0, max) : out;
  }
  const nearIds = []; for (let i = 0; i < tn; i += small && i > 6000 ? 2 : 1) nearIds.push(i); // phones: every tree close by, every other one behind them
  const nearN = nearIds.length, mid = farTrees(small ? 34000 : 90000), all = nearN + mid.length; let shown = all;
  const quad = new T.InstancedBufferGeometry(); quad.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); quad.setIndex([0, 1, 2, 0, 2, 3]);
  const tp = new Float32Array(all * 4), tc = new Float32Array(all * 4);
  nearIds.forEach((id, i) => {
    const c = rec.getUint8(id * 8 + 7), p = meta.palette[c >> 5];
    tp.set([rec.getInt16(id * 8, true) / 8 - 1100, rec.getUint16(id * 8 + 4, true) / 32 + 100 - lake, -(rec.getInt16(id * 8 + 2, true) / 8 + 2300), rec.getUint8(id * 8 + 6) / 16 * (small && id > 6000 ? 1.2 : 1)], i * 4);
    tc.set([...p, (c & 31) / 31], i * 4);
  });
  mid.forEach((t, i) => { tp.set(t.slice(0, 4), (nearN + i) * 4); tc.set(t.slice(4, 8), (nearN + i) * 4); });
  quad.setAttribute('aP', new T.InstancedBufferAttribute(tp, 4)); quad.setAttribute('aC', new T.InstancedBufferAttribute(tc, 4)); quad.instanceCount = shown;
  const trees = add(quad, mat({ uniforms: treeU, alphaToCoverage: true,
    vertexShader: `in vec4 aP; in vec4 aC; uniform float uEx, uGrow; out vec2 vQ; out vec4 vC; out vec3 vRel; out float vS;
      void main() { vQ = position.xy; vC = aC; vS = fract(aP.x * .137 + aP.z * .071);
        vec3 c = vec3(aP.x, (aP.y + (aC.a < 0. ? 5. : 10.5 + vS * 4.)) * uEx, aP.z) * ${U}; float d = distance(c, cameraPosition) * 100.;
        float g = uGrow * smoothstep(6., 26., d) * smoothstep(4400., 3000., d); // never fills the lens
        vec3 rt = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), up = normalize(mix(vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]), vec3(0., 1., 0.), .45));
        vec3 w = c + (rt * vQ.x * .72 + up * vQ.y * (.80 + vS * .35)) * aP.w * g * ${U}; vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }`,
    fragmentShader: `in vec2 vQ; in vec4 vC; in vec3 vRel; in float vS;
      void main() { vec2 t = vQ * .11 + vS * vec2(7.3, 3.1); vec4 n = texture(uNoise, t), n2 = texture(uNoise, mat2(.8, .6, -.6, .8) * t * 2.7);
        float r = length(vQ) + (n.b - .5) * .46 + (n2.a - .5) * .34 + smoothstep(-.2, -1., vQ.y) * .12, a = clamp((.84 - r) / max(fwidth(r), .001) + .5, 0., 1.); if (a < .02) discard;
        vec3 F = -normalize(vRel), Rt = normalize(cross(vec3(0., 1., 0.), F)), Up = cross(F, Rt); float leaf = texture(uNoise, mat2(.6, .8, -.8, .6) * t * 6.1).a;
        vec3 c;
        if (vC.a < 0.) c = vC.rgb * (.42 + .72 * smoothstep(-.9, .7, vQ.y + (n2.a - .5) * .6 + dot(Rt, uSun) * vQ.x * .5)) * (.74 + vS * .52);
        else {
          vec2 b = vQ + (vec2(n.b, n2.b) - .5) * 1.1; vec3 N = normalize(Rt * b.x + Up * b.y + F * sqrt(max(.12, 1. - dot(b, b))));
          float sunl = max(dot(N, uSun) + .18, 0.) / 1.18 * mix(.30, 1., vC.a) * smoothstep(-.9, .35, vQ.y + n.b * .4);
          c = tone(vC.rgb * vec3(1.06, .96, .80) * (.34 + n2.a * .5 + leaf * .56) * (.70 + vS * .5) * (sunl * vec3(1., .72, .42) * 5. + (.5 + .5 * N.y) * smoothstep(-1., .5, vQ.y) * vec3(.56, .60, .76) * .60));
        }
        outC = vec4(haze(c, vRel), a); }` }));

  /* where the drone was: a stem of light at each spot, and the dotted trail that joins them */
  const mp = [], ms = [];
  spots.forEach((s, i) => { mp.push(s.pos.x, s.pos.y + 260, s.pos.z); ms.push(i ? 7 : 13); });
  for (let i = 0; i < spots.length - 1; i++) { const a = spots[i], b = spots[i + 1], n = Math.round(Math.hypot(b.x - a.x, b.y - a.y) / 62);
    for (let k = 1; k < n; k++) { const t = k / n, bow = Math.sin(t * PI) * 90, x = mix(a.x, b.x, t) + bow, y = mix(a.y, b.y, t); mp.push(x, heightAt(x, y) + 16, -y); ms.push(2.6); } }
  const pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(new Float32Array(mp), 3)); pg.setAttribute('aS', new T.BufferAttribute(new Float32Array(ms), 1));
  const markU = { uA: { value: 1 }, uPx: { value: 1 } };
  const dots = new T.Points(pg, mat({ uniforms: markU, transparent: true, depthWrite: false,
    vertexShader: `in float aS; uniform float uEx, uPx; void main() { gl_Position = projectionMatrix * viewMatrix * vec4(vec3(position.x, position.y * uEx, position.z) * ${U}, 1.); gl_PointSize = aS * 2. * uPx; }`,
    fragmentShader: `uniform float uA; void main() { float r = length(gl_PointCoord - .5) * 2.; outC = vec4(1., .93, .80, uA * (smoothstep(.46, .36, r) + smoothstep(1., .3, r) * .35)); }` }));
  const sg = new T.BufferGeometry(), sv = []; spots.forEach(s => sv.push(s.pos.x, heightAt(s.x, s.y), s.pos.z, s.pos.x, s.pos.y + 260, s.pos.z)); sg.setAttribute('position', new T.BufferAttribute(new Float32Array(sv), 3));
  const stems = new T.LineSegments(sg, mat({ uniforms: markU, transparent: true, depthWrite: false, fragmentShader: `uniform float uA; void main() { outC = vec4(1., .93, .80, uA * .6); }` }));
  for (const m of [stems, dots]) { m.frustumCulled = false; m.renderOrder = 5; scene.add(m); }

  /* ---------- final pass: speed blur, and the soft dark state behind a photo ---------- */
  const rt = new T.WebGLRenderTarget(4, 4, { samples: 4, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, colorSpace: T.NoColorSpace });
  const postU = { uT: { value: rt.texture }, uC: { value: new T.Vector2(.5, .5) }, uBlur: { value: 0 }, uSoft: { value: 0 }, uDim: { value: 1 }, uRes: { value: new T.Vector2() } };
  const post = new T.Scene(); const pm = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: postU,
    vertexShader: `out vec2 vU; void main() { vU = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
    fragmentShader: `precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT; uniform vec2 uC, uRes; uniform float uBlur, uSoft, uDim;
      void main() { float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec3 c = vec3(0.); vec2 to = (vU - uC) * uBlur;
        if (uBlur < .002 && uSoft < .02) c = texture(uT, vU).rgb;
        else { float r = exp2(uSoft) * 1.6; for (int i = 0; i < 16; i++) { float k = (float(i) + j) / 16., a = k * 40.2; vec2 disc = vec2(cos(a), sin(a)) * sqrt(k) * r * step(.02, uSoft) / uRes; c += textureLod(uT, vU - to * k + disc, uSoft).rgb; } c /= 16.; }
        float l = dot(c, vec3(.3, .6, .1)); c = mix(c, vec3(l), (1. - uDim) * .25) * uDim;
        vec2 q = vU - .5; c *= 1. - dot(q, q) * .55; outC = vec4(c + (j - .5) / 255., 1.); }` })); pm.frustumCulled = false; post.add(pm);
  const flat = new T.PerspectiveCamera(), cam = new T.PerspectiveCamera(); cam.matrixAutoUpdate = true;

  /* ---------- the camera path ---------- */
  const v = () => new T.Vector3(), UP = new T.Vector3(0, 1, 0), m4 = new T.Matrix4();
  const dirOf = (az, el) => new T.Vector3(Math.sin(rad(az)) * Math.cos(rad(el)), Math.sin(rad(el)), -Math.cos(rad(az)) * Math.cos(rad(el)));
  const look = (from, to) => new T.Quaternion().setFromRotationMatrix(m4.lookAt(from, to, UP));
  for (const s of spots) { s.quat = look(v(), dirOf(s.yaw, s.pitch)); }
  const CENTER = new T.Vector3(-150, 0, 150);
  let size = box, dpr = 1, dprCap = small ? 1.5 : 1.75;
  const pose = { pos: v(), quat: new T.Quaternion(), k: 1, cx: 0, cy: 0, sky: 0, ex: 1, trees: 0, mark: 1 };

  /** From the overview (t = 0) to a spot (t = 1). Distance shrinks by a steady ratio, so the drop feels even all the way in. */
  function descend(t, spot, az0) {
    const e = t * t * (3 - 2 * t) * .35 + smooth(0, 1, t) * .65, { vw, vh, ch, photo } = size;
    const tall = vw < vh, reach = tall ? 268 : 208, ov = dirOf(az0, tall ? 42 : 33).multiplyScalar(reach).add(CENTER.clone().multiplyScalar(U));
    const ex = mix(1.7, 1, smooth(.12, .5, e)), end = spot.pos.clone().multiplyScalar(U); end.y *= ex;
    const off = ov.clone().sub(end), d0 = off.length(), el0 = Math.asin(off.y / d0) / PI * 180, azA = Math.atan2(off.x, -off.z) / PI * 180;
    const azB = spot.yaw + 180, turn = ((azB - azA + 540) % 360) - 180, d1 = .5;
    const d = d1 * (Math.pow(d0 / d1 + 1, 1 - e) - 1), side = smooth(0, .8, e);
    pose.pos.copy(dirOf(azA + turn * side, mix(el0, 9, e * e))).multiplyScalar(d).add(end);
    const aim = CENTER.clone().multiplyScalar(U).lerp(end, smooth(0, .3, e)), far = look(pose.pos, d > .01 ? aim : end);
    pose.quat.copy(far).slerp(spot.quat, smooth(.55, .97, e));
    // zoom and center: the overview is framed for the title; arrival matches the photo's own lens and place on screen exactly
    const kO = Math.tan(rad(17)) / Math.min(vh * .5, vw * (tall ? .56 : .32)), kP = Math.tan(rad(spot.hfov / 2)) / (spot === spots[0] ? photo.w / 2 : Math.max(vw, vh * .9) / 2), z = smooth(.15, .85, e);
    pose.k = Math.exp(mix(Math.log(kO), Math.log(kP), z));
    pose.cx = mix(tall ? vw * .5 : vw * .635, spot === spots[0] ? photo.x : vw / 2, z); pose.cy = mix(tall ? vh * .40 : vh * .45, spot === spots[0] ? photo.y : vh / 2, z);
    pose.sky = smooth(.20, .50, e); pose.ex = ex; pose.trees = smooth(.42, .70, e); pose.mark = 1 - smooth(.34, .56, e);
  }
  function glide(leg) {
    const i = Math.min(Math.floor(leg), spots.length - 2), t = leg - i, a = spots[i], b = spots[i + 1], { vw, vh, photo } = size;
    pose.pos.lerpVectors(a.pos, b.pos, t).multiplyScalar(U); pose.pos.y += Math.sin(t * PI) * a.pos.distanceTo(b.pos) * .16 * U;
    pose.quat.slerpQuaternions(a.quat, b.quat, smooth(.05, .95, t));
    const kAt = s => Math.tan(rad(s.hfov / 2)) / (s === spots[0] ? photo.w / 2 : Math.max(vw, vh * .9) / 2), first = i ? 1 : t;
    pose.k = mix(kAt(a), kAt(b), t); pose.cx = mix(photo.x, vw / 2, first); pose.cy = mix(photo.y, vh / 2, first);
    pose.sky = 1; pose.ex = 1; pose.trees = 1; pose.mark = 0;
  }

  const lastPos = v(), lastQ = new T.Quaternion(), tmp = v(); let blur = 0, fresh = true;
  function draw(s, turn, dt) {
    if (s.lift > 0) descend(1 - s.lift, spots.at(-1), 176 + turn * 1.3);
    else if (s.leg > 0) glide(s.leg);
    else descend(s.dive, spots[0], 292 + turn * 1.3);

    cam.position.copy(pose.pos); cam.quaternion.copy(pose.quat); cam.updateMatrixWorld();
    const { vw, ch } = size, n = .04, k = pose.k * n; // an off-center lens, so the picture lines up with where the photo sits on screen
    cam.projectionMatrix.makePerspective(-pose.cx * k, (vw - pose.cx) * k, pose.cy * k, -(ch - pose.cy) * k, n, 700, cam.coordinateSystem);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();

    // blur grows with how fast the ground is passing, never with a slow scroll, and is gone at rest
    const moved = fresh ? 0 : lastPos.distanceTo(pose.pos) / Math.max(.6, pose.pos.y + .5) / dt, turned = fresh ? 0 : lastQ.angleTo(pose.quat) / dt;
    const want = s.hold > .5 ? 0 : clamp((moved - .25) * .07 + (turned - .5) * .035, 0, .085); blur += (want - blur) * (1 - Math.exp(-dt * 10)); if (blur < .0015) blur = 0;
    tmp.copy(pose.pos).sub(lastPos); if (!fresh && tmp.lengthSq() > 1e-10) { tmp.normalize().multiplyScalar(50).add(pose.pos).project(cam); if (Math.abs(tmp.z) < 1) postU.uC.value.set(clamp(tmp.x * .5 + .5, -.2, 1.2), clamp(tmp.y * .5 + .5, -.2, 1.2)); else postU.uC.value.set(.5, .5); }
    lastPos.copy(pose.pos); lastQ.copy(pose.quat); fresh = false;

    shared.uSky.value = pose.sky; shared.uEx.value = pose.ex; treeU.uGrow.value = pose.trees; trees.visible = pose.trees > .01; farMesh.visible = pose.sky > .34;
    markU.uA.value = pose.mark; dots.visible = stems.visible = pose.mark > .01; markU.uPx.value = dpr * (size.vw < 700 ? .6 : 1);
    postU.uBlur.value = blur; postU.uSoft.value = s.hold * 3.6; postU.uDim.value = mix(1, .26, s.hold);
    renderer.setRenderTarget(rt); renderer.render(scene, cam); renderer.setRenderTarget(null); renderer.render(post, flat);
    return blur > 0;
  }
  function resize(b) {
    size = b; dpr = Math.min(devicePixelRatio || 1, dprCap); renderer.setPixelRatio(dpr); renderer.setSize(b.vw, b.ch, false);
    const w = renderer.domElement.width, h = renderer.domElement.height; rt.setSize(w, h); postU.uRes.value.set(w, h);
  }
  /** Called when frames run slow. Returns false when there is nothing left to give up. */
  function lighten() {
    if (dprCap <= .8) return false;
    dprCap = Math.max(.8, dprCap * .75); shown = Math.min(shown, nearN); quad.instanceCount = shown; resize(size); return true;
  }
  const dispose = () => { rt.dispose(); renderer.dispose(); };
  resize(box);
  draw({ dive: .75, leg: 0, lift: 0, hold: 0 }, 0, .016); fresh = true; blur = 0; // builds every shader and uploads the trees now, not mid-dive
  return { draw, resize, lighten, dispose, pose, renderer, trees: { near: nearN, far: mid.length } };
}
