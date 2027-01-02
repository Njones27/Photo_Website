// The home page's way out: the cover photo closes onto the place it shows, the camera lifts out of that place, and keeps going
// until the block is one light on a dark topographic map of the country, among a light for every other place.
//
//   const atlas = createAtlas({ canvas, film, go, section, pin, img, copy, block, map, lights, zones, place: 'loc/cr24/', data: 'loc/atlas/', ground, still });
//
// section: the tall part of the page, pin: what sticks to the screen in it, img: the cover photo filling the pin (object-fit: cover).
// copy, block, map: the words over the photo, over the block and over the map. lights: [{ x, y, el }], a link for each light, with its km on the map (toKm in earth.js), placed here.
// zones: the same for the names of the grid zones, which show only where nothing else is.
// film: the same way out as pictures (film.js), shown from the first scroll until the 3D is ready. It is freed after that. Without one the photo simply stays that long.
// go: a promise; nothing of the 3D is downloaded or built before it. ground(x, y): the map's heights in km, for the lights while the film shows, or null as long as they are not here.
// still(why): called when this device ends up without 3D. <html> gets the class atlas-live while the 3D is on screen.
//
// The place itself is drawn by scene.js, unchanged. Only its camera path is wrapped, so that it can go on past the overview, and the map is drawn over it with
// a square left open for the block. Both use one camera, so the block sits in the map at its true size and place.
import * as T from './three.r187.min.js';
import { createStage } from './scene.js';
import { work } from './work.js';
import { PACE, isPhone } from './settings.js';
import { framingOut, out as outward } from './film.js';
import { KM, R, heightsIn, nameBox, onEarth, placeNames, zonesWithRoom } from './earth.js';
const { PI } = Math, FADE = .5 /* seconds from the film to the 3D */, rad = d => d * PI / 180, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); }, over = (a, b, v) => clamp((v - a) / (b - a));
const root = document.documentElement, CATCHUP = 1.8; // screens a second

/** Where the scroll is, in screen heights from the top of the section. The section is 5.2 screens tall.
    From the block to the map is one move that plays by itself: it starts once the scroll is past out[1], goes back once it is before out[0], and never stops halfway.
    The map then stays exactly where it is until the section ends. */
export const STEPS = { words: [.02, .42], close: [.10, .85], lift: [.66, 2.45], name: [2.1, 2.45], out: [2.7, 2.8], keep: 2.5 };
const FLY = { out: 2, back: 1.3 }; // seconds
/** The view of the whole map, for each shape of screen: heading and tilt. Upright phones look west by north-west, so that the far coast recedes up the screen
    and the towns close together in the east get the room. How far out it sits follows from fitting every light and its name on the screen. */
export const VIEWS = { wide: { heading: -4, tilt: 58 }, tall: { heading: -52, tilt: 54 }, low: { heading: -4, tilt: 38 } }; // low: a phone on its side
export const shapeOf = (w, h) => w < h ? 'tall' : h < 500 ? 'low' : 'wide';

const VERT = /* glsl */`uniform sampler2D uH; uniform vec4 uBox; uniform float uEx, uRaise; out vec2 vM; out float vFace;
  void main() { vM = position.xy; float rho = length(vM), c = 2. * asin(rho / 2. / ${R}.), s = rho > 0. ? sin(c) / rho : 1. / ${R}.;
    vec3 n = vec3(vM.x * s, cos(c), -vM.y * s); float h = texture(uH, (vM - uBox.xy) / (uBox.zw - uBox.xy)).r * 255. / 4.; h = h * h / 1000.;
    vec3 p = (n * (${R}. + h * uEx) - vec3(0., ${R}., 0.)) * ${KM}. + vec3(0., uRaise, 0.);
    vFace = dot(n, normalize(cameraPosition - p)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`;
/** The look of the map, as the page shows it: flat tints by height, and lines. */
const LOOK = { night: '#090b0e', sea: '#0b161d', depth: '#3f7690', coast: '#7fb9d3', river: '#5fa2c2', border: '#a39f92', grid: '#cfcabb', contour: '#b98a5c', index: '#eab983',
  tints: [[0, '#15201a'], [100, '#18241b'], [200, '#1c281c'], [300, '#212b1e'], [500, '#28301f'], [750, '#302f21'], [1000, '#383023'], [1500, '#413428'], [2000, '#4b3b2d'], [2500, '#574534'], [3000, '#64513e']] }; // from this many metres up
const rgb = c => `vec3(${[1, 3, 5].map(i => (parseInt(c.slice(i, i + 2), 16) / 255).toFixed(4))})`;
const FRAG = center => /* glsl */`precision highp float; in vec2 vM; in float vFace; out vec4 outC;
  uniform sampler2D uTall[3], uLine[3]; uniform vec4 uBoxes[3]; uniform vec3 uReach, uMix; uniform vec2 uRes; uniform float uA, uHole, uFar, uPx;
  // metres above the sea from a height picture, smooth between its pixels (cubic B-spline), or contour lines would show its squares
  float tall(sampler2D t, vec2 u) { ivec2 n = textureSize(t, 0); vec2 p = u * vec2(n) - .5, f = fract(p); ivec2 i = ivec2(floor(p)); float sum = 0.;
    vec4 x = vec4((1. - f.x) * (1. - f.x) * (1. - f.x), 4. - 6. * f.x * f.x + 3. * f.x * f.x * f.x, 1. + 3. * f.x + 3. * f.x * f.x - 3. * f.x * f.x * f.x, f.x * f.x * f.x) / 6.;
    vec4 y = vec4((1. - f.y) * (1. - f.y) * (1. - f.y), 4. - 6. * f.y * f.y + 3. * f.y * f.y * f.y, 1. + 3. * f.y + 3. * f.y * f.y - 3. * f.y * f.y * f.y, f.y * f.y * f.y) / 6.;
    for (int b = 0; b < 4; b++) for (int a = 0; a < 4; a++) { vec2 c = texelFetch(t, clamp(i + ivec2(a - 1, b - 1), ivec2(0), n - 1), 0).rg * 255.; sum += x[a] * y[b] * (c.r * 256. + c.g); }
    return sum / 65535. * 20000. - 12000.; }
  vec2 at(vec4 b) { return (vM - b.xy) / (b.zw - b.xy); }
  float inside(vec2 u) { vec2 e = min(u, 1. - u); return smoothstep(0., .3, min(e.x, e.y)); }
  // how much of a pixel a line w wide covers at d from its middle, both in pixels
  float line(float w, float d) { return 1. - smoothstep(w * uPx * .5 - .6, w * uPx * .5 + .6, d); }
  // a line at every multiple of each. Where lines come so close that they would run together, they fade: gap is how far apart they have to be, in pixels
  float every(float v, float g, float each, float w, vec2 gap) { float f = v / each; return line(w, abs(f - round(f)) * each / g) * smoothstep(gap.x, gap.y, each / g / uPx); }
  // distances, in km: red to the coast (more on land), green to a border, blue to a river; cut off at reach
  vec3 dist(sampler2D t, vec2 u, float reach) { vec3 c = texture(t, u).rgb; return vec3((c.r * 255. - 128.) / 127., c.gb) * reach; }
  // a line w wide at distance d. Close up it is never thinner than the picture of distances can hold, or it would break into dashes
  float near(float d, float reach, float w, float km, float texel) { return abs(d) > reach * .98 ? 0. : line(max(w, texel / km / uPx), abs(d) / km); }
  void main() {
    vec2 u0 = at(uBoxes[0]), u1 = at(uBoxes[1]), u2 = at(uBoxes[2]); float m1 = inside(u1) * uMix.y, m2 = inside(u2) * uMix.z;
    float e = tall(uTall[0], clamp(u0, 0., 1.)); if (m1 > 0.) e = mix(e, tall(uTall[1], u1), m1); if (m2 > 0.) e = mix(e, tall(uTall[2], u2), m2);
    float g = length(vec2(dFdx(e), dFdy(e))) + 1e-5, km = max((length(dFdx(vM)) + length(dFdy(vM))) * .5, 1e-5);
    vec3 d0 = dist(uLine[0], u0, uReach.x), d1 = dist(uLine[1], u1, uReach.y), d2 = dist(uLine[2], u2, uReach.z);
    // the finest layer that covers this spot
    float land = mix(mix(clamp(d0.r / km + .5, 0., 1.), clamp(d1.r / km + .5, 0., 1.), m1), clamp(d2.r / km + .5, 0., 1.), m2);
    vec3 w = vec3(1.6, 1.1, 1.1), on, texel; texel = vec3((uBoxes[0].z - uBoxes[0].x) / float(textureSize(uLine[0], 0).x), (uBoxes[1].z - uBoxes[1].x) / float(textureSize(uLine[1], 0).x), (uBoxes[2].z - uBoxes[2].x) / float(textureSize(uLine[2], 0).x));
    for (int i = 0; i < 3; i++) on[i] = mix(mix(near(d0[i], uReach.x, w[i], km, texel.x), near(d1[i], uReach.y, w[i], km, texel.y), m1), near(d2[i], uReach.z, w[i], km, texel.z), m2);

    vec3 c = ${rgb(LOOK.tints[0][1])};
    ${LOOK.tints.slice(1).map(([m, t]) => `c = mix(c, ${rgb(t)}, clamp((e - ${m}.) / g + .5, 0., 1.));`).join('\n    ')}
    c = mix(c, ${rgb(LOOK.river)}, on.b * .8);
    // close by, every 20 m and a heavier line every 100; from far away, every 100 and every 500
    float dry = step(20., e), twenty = every(e, g, 20., .9, vec2(1.3, 3.2)) * dry, hundred = every(e, g, 100., .9, vec2(1.3, 3.2)) * dry, heavy = every(e, g, 100., 1.5, vec2(1.2, 3.)) * dry, most = every(e, g, 500., 1.5, vec2(1.2, 3.)) * dry;
    c = mix(c, ${rgb(LOOK.contour)}, mix(twenty, hundred, uFar) * .6); c = mix(c, ${rgb(LOOK.index)}, mix(heavy * .8, most * .95, uFar)); c = mix(c, ${rgb(LOOK.border)}, on.g * .6);
    vec3 sea = mix(${rgb(LOOK.sea)}, ${rgb(LOOK.depth)}, every(e, g, 500., .8, vec2(1.3, 3.2)) * step(e, -120.) * .5);
    c = mix(mix(sea, c, land), ${rgb(LOOK.coast)}, on.r);

    // the military grid zones, 6 degrees by 8
    float rho = max(length(vM), 1e-4), a = 2. * asin(rho / 2. / ${R}.), p0 = ${rad(center[0]).toFixed(6)}; vec2 deg = degrees(vec2(asin(cos(a) * sin(p0) + vM.y * sin(a) * cos(p0) / rho), atan(vM.x * sin(a), rho * cos(p0) * cos(a) - vM.y * sin(p0) * sin(a)))) + vec2(0., ${center[1].toFixed(6)});
    float grid = max(every(deg.x, length(vec2(dFdx(deg.x), dFdy(deg.x))) + 1e-7, 8., 1.2, vec2(2., 8.)), every(deg.y, length(vec2(dFdx(deg.y), dFdy(deg.y))) + 1e-7, 6., 1.2, vec2(2., 8.)));
    c = mix(c, ${rgb(LOOK.grid)}, grid * .28);

    vec2 edge = min(u0, 1. - u0); c = mix(${rgb(LOOK.night)}, c, smoothstep(.01, .10, vFace) * smoothstep(0., .07, min(edge.x, edge.y)));
    vec2 q = gl_FragCoord.xy / uRes - .5; c *= 1. - dot(q, q) * .25;
    float hole = uHole * smoothstep(5.03, 4.90, max(abs(vM.x), abs(vM.y)));  // the block is 10 km across
    outC = vec4(c + (fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) - .5) / 255., uA * (1. - hole)); }`;
const NIGHT = { vertexShader: 'void main() { gl_Position = vec4(position.xy, .99999, 1.); }',
  fragmentShader: `precision highp float; uniform float uA; uniform vec2 uRes; out vec4 outC; void main() { vec2 q = gl_FragCoord.xy / uRes - .5; outC = vec4(${rgb(LOOK.night)} * (1. - dot(q, q) * .25), uA); }` };

/** The map, drawn with the stage's renderer. Its pictures reach the graphics card a tile at a time. */
async function readMap(url, stage, signal) {
  const { meta, pictures, heights } = await work('map', { url: new URL(url, location.href).href, small: isPhone() }, signal), tex = pictures.map(p => stage.picture(p, false)); // three height pictures, three of distances, the ground's shape
  const drop = () => { for (const p of pictures) for (const x of p.list) x.p.close(); for (const t of tex) t.dispose(); };
  const [x0, y0, x1, y1] = meta.layers[0].box, nx = 486, ny = 439, pos = new Float32Array((nx + 1) * (ny + 1) * 3), idx = new Uint32Array(nx * ny * 6);
  for (let j = 0, o = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { pos[o++] = mix(x0, x1, i / nx); pos[o++] = mix(y0, y1, j / ny); o++; }
  for (let j = 0, o = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; idx.set([a, a + 1, b, a + 1, b + 1, b], o); o += 6; }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setIndex(new T.BufferAttribute(idx, 1));
  const val = value => ({ value }), boxes = meta.layers.map(l => new T.Vector4(...l.box));
  const u = { uTall: val(tex.slice(0, 3)), uLine: val(tex.slice(3, 6)), uH: val(tex[6]), uBox: val(boxes[0]), uBoxes: val(boxes), uReach: val(new T.Vector3(...meta.layers.map(l => l.reach))), uMix: val(new T.Vector3(1, 1, 1)), uRes: val(new T.Vector2()), uPx: val(1), uA: val(0), uHole: val(1), uFar: val(0), uEx: val(0), uRaise: val(0) };
  const mat = o => new T.ShaderMaterial({ glslVersion: T.GLSL3, transparent: true, ...o }), scene = new T.Scene();
  const night = new T.Mesh(new T.PlaneGeometry(2, 2), mat({ ...NIGHT, uniforms: { uA: u.uA, uRes: u.uRes }, depthWrite: false })), land = new T.Mesh(g, mat({ vertexShader: VERT, fragmentShader: FRAG(meta.center), uniforms: u }));
  night.renderOrder = 1; /* after the land, and only where there is none: the opening for the block counts as land */ night.frustumCulled = land.frustumCulled = false; scene.add(night); scene.add(land);
  return { meta, u, scene, height: heightsIn(heights, meta.layers[0].box), async upload() { for (const [i, t] of tex.entries()) await stage.putTiles(t, pictures[i], signal); }, free() { g.dispose(); night.geometry.dispose(); night.material.dispose(); land.material.dispose(); drop(); } };
}

export function createAtlas({ canvas, film = null, go = Promise.resolve(), section, pin, img, copy, block, map, lights, zones = [], place, data, ground = () => null, still }) {
  const job = new AbortController(), cam = new T.PerspectiveCamera(), FAR = 400, at = new T.Vector3(), aim = new T.Vector3(), home = new T.Vector3(), v = new T.Vector3(), m4 = new T.Matrix4(), UP = new T.Vector3(0, 1, 0);
  let stage = null, land = null, box = null, ready = false, gone = false, raf = 0, last = 0, ys = 0, turn = 0, tick = 0, shown = null, waited = 0, behind = true, fly = 0, goal = 0, way = null, view = null, calm = false, stood = 0, blend = 0, names = null, seen = [], afar = 0; // afar: the camera's distance on the way out; blend: from the film (0) to the 3D (1); names: which side of its light each name is on while the film shows; calm: only the block turns; stood: seconds since the last scroll

  function measure() {
    const r = section.getBoundingClientRect(), vw = pin.clientWidth, ch = pin.offsetHeight, ar = img.naturalWidth / img.naturalHeight || 16 / 9, w = Math.max(vw, ch * ar), [px, py] = getComputedStyle(img).objectPosition.split(' ').map(s => parseFloat(s) / 100);
    const vh = copy.parentElement.offsetHeight; // the part of the screen that is always in view; the pin may run on under a phone's toolbar
    box = { vw, vh, ch, top: r.top + scrollY, photo: { x: (vw - w) * px + w / 2, y: (ch - w / ar) * py + w / ar / 2, w, h: w / ar } }; stage?.resize(box); shown = view = names = null;
  }
  const stateAt = y => { const t = (y - box.top) / box.vh, S = STEPS, on = k => over(...S[k], t); return { t, words: 1 - smooth(...S.words, t), open: 1 - on('close'), dive: 1 - on('lift'), name: smooth(...S.name, t) * (1 - smooth(0, .3, fly)), out: smooth(0, 1, fly), lights: smooth(.78, 1, fly) }; };

  /** Point the camera: from the way out's start (e = 0) to the whole map (e = 1). */
  function aimCamera(e, V) {
    const { vw, vh } = box, az1 = rad(180 + V.heading), D = way.d * Math.pow(V.km * KM / way.d, e), far = (D - way.d) / (V.km * KM - way.d);
    const az = way.az + Math.atan2(Math.sin(az1 - way.az), Math.cos(az1 - way.az)) * smooth(0, .92, e), el = mix(way.el, rad(V.tilt), smooth(0, 1, e));
    aim.copy(home).lerp(v.set(...onEarth(...V.at)), far); at.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).multiplyScalar(D).add(aim);
    cam.position.copy(at); cam.quaternion.setFromRotationMatrix(m4.lookAt(at, aim, UP)); cam.updateMatrixWorld();
    const { k, cx, cy } = framingOut(e, box, way), n = D * .04;
    cam.projectionMatrix.makePerspective(-cx * k * n, (vw - cx) * k * n, cy * k * n, -(box.ch - cy) * k * n, n, D * 12, cam.coordinateSystem); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    return { D, k, cx, cy };
  }
  /** How far out, and over what, the last view sits: every light and its name on the screen, clear of the top bar and the words below. */
  function fitMap() {
    const { vw, vh } = box, shape = shapeOf(vw, vh), V = { ...VIEWS[shape], km: 3600, at: [-700, 0] }, low = shape === 'low', room = { l: 14, r: vw - 14, t: low ? 58 : vh < 700 ? 68 : 84, b: vh - (shape === 'tall' ? vh > 600 ? 166 : 112 : low ? 24 : 56) };
    const names = lights.map(l => ({ l, w: l.el.querySelector('span').offsetWidth }));
    for (let i = 0; i < 60; i++) {
      const { k, D } = aimCamera(1, V), ex = lift(D / KM), q = names.map(({ l, w }) => ({ ...toScreen(spot(l, ex)), w })); if (i % 15 === 0 && i < 45) V.sides = placeNames(q, [room.l, room.t, room.r, room.b]);
      const all = q.map((a, n) => nameBox(a, V.sides[n])), l = Math.min(...q.map(a => a.x - 9), ...all.map(a => a[0])), r = Math.max(...q.map(a => a.x + 9), ...all.map(a => a[2])), t = Math.min(...q.map(a => a.y - 14), ...all.map(a => a[1])), b = Math.max(...q.map(a => a.y + 14), ...all.map(a => a[3]));
      const kmpx = k * D / KM, dx = ((l + r) - (room.l + room.r)) / 2 * kmpx * .6, dy = -((t + b) - (room.t + room.b)) / 2 * kmpx * .6 / Math.sin(rad(V.tilt)), h = rad(V.heading);
      V.at = [V.at[0] + dx * Math.cos(h) + dy * Math.sin(h), V.at[1] - dx * Math.sin(h) + dy * Math.cos(h)];
      V.km *= clamp(Math.max((r - l) / (room.r - room.l), (b - t) / (room.b - room.t)), .9, 1.1);
    }
    const { D } = aimCamera(1, V), ex = lift(D / KM), put = (l, el) => ({ ...toScreen(spot(l, ex)), w: el.offsetWidth }), words = map.querySelector('.map-copy')?.getBoundingClientRect(), pinned = pin.getBoundingClientRect(); for (const z of zones) z.el.hidden = false;
    const free = zonesWithRoom(zones.map(z => put(z, z.el)), names.map(({ l, w }) => ({ ...toScreen(spot(l, ex)), w })), V.sides, [0, room.t, vw, vh - 40], words ? [[words.left - 20, words.top - pinned.top - 12, words.right + 20, vh]] : []); seen = zones.filter((z, i) => { z.el.hidden = !free[i]; return free[i]; });
    return V;
  }
  /** The camera past the overview, for the block (which it wants close by) and for the map (which it sees from its true height). */
  function flyOut(s, start) {
    // where the overview looks, read off the place's own path
    v.set(0, 0, -1).applyQuaternion(start.quat); home.copy(start.pos).addScaledVector(v, start.pos.y / -v.y); v.copy(start.pos).sub(home);
    way = { d: v.length(), az: Math.atan2(v.x, -v.z), el: Math.asin(v.y / v.length()), k: start.k, cx: start.cx, cy: start.cy };
    view ??= fitMap();
    const { D, k, cx, cy } = aimCamera(outward(s.out), view);
    // the same picture of the block from no further than FAR: move in along the line of sight and widen the lens to match
    const away = at.distanceTo(home), s1 = Math.max(1, away / FAR), q = toScreen(v.copy(home));
    return { D, px: 100 / away / k, pose: { pos: at.clone().sub(home).multiplyScalar(1 / s1).add(home), quat: cam.quaternion, k: k * s1, cx: q.x - (q.x - cx) / s1, cy: q.y - (q.y - cy) / s1, mark: 1 - smooth(0, .2, s.out) } };
  }
  /** How much taller than life the ground is drawn, by how far out the camera is. */
  const lift = km => clamp(km / 260 - .3, 0, 14), spot = (l, ex) => v.set(...onEarth(l.x, l.y, land.height(l.x, l.y) * ex));
  const toScreen = p => { p.project(cam); return { x: (p.x * .5 + .5) * box.vw, y: (.5 - p.y * .5) * box.ch }; };

  function draw(s, dt) {
    let settling = false;
    if (!(s.out > 0)) { path = null; stage.renderer.autoClear = true; settling = stage.draw({ dive: s.dive, leg: 0, lift: 0, hold: smooth(.1, .8, s.open) }, turn, dt); shown = null; return settling; }
    const key = [s.out, s.lights].join(); if (key === shown) return false; shown = key;
    const f = flyOut(s, stage.place.path.overview(turn, box)), { u } = land, r = stage.renderer, km = f.D / KM; path = f.pose; afar = f.D;
    if (f.px > 5) settling = stage.draw({ dive: 0, leg: 0, lift: 0, hold: 0 }, ++tick, dt); else r.clear(); // tick: the scene skips a picture it thinks it has drawn already
    path = null; u.uRes.value.set(r.domElement.width, r.domElement.height);
    u.uA.value = smooth(Math.log(26), Math.log(110), Math.log(km)); u.uHole.value = smooth(7, 22, f.px); u.uEx.value = lift(km); u.uRaise.value = 1.2;
    const between = (a, b) => smooth(Math.log(a), Math.log(b), Math.log(km)); u.uMix.value.set(1, 1 - between(900, 2400), 1 - between(90, 320)); u.uFar.value = between(280, 1100);
    u.uPx.value = r.domElement.width / (shapeOf(box.vw, box.vh) === 'tall' ? 864 : 1600); // lines are as wide as on a picture of this size, whatever the screen
    r.autoClear = false; r.render(land.scene, cam); r.autoClear = true;
    if (settling) shown = null; return settling; // the speed blur is still fading
  }
  let path = null; // the camera to use instead of the place's own, while the view is on its way out

  function paint(s) {
    const o = s.open, e = 1 - (1 - o) ** 3, inX = (1 - e) * 42, inY = (1 - e) * 40, put = (el, a) => { el.style.opacity = a; el.style.visibility = a > .01 ? 'visible' : 'hidden'; };
    put(img, smooth(0, .22, o)); img.style.clipPath = o < 1 ? `inset(${inY}% ${inX}% round ${(1 - e) * 14}px)` : 'none';
    pin.style.setProperty('--veil', smooth(.55, 1, o)); put(copy, s.words); put(block, s.name); put(map, s.lights);
    if (s.lights > 0) placeLights(s);
  }
  function placeLights(s) {
    const real = ready && land && view, high = film && blend < 1 && ground(0, 0) !== null; if (!real && !high) return; // no view yet when the page was measured from further down
    const drawn = high && lights.map(l => film.toScreen(ex => onEarth(l.x, l.y, ground(l.x, l.y) * ex), s, box)), ex = real && land.u.uEx.value;
    if (drawn && !real) names ??= placeNames(lights.map((l, i) => ({ ...film.toScreen(ex => onEarth(l.x, l.y, ground(l.x, l.y) * ex), { out: 1 }, box), w: l.el.querySelector('span').offsetWidth })), [14, 68, box.vw - 14, box.vh - 56]);
    lights.forEach((l, i) => { const p = real && toScreen(spot(l, ex)), q = drawn ? drawn[i] : p, f = real ? drawn ? blend : 1 : 0, x = f ? mix(q.x, p.x, f) : q.x, y = f ? mix(q.y, p.y, f) : q.y; l.el.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`; l.el.dataset.side = real ? view.sides[i] : names[i]; });
    if (real) for (const z of seen) { const { x, y } = toScreen(spot(z, ex)); z.el.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`; } else for (const z of zones) z.el.hidden = true; // they wait for the 3D
  }

  function frame(now) {
    raf = 0; if (gone || !box) return;
    if (now - last < (calm && scrollY === ys ? PACE.idle : PACE.moving)) return wake();
    const gapT = (now - last) / 1000, dt = Math.min(.05, gapT || .016); last = now;
    const moving = ready || !!film?.ready && film.fits(box); // something to show behind the photo: the film, and then the 3D
    if (ready && blend < 1) { blend = film && scrollY < box.top + section.offsetHeight ? Math.min(1, blend + dt / FADE) : 1; if (film) film.canvas.style.opacity = 1 - smooth(0, 1, blend); if (blend === 1) film?.free(); }
    const target = moving ? scrollY : box.top, gap = target - ys; // until then the photo simply stays
    if (!moving && scrollY > box.top + box.vh * .3) { waited += dt; if (waited > 14) return giveUp('took too long to load'); }
    stood = ready && !gap && fly === goal && blend === 1 ? stood + Math.min(gapT, 1) : 0; const below = target > box.top + section.offsetHeight;
    if (Math.abs(gap) < box.vh * .1) behind = !moving; const step = gap * (1 - Math.exp(-dt * 8)), most = behind ? box.vh * CATCHUP * dt : 1e9; // scrolled on before there was anything to show: fly there, not jump
    ys = below || Math.abs(gap) < .4 ? target : !behind && Math.abs(gap) > box.vh * 5 ? target : ys + clamp(step, -most, most);
    const at = (ys - box.top) / box.vh, S = STEPS; goal = at > S.out[1] ? 1 : at < S.out[0] ? 0 : goal;
    fly = below || !moving ? goal : goal ? Math.min(1, fly + dt / FLY.out) : Math.max(0, fly - dt / FLY.back);
    if (fly > 0 && !below) ys = Math.max(ys, box.top + S.keep * box.vh); // on the way back the block waits for the camera before it moves on
    const s = stateAt(ys); if (behind) s.words = Math.min(s.words, stateAt(scrollY).words); // the words answer the scroll at once, the photo stays until there is something behind it
    let settling = !moving && scrollY > box.top + box.vh * .3; if (!ready && moving && !below) film.draw(s, box);
    const idle = ready && !below && stood < PACE.spin && s.dive === 0 && s.out === 0; if (idle) turn += dt * (1 - smooth(PACE.spin - 4, PACE.spin, stood));
    if (ready && !below) {
      settling = draw(s, dt); if (blend < 1) { film.draw(s, box); settling = true; }
      const ok = stage.keepUp(calm ? dt - 1 / 60 : dt); if (!ok) return giveUp('too slow'); if (ok === 'lighter') { shown = null; settling = true; }
    }
    paint(s); // after drawing: the lights stand where this picture has them
    calm = idle && !settling && ys === target && fly === goal;
    if (settling || idle || ys !== target || fly !== goal) wake();
  }
  const wake = () => { if (raf || gone || document.hidden) return; if (performance.now() - last > 200) last = performance.now() - 16; raf = requestAnimationFrame(frame); };
  let rt = 0; const remeasure = () => { clearTimeout(rt); rt = setTimeout(() => { if (gone) return; measure(); wake(); }, 60); };
  addEventListener('scroll', wake, { passive: true }); addEventListener('resize', remeasure); document.addEventListener('visibilitychange', wake);

  function dispose() {
    if (gone) return; gone = true; job.abort(); film?.free(); cancelAnimationFrame(raf); clearTimeout(rt); root.classList.remove('atlas-live');
    removeEventListener('scroll', wake); removeEventListener('resize', remeasure); document.removeEventListener('visibilitychange', wake);
    land?.free(); stage?.dispose(); for (const el of [img, copy, block, map]) for (const k of ['opacity', 'visibility', 'clip-path']) el.style.removeProperty(k); pin.style.removeProperty('--veil');
    for (const { el } of [...lights, ...zones]) el.style.removeProperty('translate');
  }
  function giveUp(why) { if (gone) return; console.warn('3D home off:', why); dispose(); still?.(String(why?.message ?? why)); }

  (async () => {
    try {
      await img.decode().catch(() => {}); if (gone) return; measure(); ys = box.top; paint(stateAt(ys)); wake(); await go; if (gone) return;
      stage = createStage(canvas, box); canvas.addEventListener('webglcontextlost', () => giveUp('graphics context lost'), { once: true });
      const [p, l] = await Promise.all([stage.load(place, job.signal), readMap(data, stage, job.signal)]); land = l; if (gone) { p.free(); return l.free(); }
      const own = p.path, extra = { sky: 0, ex: 1, trees: 0, mark: 1 };
      p.path = { ...own, overview: (t, size) => { const o = own.at({ dive: 0, leg: 0, lift: 0 }, t, size); extra.ex = o.ex; extra.mark = o.mark; return o; }, at: (s, t, size) => path ? { ...extra, ...path } : own.at(s, t, size), clearance: () => path ? 1e4 : own.clearance() };
      const maps = stage.renderer.compileAsync(l.scene, cam); await stage.show(p, job.signal); await l.upload(); await maps; if (gone) return;
      draw({ ...stateAt(box.top), out: .5, dive: 0, lights: 0 }, .016); shown = null; await stage.pause(job.signal); // everything has been drawn once, behind the photo
      measure(); ready = true; root.classList.add('atlas-live'); wake();
    } catch (e) { giveUp(e); }
  })();
  return { wake, dispose, stateAt, get ready() { return ready; }, get box() { return box; }, get stage() { return stage; }, get land() { return land; }, get cam() { return cam; }, get far() { return afar; }, draw, placeLights };
}
