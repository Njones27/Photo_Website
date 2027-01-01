// Aircraft that fly past while the page scrolls from one photo spot to the next, with their lights, fire and trails.
// A place asks for them in `rich.flights`, see scripts/bake/README.md. Their files are fetched after the place is on screen.
import * as T from './three.r187.min.js';
import { U, jets as skinShader, plumes, COMMON } from './shaders.js';
import { readModel } from './place.js';
import { MATERIALS } from './geometry.js';

const UP = new T.Vector3(0, 1, 0), STEPS = 26, smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** A smooth way through the points of a flight, [x, y, height, bank], cut into short pieces of known length. */
function wayOf(points) {
  const at = [], n = points.length;
  for (let k = 0; k < n - 1; k++) for (let i = 0; i < 40; i++) {
    const t = i / 40, [a, b, c, d] = [-1, 0, 1, 2].map(o => points[Math.min(n - 1, Math.max(0, k + o))]);
    at.push(b.map((_, q) => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3)));
  }
  at.push(points[n - 1]); const far = [0]; for (let i = 1; i < at.length; i++) far[i] = far[i - 1] + Math.hypot(at[i][0] - at[i - 1][0], at[i][1] - at[i - 1][1], at[i][2] - at[i - 1][2]);
  return { knot: k => far[k * 40], /** Where it is l metres along, and past either end straight on. */ point(l) {
    let lo = 0, hi = far.length - 2; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (far[m] <= l) lo = m; else hi = m - 1; } const f = (l - far[lo]) / (far[lo + 1] - far[lo] || 1); return at[lo].map((v, q) => q === 3 ? v + (at[lo + 1][3] - v) * Math.min(1, Math.max(0, f)) : v + (at[lo + 1][q] - v) * f);
  } };
}

/** seen(leg): where the camera is at that place in the scroll, { pos, yaw } in metres and degrees. */
export function hangar({ scene, shared, own, get, place, isPhone, seen }) {
  const flights = [], owned = [], base = place.meta.base_m;
  const material = o => { const m = new T.ShaderMaterial({ glslVersion: T.GLSL3, uniforms: { ...shared, ...own, uSkin: { value: null }, uSkinned: { value: 0 }, uTime: { value: 0 }, uRotor: { value: new T.Vector4() }, uTurn: { value: 0 }, uPaint: { value: new T.Vector4() }, uHull: { value: new T.Vector4(1, 1, 1, 1) }, uNumber: { value: new T.Vector4() }, uPipe: { value: new T.Vector4(0, -7.3, 0, .585) }, uTail: { value: new T.Vector3(0, 1, 1) } }, vertexShader: o.vertexShader, fragmentShader: COMMON + 'out vec4 outC;\n' + o.fragmentShader, ...o.how }); owned.push(m); return m; };
  const f = new T.Vector3(), r = new T.Vector3(), u = new T.Vector3(), p = new T.Vector3(), q = new T.Vector3(), eye = new T.Vector3(), v = new T.Vector3(), w = new T.Vector3();

  /** Fetch one flight and make its meshes. Returns them, so that the caller can warm them up. */
  const paint = k => { const c = place.meta.rich?.paints?.[k - 50]; return c ? [c[0], c[1], c[2], 14] : MATERIALS[k] ?? MATERIALS[2]; }; // colors of the place's own
  async function board(facts, signal) {
    const m = readModel(await get(isPhone && facts.lite || facts.file, 'arrayBuffer', signal)), n = m.mat.length, col = new Uint8Array(n * 4), geo = new T.BufferGeometry(), nor = new Int8Array(n * 4);
    for (let i = 0; i < n; i++) { const c = paint(m.mat[i]); for (let k = 0; k < 3; k++) { col[i * 4 + k] = Math.sqrt(c[k]) * 255; nor[i * 4 + k] = m.nor[i * 3 + k]; } col[i * 4 + 3] = c[3]; nor[i * 4 + 3] = m.open ? m.open[i] >> 1 : 127; }
    geo.setAttribute('position', new T.BufferAttribute(m.pos, 3)); geo.setAttribute('aN', new T.BufferAttribute(nor, 4, true)); geo.setAttribute('aC', new T.BufferAttribute(col, 4, true)); geo.setIndex(new T.BufferAttribute(m.idx, 1));
    const body = material(skinShader); owned.push(geo); if (facts.rotor) body.uniforms.uRotor.value.set(...facts.rotor); // [x, y, z, radius, radians a second]: what is above z and within the radius turns
    if (facts.skin) { const b = await createImageBitmap(await get(facts.skin, 'blob', signal), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), t = new T.Texture(b); t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = 4; t.needsUpdate = true; body.uniforms.uSkin.value = t; body.uniforms.uSkinned.value = 1; owned.push(t); }
    if (facts.paint) { // a skin in full color, see aircraft.py: four views under each other, and a row of numbers for the fins
      const { hull: h, gloss = .85, metal = 0, gold = 0, burn = 0, pipe } = facts, b = await createImageBitmap(await get(facts.paint, 'blob', signal), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), t = new T.Texture(b), u = body.uniforms; t.flipY = false; t.colorSpace = T.NoColorSpace; t.anisotropy = 4; t.needsUpdate = true; owned.push(t);
      u.uSkin.value = t; u.uPaint.value.set(1, gloss, metal, gold); u.uHull.value.set(h.long, h.half, h.up, h.tall); u.uTail.value.set(h.nose, h.digits ?? 0, burn); if (pipe) u.uPipe.value.set(...pipe);
    }
    const group = facts.group ?? [[0, 0, 0]], trails = facts.trails, engines = trails?.pipes ?? [0], craft = group.map((_, k) => { let own_ = body; if (facts.numbers) { own_ = material(skinShader); for (const n in body.uniforms) own_.uniforms[n] = body.uniforms[n]; const [[s, z], wide] = facts.hull.at; own_.uniforms.uNumber = { value: new T.Vector4(s, z, wide, facts.numbers[k] ?? 0) }; } const x = new T.Mesh(geo, own_); x.frustumCulled = false; x.matrixAutoUpdate = false; x.visible = false; x.renderOrder = 2; scene.add(x); return x; });
    // everything that glows or drifts, in one mesh of strips and squares whose corners are set anew for each frame
    const most = group.length * ((trails ? ((trails.tip ? 2 : 0) + engines.length * 2 + (trails.show ? 1 : 0) + (trails.over ? 1 : 0)) * STEPS + engines.length : 0) + (facts.lights?.length ?? 0) + (facts.props?.length ?? 0) + (facts.flares ? facts.flares.n * 5 : 0) + 2), air = new T.BufferGeometry(), at = new Float32Array(most * 12), look = new Float32Array(most * 16), index = new Uint16Array(most * 6);
    for (let i = 0; i < most; i++) index.set([0, 1, 2, 2, 1, 3].map(k => i * 4 + k), i * 6);
    air.setAttribute('position', new T.BufferAttribute(at, 3)); air.setAttribute('aK', new T.BufferAttribute(look, 4)); air.setIndex(new T.BufferAttribute(index, 1)); owned.push(air);
    const smoke = new T.Mesh(air, material(plumes)); smoke.frustumCulled = false; smoke.visible = false; smoke.renderOrder = 6; scene.add(smoke);
    flights.push({ ...facts, group, craft, smoke, air, at, look, legs: facts.path.map(k => k[0]), from: facts.path[0][0], to: facts.path[facts.path.length - 1][0], way: wayOf(facts.path.map(onMap)), drift: 0 }); return [...craft, smoke];
  }

  /** A point of a flight is [leg, metres ahead of the camera as it is then, to its right, above it, bank], or with a 1 at the end [leg, x, y, height above the sea, bank, 1]. */
  function onMap([leg, a, b, up, bank, fixed]) {
    if (fixed) return [a, b, up, bank]; const { x, y, z, yaw } = seen(leg), s = Math.sin(yaw), c = Math.cos(yaw); return [x + a * s + b * c, y + a * c - b * s, z + base + up, bank];
  }
  /** Metres along at a place in the scroll: each point is passed at its own leg, without a jolt between them. */
  function lengthAt({ legs, way }, leg) {
    let k = 0; while (k < legs.length - 2 && leg > legs[k + 1]) k++; const speed = i => (way.knot(i + 1) - way.knot(i)) / (legs[i + 1] - legs[i]), n = legs.length - 1, at = i => i <= 0 ? speed(0) : i >= n ? speed(n - 1) : 2 * speed(i - 1) * speed(i) / (speed(i - 1) + speed(i)), h = legs[k + 1] - legs[k], t = (leg - legs[k]) / h;
    return (2 * t ** 3 - 3 * t * t + 1) * way.knot(k) + (t ** 3 - 2 * t * t + t) * h * at(k) + (3 * t * t - 2 * t ** 3) * way.knot(k + 1) + (t ** 3 - t * t) * h * at(k + 1);
  }

  /** Where aircraft k of a flight is, l metres along: sets p, f forward, r right and u up, in the scene's own directions but in metres. */
  function pose(a, k, l) {
    const [x, y, z, bank] = a.way.point(l), [x1, y1, z1] = a.way.point(l + 4), [dx, dy, dz] = a.group[k], b = bank / 180 * Math.PI, lean = (a.nose ?? 0) / 180 * Math.PI;
    f.set(x1 - x, z1 - z, y - y1).normalize(); r.crossVectors(f, UP).normalize(); u.crossVectors(r, f); p.set(x, z - base, -y).addScaledVector(r, dx).addScaledVector(f, dy).addScaledVector(u, dz);
    q.copy(r).multiplyScalar(Math.cos(b)).addScaledVector(u, -Math.sin(b)); u.multiplyScalar(Math.cos(b)).addScaledVector(r, Math.sin(b)); r.copy(q); q.copy(f).multiplyScalar(Math.cos(lean)).addScaledVector(u, Math.sin(lean)); u.multiplyScalar(Math.cos(lean)).addScaledVector(f, -Math.sin(lean)); f.copy(q);
  }

  /** On the ramp, once and for all. */
  function stand(a) { if (!a.stands) a.group.forEach((_, k) => { pose(a, k, 0); a.craft[k].matrix.set(r.x * U, f.x * U, u.x * U, p.x * U, r.y * U, f.y * U, u.y * U, p.y * U, r.z * U, f.z * U, u.z * U, p.z * U, 0, 0, 0, 1); a.craft[k].matrixWorldNeedsUpdate = true; }); a.stands = true; }
  /** Nothing in the air: only what is parked, also on the way down to the first place. It moves nothing, so the page can be still. */
  const rest = leg => { for (const a of flights) { const on = !!a.parked && leg > a.from && leg < a.to; if (on) stand(a); for (const x of a.craft) x.visible = on; a.smoke.visible = false; } };
  /** Put everything where it belongs for a place in the scroll. Returns whether something still moves by itself. */
  function fly(leg, hold, dt, cam, time) {
    let any = false; eye.copy(cam.position).multiplyScalar(1 / U);
    for (const a of flights) {
      const on = leg > a.from && leg < a.to; for (const x of a.craft) x.visible = on; a.smoke.visible = on && !a.parked; if (!on) { a.drift = 0; continue; }
      if (a.parked) { stand(a); continue; }
      any ||= a.drift < (a.far ?? 40); if (hold < .5) a.drift = Math.min(a.drift + dt * (a.slow ?? 7), a.far ?? 40); // it never quite stops when the page does
      const along = lengthAt(a, leg) + a.drift; let quad = 0; const show = smooth(a.from, a.from + .04, leg);
      const corner = (i, c, x, y, kind, power) => { const o = (i * 4 + c) * 3, l = (i * 4 + c) * 4; a.at[o] = v.x * U; a.at[o + 1] = v.y * U; a.at[o + 2] = v.z * U; a.look[l] = x; a.look[l + 1] = y; a.look[l + 2] = kind; a.look[l + 3] = power; };
      /** A square of light that faces the camera. */
      const light = (size, kind, power) => { w.copy(eye).sub(q).normalize(); const rx = r1.crossVectors(w, UP).normalize(), uy = u1.crossVectors(rx, w); for (let c = 0; c < 4; c++) { const sx = c & 1 ? 1 : -1, sy = c & 2 ? 1 : -1; v.copy(q).addScaledVector(w, .6).addScaledVector(rx, sx * size).addScaledVector(uy, sy * size); corner(quad, c, sx, sy, kind, power); } quad++; };
      /** A strip behind the aircraft, from places it has passed. */
      const strip = (dx, dy, dz, long, w0, w1, kind, power, k) => {
        for (let i = 0; i <= STEPS; i++) {
          const t = (i / STEPS) ** 1.6, back = t * long; pose(a, k, along - back); q.copy(p).addScaledVector(r, dx).addScaledVector(f, dy).addScaledVector(u, dz); w.copy(q).sub(eye); r1.crossVectors(f, w).normalize(); const wide = w0 + (w1 - w0) * Math.sqrt(t);
          for (const s of [0, 1]) { v.copy(q).addScaledVector(r1, (s ? 1 : -1) * wide); if (i < STEPS) corner(quad + i, s, s ? 1 : -1, t, kind, power); if (i) corner(quad + i - 1, 2 + s, s ? 1 : -1, t, kind, power); }
        } quad += STEPS;
      };
      a.group.forEach((_, k) => {
        pose(a, k, along); a.craft[k].matrix.set(r.x * U, f.x * U, u.x * U, p.x * U, r.y * U, f.y * U, u.y * U, p.y * U, r.z * U, f.z * U, u.z * U, p.z * U, 0, 0, 0, 1); a.craft[k].matrixWorldNeedsUpdate = true;
        const toEye = w.copy(eye).sub(p).normalize(), ahead = toEye.dot(f); P0.copy(p); F0.copy(f); R0.copy(r); U0.copy(u);
        if (a.trails) {
          const { tip, engine, pipes = [0], low = 0, soot = .5, fire = 1, flame = [5.2, .46, .10, 4], glow = 2.6, vapor = .62, over, show: white } = a.trails;
          if (tip) { const [tx, ty, tz] = tip; strip(-tx, ty, tz, 95, .05, .55, 2, vapor * show, k); strip(tx, ty, tz, 95, .05, .55, 2, vapor * show, k); }
          for (const x of pipes) { if (soot) strip(x, engine, low, 150, .5, 3.4, 3, soot * show, k); if (fire) { strip(x, engine, low, flame[0], flame[1], flame[2], flame[3], fire, k); q.copy(P0).addScaledVector(R0, x).addScaledVector(F0, engine - .3).addScaledVector(U0, low); light(glow, 5, smooth(-.35, .75, -ahead) * 1.1 * fire); } }
          if (white) strip(white[0], white[1], white[2], 420, .22, white[3] ?? 3, 11 + (along / 30 - Math.floor(along / 30)) * .4, show, k); // the smoke of an air show, which stays where it was made
          if (over) strip(over[0], over[1], over[2], over[3], over[4], over[5], 12, over[6] * show, k);                                      // the cloud that a hard turn draws over the wings
        }
        for (const [x, y, z, size, blades = 3] of a.props ?? []) for (let c = 0, i = quad++; c < 4; c++) { const sx = c & 1 ? 1 : -1, sy = c & 2 ? 1 : -1; v.copy(P0).addScaledVector(R0, x + sx * size).addScaledVector(F0, y).addScaledVector(U0, z + sy * size); corner(i, c, sx, sy, 10, blades); }
        if (a.flares) for (let i = 0; i < a.flares.n; i++) { // each falls behind, burning, and draws a line of smoke
          const from = a.flares.at * a.way.knot(a.legs.length - 1) + i * a.flares.gap, d = along - from, side = i % 2 ? 1 : -1; if (d < 0 || d > 260) continue; pose(a, k, from);
          const at = t => q.copy(p).addScaledVector(f, d * .55 * t).addScaledVector(r, side * d * .10 * t).addScaledVector(UP, -.0011 * d * d * t * t - d * .03 * t);
          for (let j = 0; j < 4; j++) for (const [e, t] of [[0, j / 4], [1, (j + 1) / 4]]) { at(t); w.copy(q).sub(eye); r1.crossVectors(f, w).normalize(); for (const s of [0, 1]) { v.copy(q).addScaledVector(r1, (s ? 1 : -1) * (.5 + 1.5 * (1 - t) * Math.min(1, d / 60))); corner(quad + j, e * 2 + s, s ? 1 : -1, 1 - t, 14, show); } } quad += 4; at(1); light(3.4 * (1 - d / 330), 13, 1 - d / 300);
        }
        for (const [x, y, z, size, kind, power] of a.lights ?? []) { q.copy(P0).addScaledVector(R0, x).addScaledVector(F0, y).addScaledVector(U0, z); const blink = kind === 8 ? (time * 1.1 % 1 < .09 ? 1 : 0) : kind === 1 ? smooth(.55, .97, ahead) : 1; light(size * (kind === 1 ? .35 + .65 * blink : 1), kind, power * blink); }
      });
      a.air.setDrawRange(0, quad * 6); a.air.attributes.position.needsUpdate = a.air.attributes.aK.needsUpdate = true; a.smoke.material.uniforms.uTime.value = time; if (a.rotor) for (const x of a.craft) x.material.uniforms.uTurn.value = time * a.rotor[4] % (Math.PI * 2);
    }
    return any;
  }
  const r1 = new T.Vector3(), u1 = new T.Vector3(), P0 = new T.Vector3(), F0 = new T.Vector3(), R0 = new T.Vector3(), U0 = new T.Vector3();
  const hide = () => { for (const a of flights) { for (const x of a.craft) x.visible = false; a.smoke.visible = false; } };
  const dispose = () => { for (const a of flights) for (const x of [...a.craft, a.smoke]) scene.remove(x); for (const x of owned) x.dispose(); flights.length = owned.length = 0; };
  return { board, fly, rest, hide, dispose, get ready() { return flights.length; }, near: leg => flights.some(a => !a.parked && leg > a.from && leg < a.to) };
}
