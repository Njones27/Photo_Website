// Draws the home page's way out in live 3D: out of the place the cover photo shows, up to its whole block, and on until the block is one light on a dark topographic
// map of the country, among a light for every other place. The home page does not load this. It shows the clip and the two still pictures that dev/home.mjs film draws with it
// (see opening.js and film.js), so after any change here they have to be drawn again.
//
//   const atlas = createAtlas({ canvas, box, lights, place: 'loc/cr24/', data: 'loc/atlas/', margin }); await atlas.ready; atlas.draw({ dive, out, open, lights });
//
// box: { vw, vh, ch, photo: { x, y, w, h } }, the screen it is for and where the cover photo lies on it. lights: [{ x, y, w }], km on the map (toKm in earth.js) and how wide the name is.
// margin: a share of the screen left free around the lights on the whole map, so that the page can fit the picture to a screen of another shape.
//
// The place itself is drawn by scene.js, unchanged. Only its camera path is wrapped, so that it can go on past the overview, and the map is drawn over it with
// a square left open for the block. Both use one camera, so the block sits in the map at its true size and place.
import * as T from './three.r187.min.js';
import { createStage } from './scene.js';
import { work } from './work.js';
import { framingOut, out as outward } from './film.js';
import { KM, R, heightsIn, nameBox, onEarth, placeNames } from './earth.js';
const { PI } = Math, rad = d => d * PI / 180, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };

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
  const { meta, pictures, heights } = await work('map', { url: new URL(url, location.href).href }, signal), tex = pictures.map(p => stage.picture(p, false)); // three height pictures, three of distances, the ground's shape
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

export function createAtlas({ canvas, box, lights, place, data, margin = 0 }) {
  const job = new AbortController(), cam = new T.PerspectiveCamera(), FAR = 400, at = new T.Vector3(), aim = new T.Vector3(), home = new T.Vector3(), v = new T.Vector3(), m4 = new T.Matrix4(), UP = new T.Vector3(0, 1, 0);
  let stage = null, land = null, tick = 0, shown = null, way = null, view = null;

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
    const { vw, vh } = box, shape = shapeOf(vw, vh), V = { ...VIEWS[shape], km: 3600, at: [-700, 0] }, low = shape === 'low', mx = vw * margin, my = vh * margin, room = { l: 14 + mx, r: vw - 14 - mx, t: (low ? 58 : vh < 700 ? 68 : 84) + my, b: vh - (shape === 'tall' ? vh > 600 ? 166 : 112 : low ? 24 : 56) - my };
    const names = lights.map(l => ({ l, w: l.w }));
    for (let i = 0; i < 60; i++) {
      const { k, D } = aimCamera(1, V), ex = lift(D / KM), q = names.map(({ l, w }) => ({ ...toScreen(spot(l, ex)), w })); if (i % 15 === 0 && i < 45) V.sides = placeNames(q, [room.l, room.t, room.r, room.b]);
      const all = q.map((a, n) => nameBox(a, V.sides[n])), l = Math.min(...q.map(a => a.x - 9), ...all.map(a => a[0])), r = Math.max(...q.map(a => a.x + 9), ...all.map(a => a[2])), t = Math.min(...q.map(a => a.y - 14), ...all.map(a => a[1])), b = Math.max(...q.map(a => a.y + 14), ...all.map(a => a[3]));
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
    const { D, k, cx, cy } = aimCamera(outward(s.out), view);
    // the same picture of the block from no further than FAR: move in along the line of sight and widen the lens to match
    const away = at.distanceTo(home), s1 = Math.max(1, away / FAR), q = toScreen(v.copy(home));
    return { D, px: 100 / away / k, pose: { pos: at.clone().sub(home).multiplyScalar(1 / s1).add(home), quat: cam.quaternion, k: k * s1, cx: q.x - (q.x - cx) / s1, cy: q.y - (q.y - cy) / s1, mark: 1 - smooth(0, .2, s.out) } };
  }
  /** How much taller than life the ground is drawn, by how far out the camera is. */
  const lift = km => clamp(km / 260 - .3, 0, 14), spot = (l, ex) => v.set(...onEarth(l.x, l.y, land.height(l.x, l.y) * ex));
  const toScreen = p => { p.project(cam); return { x: (p.x * .5 + .5) * box.vw, y: (.5 - p.y * .5) * box.ch }; };

  /** Draw the view for a state: dive 1 is at the photo and 0 at the block, out 1 is the whole map. Returns whether something still moves. */
  function draw(s, dt = .016) {
    let settling = false;
    if (!(s.out > 0)) { path = null; stage.renderer.autoClear = true; settling = stage.draw({ dive: s.dive, leg: 0, lift: 0, hold: smooth(.1, .8, s.open ?? 0) }, 0, dt); shown = null; return settling; }
    if (s.out === shown) return false; shown = s.out;
    const f = flyOut(s, stage.place.path.overview(0, box)), { u } = land, r = stage.renderer, km = f.D / KM; path = f.pose;
    if (f.px > 5) settling = stage.draw({ dive: 0, leg: 0, lift: 0, hold: 0 }, ++tick, dt); else r.clear(); // tick: the scene skips a picture it thinks it has drawn already
    path = null; u.uRes.value.set(r.domElement.width, r.domElement.height);
    u.uA.value = smooth(Math.log(26), Math.log(110), Math.log(km)); u.uHole.value = smooth(7, 22, f.px); u.uEx.value = lift(km); u.uRaise.value = 1.2;
    const between = (a, b) => smooth(Math.log(a), Math.log(b), Math.log(km)); u.uMix.value.set(1, 1 - between(900, 2400), 1 - between(90, 320)); u.uFar.value = between(280, 1100);
    u.uPx.value = r.domElement.width / (shapeOf(box.vw, box.vh) === 'tall' ? 864 : 1600); // lines are as wide as on a picture of this size, whatever the screen
    r.autoClear = false; r.render(land.scene, cam); r.autoClear = true;
    if (settling) shown = null; return settling; // the speed blur is still fading
  }
  let path = null; // the camera to use instead of the place's own, while the view is on its way out

  const ready = (async () => {
    stage = createStage(canvas, box);
    const [p, l] = await Promise.all([stage.load(place, job.signal), readMap(data, stage, job.signal)]); land = l;
    const own = p.path, extra = { sky: 0, ex: 1, trees: 0, mark: 1 };
    p.path = { ...own, overview: (t, size) => { const o = own.at({ dive: 0, leg: 0, lift: 0 }, t, size); extra.ex = o.ex; extra.mark = o.mark; return o; }, at: (s, t, size) => path ? { ...extra, ...path } : own.at(s, t, size), clearance: () => path ? 1e4 : own.clearance() };
    const maps = stage.renderer.compileAsync(l.scene, cam); await stage.show(p, job.signal); await l.upload(); await maps;
  })();
  return { ready, draw, get stage() { return stage; }, get land() { return land; }, get cam() { return cam; } };
}
