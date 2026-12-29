// The home page's way out: the cover photo closes onto the place it shows, the camera lifts out of that place, and keeps going
// until the block is one light on a dark relief map of the country, among a light for every other place.
//
//   const atlas = createAtlas({ canvas, section, pin, img, copy, block, map, lights, place: 'loc/cr24/', data: 'loc/atlas/', still });
//
// section: the tall part of the page, pin: what sticks to the screen in it, img: the cover photo filling the pin (object-fit: cover).
// copy, block, map: the words over the photo, over the block and over the map. lights: [{ id, el }], a link for each light, placed here.
// still(why): called when this device ends up without 3D. <html> gets the class atlas-live while the 3D is on screen.
//
// The place itself is drawn by scene.js, unchanged. Only its camera path is wrapped, so that it can go on past the overview, and the map is drawn over it with
// a square left open for the block. Both use one camera, so the block sits in the map at its true size and place.
import * as T from './three.r187.min.js';
import { createStage } from './scene.js';
import { SLOW } from './settings.js';
const { PI } = Math, rad = d => d * PI / 180, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); }, over = (a, b, v) => clamp((v - a) / (b - a));
const root = document.documentElement, KM = 10, R = 6371, LENS = .61; // 1 km is 10 scene units

/** Where the scroll is, in screen heights from the top of the section. The section is 5.8 screens tall. */
export const STEPS = { words: [.02, .42], close: [.10, .85], lift: [.66, 2.45], name: [2.1, 2.45], out: [2.75, 4.35], lights: [4.05, 4.35] };
/** The view of the whole map, for each shape of screen: heading and tilt. Upright phones look north-west, so that the far coast recedes up the screen
    and the towns close together in the east get the room. How far out it sits follows from fitting every light and its name on the screen. */
export const VIEWS = { wide: { heading: -4, tilt: 58 }, tall: { heading: -34, tilt: 54 }, low: { heading: -4, tilt: 38 } }; // low: a phone on its side
/** Which side of its light a name stands on: left, right, top or bottom. */
const SIDE = { wide: { lexington: 'l', indianapolis: 'l', chicago: 'l', huntsville: 'l', smokies: 'b', washington: 't' }, tall: { lexington: 'l', indianapolis: 'l', chicago: 'l', huntsville: 'l', smokies: 'b', washington: 't', 'pax-river': 'b' }, low: { lexington: 'l', indianapolis: 'l', chicago: 'l', huntsville: 'l', smokies: 'b', washington: 't' } };
export const shapeOf = (w, h) => w < h ? 'tall' : h < 500 ? 'low' : 'wide';

/** Km on the map to the scene: the map is wrapped onto the round Earth, with the block on top of it. */
function onEarth([x, y], out = new T.Vector3()) {
  const rho = Math.hypot(x, y), c = 2 * Math.asin(rho / 2 / R), s = rho ? Math.sin(c) / rho : 1 / R;
  return out.set(x * s * R, (Math.cos(c) - 1) * R, -y * s * R).multiplyScalar(KM);
}

const VERT = /* glsl */`uniform sampler2D uH; uniform vec4 uBox; uniform float uEx, uRaise; out vec2 vM; out float vFace;
  void main() { vM = position.xy; float rho = length(vM), c = 2. * asin(rho / 2. / ${R}.), s = rho > 0. ? sin(c) / rho : 1. / ${R}.;
    vec3 n = vec3(vM.x * s, cos(c), -vM.y * s); float h = texture(uH, (vM - uBox.xy) / (uBox.zw - uBox.xy)).r * 255. / 4.; h = h * h / 1000.;
    vec3 p = (n * (${R}. + h * uEx) - vec3(0., ${R}., 0.)) * ${KM}. + vec3(0., uRaise, 0.);
    vFace = dot(n, normalize(cameraPosition - p)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`;
const frag = n => /* glsl */`precision highp float; in vec2 vM; in float vFace; out vec4 outC;
  uniform sampler2D uWide, uEast, uNear; uniform vec4 uBox, uBoxE, uBoxN; uniform vec2 uRes, uL[${n}]; uniform float uA, uHole, uGlow, uReach, uFar, uClose;
  vec4 part(sampler2D t, vec4 b) { vec2 u = (vM - b.xy) / (b.zw - b.xy), e = min(u, 1. - u); return vec4(texture(t, clamp(u, 0., 1.)).rgb, smoothstep(0., .12, min(e.x, e.y))); }
  void main() {
    vec4 w = part(uWide, uBox), e = part(uEast, uBoxE), d = part(uNear, uBoxN); vec3 c = mix(mix(w.rgb, e.rgb, e.a), d.rgb, d.a * uClose) * .5; c = pow(c, vec3(mix(.86, 1., uFar))) * mix(vec3(.62), 1. + c * 3.6, uFar);
    float light = 0.; for (int i = 0; i < ${n}; i++) { float r = length(vM - uL[i]) / uReach; light += exp(-r * r * 3.) + .30 * exp(-r * r * .35); }
    c += vec3(1., .72, .42) * light * uGlow * (.03 + c * .9);
    vec3 night = vec3(.024, .029, .038);
    c = mix(night, c, smoothstep(.02, .30, vFace) * w.a);
    vec2 q = gl_FragCoord.xy / uRes - .5; c *= 1. - dot(q, q) * .55;
    float hole = uHole * smoothstep(5.03, 4.90, max(abs(vM.x), abs(vM.y)));  // the block is 10 km across
    outC = vec4(c + (fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) - .5) / 255., uA * (1. - hole)); }`;
const NIGHT = { vertexShader: 'void main() { gl_Position = vec4(position.xy, .99999, 1.); }',
  fragmentShader: 'precision highp float; uniform float uA; uniform vec2 uRes; out vec4 outC; void main() { vec2 q = gl_FragCoord.xy / uRes - .5; outC = vec4(vec3(.024, .029, .038) * (1. - dot(q, q) * .55), uA); }' };

/** The map, drawn with a renderer that is already there. */
async function readMap(url, renderer, signal) {
  const base = new URL(url, location.href), get = async (f, as) => { const r = await fetch(new URL(f, base), { signal }); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r[as](); };
  const meta = await get('atlas.json', 'json'), pics = await Promise.all([...meta.layers, meta.height].map(async l => createImageBitmap(await get(l.file, 'blob'), { imageOrientation: 'flipY', colorSpaceConversion: 'none' })));
  const tex = pics.map((p, i) => { const t = new T.Texture(p); t.flipY = false; t.colorSpace = T.NoColorSpace; t.magFilter = T.LinearFilter; t.generateMipmaps = i < 3; t.minFilter = i < 3 ? T.LinearMipmapLinearFilter : T.LinearFilter; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t; });
  const [x0, y0, x1, y1] = meta.layers[0].box, nx = 236, ny = 188, pos = new Float32Array((nx + 1) * (ny + 1) * 3), idx = new Uint32Array(nx * ny * 6);
  for (let j = 0, o = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { pos[o++] = mix(x0, x1, i / nx); pos[o++] = mix(y0, y1, j / ny); o++; }
  for (let j = 0, o = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; idx.set([a, a + 1, b, a + 1, b + 1, b], o); o += 6; }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setIndex(new T.BufferAttribute(idx, 1));
  const val = value => ({ value }), box = i => val(new T.Vector4(...meta.layers[i].box)), n = meta.lights.length;
  const u = { uWide: val(tex[0]), uEast: val(tex[1]), uNear: val(tex[2]), uH: val(tex[3]), uBox: box(0), uBoxE: box(1), uBoxN: box(2), uL: val(meta.lights.map(l => new T.Vector2(l.x, l.y))), uRes: val(new T.Vector2()), uA: val(0), uHole: val(1), uGlow: val(0), uReach: val(60), uFar: val(0), uClose: val(1), uEx: val(0), uRaise: val(0) };
  const mat = o => new T.ShaderMaterial({ glslVersion: T.GLSL3, transparent: true, ...o }), scene = new T.Scene();
  const night = new T.Mesh(new T.PlaneGeometry(2, 2), mat({ ...NIGHT, uniforms: { uA: u.uA, uRes: u.uRes }, depthWrite: false })), land = new T.Mesh(g, mat({ vertexShader: VERT, fragmentShader: frag(n), uniforms: u }));
  night.renderOrder = 1; /* after the land, and only where there is none: the opening for the block counts as land */ night.frustumCulled = land.frustumCulled = false; scene.add(night); scene.add(land);
  return { meta, u, scene, free() { g.dispose(); night.geometry.dispose(); night.material.dispose(); land.material.dispose(); for (const t of tex) t.dispose(); for (const p of pics) p.close(); } };
}

export function createAtlas({ canvas, section, pin, img, copy, block, map, lights, place, data, still }) {
  const job = new AbortController(), cam = new T.PerspectiveCamera(), FAR = 400, at = new T.Vector3(), aim = new T.Vector3(), home = new T.Vector3(), v = new T.Vector3(), m4 = new T.Matrix4(), UP = new T.Vector3(0, 1, 0);
  let stage = null, land = null, box = null, ready = false, gone = false, raf = 0, last = 0, ys = 0, turn = 0, slow = 0, tick = 0, shown = null, waited = 0, way = null, view = null;

  function measure() {
    const r = section.getBoundingClientRect(), vw = pin.clientWidth, ch = pin.offsetHeight, ar = img.naturalWidth / img.naturalHeight || 16 / 9, w = Math.max(vw, ch * ar), [px, py] = getComputedStyle(img).objectPosition.split(' ').map(s => parseFloat(s) / 100);
    const vh = copy.parentElement.offsetHeight; // the part of the screen that is always in view; the pin may run on under a phone's toolbar
    box = { vw, vh, ch, top: r.top + scrollY, photo: { x: (vw - w) * px + w / 2, y: (ch - w / ar) * py + w / ar / 2, w, h: w / ar } }; stage?.resize(box); shown = view = null;
  }
  const stateAt = y => { const t = (y - box.top) / box.vh, S = STEPS, on = k => over(...S[k], t); return { t, words: 1 - smooth(...S.words, t), open: 1 - on('close'), dive: 1 - on('lift'), name: smooth(...S.name, t) * (1 - smooth(S.out[0], S.out[0] + .35, t)), out: on('out'), lights: smooth(...S.lights, t) }; };

  /** Point the camera: from the way out's start (e = 0) to the whole map (e = 1). */
  function aimCamera(e, V) {
    const { vw, vh } = box, az1 = rad(180 + V.heading), D = way.d * Math.pow(V.km * KM / way.d, e), far = (D - way.d) / (V.km * KM - way.d);
    const az = way.az + Math.atan2(Math.sin(az1 - way.az), Math.cos(az1 - way.az)) * smooth(0, .92, e), el = mix(way.el, rad(V.tilt), smooth(0, 1, e));
    aim.copy(home).lerp(onEarth(V.at, v), far); at.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).multiplyScalar(D).add(aim);
    cam.position.copy(at); cam.quaternion.setFromRotationMatrix(m4.lookAt(at, aim, UP)); cam.updateMatrixWorld();
    const k = Math.exp(mix(Math.log(way.k), Math.log(LENS / Math.max(vw * .62, vh)), e)), cx = mix(way.cx, vw / 2, e), cy = mix(way.cy, vh / 2, e), n = D * .04;
    cam.projectionMatrix.makePerspective(-cx * k * n, (vw - cx) * k * n, cy * k * n, -(box.ch - cy) * k * n, n, D * 12, cam.coordinateSystem); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    return { D, k, cx, cy };
  }
  /** How far out, and over what, the last view sits: every light and its name on the screen, clear of the top bar and the words below. */
  function fitMap() {
    const { vw, vh } = box, shape = shapeOf(vw, vh), V = { ...VIEWS[shape], km: 3600, at: [-700, 0] }, low = shape === 'low', room = { l: 14, r: vw - 14, t: low ? 58 : 84, b: vh - (shape === 'tall' ? 170 : low ? 24 : 56) };
    const names = lights.map(({ id, el }) => { const l = land.meta.lights.find(l => l.id === id), w = el.firstElementChild.offsetWidth, side = SIDE[shape][id] ?? 'r'; return { p: onEarth([l.x, l.y]), l: side === 'l' ? w - 17 : side === 'r' ? 10 : w / 2, r: side === 'r' ? w - 17 : side === 'l' ? 10 : w / 2 }; });
    for (let i = 0; i < 60; i++) {
      const { k, D } = aimCamera(1, V), q = names.map(n => ({ ...toScreen(v.copy(n.p)), n })), l = Math.min(...q.map(a => a.x - a.n.l)), r = Math.max(...q.map(a => a.x + a.n.r)), t = Math.min(...q.map(a => a.y - 24)), b = Math.max(...q.map(a => a.y + 24));
      const kmpx = k * D / KM, dx = ((l + r) - (room.l + room.r)) / 2 * kmpx * .6, dy = -((t + b) - (room.t + room.b)) / 2 * kmpx * .6 / Math.sin(rad(V.tilt)), h = rad(V.heading);
      V.at = [V.at[0] + dx * Math.cos(h) + dy * Math.sin(h), V.at[1] - dx * Math.sin(h) + dy * Math.cos(h)];
      V.km *= clamp(Math.max((r - l) / (room.r - room.l), (b - t) / (room.b - room.t)), .9, 1.1);
    }
    return V;
  }
  /** The camera past the overview, for the block (which it wants close by) and for the map (which it sees from its true height). */
  function flyOut(s, start) {
    // where the overview looks, read off the place's own path
    v.set(0, 0, -1).applyQuaternion(start.quat); home.copy(start.pos).addScaledVector(v, start.pos.y / -v.y); v.copy(start.pos).sub(home);
    way = { d: v.length(), az: Math.atan2(v.x, -v.z), el: Math.asin(v.y / v.length()), k: start.k, cx: start.cx, cy: start.cy };
    view ??= fitMap();
    const { D, k, cx, cy } = aimCamera(smooth(0, 1, s.out) * .6 + s.out * .4, view);
    // the same picture of the block from no further than FAR: move in along the line of sight and widen the lens to match
    const away = at.distanceTo(home), s1 = Math.max(1, away / FAR), q = toScreen(v.copy(home));
    return { D, px: 100 / away / k, pose: { pos: at.clone().sub(home).multiplyScalar(1 / s1).add(home), quat: cam.quaternion, k: k * s1, cx: q.x - (q.x - cx) / s1, cy: q.y - (q.y - cy) / s1, mark: 1 - smooth(0, .2, s.out) } };
  }
  const toScreen = p => { p.project(cam); return { x: (p.x * .5 + .5) * box.vw, y: (.5 - p.y * .5) * box.ch }; };

  function draw(s, dt) {
    let settling = false;
    if (!(s.out > 0)) { path = null; stage.renderer.autoClear = true; settling = stage.draw({ dive: s.dive, leg: 0, lift: 0, hold: smooth(.1, .8, s.open) }, turn, dt); shown = null; return settling; }
    const key = [s.out, s.lights].join(); if (key === shown) return false; shown = key;
    const f = flyOut(s, stage.place.path.overview(turn, box)), { u } = land, r = stage.renderer, km = f.D / KM; path = f.pose;
    if (f.px > 5) settling = stage.draw({ dive: 0, leg: 0, lift: 0, hold: 0 }, ++tick, dt); else r.clear(); // tick: the scene skips a picture it thinks it has drawn already
    path = null; u.uRes.value.set(r.domElement.width, r.domElement.height);
    u.uA.value = smooth(Math.log(26), Math.log(110), Math.log(km)); u.uHole.value = smooth(7, 22, f.px); u.uGlow.value = smooth(.45, 1, s.out); u.uReach.value = km * .017; u.uEx.value = clamp(km / 260 - .3, 0, 14); u.uRaise.value = 1.2; u.uClose.value = 1 - smooth(Math.log(220), Math.log(520), Math.log(km)); u.uFar.value = smooth(Math.log(120), Math.log(1500), Math.log(km));
    r.autoClear = false; r.render(land.scene, cam); r.autoClear = true;
    if (settling) shown = null; return settling; // the speed blur is still fading
  }
  let path = null; // the camera to use instead of the place's own, while the view is on its way out

  function paint(s) {
    const o = s.open, e = 1 - (1 - o) ** 3, inX = (1 - e) * 42, inY = (1 - e) * 40, put = (el, a) => { el.style.opacity = a; el.style.visibility = a > .01 ? 'visible' : 'hidden'; };
    put(img, smooth(0, .22, o)); img.style.clipPath = o < 1 ? `inset(${inY}% ${inX}% round ${(1 - e) * 14}px)` : 'none';
    pin.style.setProperty('--veil', smooth(.55, 1, o)); put(copy, s.words); put(block, s.name); put(map, s.lights);
    if (s.lights > 0 && land) placeLights();
  }
  function placeLights() {
    const side = SIDE[shapeOf(box.vw, box.vh)];
    for (const { id, el } of lights) { const l = land.meta.lights.find(l => l.id === id); if (!l) continue; const p = toScreen(onEarth([l.x, l.y], v)); el.style.translate = `${p.x.toFixed(1)}px ${p.y.toFixed(1)}px`; el.dataset.side = side[id] ?? 'r'; }
  }

  function frame(now) {
    raf = 0; if (gone || !box) return;
    const gapT = (now - last) / 1000, dt = Math.min(.05, gapT || .016); last = now;
    const target = ready ? scrollY : box.top, gap = target - ys; // until the 3D is ready the photo simply stays
    if (!ready && scrollY > box.top + box.vh * .3) { waited += dt; if (waited > 8) return giveUp('took too long to load'); }
    const below = target > box.top + section.offsetHeight;
    ys = below || Math.abs(gap) < .4 || Math.abs(gap) > box.vh * 5 ? target : ys + gap * (1 - Math.exp(-dt * 8));
    const s = stateAt(ys); let settling = !ready && scrollY > box.top + box.vh * .3;
    const idle = ready && !below && s.dive === 0 && s.out === 0; if (idle) turn += dt;
    if (ready && !below) {
      settling = draw(s, dt);
      slow = dt > SLOW.frame ? slow + 1 : Math.max(0, slow - .5);
      if (slow > SLOW.patience) { slow = 0; if (!stage.lighten()) return giveUp('too slow'); shown = null; settling = true; }
    }
    paint(s); // after drawing: the lights stand where this picture has them
    if (settling || idle || ys !== target) wake();
  }
  const wake = () => { if (raf || gone || document.hidden) return; if (performance.now() - last > 200) last = performance.now() - 16; raf = requestAnimationFrame(frame); };
  let rt = 0; const remeasure = () => { clearTimeout(rt); rt = setTimeout(() => { if (gone) return; measure(); wake(); }, 60); };
  addEventListener('scroll', wake, { passive: true }); addEventListener('resize', remeasure); document.addEventListener('visibilitychange', wake);

  const sides = lights.map(({ el }) => el.dataset.side); // as the still map has them
  function dispose() {
    if (gone) return; gone = true; job.abort(); cancelAnimationFrame(raf); clearTimeout(rt); root.classList.remove('atlas-live');
    removeEventListener('scroll', wake); removeEventListener('resize', remeasure); document.removeEventListener('visibilitychange', wake);
    land?.free(); stage?.dispose(); for (const el of [img, copy, block, map]) for (const k of ['opacity', 'visibility', 'clip-path']) el.style.removeProperty(k); pin.style.removeProperty('--veil');
    lights.forEach(({ el }, i) => { el.style.removeProperty('translate'); el.dataset.side = sides[i]; });
  }
  function giveUp(why) { if (gone) return; console.warn('3D home off:', why); dispose(); still?.(String(why?.message ?? why)); }

  (async () => {
    try {
      await img.decode().catch(() => {}); if (gone) return; measure(); ys = box.top; paint(stateAt(ys)); wake();
      stage = createStage(canvas, box); canvas.addEventListener('webglcontextlost', () => giveUp('graphics context lost'), { once: true });
      const [p, l] = await Promise.all([stage.load(place, job.signal), readMap(data, stage.renderer, job.signal)]); land = l; if (gone) { p.free(); return l.free(); }
      const own = p.path, extra = { sky: 0, ex: 1, trees: 0, mark: 1 };
      p.path = { ...own, overview: (t, size) => { const o = own.at({ dive: 0, leg: 0, lift: 0 }, t, size); extra.ex = o.ex; extra.mark = o.mark; return o; }, at: (s, t, size) => path ? { ...extra, ...path } : own.at(s, t, size), clearance: () => path ? 1e4 : own.clearance() };
      stage.show(p); draw({ ...stateAt(box.top), out: .5, dive: 0, lights: 0 }, .016); shown = null; // builds the map's shader now, behind the photo
      measure(); ready = true; root.classList.add('atlas-live'); wake();
    } catch (e) { giveUp(e); }
  })();
  return { dispose, stateAt, get ready() { return ready; }, get box() { return box; }, get stage() { return stage; }, get land() { return land; }, draw, placeLights };
}
