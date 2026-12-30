// The camera path: down from an overview to the photographer's eye, on to each later spot, and back out.
import * as T from './three.r187.min.js';
import { U } from './shaders.js';
import { LOOK } from './settings.js';
const { PI } = Math, rad = d => d * PI / 180, deg = r => r / PI * 180;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const v = () => new T.Vector3(), UP = new T.Vector3(0, 1, 0), m4 = new T.Matrix4();
const dirOf = (az, el) => new T.Vector3(Math.sin(rad(az)) * Math.cos(rad(el)), Math.sin(rad(el)), -Math.cos(rad(az)) * Math.cos(rad(el)));
const look = (from, to) => new T.Quaternion().setFromRotationMatrix(m4.lookAt(from, to, UP));

export function cameraPath(place) {
  const { meta, topAt, heightAt, inside } = place, scale = meta.size_m / 10000, relief = place.buildings.length ? LOOK.reliefCity : LOOK.relief;
  const spots = meta.spots.map(s => {
    const eye = Math.max(s.z - meta.base_m, inside(s.x, s.y) ? heightAt(s.x, s.y) + 1.5 : -1e9); // map heights can be a little off: never start underground
    const spot = { ...s, pos: new T.Vector3(s.x, eye, -s.y), quat: look(v(), dirOf(s.yaw, s.pitch)), approach: s.steep ?? 9 }; // steep: a tower stands behind the photographer, so come down past it
    // come in steeply enough to clear the hills and roofs behind the photographer
    for (let turn = -20; turn <= 20; turn += 5) for (let d = 8; d < 2500 * scale; d *= 1.12) {
      const a = rad(s.yaw + 180 + turn), top = topAt(s.x + Math.sin(a) * d, s.y + Math.cos(a) * d);
      if (top > eye) spot.approach = Math.max(spot.approach, Math.min(78, deg(Math.atan2(top + 6 - eye, d))));
    }
    return spot;
  });
  /** The way from spot i straight to spot j: which way to turn, and a hop that grows until it clears everything on the way. */
  const ways = {}, way = (i, j) => ways[`${i} ${j}`] ??= j === i + 1 && spots[j].via ? guided(spots[i], spots[j]) : (() => {
    const a = spots[i], b = spots[j], gap = a.pos.distanceTo(b.pos), n = clamp(Math.ceil(gap / 8), 8, 400) | 0, turn = ((b.yaw - a.yaw + 540) % 360) - 180, wide = smooth(25, 130, Math.abs(turn)); let best = null;
    for (const p of [1, .7, .45, .3]) {
      let h = Math.max(gap * .16, wide * LOOK.turnRise); const first = h;
      for (let k = 1; k < n; k++) { const t = k / n, y = mix(a.pos.y, b.pos.y, t), top = topAt(mix(a.x, b.x, t), mix(a.y, b.y, t)); if (top > y) h = Math.max(h, (top + 12 - y) / Math.sin(t * PI) ** p); }
      if (!best || h < best.h * .7) best = { h, p, turn, wide }; if (best.h === first) break;
    }
    return best;
  })();
  /** A way with places to pass on it, `via` of the spot it leads to: each [x, y, metres above the ground, heading, pitch, degrees across the lens]. A smooth line runs through all of them, and none is passed in a hurry. */
  function guided(a, b) {
    const flat = (s, fov) => [s.pos.x, s.pos.y, s.pos.z, s.yaw, s.pitch, fov], P = [flat(a), ...b.via.map(([x, y, up, yaw, pitch, fov]) => [x, heightAt(x, y) + up, -y, yaw, pitch, Math.tan(rad(fov / 2))]), flat(b)], at = [0];
    for (let k = 1; k < P.length; k++) { P[k][3] = P[k - 1][3] + ((P[k][3] - P[k - 1][3] + 540) % 360) - 180; at[k] = at[k - 1] + Math.sqrt(Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1], P[k][2] - P[k - 1][2])) + Math.abs(P[k][3] - P[k - 1][3]) * .03; }
    const slope = (k, c) => { if (!k || k === P.length - 1) return 0; const l = (P[k][c] - P[k - 1][c]) / (at[k] - at[k - 1]), r = (P[k + 1][c] - P[k][c]) / (at[k + 1] - at[k]); return l * r <= 0 ? 0 : 2 * l * r / (l + r); }; // never past a point on the way to the next
    return { via: true, point(t, k0, k1) {
      P[0][5] = k0; P[P.length - 1][5] = k1; const u = t * at[at.length - 1]; let k = 0; while (k < P.length - 2 && u > at[k + 1]) k++; const w = at[k + 1] - at[k], f = (u - at[k]) / w, g = f * f, h = g * f;
      return P[k].map((p, c) => (2 * h - 3 * g + 1) * p + (h - 2 * g + f) * w * slope(k, c) + (3 * g - 2 * h) * P[k + 1][c] + (h - g) * w * slope(k + 1, c));
    } };
  }
  const CENTER = new T.Vector3(-150, 0, 150).multiplyScalar(scale * U);
  const pose = { pos: v(), quat: new T.Quaternion(), k: 1, cx: 0, cy: 0, sky: 0, ex: 1, trees: 0, mark: 1, trail: 0, spot: 0, ends: [0], level: 1 }; // ends: the spots the camera is between; spot: the nearest one; level: how far the water's own height can be trusted between two spots
  const lens = (s, { vw, vh, photo }) => s === spots[0] ? Math.tan(rad(s.hfov / 2)) / (photo.w / 2) : Math.tan(rad(Math.max(s.hfov, s.minLens ?? LOOK.minLens) / 2)) / (Math.max(vw, vh * .9) / 2);

  /** From the overview (t = 0) to a spot (t = 1). Distance shrinks by a steady ratio, so the drop feels even all the way in. */
  function descend(t, spot, az0, size) {
    const e = t * t * (3 - 2 * t) * .35 + smooth(0, 1, t) * .65, { vw, vh, photo } = size;
    const tall = vw < vh, reach = (tall ? 268 : 208) * scale, ov = dirOf(az0, tall ? 42 : 33).multiplyScalar(reach).add(CENTER);
    const ex = mix(relief, 1, smooth(.12, .5, e)), end = spot.pos.clone().multiplyScalar(U); end.y *= ex;
    const off = ov.clone().sub(end), d0 = off.length(), el0 = deg(Math.asin(off.y / d0)), azA = deg(Math.atan2(off.x, -off.z));
    const azB = spot.yaw + 180 + (spot.beside ?? 0), turn = ((azB - azA + 540) % 360) - 180, d1 = .5 * scale;
    const d = d1 * (Math.pow(d0 / d1 + 1, 1 - e) - 1), side = smooth(0, .8, e);
    pose.pos.copy(dirOf(azA + turn * side, mix(el0, spot.approach, e * e))).multiplyScalar(d).add(end);
    const aim = CENTER.clone().lerp(end, smooth(0, .3, e)), far = look(pose.pos, d > .01 * scale ? aim : end);
    pose.quat.copy(far).slerp(spot.quat, smooth(.55, .97, e));
    // zoom and center: the overview is framed for the title; arrival matches the photo's own lens and place on screen exactly
    const kO = Math.tan(rad(17)) / Math.min(vh * .5, vw * (tall ? .56 : .32)), kP = lens(spot, size), z = smooth(.15, .85, e), cover = spot === spots[0];
    pose.k = Math.exp(mix(Math.log(kO), Math.log(kP), z));
    pose.cx = mix(tall ? vw * .5 : vw * .635, cover ? photo.x : vw / 2, z); pose.cy = mix(tall ? vh * .40 : vh * .45, cover ? photo.y : vh / 2, z);
    pose.sky = smooth(.20, .50, e); pose.ex = ex; pose.trees = smooth(.42, .70, e); pose.mark = 1 - smooth(.34, .56, e); pose.trail = 1 - smooth(.90, .985, t); pose.spot = spots.indexOf(spot); pose.ends = [pose.spot]; pose.level = 1;
  }
  /** On from spot i to spot j, straight there. t has its own easing already. In a wide turn the lens opens up, so that the scene never sweeps past. */
  function travel(i, j, t, size) {
    if (j === i + 1 && spots[j].early) t = clamp(t / (1 - spots[j].early)); // there before the page is, to watch something pass
    const a = spots[i], b = spots[j], { vw, vh, photo } = size, hop = way(i, j), mid = Math.sin(clamp(t) * PI), k0 = lens(a, size), k1 = lens(b, size);
    pose.pos.lerpVectors(a.pos, b.pos, t).multiplyScalar(U); if (!hop.via) pose.pos.y += mid ** hop.p * hop.h * U;
    if (t <= 0 || t >= 1) pose.quat.copy(t > 0 ? b.quat : a.quat); else pose.quat.copy(look(v(), dirOf(a.yaw + (hop.turn ?? 0) * t, mix(a.pitch, b.pitch, t)))); // turning about the upright, so the horizon stays level
    if (hop.via && t > 0 && t < 1) { const [x, y, z, yaw, pitch, k] = hop.point(t, k0 * Math.max(vw, vh * .9) / 2, k1 * Math.max(vw, vh * .9) / 2); pose.pos.set(x, y, z).multiplyScalar(U); pose.quat.copy(look(v(), dirOf(yaw, pitch))); hop.k = k / (Math.max(vw, vh * .9) / 2); }
    const cx = i ? vw / 2 : photo.x, cy = i ? vh / 2 : photo.y; pose.k = mix(k0, k1, k1 > k0 ? 1 - (1 - t) ** 2 : t * t) + (hop.wide ?? 0) * mid * LOOK.turnLens / (Math.max(vw, vh * .9) / 2); if (hop.via && t > 0 && t < 1) pose.k = hop.k; pose.cx = mix(cx, j ? vw / 2 : photo.x, t); pose.cy = mix(cy, j ? vh / 2 : photo.y, t);
    pose.sky = 1; pose.ex = 1; pose.trees = 1; pose.mark = 0; pose.trail = 0; pose.spot = t < .5 ? i : j; pose.ends = [i, j]; pose.level = a.mirror === b.mirror ? 1 : smooth(.04, .25, Math.abs(t - .5));
  }
  const inAz = spots[0].yaw + 180 + LOOK.swingIn;
  /** s: { dive 0..1, leg 0..spots-1, lift 0..1, end, hop }. hop: [from, to, 0..1], the way between two spots, which need not be neighbours; without it the way follows leg. end is the spot the way out starts from, normally the last photo's; the place's last spot when left out. */
  function at(s, turn, size) {
    if (s.lift > 0) { const last = spots[s.end] ?? spots.at(-1); descend(1 - s.lift, last, last.yaw + 180 + LOOK.swingOut + turn * LOOK.spin, size); }
    else if (s.hop) travel(...s.hop, size);
    else if (s.leg > 0 && spots.length > 1) { const i = Math.min(Math.floor(s.leg), spots.length - 2); travel(i, i + 1, s.leg - i, size); }
    else descend(s.dive, spots[0], inAz + turn * LOOK.spin, size);
    return pose;
  }
  /** The camera's height over whatever is under it, in metres. */
  const clearance = () => pose.pos.y / U / pose.ex - topAt(pose.pos.x / U, -pose.pos.z / U);
  /** The camera's height over the land at the spots, in metres. Never over what it flies past, or every roof would show. */
  const land = Math.max(...spots.map(s => inside(s.pos.x, -s.pos.z) ? heightAt(s.pos.x, -s.pos.z) : 0)), height = () => pose.pos.y / U / pose.ex - land;
  const aloft = Math.max(0, ...spots.map(s => s.pos.y - land)); // how high the highest spot hangs over it
  return { at, clearance, height, aloft, spots, scale };
}
