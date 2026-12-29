// One canvas that can show any place: a block of real terrain with water, trees, buildings and a sky, and one camera.
//
//   const stage = createStage(canvas, box);
//   const place = await stage.load('/loc/cr24/');   // downloads and prepares, shows nothing yet
//   stage.show(place);                              // swaps it in and frees the one before
//   stage.draw({ dive, leg, lift, hold, fade }, turn, dt);
//
// box: { vw, vh, ch, photo: { x, y, w, h } }, in page pixels: the screen, the canvas height, and where the cover photo sits.
import * as T from './three.r187.min.js';
import { PHONE, COMPUTER, LOOK, SLOW, isPhone } from './settings.js';
import { SKIES } from './skies.js';
import { fetchAhead, readPlace } from './place.js';
import { gridMesh, coarser, skirt, solidMesh, treeMesh, poolMesh, trailMesh, markers } from './geometry.js';
import { cameraPath } from './camera.js';
import * as S from './shaders.js';
T.ColorManagement.enabled = false;
const { U } = S, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const rest = () => new Promise(r => setTimeout(r)); // lets the page breathe between heavy steps

function noiseTexture() { // tiling value noise, a different octave in each channel
  const n = 256, d = new Uint8Array(n * n * 4); let s = 9;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, ease = t => t * t * (3 - 2 * t);
  [8, 16, 64, 128].forEach((cells, ch) => {
    const g = Float32Array.from({ length: cells * cells }, rnd), k = cells / n;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const fx = x * k, fy = y * k, ix = fx | 0, iy = fy | 0, u = ease(fx - ix), v = ease(fy - iy), jx = (ix + 1) % cells, jy = (iy + 1) % cells;
      d[(y * n + x) * 4 + ch] = 255 * mix(mix(g[iy * cells + ix], g[iy * cells + jx], u), mix(g[jy * cells + ix], g[jy * cells + jx], u), v);
    }
  });
  const t = new T.DataTexture(d, n, n, T.RGBAFormat, T.UnsignedByteType);
  t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

/** The two pictures every place shares: ground materials and trees. Fetched once, however many places are shown. Each is gray columns side by side, one for each channel. */
let packed = null;
const columns = (name, tall, flip) => fetch(new URL('tex/' + name, import.meta.url)).then(r => { if (!r.ok) throw new Error(`${name}: ${r.status}`); return r.blob(); }).then(b => createImageBitmap(b, { imageOrientation: flip ? 'flipY' : 'none', colorSpaceConversion: 'none' })).then(p => {
  const w = p.width / 4, h = p.height, c = new OffscreenCanvas(p.width, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(p, 0, 0); p.close(); const from = new Uint32Array(g.getImageData(0, 0, w * 4, h).data.buffer), out = new Uint32Array(w * h);
  for (let y = 0, i = 0, o = 0; y < h; y++, o += w * 3) for (let x = 0; x < w; x++, i++, o++) out[i] = from[o] & 255 | (from[o + w] & 255) << 8 | (from[o + w * 2] & 255) << 16 | (from[o + w * 3] & 255) << 24;
  return { data: new Uint8Array(out.buffer), w, h: h / tall, n: tall };
});
const shareds = () => packed ??= Promise.all([columns('ground.webp', 7, false), columns('trees.webp', 1, true)]).catch(e => { packed = null; throw e; });

/** Can this device draw, smoothed, into numbers above 1? Then lamps and glints can glow. */
function halfFloats(gl) {
  if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) return false;
  if (!(gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES)?.[0] >= 4)) return false;
  const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, 4, 4, 0, gl.RGBA, gl.HALF_FLOAT, null); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D, null); gl.deleteFramebuffer(f); gl.deleteTexture(t); while (gl.getError()); return ok;
}

export function createStage(canvas, box) {
  const phone = isPhone(), quality = phone ? PHONE : COMPUTER;
  const renderer = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.outputColorSpace = T.LinearSRGBColorSpace; // shaders write display values themselves
  renderer.info.autoReset = false; const bright = halfFloats(renderer.getContext());
  const aniso = Math.min(quality.anisotropy, renderer.capabilities.getMaxAnisotropy());

  /* ---------- surfaces, built once and kept from place to place ---------- */
  const val = value => ({ value }), vec = () => val(new T.Vector3()), num = (v = 0) => val(v);
  const blank = new T.DataTexture(new Uint8Array(4), 1, 1, T.RGBAFormat, T.UnsignedByteType); blank.needsUpdate = true;
  const noise = noiseTexture();
  const flatStack = new T.DataArrayTexture(new Uint8Array(4), 1, 1, 1); flatStack.needsUpdate = true;
  const target = (w, h, type, samples = 0) => new T.WebGLRenderTarget(w, h, { type, samples, depthBuffer: samples > 0, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, colorSpace: T.NoColorSpace }), hdr = bright ? T.HalfFloatType : T.UnsignedByteType;
  const cloudMap = target(quality.clouds, Math.round(quality.clouds / 3), T.UnsignedByteType), envMap = target(256, 128, T.UnsignedByteType); cloudMap.texture.wrapS = envMap.texture.wrapS = T.RepeatWrapping;
  const shadeMap = () => { const d = new T.DepthTexture(quality.shadow, quality.shadow, T.UnsignedIntType); d.compareFunction = T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter; return new T.WebGLRenderTarget(quality.shadow, quality.shadow, { depthTexture: d }); }, shadeNear = shadeMap(), shadeAll = shadeMap(), sunCam = new T.OrthographicCamera();
  const shared = { uSun: vec(), uLight: vec(), uSky: num(), uEx: num(1), uNoise: val(noise), uLow: vec(), uMid: vec(), uHigh: vec(), uGlow: vec(), uGlowAmount: num(), uTint: vec(), uHazeM: num(1), uSunC: vec(), uAmbC: vec(), uSize: num(1), uStars: num(), uCloudLit: vec(), uCloudDark: vec(),
    uCloudMap: val(cloudMap.texture), uEnv: val(envMap.texture), uShadeNear: val(shadeNear.depthTexture), uShadeAll: val(shadeAll.depthTexture), uToNear: val(new T.Matrix4()), uToAll: val(new T.Matrix4()), uShadeOn: val(new T.Vector2(0, 0)) };
  const mirror = target(4, 4, hdr); mirror.depthBuffer = true;
  const own = {
    uGrow: num(), uOpen: num(), uLow01: num(), uCrown: num(), uEdge: num(), uBox: vec(), uNear: val(blank), uKind: val(blank), uDetail: val(flatStack), uTrees: val(blank), uReach: val(new T.Vector2(...LOOK.detail)), uFine: num(1), uGrade: vec(), uScale: num(1), uFarSize: num(1), uLeaf: vec(), uWindows: num(),
    uMask: val(blank), uDeep: vec(), uDeep2: vec(), uBank: vec(), uShallow: vec(), uGlint: vec(), uA: num(1), uPx: num(1), uMirror: val(mirror.texture), uMirrorOn: val(new T.Vector2()), uRes: val(new T.Vector2()), uZoom: val(new T.Vector2()), uTrailA: num(), uJet: num(),
  };
  const groundMap = val(blank), farMap = val(blank), scene = new T.Scene(), meshes = {}, empty = new T.BufferGeometry();
  const surface = (name, order, Kind, { uMap, ...o }) => {
    const m = new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: S.VERT, ...o, uniforms: { ...shared, ...own, ...(uMap && { uMap }) }, fragmentShader: S.COMMON + 'out vec4 outC;\n' + o.fragmentShader });
    const x = meshes[name] = new Kind(empty, m); x.frustumCulled = false; x.renderOrder = order; x.visible = false; scene.add(x);
  };
  surface('sky', -10, T.Mesh, { ...S.sky, side: T.BackSide, depthWrite: false, depthTest: false });
  surface('far', -5, T.Mesh, { fragmentShader: S.far, transparent: true, uMap: farMap });
  surface('ground', 0, T.Mesh, { fragmentShader: S.ground, uMap: groundMap });
  surface('cut', 0, T.Mesh, { ...S.cut, side: T.DoubleSide });
  surface('solid', 0, T.Mesh, { ...S.solid, side: T.DoubleSide });
  surface('trees', 0, T.Mesh, { ...S.trees, alphaToCoverage: true });
  surface('water', 1, T.Mesh, { fragmentShader: S.water, transparent: true });
  surface('pools', 1, T.Mesh, { fragmentShader: S.pools, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  surface('trail', 4, T.Mesh, { ...S.trail, side: T.DoubleSide, transparent: true, depthWrite: false });
  surface('stems', 5, T.LineSegments, { fragmentShader: S.stems, transparent: true, depthWrite: false });
  surface('dots', 5, T.Points, { ...S.dots, transparent: true, depthWrite: false });
  const casters = new T.Scene(), casting = {};
  for (const [name, o] of [['ground', S.casters.plain], ['solid', S.casters.plain], ['trees', S.casters.trees]]) { const m = new T.ShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, uniforms: { uTrees: own.uTrees }, vertexShader: o.vertexShader, fragmentShader: 'precision highp float; out vec4 outC; ' + o.fragmentShader, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 4 }), x = casting[name] = new T.Mesh(empty, m); x.frustumCulled = false; casters.add(x); }
  const skyBall = new T.SphereGeometry(300, 32, 20);

  const rt = target(4, 4, hdr, 4), glowMap = target(4, 4, hdr);
  const paint = (o, uniforms) => { const q = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms, vertexShader: o.vertexShader, fragmentShader: o.fragmentShader })), s = new T.Scene(); q.frustumCulled = false; s.add(q); return s; }, whole = o => ({ ...o, fragmentShader: S.COMMON + 'out vec4 outC;\n' + o.fragmentShader });
  const cloudU = { uHeap: num(), uThin: num(), uSteps: val(phone ? 20 : 28) }, envU = { uLand: vec() }, cloudScene = paint(whole(S.clouds), { ...shared, uCloudMap: val(blank), uEnv: val(blank), ...cloudU }), envScene = paint(whole(S.env), { ...shared, uEnv: val(blank), ...envU });
  const settleU = { uT: val(blank) }, settleScene = paint(S.settle, settleU);
  const brightScene = paint(S.bright, { uT: val(rt.texture), uOver: num(bright ? 1 : .93) });
  const postU = { uT: val(rt.texture), uB: val(glowMap.texture), uC: val(new T.Vector2(.5, .5)), uBlur: num(), uSoft: num(), uDim: num(1), uFade: num(1), uGlowOn: num(), uRes: val(new T.Vector2()) }, post = paint(S.post, postU);
  const flat = new T.PerspectiveCamera(), cam = new T.PerspectiveCamera(), low = new T.PerspectiveCamera();

  let size = box, dpr = 1, dprCap = quality.dpr, now = null, gone = false;
  const can = { glow: true, mirror: true, farTrees: true }; // what a slow device has not had to give up yet

  /* ---------- places ---------- */
  /** Download a place and build its meshes. Nothing is on the graphics card until show(). Pass a signal to give up early. */
  async function load(url, signal) {
    const [place, [stones, leaves]] = await Promise.all([readPlace(url, signal, quality.hd), shareds()]), { meta, half, files } = place, geo = {}, tex = {};
    const free = () => { for (const g of Object.values(geo)) g.dispose(); for (const t of Object.values(tex)) t.dispose(); place.close(); };
    const step = async () => { await rest(); signal?.throwIfAborted(); if (gone) throw new Error('stage is gone'); };
    try {
      if (own.uDetail.value === flatStack) {
        const d = new T.DataArrayTexture(stones.data, stones.w, stones.h, stones.n), l = new T.DataTexture(leaves.data, leaves.w, leaves.h); d.wrapS = d.wrapT = T.RepeatWrapping;
        for (const t of [d, l]) { t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; } own.uDetail.value = d; own.uTrees.value = l;
      }
      if (place.kind) { const t = tex.kind = new T.DataTexture(place.kind.data, place.kind.n, place.kind.n, T.RedFormat); t.unpackAlignment = 1; t.needsUpdate = true; } // read exactly, never blended
      for (const k of ['ground', 'near', 'far', 'water']) if (files[k]) {
        const t = tex[k] = new T.Texture(files[k]); t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = aniso;
        t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
      }
      geo.ground = gridMesh(place.xs, place.ys, place.H, meta.base_m, quality.gridStep); await step();
      geo.groundLow = coarser(geo.ground, Math.ceil((place.xs.length - 1) / quality.gridStep) + 1, Math.ceil((place.ys.length - 1) / quality.gridStep) + 1, quality.mirror.step);
      const path = cameraPath(place); geo.cut = skirt(place, 470 * path.scale);
      if (meta.far) { const cell = meta.far.size_m / (meta.far.n - 1) * quality.farStep; geo.far = gridMesh(place.fx, place.fx, place.FH, meta.base_m + 3, quality.farStep, (x, y) => Math.max(Math.abs(x), Math.abs(y)) > half - cell / 2 + .5); }
      if (meta.water) { geo.water = new T.PlaneGeometry(meta.size_m, meta.size_m); geo.water.rotateX(-Math.PI / 2); }
      Object.assign(geo, markers(place, path.scale)); await step();
      let solid = null; if (place.buildings.length || place.models.length) { solid = solidMesh(place, quality.buildings); geo.solid = solid.geometry; await step(); }
      if (meta.pools?.length) geo.pools = poolMesh(place); if (meta.trail) geo.trail = trailMesh(place);
      let trees = null; if (place.trees) { trees = await treeMesh(place, quality, step); geo.trees = trees.geometry; await step(); }
      // keep only what drawing needs; the raw files can go
      return { meta, path, geo, tex, trees: trees && { near: trees.near, all: trees.all }, solid: solid && { all: solid.all, upTo: solid.upTo }, highest: place.H.reduce((a, b) => Math.max(a, b), 0) - meta.base_m, city: place.buildings.length > 2000, openWater: place.openWater, free, drop: () => place.close() };
    } catch (e) { free(); throw e; }
  }

  function show(p) {
    const old = now, { meta } = p, sky = SKIES[meta.sky], set = (u, a) => u.value.fromArray(a); now = p;
    shared.uSun.value.set(meta.sun[0], meta.sun[2], -meta.sun[1]); shared.uSize.value = meta.size_m; shared.uHazeM.value = sky.hazeKm * 1000; shared.uGlowAmount.value = sky.glowAmount;
    set(shared.uLow, sky.low); set(shared.uMid, sky.mid); set(shared.uHigh, sky.high); set(shared.uGlow, sky.glow); set(shared.uTint, sky.tint); 
    // trees and buildings take the light that was baked into the ground, warmed as in the pilot; older places fall back to the sky's own
    const l = meta.light, dir = l?.dir ?? meta.sun; shared.uLight.value.set(dir[0], dir[2], -dir[1]);
    set(shared.uSunC, l ? l.sun.map((c, i) => c * LOOK.warmSun[i]) : sky.sun); set(shared.uAmbC, l ? l.sky.map((c, i) => c * LOOK.warmShade[i]) : sky.ambient);
    set(shared.uCloudLit, sky.cloudLit); set(shared.uCloudDark, sky.cloudDark); shared.uStars.value = sky.stars; own.uWindows.value = sky.windows; set(own.uLeaf, sky.leaf); set(own.uGrade, sky.land ?? [1, 1, 1]);
    set(own.uDeep, sky.deep); set(own.uDeep2, sky.deep2); set(own.uBank, sky.bank); set(own.uShallow, sky.shallow); set(own.uGlint, sky.glint);
    own.uOpen.value = p.openWater ? 1 : 0; own.uCrown.value = p.trees && !p.city ? 1 : 0; own.uEdge.value = meta.far ? 0 : 1; own.uScale.value = p.path.scale; own.uFarSize.value = meta.far?.size_m ?? 1;
    own.uBox.value.set(meta.near?.x ?? 0, meta.near?.y ?? 0, meta.near?.size_m ?? 0); own.uJet.value = meta.trail?.kind === 'exhaust' ? 1 : 0;
    groundMap.value = p.tex.ground; farMap.value = p.tex.far ?? blank; own.uNear.value = p.tex.near ?? blank; own.uMask.value = p.tex.water ?? blank; own.uKind.value = p.tex.kind ?? blank;
    for (const [k, m] of Object.entries(meshes)) m.geometry = k === 'sky' ? skyBall : p.geo[k] ?? empty;
    for (const [k, m] of Object.entries(casting)) { m.geometry = p.geo[k] ?? empty; m.visible = !!p.geo[k]; }
    paintSky(sky); shadedFor = -1; shadeFrom(shadeAll, shared.uToAll.value, 0, 0, meta.size_m * .72, p.highest); shared.uShadeOn.value.set(0, quality.shadow);
    draw({ dive: .75, leg: 0, lift: 0, hold: 0 }, 0, .016); fresh = true; blur = 0; drawn = ''; // builds every shader and uploads everything now, not mid-dive
    p.drop(); if (old && old !== p) old.free();
  }

  /** Clouds and blurred reflections, painted once. */
  function paintSky(sky) {
    cloudU.uHeap.value = sky.clouds; cloudU.uThin.value = sky.thin; envU.uLand.value.fromArray(sky.shallow).lerp(shared.uMid.value, .25);
    const rough = new T.WebGLRenderTarget(cloudMap.width, cloudMap.height, { depthBuffer: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); settleU.uT.value = rough.texture;
    renderer.setRenderTarget(rough); renderer.render(cloudScene, flat); renderer.setRenderTarget(cloudMap); renderer.render(settleScene, flat); rough.dispose(); renderer.setRenderTarget(envMap); renderer.render(envScene, flat); renderer.setRenderTarget(null);
  }
  /** Shadows over a square of ground, r metres each way. The sun never moves within a place, so this runs once for each square. */
  function shadeFrom(map, to, x, y, r, high) {
    const s = r * U, c = tmp.set(x * U, high * .4 * U, -y * U), reach = 60 + s * 2; sunCam.left = sunCam.bottom = -s; sunCam.right = sunCam.top = s; sunCam.near = 1; sunCam.far = reach * 2; sunCam.updateProjectionMatrix();
    sunCam.position.copy(shared.uLight.value).normalize().multiplyScalar(reach).add(c); sunCam.up.set(0, 1, 0); if (shared.uLight.value.y > .99) sunCam.up.set(0, 0, 1); sunCam.lookAt(c); sunCam.updateMatrixWorld();
    if (casting.trees.visible) casting.trees.geometry.instanceCount = now.trees.near; if (casting.solid.visible) casting.solid.geometry.setDrawRange(0, Infinity);
    renderer.setRenderTarget(map); renderer.clear(); renderer.render(casters, sunCam); renderer.setRenderTarget(null);
    to.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(sunCam.projectionMatrix).multiply(sunCam.matrixWorldInverse).multiply(m4.makeScale(U, U, U));
  }

  /* ---------- drawing ---------- */
  const lastPos = new T.Vector3(), lastQ = new T.Quaternion(), tmp = new T.Vector3(), m4 = new T.Matrix4(), plane = new T.Vector4(), corner = new T.Vector4(); let shadedFor = -1, blur = 0, fresh = true, drawn = '';
  /**
   * s: dive, lift 0..1; leg 0..spots-1; end, the spot to lift out from (default the last); hold 0..1 while a photo covers the scene; fade 1 shown, 0 dark (default 1).
   * Returns true while something is still settling. The same state twice draws nothing.
   */
  function draw(s, turn, dt) {
    if (!now) return false;
    const { path, meta } = now, fade = s.fade ?? 1, spins = s.lift > 0 || !(s.leg > 0) && s.dive < 1, key = [s.dive, s.leg, s.lift, s.hold, fade, spins ? turn : 0].join();
    if (key === drawn && !blur) return false; drawn = key;
    renderer.info.reset(); const pose = path.at(s, turn, size), scale = path.scale;
    cam.position.copy(pose.pos); cam.quaternion.copy(pose.quat); cam.updateMatrixWorld();
    // an off-center lens, so the picture lines up with where the photo sits on screen. At street level it also has to focus closer
    const { vw, ch } = size, above = path.clearance(), n = clamp(above * .4 * U, .006, .04), k = pose.k * n;
    cam.projectionMatrix.makePerspective(-pose.cx * k, (vw - pose.cx) * k, pose.cy * k, -(ch - pose.cy) * k, n, Math.max(700, own.uFarSize.value * U * 1.5), cam.coordinateSystem);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();

    // blur grows with how fast the ground is passing, never with a slow scroll, and is gone at rest
    const moved = fresh ? 0 : lastPos.distanceTo(pose.pos) / Math.max(.6 * scale, pose.pos.y + .5 * scale) / dt, turned = fresh ? 0 : lastQ.angleTo(pose.quat) / dt;
    const want = s.hold > .5 ? 0 : clamp((moved - .25) * .07 + (turned - .5) * .035, 0, LOOK.blurMax); blur += (want - blur) * (1 - Math.exp(-dt * 10)); if (blur < .0015) blur = 0;
    tmp.copy(pose.pos).sub(lastPos); if (!fresh && tmp.lengthSq() > 1e-10) { tmp.normalize().multiplyScalar(50).add(pose.pos).project(cam); if (Math.abs(tmp.z) < 1) postU.uC.value.set(clamp(tmp.x * .5 + .5, -.2, 1.2), clamp(tmp.y * .5 + .5, -.2, 1.2)); else postU.uC.value.set(.5, .5); }
    lastPos.copy(pose.pos); lastQ.copy(pose.quat); fresh = false;

    shared.uSky.value = pose.sky; shared.uEx.value = pose.ex; own.uGrow.value = pose.trees; own.uLow01.value = clamp((25 - above) / 15); // near the ground, below any drone
    own.uA.value = pose.mark; own.uPx.value = dpr * (vw < 700 ? .6 : 1); own.uTrailA.value = pose.trail ?? 0; own.uZoom.value.set(cam.projectionMatrix.elements[0], cam.projectionMatrix.elements[5]);
    const spot = path.spots[pose.spot ?? 0]; if (shadedFor !== spot && pose.sky > .3) { shadedFor = spot; shadeFrom(shadeNear, shared.uToNear.value, spot.x + Math.sin(spot.yaw / 180 * Math.PI) * 250, spot.y + Math.cos(spot.yaw / 180 * Math.PI) * 250, 800, spot.pos.y); shared.uShadeOn.value.x = 1; }
    const { geo } = now, on = { sky: true, ground: true, cut: pose.sky < .5, water: meta.water, pools: geo.pools, solid: geo.solid, trees: geo.trees && pose.trees > .01, far: geo.far && pose.sky > .34, trail: geo.trail && pose.trail > .01, dots: pose.mark > .01, stems: pose.mark > .01 };
    const level = spot.mirror === undefined ? 0 : spot.mirror - meta.base_m, high = pose.pos.y / U / pose.ex - level, wet = (meta.water || geo.pools) && pose.sky > .5 && can.mirror ? (1 - smooth(...LOOK.mirrorBelow, high)) * (high > .1 ? 1 : 0) * (pose.level ?? 1) : 0; own.uMirrorOn.value.set(0, level);
    if (wet > .01 && s.hold < .98) { reflect(level * U, on); own.uMirrorOn.value.x = wet; }
    for (const name in meshes) meshes[name].visible = !!on[name];
    if (geo.trees) geo.trees.instanceCount = can.farTrees ? now.trees.all : now.trees.near; if (geo.solid) geo.solid.setDrawRange(0, Infinity);
    const glow = can.glow && LOOK.glow > 0 && pose.sky > .3 && s.hold < .5;
    postU.uBlur.value = blur; postU.uSoft.value = s.hold * LOOK.holdBlur; postU.uDim.value = mix(1, LOOK.holdLight, s.hold); postU.uFade.value = fade; postU.uGlowOn.value = glow ? LOOK.glow * pose.sky * (1 - s.hold * 2) : 0;
    renderer.setRenderTarget(rt); renderer.render(scene, cam); if (glow) { renderer.setRenderTarget(glowMap); renderer.render(brightScene, flat); } renderer.setRenderTarget(null); renderer.render(post, flat);
    return blur > 0;
  }
  /** Draw the scene as the water at height h sees it: from below, upside down, with everything under the water cut off. */
  function reflect(h, on) {
    const { mirror: q } = quality, e = low.matrixWorld.copy(cam.matrixWorld).elements; // reflected left to right as it was, with up turned over, so that it is still an ordinary camera
    e[1] = -e[1]; e[4] = -e[4]; e[6] = -e[6]; e[9] = -e[9]; e[13] = 2 * h - e[13]; low.matrixWorld.decompose(low.position, low.quaternion, low.scale); low.updateMatrixWorld();
    const p = low.projectionMatrix.copy(cam.projectionMatrix).elements; p[9] = -p[9];
    // tilt the near side of the view to lie along the water (E. Lengyel, Oblique View Frustum Depth Projection and Clipping)
    plane.set(0, 1, 0, -h + .002).applyMatrix4(m4.copy(low.matrixWorld).transpose());
    corner.set((Math.sign(plane.x) + p[8]) / p[0], (Math.sign(plane.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]); plane.multiplyScalar(2 / plane.dot(corner)); p[2] = plane.x; p[6] = plane.y; p[10] = plane.z + 1; p[14] = plane.w;
    low.projectionMatrixInverse.copy(low.projectionMatrix).invert();
    const { geo } = now, show = { sky: true, ground: true, far: on.far, solid: on.solid && q.buildings, trees: on.trees && q.trees }; for (const name in meshes) meshes[name].visible = !!show[name];
    meshes.ground.geometry = geo.groundLow; if (show.solid) geo.solid.setDrawRange(0, now.solid.upTo(q.buildings)); if (show.trees) geo.trees.instanceCount = Math.round(now.trees.all * q.trees); own.uReach.value.set(0, .001); // no close-up ground
    renderer.setRenderTarget(mirror); renderer.clear(); renderer.render(scene, low); meshes.ground.geometry = geo.ground; own.uReach.value.set(...LOOK.detail);
  }
  function resize(b) {
    size = b; dpr = Math.min(devicePixelRatio || 1, dprCap); renderer.setPixelRatio(dpr); renderer.setSize(b.vw, b.ch, false); drawn = '';
    const w = renderer.domElement.width, h = renderer.domElement.height; rt.setSize(w, h); postU.uRes.value.set(w, h); own.uRes.value.set(w, h); glowMap.setSize(Math.max(1, w >> 2), Math.max(1, h >> 2)); mirror.setSize(Math.max(1, Math.round(w * quality.mirror.scale)), Math.max(1, Math.round(h * quality.mirror.scale)));
  }
  /** Called when frames run slow. Gives up the least missed thing first; returns false when there is nothing left. */
  function lighten() {
    drawn = ''; const next = ['glow', 'mirror', 'farTrees'].find(k => can[k] && (k !== 'mirror' || now?.meta.water || now?.geo.pools) && (k !== 'farTrees' || now?.trees && now.trees.near < now.trees.all));
    if (next) { can[next] = false; return true; }
    if (dprCap <= SLOW.dprFloor) return false;
    dprCap = Math.max(SLOW.dprFloor, dprCap * SLOW.dprStep); resize(size); return true;
  }
  function dispose() {
    if (gone) return; gone = true; now?.free(); now = null;
    for (const m of Object.values(meshes)) m.material.dispose();
    for (const m of Object.values(casting)) m.material.dispose(); for (const x of [cloudScene, settleScene, envScene, brightScene, post]) for (const q of x.children) { q.geometry.dispose(); q.material.dispose(); }
    for (const x of [skyBall, empty, noise, blank, flatStack, own.uDetail.value, own.uTrees.value, rt, mirror, glowMap, cloudMap, envMap, shadeNear, shadeAll, shadeNear.depthTexture, shadeAll.depthTexture, renderer]) x.dispose();
  }
  resize(box);
  return { load, ahead: (url, signal) => fetchAhead(url, signal, quality.hd), show, draw, resize, lighten, dispose, renderer, can, bright, phone, get place() { return now; } };
}
