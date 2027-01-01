// One canvas that can show any place: a block of real terrain with water, trees, buildings and a sky, and one camera.
//
//   const stage = createStage(canvas, box);
//   const place = await stage.load('/loc/cr24/');   // downloads and prepares in a worker, shows nothing yet
//   await stage.show(place);                        // swaps it in, a small piece each frame, and frees the one before. Keep the canvas out of sight until it is done
//   stage.draw({ dive, leg, lift, hold, fade }, turn, dt);
//
// box: { vw, vh, ch, photo: { x, y, w, h } }, in page pixels: the screen, the canvas height, and where the cover photo sits.
import * as T from './three.r187.min.js';
import { PHONE, COMPUTER, LOOK, PACE, SLOW, isPhone } from './settings.js';
import { SKIES } from './skies.js';
import { fetchAhead, landOf } from './place.js';
import { nextFrame, work } from './work.js';
import { cameraPath } from './camera.js';
import * as S from './shaders.js';
import { hangar } from './jets.js';
import { fireworks } from './fireworks.js';
T.ColorManagement.enabled = false;
const { U } = S, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const SPHERE = { center: new T.Vector3(), radius: 1 }; // nothing here is culled or sorted by size, so three.js need not measure every mesh
function mesh({ index, instances, attributes }) {
  const g = instances === undefined ? new T.BufferGeometry() : new T.InstancedBufferGeometry(); g.boundingSphere = SPHERE; if (instances !== undefined) g.instanceCount = instances; if (index) g.setIndex(new T.BufferAttribute(index, 1));
  for (const [k, a] of Object.entries(attributes)) g.setAttribute(k, new (a.each ? T.InstancedBufferAttribute : T.BufferAttribute)(a.array, a.size, a.normalized)); return g;
}
/** The materials, trees and noise every place shares. Fetched once, however many places are shown. */
let packed = null, scanned = null, sketched = null, wooded = null; const crowns = hd => wooded ??= work('crowns', { hd }).catch(e => { wooded = null; throw e; }); const shareds = hd => packed ??= work('shared', { hd }).catch(e => { packed = null; throw e; }), scans = hd => scanned ??= work('scans', { hd }).catch(e => { scanned = null; throw e; }), sketches = () => sketched ??= work('drawn').catch(e => { sketched = null; throw e; });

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
  renderer.info.autoReset = false; const gl = renderer.getContext(), bright = halfFloats(gl), timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  renderer.debug.checkShaderErrors = !!new URLSearchParams(location.search).get('shaders'); // asking for errors makes the page wait for the compiler; ?shaders=1 to see them
  const aniso = Math.min(quality.anisotropy, renderer.capabilities.getMaxAnisotropy());

  /* ---------- surfaces, built once and kept from place to place ---------- */
  const val = value => ({ value }), vec = () => val(new T.Vector3()), num = (v = 0) => val(v);
  const blank = new T.DataTexture(new Uint8Array(4), 1, 1, T.RGBAFormat, T.UnsignedByteType); blank.needsUpdate = true;
  const flatStack = new T.DataArrayTexture(new Uint8Array(4), 1, 1, 1); flatStack.needsUpdate = true;
  const target = (w, h, type, samples = 0) => new T.WebGLRenderTarget(w, h, { type, samples, depthBuffer: samples > 0, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, colorSpace: T.NoColorSpace }), hdr = bright ? T.HalfFloatType : T.UnsignedByteType;
  const cloudMap = target(quality.clouds, Math.round(quality.clouds / 3), T.UnsignedByteType), envMap = target(256, 128, T.UnsignedByteType); cloudMap.texture.wrapS = envMap.texture.wrapS = T.RepeatWrapping;
  const shadeMap = () => { const d = new T.DepthTexture(quality.shadow, quality.shadow, T.UnsignedIntType); d.compareFunction = T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter; return new T.WebGLRenderTarget(quality.shadow, quality.shadow, { depthTexture: d }); }, shadeNear = shadeMap(), shadeAll = shadeMap(), sunCam = new T.OrthographicCamera();
  const shared = { uSun: vec(), uLight: vec(), uSky: num(), uEx: num(1), uNoise: val(blank), uLow: vec(), uMid: vec(), uHigh: vec(), uGlow: vec(), uGlowAmount: num(), uTint: vec(), uHazeM: num(1), uSunC: vec(), uAmbC: vec(), uSize: num(1), uStars: num(), uCam: num(), uCrisp: num(), uAbove: num(), uCloudLit: vec(), uCloudDark: vec(), uAir: val(new T.Vector3(1, 1, 1)), uCloudMap2: val(blank), uDomes: num(),
    uCloudMap: val(cloudMap.texture), uEnv: val(envMap.texture), uShadeNear: val(shadeNear.depthTexture), uShadeAll: val(shadeAll.depthTexture), uToNear: val(new T.Matrix4()), uToAll: val(new T.Matrix4()), uShadeOn: val(new T.Vector2(0, 0)) };
  const mirror = target(4, 4, hdr, 4); // smooth edges: it is small, and drawn large
 
  const own = {
    uGrow: num(), uSurf: val(new T.Vector4()), uSurfAt: val(new T.Vector4()), uOpen: num(), uLow01: num(), uCrown: num(), uEdge: num(), uBox: vec(), uNear: val(blank), uKind: val(blank), uPaths: val(blank), uWays: val(new T.Vector4()), uSharp: val([0, 1, 2, 3].map(() => new T.Vector4())), uSharpAt: val([0, 1, 2, 3].map(() => new T.Vector2())), uSheet: val(new T.Vector2()), uMural: val(new T.Vector4()), uField: val(new T.Vector4()), uRun: val([0, 1, 2].map(() => new T.Vector4())), uRich: num(), uWild: num(), uScrub: num(), uGlass: num(), uWaves: num(1), uApron: vec(), uWater: vec(), uShore: num(), uDetail: val(flatStack), uScan: val(flatStack), uHero: val(new T.Vector4()), uHeroWay: val(new T.Vector2()), uTrees: val(blank), uForest: val(new T.Vector4()), uRock: vec(), uFall: vec(), uWas: val([0, 1, 2, 3].map(() => new T.Vector3())), uReach: val(new T.Vector2(...LOOK.detail)), uFine: num(1), uGrade: vec(), uPhoto: vec(), uScale: num(1), uFarSize: num(1), uLeaf: vec(), uWindows: num(), uWall: val(new T.Vector4()),
    uMask: val(blank), uDeep: vec(), uDeep2: vec(), uBank: vec(), uShallow: vec(), uGlint: vec(), uA: num(1), uPx: num(1), uMirror: val(mirror.texture), uMirrorOn: val(new T.Vector2()), uRes: val(new T.Vector2()), uZoom: val(new T.Vector2()), uTrailA: num(), uJet: num(),
  };
  Object.assign(own, { uNight: val(flatStack), uNightBox: val(new T.Vector4(0, 0, 0, 0)), uShineAt: val(Array.from({ length: 6 }, () => new T.Vector4())), uShine: val(Array.from({ length: 6 }, () => new T.Vector3())), uFlood: val(Array.from({ length: 6 }, () => new T.Vector4())), uFloodLow: val(Array.from({ length: 6 }, () => new T.Vector4())), uFloodHigh: val(Array.from({ length: 6 }, () => new T.Vector3())) }); Object.assign(own, { uPitch: val(Array.from({ length: 4 }, () => new T.Vector4())), uPitchSize: val(Array.from({ length: 4 }, () => new T.Vector4())) }); own.uWet = val(new T.Vector3()); own.uDusk = num(); own.uStreak = num(); // see night.js
  const groundMap = val(blank), farMap = val(blank), scene = new T.Scene(), meshes = {}, empty = new T.BufferGeometry(), skyBall = new T.SphereGeometry(300, 32, 20);
  // The shaders are compiled before the first place is here, and three.js compiles them again, with the page standing still, for a shape that has corners or normals where the first had none. So each starts on a shape like its later one
  const corners = new T.BufferGeometry(); corners.setAttribute('position', new T.BufferAttribute(new Float32Array(9), 3)); const like = { sky: skyBall, water: skyBall };
  const surface = (name, order, Kind, { uMap, ...o }) => {
    const m = new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: S.VERT, ...o, uniforms: { ...shared, ...own, ...(uMap && { uMap }) }, fragmentShader: S.COMMON + 'out vec4 outC;\n' + o.fragmentShader });
    const x = meshes[name] = new Kind(like[name] ?? corners, m); x.frustumCulled = false; x.renderOrder = order; x.visible = false; scene.add(x);
  };
  surface('sky', -10, T.Mesh, { ...S.sky, side: T.BackSide, depthWrite: false, depthTest: false });
  surface('far', -5, T.Mesh, { fragmentShader: S.far, transparent: true, uMap: farMap });
  surface('ground', 0, T.Mesh, { fragmentShader: S.ground, uMap: groundMap });
  surface('cut', 0, T.Mesh, { ...S.cut, side: T.DoubleSide });
  surface('solid', 0, T.Mesh, { ...S.solid, side: T.DoubleSide });
  surface('trees', 0, T.Mesh, { ...S.trees, alphaToCoverage: true });
  surface('hero', 0, T.Mesh, { ...S.hero, alphaToCoverage: true, side: T.DoubleSide });
  surface('grass', 0, T.Mesh, { ...S.grass, side: T.DoubleSide });
  surface('water', 1, T.Mesh, { fragmentShader: S.water, transparent: true });
  surface('pools', 1, T.Mesh, { fragmentShader: S.pools, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  surface('bulbs', 3, T.Points, { ...S.bulbs, transparent: true, depthWrite: false, blending: 2 }); // light is added to what is behind it
  surface('trail', 4, T.Mesh, { ...S.trail, side: T.DoubleSide, transparent: true, depthWrite: false });
  surface('stems', 5, T.LineSegments, { fragmentShader: S.stems, transparent: true, depthWrite: false });
  surface('dots', 5, T.Points, { ...S.dots, transparent: true, depthWrite: false });
  const casters = new T.Scene(), casting = {};
  for (const [name, o] of [['ground', S.casters.plain], ['solid', S.casters.plain], ['trees', S.casters.trees]]) { const m = new T.ShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, uniforms: { uTrees: own.uTrees, uForest: own.uForest, uHero: val(new T.Vector4()), uHeroWay: val(new T.Vector2()) }, vertexShader: o.vertexShader, fragmentShader: 'precision highp float; out vec4 outC; ' + o.fragmentShader, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 4 }), x = casting[name] = new T.Mesh(corners, m); x.frustumCulled = false; casters.add(x); }

  const rt = target(4, 4, hdr, 4), glowMap = target(4, 4, hdr), nookMap = target(4, 4, T.UnsignedByteType), quick = target(4, 4, hdr, 4); if (quality.nooks) { for (const t of [rt, quick]) t.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType); nookMap.texture.generateMipmaps = false; nookMap.texture.minFilter = T.LinearFilter; }
  const paint = (o, uniforms) => { const q = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ glslVersion: T.GLSL3, depthTest: false, depthWrite: false, uniforms, vertexShader: o.vertexShader, fragmentShader: o.fragmentShader })), s = new T.Scene(); q.frustumCulled = false; s.add(q); return s; }, whole = o => ({ ...o, fragmentShader: S.COMMON + 'out vec4 outC;\n' + o.fragmentShader });
  const cloudU = { uHeap: num(), uThin: num(), uSteps: val(phone ? 20 : 28) }, envU = { uLand: vec() }, cloudScene = paint(whole(S.clouds), { ...shared, uCloudMap: val(blank), uEnv: val(blank), ...cloudU }), envScene = paint(whole(S.env), { ...shared, uEnv: val(blank), ...envU });
  const faces = target(576, 144, hdr), probeScene = paint(whole(S.probe), { ...shared, uEnv: val(blank), uLand: envU.uLand, uFaces: val(faces.texture) }); faces.depthBuffer = true;
  const settleU = { uT: val(blank) }, settleScene = paint(S.settle, settleU);
  const overU = num(bright ? 1 : .93), brightU = { uT: val(rt.texture), uOver: overU }, brightScene = paint(S.bright, brightU);
  const postU = { uT: val(rt.texture), uB: val(glowMap.texture), uC: val(new T.Vector2(.5, .5)), uBlur: num(), uSoft: num(), uDim: num(1), uFade: num(1), uGlowOn: num(), uN: val(nookMap.texture), uNooks: num(), uFilm: num(), uExpose: num(1), uPunch: num(), uCalm: num(), uRes: val(new T.Vector2()) }, post = paint(S.post, postU);
  const nookU = { uD: val(rt.depthTexture ?? blank), uBack: val(new T.Matrix4()), uView: val(new T.Vector4()), uPart: val(new T.Vector2()) }, nookScene = paint(S.nooks, nookU);
  const flat = new T.PerspectiveCamera(), cam = new T.PerspectiveCamera(), low = new T.PerspectiveCamera();

  let size = box, dpr = 1, dprCap = quality.dpr, quickly = quality.quick, now = null, gone = false, drawnTrees = blank, grove = blank, wood = blank; // the two sets of tree pictures: drawn ones, and scans for places with a rich part
  const can = { glow: true, nooks: !!quality.nooks, mirror: true, farTrees: true, near: true }; // what a slow device has not had to give up yet

  /* ---------- work in small pieces, so that the page keeps scrolling ---------- */
  const check = signal => { signal?.throwIfAborted(); if (gone) throw new Error('stage is gone'); };
  /** Let the page draw, and the graphics card finish what it was given. Returns how many frames that took. */
  async function pause(signal) { const f = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); let n = 0; do { await nextFrame(); n++; } while (!gone && n < 60 && f && gl.getSyncParameter(f, gl.SYNC_STATUS) !== gl.SIGNALED); gl.deleteSync(f); check(signal); return n; }
  /** The same between small pieces: where a frame was enough for the last one, the next few share a frame. */
  let spare = 0; const pace = async signal => { if (spare) { spare--; return check(signal); } spare = await pause(signal) < 2 ? 2 : 0; };
  /** Every shader, compiled side by side by the browser. Starts with the stage, while the first files are still on their way. */
  const built = (async () => {
    const jobs = [], all = [...Object.values(meshes).map(m => [m, scene]), ...Object.values(casting).map(m => [m, casters]), ...[cloudScene, settleScene, envScene, probeScene, nookScene, brightScene, post].map(x => [x.children[0], x])];
    for (const [m, x] of all) { await nextFrame(); if (gone) return; jobs.push(renderer.compileAsync(m, cam, x)); } await Promise.all(jobs);
  })(); built.catch(() => {});
  /** Put pictures on the graphics card, a tile or three a frame. `tiles` is { width, height, list: [{ x, y, p }] }, see prepare.js. */
  async function putTiles(t, { list }, signal) {
    t.source.dataReady = false; t.mipmapsAutoUpdate = false; t.needsUpdate = true; renderer.initTexture(t); const at = new T.Vector3();
    for (let i = 0; i < list.length; i++) { const { x, y, p } = list[i], one = new T.Texture(p); one.flipY = false; t.mipmapsAutoUpdate = i === list.length - 1; renderer.copyTextureToTexture(one, t, null, at.set(x, y, 0)); p.close(); await pace(signal); }
  }
  const picture = ({ width, height }, mips = true) => { const t = new T.DataTexture(null, width, height); t.colorSpace = T.NoColorSpace; t.anisotropy = aniso; t.magFilter = T.LinearFilter; t.minFilter = mips ? T.LinearMipmapLinearFilter : T.LinearFilter; t.generateMipmaps = mips; return t; };
  /** The same for plain numbers: one layer, or 1024 rows, at a time. */
  async function putNumbers(t, data, signal, each = 4) { // each: bytes a pixel
    const { width: w, height: h, depth } = t.image, stack = !!t.isDataArrayTexture, n = stack ? depth : Math.ceil(h / 1024), size = w * each * (stack ? h : 1024); t.source.dataReady = false; t.mipmapsAutoUpdate = false; t.needsUpdate = true; renderer.initTexture(t);
    for (let i = 0; i < n; i++) { const part = data.subarray(i * size, (i + 1) * size), tall = part.length / w / each, one = new T.DataTexture(part, w, tall, t.format); one.unpackAlignment = t.unpackAlignment; /* also for a layer: three.js copies nothing from a stack */ t.mipmapsAutoUpdate = i === n - 1; renderer.copyTextureToTexture(one, t, null, new T.Vector3(0, stack ? 0 : i * 1024, stack ? i : 0)); await pace(signal); }
  }

  /* ---------- places ---------- */
  /** Download a place and build its meshes. Nothing is on the graphics card until show(). Pass a signal to give up early. */
  async function load(url, signal) {
    shareds(quality.hd).catch(() => {}); const p = await work('place', { url: new URL(url, location.href).href, quality }, signal), { meta, pictures } = p, geo = {}, tex = {}, made = {}; await shareds(quality.hd); await (meta.rich ? scans(quality.hd) : sketches()); if (meta.rich?.forest) await crowns(quality.hd);
    const free = () => { made.jets?.dispose(); made.sparks?.dispose(); for (const g of Object.values(geo)) g.dispose(); for (const t of Object.values(tex)) t.dispose(); for (const x of Object.values(pictures)) for (const { p } of x.list) p.close(); };
    try {
      for (const [k, g] of Object.entries(p.geo)) if (k !== 'groundLow') geo[k] = mesh(g); geo.groundLow = mesh({ index: p.geo.groundLow.index, attributes: {} }); geo.groundLow.setAttribute('position', geo.ground.attributes.position); // the same corners
      if (meta.water) { geo.water = new T.PlaneGeometry(meta.size_m, meta.size_m); geo.water.rotateX(-Math.PI / 2); }
      const { near, all } = p.trees ?? {}, share = p.solid?.share; await nextFrame(); check(signal); const path = cameraPath({ meta, buildings: { length: p.blocks }, ...landOf(p.land) });
      return Object.assign(made, { meta, path, geo, home: new URL(meta.files, new URL(url, location.href)), reach: p.reach, night: p.night, feet: p.feet, tex, pictures, kind: p.kind, paths: p.paths, trees: p.trees && { near, all }, solid: share && { upTo: part => share[Math.round(clamp(part) * (share.length - 1))] }, highest: p.highest, city: p.blocks > 2000, openWater: p.openWater, free });
    } catch (e) { free(); throw e; }
  }

  /** The light and the colors of an hour, as plain numbers, so that two of them can be blended. */
  const PAINTS = { low: shared.uLow, mid: shared.uMid, high: shared.uHigh, glow: shared.uGlow, tint: shared.uTint, sun: shared.uSunC, ambient: shared.uAmbC, leaf: own.uLeaf, land: own.uGrade, photo: own.uPhoto, air: shared.uAir, deep: own.uDeep, deep2: own.uDeep2, bank: own.uBank, shallow: own.uShallow, glint: own.uGlint, water: own.uWater }, SHARES = { hazeM: shared.uHazeM, glowAmount: shared.uGlowAmount, stars: shared.uStars, windows: own.uWindows, dusk: own.uDusk };
  const moodOf = (sky, l, dome) => ({ photo: [1, 1, 1], air: [1, 1, 1], water: [1, 1, 1], ...sky, dusk: sky.dusk ?? sky.windows, land: sky.land ?? [1, 1, 1], sun: l?.sun ? l.sun.map((c, i) => c * LOOK.warmSun[i]) : sky.sun, ambient: l?.sky ? l.sky.map((c, i) => c * LOOK.warmShade[i]) : sky.ambient, hazeM: sky.hazeKm * 1000, dome });
  function wear(a, b = a, f = 0) { for (const k in PAINTS) PAINTS[k].value.fromArray(a[k].map((v, i) => mix(v, b[k][i], f))); for (const k in SHARES) SHARES[k].value = mix(a[k], b[k], f); }
  /** From high up a rich place looks as it did before it was rebuilt: the calm photo from the air, its light and its water. The new detail takes over on the way down. */
  function rise(p, g) { shared.uAbove.value = g; if (!(g > 0)) return; const c = p.calm; for (const k in PAINTS) if (k !== 'photo') { const u = PAINTS[k].value; u.fromArray(u.toArray().map((v, i) => mix(v, c[k][i], g))); } for (const k in SHARES) SHARES[k].value = mix(SHARES[k].value, c[k], g); }
  /** One photographed sky, or two on the way between hours. */
  function underSky(p, a, b, f) { shared.uCloudMap.value = p.domes[a] ?? p.domes[0]; shared.uCloudMap2.value = p.domes[b] ?? p.domes[0]; shared.uDomes.value = a === b ? 0 : f; }

  async function show(p, signal) {
    const old = now, { meta, tex } = p, sky = { ...SKIES[meta.sky], ...meta.rich?.sky }, set = (u, a) => u.value.fromArray(a); now = null; old?.free();
    try {
      check(signal); const full = t => { t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; return t; };
      if (own.uDetail.value === flatStack) {
        const { stones: a, noise: c } = await shareds(quality.hd); check(signal);
        const d = full(new T.DataArrayTexture(null, a.w, a.h, a.n)), n = full(new T.DataTexture(null, c.w, c.h)); d.wrapS = d.wrapT = n.wrapS = n.wrapT = T.RepeatWrapping; d.anisotropy = aniso;
        try { await putNumbers(n, c.data, signal); await putNumbers(d, a.data, signal); } catch (e) { for (const t of [d, n]) t.dispose(); throw e; }
        own.uDetail.value = d; shared.uNoise.value = n;
      }
      if (meta.rich && own.uScan.value === flatStack) { const { stone: a, trees: b } = await scans(quality.hd), t = full(new T.DataArrayTexture(null, a.w, a.h, a.n)), l = full(new T.DataTexture(null, b.w, b.h)); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = l.anisotropy = aniso; try { await putNumbers(t, a.data, signal); await putNumbers(l, b.data, signal); } catch (e) { t.dispose(); l.dispose(); throw e; } own.uScan.value = t; grove = l; }
      if (!meta.rich && drawnTrees === blank) { const b = await sketches(), l = full(new T.DataTexture(null, b.w, b.h)); l.anisotropy = aniso; try { await putNumbers(l, b.data, signal); } catch (e) { l.dispose(); throw e; } drawnTrees = l; }
      if (meta.rich?.forest && wood === blank) { const b = await crowns(quality.hd), l = full(new T.DataTexture(null, b.w, b.h)); l.anisotropy = aniso; try { await putNumbers(l, b.data, signal); } catch (e) { l.dispose(); throw e; } wood = l; }
      own.uTrees.value = meta.rich?.forest ? wood : meta.rich ? grove : drawnTrees; { const f = meta.rich?.forest; own.uForest.value.set(f ? 1 : 0, f?.shore ?? 0, +(meta.rich?.country ?? 0), f?.litter ?? .7); set(own.uRock, f?.rock ?? [.30, .245, .185]); set(own.uFall, f?.far ?? [0, 0, 0]); }
      if (p.kind) { const { data, w, h } = p.kind, t = tex.kind = new T.DataTexture(data, w, h, T.RedFormat); t.unpackAlignment = 1; t.needsUpdate = true; renderer.initTexture(t); await pause(signal); } // read exactly, never blended
      if (p.paths) { const { data, w, h } = p.paths, t = tex.paths = new T.DataTexture(null, w, h, 1030 /* RGFormat, which the trimmed three.js does not name */); t.magFilter = t.minFilter = T.LinearFilter; t.unpackAlignment = 1; await putNumbers(t, data, signal, 2); p.paths = null; }
      if (p.night?.data) { const { data, w, h } = p.night, t = tex.night = new T.DataArrayTexture(null, w, h, 2); t.magFilter = t.minFilter = T.LinearFilter; await putNumbers(t, data, signal); p.night.data = null; }
      for (const k in p.pictures) { tex[k] = picture(p.pictures[k]); if (k.startsWith('dome')) tex[k].wrapS = T.RepeatWrapping; await putTiles(tex[k], p.pictures[k], signal); }
      await built; check(signal);

      shared.uSun.value.set(meta.sun[0], meta.sun[2], -meta.sun[1]); shared.uSize.value = meta.size_m;
      // trees and buildings take the light that was baked into the ground, warmed as in the pilot; older places fall back to the sky's own
      const l = meta.light, dir = l?.dir ?? meta.sun; shared.uLight.value.set(dir[0], dir[2], -dir[1]);
      set(shared.uCloudLit, sky.cloudLit); set(shared.uCloudDark, sky.cloudDark);
      p.moods = meta.spots.some(s => s.mood) ? meta.spots.map(s => moodOf({ ...sky, ...s.mood?.sky }, { ...l, ...s.mood?.light }, s.mood?.dome ?? 0)) : null; p.mood = p.moods?.[0] ?? moodOf(sky, l, 0); wear(p.mood); { const a = meta.rich?.above; shared.uAbove.value = 0; p.calm = a ? moodOf(SKIES[a.sky ?? meta.sky], a.light, 0) : null; if (a) own.uWas.value.forEach((v, i) => v.fromArray(a.was[i])); }
      own.uOpen.value = p.openWater ? 1 : 0; own.uCrown.value = p.trees && !p.city ? 1 : 0; own.uEdge.value = meta.far ? 0 : 1; own.uScale.value = p.path.scale; own.uFarSize.value = meta.far?.size_m ?? 1;
      own.uBox.value.set(meta.near?.x ?? 0, meta.near?.y ?? 0, meta.near?.size_m ?? 0); own.uWays.value.set(...meta.rich?.ways ?? [meta.near?.x ?? 0, meta.near?.y ?? 0, meta.near?.size_m ?? 1, meta.near?.size_m ?? 1]); { const q = meta.rich?.sharp; own.uSheet.value.set(q?.total ?? own.uWays.value.w, q?.zoom ?? 0); for (let i = 0; i < 4; i++) { const a = q?.at[i] ?? [0, 0, 0, 0, 0, 0]; own.uSharp.value[i].set(a[0], a[1], a[2], a[3]); own.uSharpAt.value[i].set(a[4], a[5]); } } own.uField.value.set(...meta.rich?.airfield ?? [0, 0, 0, 0]); { const [x, y, top, slope] = meta.rich?.mural ?? [0, 0, 0, 0]; own.uMural.value.set(x, y, top - meta.base_m, slope); } own.uRun.value.forEach((v, i) => v.set(...meta.rich?.runways?.[i] ?? [0, 0, 0, 0])); own.uJet.value = meta.trail?.kind === 'exhaust' ? 1 : 0;
      groundMap.value = p.tex.ground; farMap.value = p.tex.far ?? blank; own.uNear.value = p.tex.near ?? blank; own.uMask.value = p.tex.water ?? blank; own.uKind.value = p.tex.kind ?? blank; own.uPaths.value = p.tex.paths ?? blank; own.uRich.value = meta.rich ? 1 : 0; own.uWild.value = meta.rich?.wild ?? 0; own.uScrub.value = meta.rich?.scrub ?? 0; own.uGlass.value = meta.rich?.glass ?? 0; own.uWaves.value = meta.rich?.waves ?? 1; own.uApron.value.fromArray(meta.rich?.apron ?? [.70, 1.00, 1.50]); own.uNight.value = p.tex.night ?? flatStack; own.uNightBox.value.set(...p.night?.box ?? [0, 0, 0, 0]); shone = '';
      for (let i = 0; i < 4; i++) { const f = meta.rich?.pitches?.[i], a = (f?.[2] ?? 0) * Math.PI / 180; own.uPitch.value[i].set(f?.[0] ?? 0, f?.[1] ?? 0, Math.sin(a), Math.cos(a)); own.uPitchSize.value[i].set(f?.[3] ?? 0, f?.[4] ?? 0, f?.[5] ?? 9.144, f?.[6] ?? 0); } // the lines on fields of artificial turf
      for (let i = 0; i < 6; i++) { const f = meta.rich?.floods?.[i]; own.uShine.value[i].set(0, 0, 0); own.uFlood.value[i].set(f?.[0] ?? 0, -(f?.[1] ?? 0), f?.[2] ?? 0, f?.[3] ?? 0); own.uFloodLow.value[i].set(...(f?.slice(4, 7) ?? [0, 0, 0]), p.feet?.[i] ?? 0); own.uFloodHigh.value[i].set(...f?.slice(7, 10) ?? [0, 0, 0]); }
      own.uShore.value = meta.rich && meta.water ? 1 : 0; { const f = meta.rich?.surf; own.uSurf.value.set(...f?.from ?? [0, 0, 1, 0]); own.uSurfAt.value.set(...f?.breakers ?? [0, 0, 0, 1]); }
      for (const [k, m] of Object.entries(meshes)) m.geometry = k === 'sky' ? skyBall : p.geo[k] ?? empty; postU.uFilm.value = shared.uCam.value = p.tex.dome ? 1 : 0; shared.uCrisp.value = p.tex.dome ? meta.rich?.film ?? 1 : 0; overU.value = p.tex.dome ? 1.3 : bright ? 1 : .93; shared.uCloudMap.value = p.tex.dome ?? cloudMap.texture; p.domes = [p.tex.dome, p.tex.dome2, p.tex.dome3, p.tex.dome4]; if (p.tex.dome) underSky(p, p.mood.dome, p.mood.dome, 0);
      for (const [k, m] of Object.entries(casting)) { m.geometry = p.geo[k] ?? empty; m.visible = !!p.geo[k]; }
      now = p; await paintSky(sky, signal);
      shared.uEnv.value = envMap.texture; const names = Object.keys(casting).filter(k => casting[k].visible); shadedFor = -1; renderer.initRenderTarget(shadeNear); renderer.initRenderTarget(shadeAll);
      for (const [i, k] of names.entries()) { shadeFrom(shadeAll, shared.uToAll.value, 0, 0, meta.size_m * .72, p.highest, k, !i); await pace(signal); } shared.uShadeOn.value.set(0, quality.shadow);
      for (const [i, k] of names.entries()) { shadeSpot(p.path.spots[0], k, !i); await pace(signal); }
      // draw everything once, a surface at a time, so that nothing is left to do on the way down
      const close = { dive: 1, leg: 0, lift: 0, hold: 0 }; for (const k in meshes) if (meshes[k].geometry !== empty) { draw(close, 0, .016, k); await pace(signal); }
      if (meta.rich) for (const k of ['grass', 'hero']) if (p.geo[k + 0]) { draw(close, 0, .016, k); await pace(signal); } // what stands around the first spot; finish() sees to the others
      if (meta.water || p.geo.pools || meta.spots?.some(q => q.wet)) { draw(close, 0, .016, 'mirror'); await pause(signal); }
      if (quickly < 1) { renderer.initRenderTarget(quick); await pace(signal); }
      await settle(close, signal); fresh = true; blur = 0; drawn = '';
    } catch (e) { if (now === p) now = null; p.free(); throw e; }
  }

  /** What can wait until the place is on screen: what stands around the later spots, and what they reflect. The spot in view goes first, and a moving camera goes before all of it. */
  async function finish(signal) {
    const p = now; if (!p?.meta.rich) return; const spots = p.meta.spots.map((s, i) => i), mine = () => { check(signal); return now === p; };
    const calm = async () => { for (let i = 0; i < 24 && performance.now() - movedAt < 150; i++) await nextFrame(); await pause(signal); return mine(); }, nearest = list => list.splice(list.reduce((a, s, i) => Math.abs(s - spotNow + .1) < Math.abs(list[a] - spotNow + .1) ? i : a, 0), 1)[0];
    for (const left = spots.slice(1); left.length;) { const i = nearest(left); for (const k of ['grass', 'hero']) if (p.geo[k + i]) { if (!await calm()) return; warm(k, p.geo[k + i]); } }
    if (p.meta.rich.fireworks) {
      if (!await calm()) return; const sparks = fireworks({ scene, shared, own, place: p, isPhone: phone }); await Promise.all(sparks.meshes.slice(-3).map(m => renderer.compileAsync(m, cam, scene))); if (now !== p) return sparks.dispose(); p.sparks = sparks; drawn = '';
    }
    if (p.meta.rich.flights?.length) {
      const jets = p.jets = hangar({ scene, shared, own, place: p, isPhone: phone, seen: leg => { const { pos, quat } = p.path.at({ dive: 1, leg, lift: 0, hold: 0 }, 0, size), d = new T.Vector3(0, 0, -1).applyQuaternion(quat); return { x: pos.x / U, y: -pos.z / U, z: pos.y / U, yaw: Math.atan2(d.x, -d.z) }; }, get: async (at, as, signal) => { const r = await fetch(new URL(at, p.home), { signal, priority: 'low' }); if (!r.ok) throw new Error(`${at}: ${r.status}`); return r[as](); } });
      for (const f of p.meta.rich.flights) { if (!await calm()) return; const made = await jets.board(f, signal); if (!await calm()) return; await Promise.all(made.map(m => renderer.compileAsync(m, cam, scene))); if (!await calm()) return; for (const name in meshes) meshes[name].visible = false; for (const m of made) m.visible = true; faces.viewport.set(0, 0, 1, 1); faces.scissor.set(0, 0, 1, 1); faces.scissorTest = true; renderer.setRenderTarget(faces); renderer.render(scene, cam); renderer.setRenderTarget(null); jets.hide(); drawn = ''; }
    }
    if (p.tex.dome) for (const left = spots.filter(i => !p.meta.spots[i].sky); left.length;) if (!await lookAround(nearest(left), calm)) return;
  }
  /** Put a mesh on the graphics card by drawing it where nobody looks. */
  function warm(k, geometry) {
    for (const name in meshes) meshes[name].visible = name === k; meshes[k].geometry = geometry; faces.viewport.set(0, 0, 1, 1); faces.scissor.set(0, 0, 1, 1); faces.scissorTest = true; renderer.setRenderTarget(faces); renderer.render(scene, cam); renderer.setRenderTarget(null);
  }

  /** Find what this device can draw in time, before anyone is watching. */
  async function settle(s, signal) {
    for (let best = 1e9, i = 0; i < SLOW.tries; i++) { // the first one or two are slow on any machine: its graphics card is still waking up
      drawn = ''; const f = performance.now(); draw(s, i, .016); const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); const { port1, port2 } = new MessageChannel();
      while (!gone && sync && gl.getSyncParameter(sync, gl.SYNC_STATUS) !== gl.SIGNALED && performance.now() - f < 1000) await new Promise(r => { port1.onmessage = r; port2.postMessage(0); });
      port1.close(); gl.deleteSync(sync); best = Math.min(best, performance.now() - f); await pause(signal); if (best < SLOW.first) return;
      if (i % 3 === 2) { if (best > SLOW.hopeless || !lighten()) throw new Error('too slow'); best = 1e9; }
    }
  }

  /** Clouds and blurred reflections, painted once, in upright strips that widen as long as the device keeps up. */
  async function paintSky(sky, signal) {
    cloudU.uHeap.value = sky.clouds; cloudU.uThin.value = sky.thin; envU.uLand.value.fromArray(sky.shallow).lerp(shared.uMid.value, .25); const mirrored = async () => { renderer.setRenderTarget(envMap); renderer.render(envScene, flat); renderer.setRenderTarget(null); await pause(signal); }; if (shared.uCam.value) return mirrored();
    const { width: w, height: h } = cloudMap, rough = new T.WebGLRenderTarget(w, h, { depthBuffer: false, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); rough.scissorTest = true; settleU.uT.value = rough.texture;
    try {
      for (let x = 0, wide = w >> 5; x < w;) { rough.scissor.set(x, 0, wide, h); renderer.setRenderTarget(rough); renderer.render(cloudScene, flat); renderer.setRenderTarget(null); x += wide; wide = await pause(signal) > 1 ? Math.max(32, wide >> 1) : Math.min(w >> 3, wide * 2); }
      renderer.setRenderTarget(cloudMap); renderer.render(settleScene, flat); renderer.setRenderTarget(null); await pause(signal); await mirrored();
    } finally { rough.dispose(); }
  }
  /** What bronze, glass and wet stone at spot i reflect: the scene drawn four ways round from in front of it, and folded into one small picture of all directions. */
  async function lookAround(i, calm) { // the page draws its own frames in between, so each step sets what it needs and puts back what draw() leaves alone
    const { geo, tex, path } = now, spot = path.spots[i], to = target(256, 128, T.UnsignedByteType), on = shared.uShadeOn.value; to.texture.wrapS = T.RepeatWrapping;
    for (let k = 0; k < 4; k++) {
      if (!await calm()) { to.dispose(); return false; } const close = on.x; on.x = 0; // the shadows close by belong to the spot in view
      shared.uAbove.value = 0; if (now.moods) { const m = now.moods[i]; wear(m); underSky(now, m.dome, m.dome, 0); } else if (now.calm) wear(now.mood);
      shared.uSky.value = shared.uEx.value = own.uGrow.value = 1; own.uLow01.value = 1; own.uHero.value.w = own.uMirrorOn.value.x = own.uWall.value.w = 0; own.uReach.value.set(0, .001); shared.uEnv.value = envMap.texture;
      low.position.set(Math.sin(spot.yaw / 180 * Math.PI) * 3, .2, -Math.cos(spot.yaw / 180 * Math.PI) * 3).add(spot.pos).multiplyScalar(U); low.rotation.set(0, -k * Math.PI / 2, 0); low.updateMatrixWorld(); low.projectionMatrix.makePerspective(-.01, .01, .01, -.01, .01, 700, low.coordinateSystem); low.projectionMatrixInverse.copy(low.projectionMatrix).invert();
      for (const name in meshes) meshes[name].visible = ['sky', 'ground', 'far', 'solid', 'trees', 'water', 'pools'].includes(name) && meshes[name].geometry !== empty; if (geo.trees) geo.trees.instanceCount = now.trees.near; if (geo.solid) geo.solid.setDrawRange(0, Infinity);
      faces.viewport.set(k * 144, 0, 144, 144); faces.scissor.set(k * 144, 0, 144, 144); faces.scissorTest = true; renderer.setRenderTarget(faces); renderer.clear(); renderer.render(scene, low); renderer.setRenderTarget(null); own.uReach.value.set(...LOOK.detail); on.x = close;
    }
    if (!await calm()) { to.dispose(); return false; } renderer.setRenderTarget(to); renderer.render(probeScene, flat); renderer.setRenderTarget(null); tex['around' + i] = to; drawn = ''; return true;
  }
  /** Shadows over a square of ground, r metres each way. The sun never moves within a place, so this runs once for each square. only: one kind of thing at a time, the first of them on a clean sheet. */
  function shadeFrom(map, to, x, y, r, high, only, first = true) {
    const s = r * U, c = tmp.set(x * U, high * .4 * U, -y * U), reach = 60 + s * 2; sunCam.left = sunCam.bottom = -s; sunCam.right = sunCam.top = s; sunCam.near = 1; sunCam.far = reach * 2; sunCam.updateProjectionMatrix();
    sunCam.position.copy(shared.uLight.value).normalize().multiplyScalar(reach).add(c); sunCam.up.set(0, 1, 0); if (shared.uLight.value.y > .99) sunCam.up.set(0, 0, 1); sunCam.lookAt(c); sunCam.updateMatrixWorld();
    if (casting.trees.visible) casting.trees.geometry.instanceCount = now.trees.near; if (casting.solid.visible) casting.solid.geometry.setDrawRange(0, Infinity);
    const all = Object.entries(casting).filter(([, m]) => m.visible); for (const [k, m] of all) m.visible = !only || k === only;
    renderer.setRenderTarget(map); if (first) renderer.clear(); renderer.autoClear = false; renderer.render(casters, sunCam); renderer.autoClear = true; renderer.setRenderTarget(null); for (const [, m] of all) m.visible = true;
    to.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(sunCam.projectionMatrix).multiply(sunCam.matrixWorldInverse).multiply(m4.makeScale(U, U, U));
  }

  const shadeSpot = (spot, only, first) => { shadedFor = spot; shadeFrom(shadeNear, shared.uToNear.value, spot.x + Math.sin(spot.yaw / 180 * Math.PI) * 250, spot.y + Math.cos(spot.yaw / 180 * Math.PI) * 250, 800, spot.pos.y, only, first); shared.uShadeOn.value.x = 1; };

  /* ---------- drawing ---------- */
  const lastPos = new T.Vector3(), lastQ = new T.Quaternion(), tmp = new T.Vector3(), m4 = new T.Matrix4(), plane = new T.Vector4(), corner = new T.Vector4(), up = new T.Vector3(0, 1, 0), side = new T.Vector3(); let shadedFor = -1, blur = 0, fresh = true, drawn = '', movedAt = 0, spotNow = 0, rough = false, roaming = false; // rough: the last picture was drawn quickly, so a sharp one must follow; roaming: aircraft still drift by themselves
  /**
   * s: dive, lift 0..1; leg 0..spots-1; end, the spot to lift out from (default the last); hold 0..1 while a photo covers the scene; fade 1 shown, 0 dark (default 1).
   * Returns true while something is still settling. The same state twice draws nothing.
   * only: the name of one surface, or 'mirror', to draw nothing else; show() warms up with it.
   */
  function draw(s, turn, dt, only) {
    if (!now) return false;
    const { path, meta } = now, fade = s.fade ?? 1, spins = s.lift > 0 || !(s.leg > 0) && s.dive < 1, key = [s.dive, s.leg, s.hop, s.lift, s.hold, fade, spins ? turn : 0].join();
    const flying = !only && !(s.lift > 0) && s.dive >= 1 && !!now.jets?.near(s.leg) && s.hold < .9;
    const sparks = !only && now.sparks, seen = sparks ? smooth(.80, .92, s.dive) * (1 - smooth(.12, .3, s.lift ?? 0)) : 0, bursting = seen > 0 && sparks.play(key, dt, s.hold, seen), flash = bursting ? sparks.light.clone().multiplyScalar(seen) : null; if (sparks && !seen) sparks.hide(); // fireworks only near the spot they were seen from
    if (key === drawn && !blur && !only && !rough && !(flying && roaming) && !bursting) return false; drawn = key; const timed = startTimer();
    renderer.info.reset(); const pose = path.at(s, turn, size), scale = path.scale;
    cam.position.copy(pose.pos); cam.quaternion.copy(pose.quat); cam.updateMatrixWorld();
    // an off-center lens, so the picture lines up with where the photo sits on screen. At street level it also has to focus closer, and from high up it must start farther out, or depth is too coarse to keep the sea bed under the water
    const here = path.spots[pose.spot ?? 0], deck = here.deck ? Math.hypot(pose.pos.x - here.pos.x * U, pose.pos.y - here.pos.y * U, pose.pos.z - here.pos.z * U) / U : 1e9; // deck: he stands on something built high above the ground or the sea bed
    const { vw, ch } = size, above = Math.min(path.clearance(), 1.6 + Math.max(0, deck - 4) * .5), n = Math.max(clamp(above * .4 * U, .006, .04), (above - 150) * .1 * U), k = pose.k * n;
    cam.projectionMatrix.makePerspective(-pose.cx * k, (vw - pose.cx) * k, pose.cy * k, -(ch - pose.cy) * k, n, Math.max(700, own.uFarSize.value * U * 1.5), cam.coordinateSystem);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();

    // blur grows with how fast the ground is passing, only in a fast scroll or a jump, and is gone soon after
    const moved = fresh ? 0 : lastPos.distanceTo(pose.pos) / Math.max(.6 * scale, pose.pos.y + .5 * scale) / dt, turned = fresh ? 0 : lastQ.angleTo(pose.quat) / dt;
    const want = s.hold > .5 ? 0 : LOOK.blurMax * clamp((Math.max(moved, turned * 4) - LOOK.blurFrom) / (LOOK.blurFull - LOOK.blurFrom), 0, 1); blur += (want - blur) * (1 - Math.exp(-dt * (want > blur ? 10 : 25))); if (blur < .0015) blur = 0;
    tmp.copy(pose.pos).sub(lastPos); if (!fresh && tmp.lengthSq() > 1e-10) { tmp.normalize().multiplyScalar(50).add(pose.pos).project(cam); if (Math.abs(tmp.z) < 1) postU.uC.value.set(clamp(tmp.x * .5 + .5, -.2, 1.2), clamp(tmp.y * .5 + .5, -.2, 1.2)); else postU.uC.value.set(.5, .5); }
    lastPos.copy(pose.pos); lastQ.copy(pose.quat); fresh = false; spotNow = pose.spot ?? 0; if (!spins && moved) movedAt = performance.now();

    rough = !only && quickly < 1 && Math.max(moved, turned * 4) > PACE.quickFrom; const to = rough ? quick : rt; own.uRes.value.set(to.width, to.height); postU.uT.value = brightU.uT.value = to.texture; if (quality.nooks) nookU.uD.value = to.depthTexture;

    if (now.moods) { const last = now.moods.length - 1, [from, to, t] = s.hop ?? [Math.min(Math.floor(s.leg), last), Math.min(Math.floor(s.leg) + 1, last), s.leg % 1], a = now.moods[from], b = now.moods[to] ?? a, f = smooth(.2, .85, t); wear(a, b, f); if (now.tex.dome) underSky(now, a.dome, b.dome, f); } else if (now.calm) wear(now.mood);
    const from = Math.max(meta.rich?.above?.from ?? 100, path.aloft * 1.25), risen = now.calm ? Math.max(1 - smooth(.2, .7, pose.sky), smooth(0, 1, Math.log(Math.max(path.height(), 1) / from) / Math.log(meta.sky === 'night' ? 9 : 3.5)) * (meta.rich.above.down ? smooth(.28, .5, -tmp.set(0, 0, -1).applyQuaternion(pose.quat).y) : 1)) : 0; // down: only while looking down, for mountains whose woods would look bare from the side
    rise(now, risen); postU.uCalm.value = risen;
    shared.uSky.value = pose.sky; shared.uEx.value = pose.ex; own.uGrow.value = pose.trees; own.uLow01.value = clamp((25 - above) / 15); // near the ground, below any drone
    own.uA.value = pose.mark; own.uPx.value = dpr * (rough ? quickly : 1) * (vw < 700 ? .6 : 1); own.uTrailA.value = pose.trail ?? 0; own.uZoom.value.set(cam.projectionMatrix.elements[0], cam.projectionMatrix.elements[5]);
    const spot = path.spots[pose.spot ?? 0]; if (shadedFor !== spot && pose.sky > .3) shadeSpot(spot);
    if (now.night?.lamps.length) shine(now.night.lamps, pose);
    const { geo } = now, around = pose.spot ?? 0, away = Math.hypot(pose.pos.x - spot.pos.x * U, pose.pos.z - spot.pos.z * U, pose.pos.y - spot.pos.y * U) / U, by = can.near && pose.trees > .5 ? 1 - smooth(LOOK.heroReach * .45, LOOK.heroReach, away) : 0; own.uHero.value.set(spot.pos.x, spot.pos.z, now.reach?.[around] ?? 0, geo['hero' + around] ? by : 0); { const c = shared.uSunC.value; postU.uPunch.value = (meta.rich ? meta.rich.film ?? 1 : 0) * mix(.3, 1, smooth(.15, 1, Math.max(c.x, c.y, c.z))) * (1 - risen); } postU.uExpose.value = mix(1, spot.expose ?? 1, pose.sky > .9 && meta.rich ? 1 - smooth(4, 70, away) : 0); own.uHeroWay.value.set(Math.sin(spot.yaw / 180 * Math.PI), -Math.cos(spot.yaw / 180 * Math.PI));
    for (const k of ['grass', 'hero']) meshes[k].geometry = geo[k + around] ?? empty;
    const on = { sky: true, ground: true, cut: pose.sky < .5, water: meta.water, pools: geo.pools, solid: geo.solid, trees: geo.trees && pose.trees > .01, bulbs: geo.bulbs && pose.sky > .3, grass: by > .01 && geo['grass' + around], hero: by > .01 && geo['hero' + around], far: geo.far && pose.sky > .34, trail: geo.trail && pose.trail > .01, dots: pose.mark > .01, stems: pose.mark > .01 }; if (only && only !== 'mirror') for (const k in meshes) on[k] = k === only && (on[k] || !/grass|hero/.test(k));
    const level = spot.mirror === undefined ? 0 : spot.mirror - meta.base_m, high = pose.pos.y / U / pose.ex - level, wet = (meta.water || geo.pools) && pose.sky > .5 && can.mirror ? (1 - smooth(...spot.mirrorBelow ?? LOOK.mirrorBelow, high)) * (high > .1 ? 1 : 0) * (pose.level ?? 1) : 0; own.uMirrorOn.value.set(0, level); own.uStreak.value = spot.streaks ?? 0;
    if (flash) shared.uAmbC.value.add(flash); // bursts light the ground and what stands on it
    const walls = pose.sky > .9 && geo.solid && can.mirror ? (pose.ends ?? []).flatMap(i => { const q = path.spots[i], w = q.wall; return w ? (w[0].length ? w : [w]).map(l => [q, toWall(l, pose.pos.x / U, -pose.pos.z / U), l]) : []; }).sort((p, q) => p[1] - q[1]) : [], [walled, off, line] = walls[0] ?? []; // one mirror at a time: the nearest wall, softly handed over where two meet
    const wall = walled && (wet < .01 || spot === walled || walled.via) ? (1 - smooth(14, 30, off)) * (walls[1] ? smooth(0, 1, walls[1][1] - off) : 1) : 0; own.uWall.value.w = 0; own.uWet.value.x = 0; if (now.tex.dome) shared.uEnv.value = (now.tex['around' + around] ?? envMap).texture; // a polished wall takes the place of the water at its spot
    if (wall > .01 && s.hold < .98 && !only) { const [x0, y0, x1, y1] = line, l = Math.hypot(x1 - x0, y1 - y0), nx = (y1 - y0) / l, nz = (x1 - x0) / l; side.set(nx, 0, nz); reflect(x0 * nx - y0 * nz, on, side); own.uWall.value.set(nx, nz, x0 * nx - y0 * nz, wall); }
    else if (only ? only === 'mirror' && (meta.water || geo.pools) : wet > .01 && s.hold < .98) { reflect(level, on); own.uMirrorOn.value.x = wet; }
    else if (pose.sky > .9 && can.mirror && (only ? only === 'mirror' : s.hold < .98)) { // a street that is wet, or worn smooth, mirrors what stands on it
      const [q, k] = streets(pose, only ? spot : null); if (k > .01) { const h = q.wet[0] - meta.base_m; reflect(h, on, up, true); own.uWet.value.set(q.wet[1] * k, h, q.wet[2] ?? 1); } }
    for (const name in meshes) meshes[name].visible = !!on[name];
    if (geo.trees) geo.trees.instanceCount = can.farTrees ? now.trees.all : now.trees.near; if (geo.solid) geo.solid.setDrawRange(0, Infinity);
    const glow = can.glow && LOOK.glow > 0 && pose.sky > .3 && s.hold < .5;
    if (flying) roaming = now.jets.fly(s.leg, s.hold, dt, cam, performance.now() / 1000); else if (!only && pose.sky > .3) now.jets?.rest(Math.max(0, s.leg)); else now.jets?.hide();
    postU.uBlur.value = blur; postU.uSoft.value = s.hold * LOOK.holdBlur; postU.uDim.value = mix(1, LOOK.holdLight, s.hold); postU.uFade.value = fade; postU.uGlowOn.value = glow ? LOOK.glow * pose.sky * (1 - s.hold * 2) : 0;
    const nooks = can.nooks && meta.rich && pose.sky > .6 && s.hold < .9; postU.uNooks.value = nooks ? smooth(.6, .9, pose.sky) * (1 - s.hold) : 0;
    renderer.setRenderTarget(to); renderer.render(scene, cam);
    if (nooks) { nookU.uBack.value.copy(cam.projectionMatrixInverse); const e = cam.projectionMatrix.elements; nookU.uView.value.set(e[0], e[5], e[8], e[9]); nookU.uPart.value.set(nookMap.width, nookMap.height); renderer.setRenderTarget(nookMap); renderer.render(nookScene, flat); }
    if (glow) { renderer.setRenderTarget(glowMap); renderer.render(brightScene, flat); } renderer.setRenderTarget(null); renderer.render(post, flat); if (timed) gl.endQuery(timer.TIME_ELAPSED_EXT);
    if (flash) shared.uAmbC.value.sub(flash);
    now.jets?.hide(); // the mirrors and the shadows do not see them
    return blur > 0 || rough || bursting || flying && roaming && s.hold < .5;
  }
  let query = null, cost = 0, slow = 0, hot = 0; // cost: milliseconds the graphics card spent on a recent frame, where the browser tells
  function startTimer() {
    if (!timer || query && !gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE)) return false;
    if (query) { if (!gl.getParameter(timer.GPU_DISJOINT_EXT)) cost = gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(query); }
    gl.beginQuery(timer.TIME_ELAPSED_EXT, query = gl.createQuery()); return true;
  }
  /** The nearest lamps before the camera also shine back from the street. Each fades out before another takes its place. */
  let shone = ''; const ahead = new T.Vector3();
  function shine(lamps, { pos, quat }) {
    const key = [pos.x, pos.y, pos.z, quat.x, quat.y].map(v => v.toFixed(4)).join(); if (key === shone) return; shone = key; const n = phone ? 3 : 6, best = []; ahead.set(0, 0, -1).applyQuaternion(quat); const x = pos.x / U, y = pos.y / U, z = pos.z / U;
    for (let i = 0; i < lamps.length; i += 6) { const dx = lamps[i] - x, dz = lamps[i + 2] - z, d = Math.hypot(dx, dz), off = d - (dx * ahead.x + dz * ahead.z), far = d + off * 1.5; if (d < 160 && (best.length <= n || far < best[n][0])) { best.push([far, i]); best.sort((a, b) => a[0] - b[0]); if (best.length > n + 1) best.pop(); } }
    const last = best[n]?.[0] ?? 1e9; for (let k = 0; k < 6; k++) { const [far, i] = (k < n && best[k]) || [], on = far === undefined ? 0 : (1 - smooth(last * .8, last, far)) * (1 - smooth(110, 160, far)); own.uShineAt.value[k].set(lamps[i] ?? 0, lamps[i + 1] ?? 0, lamps[i + 2] ?? 0, on); own.uShine.value[k].set(lamps[i + 3] ?? 0, lamps[i + 4] ?? 0, lamps[i + 5] ?? 0); }
  }
  /** Metres on the map from a point to an upright wall. */
  const toWall = ([x0, y0, x1, y1], x, y) => { const u = x1 - x0, v = y1 - y0, t = clamp(((x - x0) * u + (y - y0) * v) / (u * u + v * v)); return Math.hypot(x - x0 - u * t, y - y0 - v * t); };
  /** Call after each frame with the seconds it took. Lightens the scene when frames keep running slow. Returns true: fine, 'lighter': the canvas needs drawing again, false: nothing left to give up. */
  function keepUp(dt) {
    if (quickly < 1 && quickly > SLOW.quick && cost > SLOW.heavy && (hot += dt) > SLOW.heat) { quickly = SLOW.quick; resize(size); return 'lighter'; }
    slow = dt > SLOW.frame ? slow + 1 : dt > SLOW.late && cost > SLOW.cost ? slow + 2 : Math.max(0, slow - .5); if (slow <= SLOW.patience) return true;
    slow = 0; return lighten() ? 'lighter' : false;
  }
  /** Draw the scene as a mirror sees it: water at height h from below, upside down, with everything under the water cut off, or an upright wall from behind, h metres along its direction n. */
  /** The wet street the camera stands on, and how strongly it shows. */
  const streets = (pose, sure) => (sure ? [sure] : (pose.ends ?? [pose.spot ?? 0]).map(i => now.path.spots[i])).reduce((best, q) => { if (!q?.wet) return best; const h = pose.pos.y / U - (q.wet[0] - now.meta.base_m), k = h < .2 ? 0 : (1 - smooth(8, 20, h)) * (1 - smooth(60, 130, Math.hypot(pose.pos.x - q.pos.x * U, pose.pos.z - q.pos.z * U) / U)); return k > best[1] ? [q, k] : best; }, [null, 0]);
  function reflect(h, on, n = up, street = false) {
    h *= U; const wall = n !== up;
    const { mirror: q } = quality, e = low.matrixWorld.copy(cam.matrixWorld).elements; // reflected left to right as it was, with up turned over, so that it is still an ordinary camera
    if (wall) for (let c = 0; c < 4; c++) { const o = c * 4, t = 2 * (e[o] * n.x + e[o + 2] * n.z - (c === 3 ? h : 0)); e[o] -= t * n.x; e[o + 2] -= t * n.z; if (!c) { e[0] = -e[0]; e[1] = -e[1]; e[2] = -e[2]; } } // the same for a wall, with left turned to right
    else { e[1] = -e[1]; e[4] = -e[4]; e[6] = -e[6]; e[9] = -e[9]; e[13] = 2 * h - e[13]; } low.matrixWorld.decompose(low.position, low.quaternion, low.scale); low.updateMatrixWorld();
    const p = low.projectionMatrix.copy(cam.projectionMatrix).elements; if (wall) p[8] = -p[8]; else p[9] = -p[9];
    // tilt the near side of the view to lie along the water (E. Lengyel, Oblique View Frustum Depth Projection and Clipping)
    plane.set(n.x, n.y, n.z, -h + (wall ? -.0004 : .002)).applyMatrix4(m4.copy(low.matrixWorld).transpose());
    corner.set((Math.sign(plane.x) + p[8]) / p[0], (Math.sign(plane.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]); plane.multiplyScalar(2 / plane.dot(corner)); p[2] = plane.x; p[6] = plane.y; p[10] = plane.z + 1; p[14] = plane.w;
    low.projectionMatrixInverse.copy(low.projectionMatrix).invert();
    const { geo } = now, some = street ? 1 : now.meta.rich ? Math.max(q.trees, .35) : q.trees, show = { sky: true, ground: true, far: on.far, solid: on.solid && q.buildings, trees: on.trees && some, bulbs: on.bulbs }; for (const name in meshes) meshes[name].visible = !!show[name];
    if (!wall) meshes.ground.geometry = geo.groundLow; if (show.solid) geo.solid.setDrawRange(0, wall || street ? Infinity : now.solid.upTo(q.buildings)); if (wall && geo.trees) meshes.trees.visible = true; if (geo.trees) geo.trees.instanceCount = wall ? now.trees.near : Math.round(now.trees.all * some); own.uReach.value.set(0, .001); // no close-up ground
    const rest = renderer.getClearAlpha(); if (now.meta.rich) renderer.setClearColor(0x4a4a34, 1); // a bank seen from under its edge is grass, not a black hole
    own.uMirror.value = blank; renderer.setRenderTarget(mirror); renderer.clear(); renderer.render(scene, low); own.uMirror.value = mirror.texture; renderer.setClearColor(0, rest); meshes.ground.geometry = geo.ground; own.uReach.value.set(...LOOK.detail);
  }
  function resize(b) {
    size = b; dpr = Math.min(devicePixelRatio || 1, dprCap); renderer.setPixelRatio(dpr); renderer.setSize(b.vw, b.ch, false); drawn = '';
    const w = renderer.domElement.width, h = renderer.domElement.height; rt.setSize(w, h); if (quickly < 1) quick.setSize(Math.round(w * quickly), Math.round(h * quickly)); postU.uRes.value.set(w, h); own.uRes.value.set(w, h); nookMap.setSize(Math.max(1, w >> 1), Math.max(1, h >> 1)); glowMap.setSize(Math.max(1, w >> 2), Math.max(1, h >> 2)); mirror.setSize(Math.max(1, Math.round(w * quality.mirror.scale)), Math.max(1, Math.round(h * quality.mirror.scale)));
  }
  /** Called when frames run slow. Gives up the least missed thing first; returns false when there is nothing left. */
  function lighten() {
    drawn = ''; const next = ['nooks', 'glow', 'mirror', 'near', 'farTrees'].find(k => can[k] && (k !== 'near' && k !== 'nooks' || now?.meta.rich) && (k !== 'mirror' || now?.meta.water || now?.geo.pools || now?.meta.spots?.some(q => q.wet)) && (k !== 'farTrees' || now?.trees && now.trees.near < now.trees.all));
    if (next) { can[next] = false; return true; }
    if (dprCap <= SLOW.dprFloor) return false;
    dprCap = Math.max(SLOW.dprFloor, dprCap * SLOW.dprStep); resize(size); return true;
  }
  function dispose() {
    if (gone) return; gone = true; now?.free(); now = null;
    for (const m of Object.values(meshes)) m.material.dispose();
    for (const m of Object.values(casting)) m.material.dispose(); for (const x of [cloudScene, settleScene, envScene, probeScene, nookScene, brightScene, post]) for (const q of x.children) { q.geometry.dispose(); q.material.dispose(); }
    for (const x of [skyBall, corners, empty, shared.uNoise.value, blank, flatStack, own.uDetail.value, own.uScan.value, drawnTrees, grove, wood, rt, quick, mirror, glowMap, nookMap, cloudMap, envMap, faces, shadeNear, shadeAll, shadeNear.depthTexture, shadeAll.depthTexture, renderer]) x.dispose();
  }
  resize(box);
  return { get quickly() { return quickly; }, get rough() { return rough; }, load, ahead: (url, signal) => fetchAhead(url, signal, quality.hd), show, finish, draw, resize, lighten, keepUp, dispose, renderer, can, bright, phone, pause, putTiles, picture, get cost() { return cost; }, get place() { return now; } };
}
