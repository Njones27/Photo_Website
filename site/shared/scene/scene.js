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
import { readPlace } from './place.js';
import { gridMesh, skirt, buildingMesh, treeMesh, markers } from './geometry.js';
import { cameraPath } from './camera.js';
import * as S from './shaders.js';
T.ColorManagement.enabled = false;
const { U } = S, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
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

export function createStage(canvas, box) {
  const quality = isPhone() ? PHONE : COMPUTER;
  const renderer = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.outputColorSpace = T.LinearSRGBColorSpace; // shaders write display values themselves
  const aniso = Math.min(quality.anisotropy, renderer.capabilities.getMaxAnisotropy());

  /* ---------- surfaces, built once and kept from place to place ---------- */
  const val = value => ({ value }), vec = () => val(new T.Vector3()), num = (v = 0) => val(v);
  const blank = new T.DataTexture(new Uint8Array(4), 1, 1, T.RGBAFormat, T.UnsignedByteType); blank.needsUpdate = true;
  const noise = noiseTexture();
  const shared = { uSun: vec(), uLight: vec(), uSky: num(), uEx: num(1), uNoise: val(noise), uLow: vec(), uMid: vec(), uHigh: vec(), uGlow: vec(), uGlowAmount: num(), uTint: vec(), uHazeM: num(1), uSunC: vec(), uAmbC: vec(), uSize: num(1) };
  const own = {
    uGrow: num(), uCity: num(), uOpen: num(), uLow01: num(), uCrown: num(), uEdge: num(), uBox: vec(), uNear: val(blank), uScale: num(1), uFarSize: num(1), uLeaf: vec(), uWindows: num(), uCloud: vec(), uClouds: num(), uStars: num(),
    uMask: val(blank), uDeep: vec(), uDeep2: vec(), uBank: vec(), uShallow: vec(), uGlint: vec(), uA: num(1), uPx: num(1),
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
  surface('buildings', 0, T.Mesh, S.buildings);
  surface('trees', 0, T.Mesh, { ...S.trees, alphaToCoverage: true });
  surface('water', 1, T.Mesh, { fragmentShader: S.water, transparent: true });
  surface('stems', 5, T.LineSegments, { fragmentShader: S.stems, transparent: true, depthWrite: false });
  surface('dots', 5, T.Points, { ...S.dots, transparent: true, depthWrite: false });
  const skyBall = new T.SphereGeometry(300, 32, 20);

  const rt = new T.WebGLRenderTarget(4, 4, { samples: 4, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, colorSpace: T.NoColorSpace });
  const postU = { uT: val(rt.texture), uC: val(new T.Vector2(.5, .5)), uBlur: num(), uSoft: num(), uDim: num(1), uFade: num(1), uRes: val(new T.Vector2()) };
  const post = new T.Scene(), quad = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms: postU, ...S.post })); quad.frustumCulled = false; post.add(quad);
  const flat = new T.PerspectiveCamera(), cam = new T.PerspectiveCamera();

  let size = box, dpr = 1, dprCap = quality.dpr, spare = true, now = null, gone = false; // spare: still able to draw the far trees

  /* ---------- places ---------- */
  /** Download a place and build its meshes. Nothing is on the graphics card until show(). Pass a signal to give up early. */
  async function load(url, signal) {
    const place = await readPlace(url, signal), { meta, half, files } = place, geo = {}, tex = {};
    const free = () => { for (const g of Object.values(geo)) g.dispose(); for (const t of Object.values(tex)) t.dispose(); place.close(); };
    const step = async () => { await rest(); signal?.throwIfAborted(); if (gone) throw new Error('stage is gone'); };
    try {
      for (const k of ['ground', 'near', 'far', 'water']) if (files[k]) {
        const t = tex[k] = new T.Texture(files[k]); t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = aniso;
        t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
      }
      geo.ground = gridMesh(place.xs, place.ys, place.H, meta.base_m, quality.gridStep); await step();
      const path = cameraPath(place); geo.cut = skirt(place, 470 * path.scale);
      if (meta.far) { const cell = meta.far.size_m / (meta.far.n - 1); geo.far = gridMesh(place.fx, place.fx, place.FH, meta.base_m + 3, 1, (x, y) => Math.max(Math.abs(x), Math.abs(y)) > half - cell / 2 + .5); }
      if (meta.water) { geo.water = new T.PlaneGeometry(meta.size_m, meta.size_m); geo.water.rotateX(-Math.PI / 2); }
      Object.assign(geo, markers(place, path.scale)); await step();
      if (place.buildings.length) { geo.buildings = buildingMesh(place, quality.buildings); await step(); }
      let trees = null; if (place.trees) { trees = treeMesh(place, quality); geo.trees = trees.geometry; await step(); }
      // keep only what drawing needs; the raw files can go
      return { meta, path, geo, tex, trees: trees && { near: trees.near, all: trees.all }, city: place.buildings.length > 0, openWater: place.openWater, free, drop: () => place.close() };
    } catch (e) { free(); throw e; }
  }

  function show(p) {
    const old = now, { meta } = p, sky = SKIES[meta.sky], set = (u, a) => u.value.fromArray(a); now = p;
    shared.uSun.value.set(meta.sun[0], meta.sun[2], -meta.sun[1]); shared.uSize.value = meta.size_m; shared.uHazeM.value = sky.hazeKm * 1000; shared.uGlowAmount.value = sky.glowAmount;
    set(shared.uLow, sky.low); set(shared.uMid, sky.mid); set(shared.uHigh, sky.high); set(shared.uGlow, sky.glow); set(shared.uTint, sky.tint); 
    // trees and buildings take the light that was baked into the ground, warmed as in the pilot; older places fall back to the sky's own
    const l = meta.light, dir = l?.dir ?? meta.sun; shared.uLight.value.set(dir[0], dir[2], -dir[1]);
    set(shared.uSunC, l ? l.sun.map((c, i) => c * LOOK.warmSun[i]) : sky.sun); set(shared.uAmbC, l ? l.sky.map((c, i) => c * LOOK.warmShade[i]) : sky.ambient);
    set(own.uCloud, sky.cloud); own.uClouds.value = sky.clouds; own.uStars.value = sky.stars; own.uWindows.value = sky.windows; set(own.uLeaf, sky.leaf);
    set(own.uDeep, sky.deep); set(own.uDeep2, sky.deep2); set(own.uBank, sky.bank); set(own.uShallow, sky.shallow); set(own.uGlint, sky.glint);
    own.uCity.value = p.city ? 1 : 0; own.uOpen.value = p.openWater ? 1 : 0; own.uCrown.value = p.trees ? p.city ? .35 : 1 : 0; own.uEdge.value = meta.far ? 0 : 1; own.uScale.value = p.path.scale; own.uFarSize.value = meta.far?.size_m ?? 1;
    own.uBox.value.set(meta.near?.x ?? 0, meta.near?.y ?? 0, meta.near?.size_m ?? 0);
    groundMap.value = p.tex.ground; farMap.value = p.tex.far ?? blank; own.uNear.value = p.tex.near ?? blank; own.uMask.value = p.tex.water ?? blank;
    for (const [k, m] of Object.entries(meshes)) m.geometry = k === 'sky' ? skyBall : p.geo[k] ?? empty;
    if (p.trees && !spare) p.geo.trees.instanceCount = p.trees.near;
    draw({ dive: .75, leg: 0, lift: 0, hold: 0 }, 0, .016); fresh = true; blur = 0; drawn = ''; // builds every shader and uploads everything now, not mid-dive
    p.drop(); if (old && old !== p) old.free();
  }

  /* ---------- drawing ---------- */
  const lastPos = new T.Vector3(), lastQ = new T.Quaternion(), tmp = new T.Vector3(); let blur = 0, fresh = true, drawn = '';
  /**
   * s: dive, lift 0..1; leg 0..spots-1; end, the spot to lift out from (default the last); hold 0..1 while a photo covers the scene; fade 1 shown, 0 dark (default 1).
   * Returns true while something is still settling. The same state twice draws nothing.
   */
  function draw(s, turn, dt) {
    if (!now) return false;
    const { path, meta } = now, fade = s.fade ?? 1, spins = s.lift > 0 || !(s.leg > 0) && s.dive < 1, key = [s.dive, s.leg, s.lift, s.hold, fade, spins ? turn : 0].join();
    if (key === drawn && !blur) return false; drawn = key;
    const pose = path.at(s, turn, size), scale = path.scale;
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
    own.uA.value = pose.mark; own.uPx.value = dpr * (vw < 700 ? .6 : 1);
    const { geo } = now, on = { sky: true, ground: true, cut: true, water: meta.water, buildings: geo.buildings, trees: geo.trees && pose.trees > .01, far: geo.far && pose.sky > .34, dots: pose.mark > .01, stems: pose.mark > .01 };
    for (const name in meshes) meshes[name].visible = !!on[name];
    postU.uBlur.value = blur; postU.uSoft.value = s.hold * LOOK.holdBlur; postU.uDim.value = mix(1, LOOK.holdLight, s.hold); postU.uFade.value = fade;
    renderer.setRenderTarget(rt); renderer.render(scene, cam); renderer.setRenderTarget(null); renderer.render(post, flat);
    return blur > 0;
  }
  function resize(b) {
    size = b; dpr = Math.min(devicePixelRatio || 1, dprCap); renderer.setPixelRatio(dpr); renderer.setSize(b.vw, b.ch, false); drawn = '';
    const w = renderer.domElement.width, h = renderer.domElement.height; rt.setSize(w, h); postU.uRes.value.set(w, h);
  }
  /** Called when frames run slow. Returns false when there is nothing left to give up. */
  function lighten() {
    if (dprCap <= SLOW.dprFloor) return false;
    dprCap = Math.max(SLOW.dprFloor, dprCap * SLOW.dprStep); spare = false; if (now?.trees) now.geo.trees.instanceCount = now.trees.near;
    resize(size); return true;
  }
  function dispose() {
    if (gone) return; gone = true; now?.free(); now = null;
    for (const m of Object.values(meshes)) m.material.dispose();
    skyBall.dispose(); empty.dispose(); noise.dispose(); blank.dispose(); quad.geometry.dispose(); quad.material.dispose(); rt.dispose(); renderer.dispose();
  }
  resize(box);
  return { load, show, draw, resize, lighten, dispose, renderer, get place() { return now; } };
}
