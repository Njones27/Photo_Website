// Fireworks over a point on the map, for places that ask for them in `rich.fireworks`, see scripts/bake/README.md.
// Every star is a streak, as a camera sees it with its shutter open. A show of `long` seconds runs while the page moves and for a while after it stops, then holds still like a photo.
import * as T from './three.r187.min.js';
import { U, COMMON } from './shaders.js';

const REST = 24, SEGMENTS = 9, KINDS = { peony: 0, willow: 1, palm: 2, fan: 3 }; // seconds it goes on after the last scroll; pieces of a streak
//                 how long it burns, how fast the stars slow down, how far they sink, how long the streak behind a star is
const NATURE = [[2.6, 1.9, 5.5, .75], [4.6, 1.5, 5.2, 2.2], [3.2, 1.7, 7.5, 1.15], [2.4, 1.25, 7.5, .95]];

const streaks = {
  vertexShader: /* glsl */`in vec4 aStar; in vec2 aAt; uniform vec3 uFrom; uniform vec4 uNature; uniform float uAge, uReach, uKind, uWide; uniform vec3 uInner, uOuter; out vec3 vC; out vec2 vK; out vec3 vRel;
    vec3 way(float t) { float s = aStar.w, go = uReach * (uKind > 2.5 ? .55 + .6 * s : uKind > 1.5 ? .85 + .2 * s : .90 + .14 * s); return uFrom + aStar.xyz * go * (1. - exp(-uNature.y * t)) - vec3(0., .5 * uNature.z * t * t / (1. + .28 * t), 0.); }
    void main() {
      float one = fract(aStar.w * 91.7), life = uNature.x * (.78 + .3 * one), head = min(uAge, life), t = max(head - uNature.w * aAt.x * smoothstep(0., .5, uAge + .15), 0.);
      vec3 p = way(t) * ${U}, q = way(t + .03) * ${U}, V = p - cameraPosition, side = normalize(cross(q - p, V) + 1e-9); float far = length(V);
      p += side * aAt.y * max(uWide * ${U}, far * .00055) * mix(1., .55, aAt.x); vRel = p - cameraPosition;
      float left = clamp(1. - uAge / life, 0., 1.), out_ = smoothstep(.0, .55, 1. - exp(-uNature.y * t));
      vec3 c = mix(uInner, uOuter, smoothstep(.42, .78, out_ + (one - .5) * .22));
      if (uKind > .5 && uKind < 1.5) c *= .75 + .7 * step(.62, fract(one * 31. + floor(uAge * 14. + aAt.x * 9.) * .37)); // gold that glitters as it falls
      c = mix(c, vec3(1.3, 1.2, 1.05), exp(-t * 9.) * .45);
      vC = c * mix(.22, 1., smoothstep(.05, .5, out_)) * pow(1. - aAt.x, .8) * (smoothstep(0., .34, left) * .9 + .1 * step(.001, left)) * smoothstep(0., .04, uAge) * (uKind > .5 ? .8 : 1.); vK = vec2(aAt.y, aAt.x);
      gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
  fragmentShader: /* glsl */`uniform float uSeen; in vec3 vC; in vec2 vK; in vec3 vRel; void main() { float e = max(1. - vK.x * vK.x, 0.); outC = vec4(max(vC, 0.) * (e * e * 1.7 * uSeen) * exp(-length(vRel) * 100. / uHazeM * .5), 0.); }`,
};
/** Soft squares that face the camera: the flash of a burst, its light in the haze, and smoke that keeps the color of what burned last. */
const puffs = {
  vertexShader: /* glsl */`in vec4 aPuff; in vec4 aTint; out vec2 vU; out vec4 vT; void main() { vU = position.xy; vT = aTint; vec3 w = aPuff.xyz * ${U}, F = normalize(cameraPosition - w), R = normalize(cross(vec3(0., 1., 0.), F)), Up = cross(F, R); gl_Position = projectionMatrix * viewMatrix * vec4(w + (R * position.x + Up * position.y) * aPuff.w * ${U}, 1.); }`,
  fragmentShader: /* glsl */`uniform float uSeen; in vec2 vU; in vec4 vT; void main() { float d = length(vU), soft = pow(max(1. - d, 0.), 2.) * uSeen; if (vT.a > 1.5) { outC = vec4(vT.rgb * (soft * .30 + exp(-d * d * 60.) * .8 * uSeen), 0.); return; }
      float n = texture(uNoise, vU * .23 + vT.a * 7.).r * .6 + texture(uNoise, vU * .61 + vT.a * 3.).a * .4; float a = soft * smoothstep(.30, .72, n) * vT.a; outC = vec4(vT.rgb * a, a * .5); }`,
};

/** The long shimmering path of their light over the water, from under the burst to the viewer: every ripple that leans the right way flashes. */
const sheen = {
  vertexShader: /* glsl */`uniform vec4 uPath; uniform float uLevel; out vec3 vRel; out vec2 vS; out float vEnd; void main() { vEnd = smoothstep(0., .12, position.y) * (1. - smoothstep(12., 45., cameraPosition.y / ${U} - uLevel)); vec2 a = uPath.xy, e = cameraPosition.xz / ${U}, d = e - a; float l = length(d); d /= l; float t = 1. - pow(1. - position.y, 3.), left = l * (1. - t) + 5. * t; vec2 m = a + d * (l - left) + vec2(-d.y, d.x) * position.x * left * uPath.z; vS = vec2(position.x, left); vRel = vec3(m.x, uLevel, m.y) * ${U} - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(cameraPosition + vRel, 1.); if (cameraPosition.y < uLevel * ${U}) gl_Position = vec4(2., 2., 2., 1.); }`,
  fragmentShader: /* glsl */`in vec3 vRel; in vec2 vS; in float vEnd; uniform vec3 uShine; uniform float uBeat; uniform vec4 uPath; void main() { float far = vS.y; vec2 w = vec2(vS.x * uPath.z, log(far) * .8);
      float n = texture(uNoise, w * vec2(3.1, 5.3) + uBeat * vec2(.011, -.02)).a * .45 + texture(uNoise, w * vec2(9.7, 13.1) + uBeat * vec2(-.02, .03)).a * .35 + texture(uNoise, w * vec2(27., 31.) + uBeat * vec2(.03, .05)).a * .20;
      float e = exp(-vS.x * vS.x * 4.) * max(1. - vS.x * vS.x, 0.), calm = smoothstep(25., 160., far); vec3 c = uShine * mix(smoothstep(.44, .66, n), .45 + .5 * n, calm * .7) * e * (.55 + .45 * calm) * smoothstep(5., 24., far); outC = vec4(c * vEnd, 0.); }`, // only for someone low over the water: from high up nobody sees such a path
};

export function fireworks({ scene, shared, own, place, isPhone }) {
  const f = place.meta.rich.fireworks, stars = isPhone ? 110 : 230, owned = [], base = place.meta.base_m, a = (f.turn ?? 0) / 180 * Math.PI, meshes = [], light = new T.Vector3(), uSeen = { value: 1 };
  const color = c => new T.Vector3(...c), at = (right, up, ahead = 0) => new T.Vector3(f.at[0] + Math.cos(a) * right + Math.sin(a) * ahead, (f.z ?? 0) - base + up, -(f.at[1] - Math.sin(a) * right + Math.cos(a) * ahead));
  const how = { glslVersion: T.GLSL3, side: 2, transparent: true, depthWrite: false, premultipliedAlpha: true };
  const material = (o, extra) => { const m = new T.ShaderMaterial({ ...how, uniforms: { ...shared, ...own, uSeen, ...extra }, vertexShader: 'precision highp float;\n' + o.vertexShader, fragmentShader: COMMON + 'out vec4 outC;\n' + o.fragmentShader }); owned.push(m); return m; };
  const put = m => { m.frustumCulled = false; m.visible = false; m.renderOrder = 7; scene.add(m); meshes.push(m); return m; };

  // one ball and one fan of stars, spread evenly and then shaken a little, so that no pattern shows
  let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const ball = fan => {
    const corners = (SEGMENTS + 1) * 2, star = new Float32Array(stars * corners * 4), along = new Float32Array(stars * corners * 2), idx = [];
    for (let i = 0; i < stars; i++) {
      const y = fan ? .35 + .65 * rnd() : 1 - 2 * (i + .5) / stars, t = i * 2.399963 + rnd() * .5, r = Math.sqrt(Math.max(0, 1 - y * y)), d = new T.Vector3(r * Math.cos(t) + (rnd() - .5) * .16, y + (rnd() - .5) * .16, r * Math.sin(t) + (rnd() - .5) * .16).normalize(), w = rnd();
      for (let k = 0; k <= SEGMENTS; k++) for (const s of [0, 1]) { const o = i * corners + k * 2 + s; star.set([d.x, d.y, d.z, w], o * 4); along.set([k / SEGMENTS, s * 2 - 1], o * 2); if (k < SEGMENTS && !s) idx.push(o, o + 1, o + 2, o + 2, o + 1, o + 3); }
    }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(stars * corners * 3), 3)); g.setAttribute('aStar', new T.BufferAttribute(star, 4)); g.setAttribute('aAt', new T.BufferAttribute(along, 2)); g.setIndex(new T.BufferAttribute(new Uint16Array(idx), 1)); owned.push(g); return g;
  }, round = ball(false), up = ball(true);

  // a shell: [second it bursts, metres right of the barge, up, radius, kind, inner color, outer color, metres further away]
  const shells = f.shells.map(([when, right, high, reach, kind, inner, outer, ahead = 0]) => {
    const k = KINDS[kind], nature = NATURE[k], m = put(new T.Mesh(k === 3 ? up : round, material(streaks, { uFrom: { value: at(right, high, ahead) }, uNature: { value: new T.Vector4(...nature) }, uAge: { value: 0 }, uReach: { value: reach }, uKind: { value: k }, uWide: { value: reach * .0075 }, uInner: { value: color(inner) }, uOuter: { value: color(outer ?? inner) } })));
    return { when, m, from: at(right, high, ahead), rise: at(right * .35, 0, ahead), reach, lasts: nature[0] * 1.1, shade: color(inner).add(color(outer ?? inner)).multiplyScalar(.5), k };
  });
  const most = shells.length * 3, quad = new T.InstancedBufferGeometry(), puff = new Float32Array(most * 4), tint = new Float32Array(most * 4); quad.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0]), 3)); quad.setIndex([0, 1, 2, 2, 1, 3]);
  quad.setAttribute('aPuff', new T.InstancedBufferAttribute(puff, 4)); quad.setAttribute('aTint', new T.InstancedBufferAttribute(tint, 4)); owned.push(quad); const air = put(new T.Mesh(quad, material(puffs, {}))); air.renderOrder = 6;

  const strip = new T.PlaneGeometry(2, 1, 16, 40); strip.translate(0, .5, 0); owned.push(strip); const path = put(new T.Mesh(strip, material(sheen, { uPath: { value: new T.Vector4(f.at[0], -f.at[1], f.wide ?? .42, 0) }, uLevel: { value: (f.water ?? f.z ?? 0) - base + .25 }, uShine: { value: new T.Vector3() }, uBeat: { value: 0 } }))); path.renderOrder = 5; path.material.depthTest = false; // only boats stand in it, and the water itself would hide it far out

  let clock = f.start ?? 0, still = 0, last = '';
  /** Moves the show on by dt seconds. Returns whether it is running. key: what the page shows; the show rests once that has not changed for a while. */
  function play(key, dt, hold, seen = 1) {
    uSeen.value = seen;     still = key === last ? still + dt : 0; last = key; const running = still < REST && hold < .9; if (running) clock = (clock + Math.min(dt, .1)) % f.long; let n = 0; const glare = light.length(); light.set(0, 0, 0); // what the last frame gave off lights the smoke of this one
    const spot = (p, size, c, power, kind) => { puff.set([p.x, p.y, p.z, size], n * 4); tint.set([c.x * power, c.y * power, c.z * power, kind], n * 4); n++; };
    for (const s of shells) {
      let age = clock - s.when; if (age < -2) age += f.long; const on = age >= 0 && age < s.lasts; s.m.visible = on;
      if (on) { s.m.material.uniforms.uAge.value = age; const power = Math.exp(-age * 1.1) * Math.min(1, age * 12); spot(s.from, s.reach * 2.1, s.shade, power * .8, 2); light.addScaledVector(s.shade, power * s.reach / 90); }
      else if (age < 0 && age > -1.6 && s.k !== 3) { const t = 1 + age / 1.6, p = tmp.copy(s.rise).lerp(s.from, 1 - (1 - t) ** 1.8); spot(p, 3.5, ember, .9, 2); }          // on its way up
      if (age >= .5 && age < 9) { const p = tmp.copy(s.from); p.y -= age * 1.5; p.x += age * 3.2; spot(p, s.reach * (.7 + age * .07), s.shade, .16 * Math.exp(-age * .30) * Math.min(1, (age - .5) * 1.4) + (.03 + .05 * Math.min(1, glare)) * (1 - age / 9), .12 + .30 * (1 - age / 9) * Math.min(1, age - .5)); }
    }
    quad.instanceCount = n; quad.attributes.aPuff.needsUpdate = quad.attributes.aTint.needsUpdate = true; air.visible = n > 0; const g = path.material.uniforms; g.uShine.value.copy(light).multiplyScalar((f.shine ?? .8) * seen); g.uBeat.value = clock; path.visible = light.lengthSq() > 1e-4; return running;
  }
  const tmp = new T.Vector3(), ember = new T.Vector3(1.2, .75, .35);
  const lamp = new T.Vector3();
  const hide = () => { for (const m of meshes) m.visible = false; };
  return { meshes, get light() { return lamp.copy(light).multiplyScalar(f.lit ?? .10); }, play, hide, dispose() { for (const m of meshes) scene.remove(m); for (const x of owned) x.dispose(); meshes.length = owned.length = 0; } };
}
