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
    const spot = { ...s, pos: new T.Vector3(s.x, eye, -s.y), quat: look(v(), dirOf(s.yaw, s.pitch)), approach: 9 };
    // come in steeply enough to clear the hills and roofs behind the photographer
    for (let turn = -20; turn <= 20; turn += 5) for (let d = 8; d < 2500 * scale; d *= 1.12) {
      const a = rad(s.yaw + 180 + turn), top = topAt(s.x + Math.sin(a) * d, s.y + Math.cos(a) * d);
      if (top > eye) spot.approach = Math.max(spot.approach, Math.min(78, deg(Math.atan2(top + 6 - eye, d))));
    }
    return spot;
  });
  /** The way from spot i straight to spot j: which way to turn, and a hop that grows until it clears everything on the way. */
  const ways = {}, way = (i, j) => ways[`${i} ${j}`] ??= (() => {
    const a = spots[i], b = spots[j], gap = a.pos.distanceTo(b.pos), n = clamp(Math.ceil(gap / 8), 8, 400) | 0, turn = ((b.yaw - a.yaw + 540) % 360) - 180, wide = smooth(25, 130, Math.abs(turn)); let best = null;
    for (const p of [1, .7, .45, .3]) {
      let h = Math.max(gap * .16, wide * LOOK.turnRise); const first = h;
      for (let k = 1; k < n; k++) { const t = k / n, y = mix(a.pos.y, b.pos.y, t), top = topAt(mix(a.x, b.x, t), mix(a.y, b.y, t)); if (top > y) h = Math.max(h, (top + 12 - y) / Math.sin(t * PI) ** p); }
      if (!best || h < best.h * .7) best = { h, p, turn, wide }; if (best.h === first) break;
    }
    return best;
  })();
  const CENTER = new T.Vector3(-150, 0, 150).multiplyScalar(scale * U);
  const pose = { pos: v(), quat: new T.Quaternion(), k: 1, cx: 0, cy: 0, sky: 0, ex: 1, trees: 0, mark: 1, trail: 0, spot: 0, level: 1 }; // spot: the nearest one; level: how far the water's own height can be trusted between two spots
  const lens = (s, { vw, vh, photo }) => s === spots[0] ? Math.tan(rad(s.hfov / 2)) / (photo.w / 2) : Math.tan(rad(Math.max(s.hfov, LOOK.minLens) / 2)) / (Math.max(vw, vh * .9) / 2);

  /** From the overview (t = 0) to a spot (t = 1). Distance shrinks by a steady ratio, so the drop feels even all the way in. */
  function descend(t, spot, az0, size) {
    const e = t * t * (3 - 2 * t) * .35 + smooth(0, 1, t) * .65, { vw, vh, photo } = size;
    const tall = vw < vh, reach = (tall ? 268 : 208) * scale, ov = dirOf(az0, tall ? 42 : 33).multiplyScalar(reach).add(CENTER);
    const ex = mix(relief, 1, smooth(.12, .5, e)), end = spot.pos.clone().multiplyScalar(U); end.y *= ex;
    const off = ov.clone().sub(end), d0 = off.length(), el0 = deg(Math.asin(off.y / d0)), azA = deg(Math.atan2(off.x, -off.z));
    const azB = spot.yaw + 180, turn = ((azB - azA + 540) % 360) - 180, d1 = .5 * scale;
    const d = d1 * (Math.pow(d0 / d1 + 1, 1 - e) - 1), side = smooth(0, .8, e);
    pose.pos.copy(dirOf(azA + turn * side, mix(el0, spot.approach, e * e))).multiplyScalar(d).add(end);
    const aim = CENTER.clone().lerp(end, smooth(0, .3, e)), far = look(pose.pos, d > .01 * scale ? aim : end);
    pose.quat.copy(far).slerp(spot.quat, smooth(.55, .97, e));
    // zoom and center: the overview is framed for the title; arrival matches the photo's own lens and place on screen exactly
    const kO = Math.tan(rad(17)) / Math.min(vh * .5, vw * (tall ? .56 : .32)), kP = lens(spot, size), z = smooth(.15, .85, e), cover = spot === spots[0];
    pose.k = Math.exp(mix(Math.log(kO), Math.log(kP), z));
    pose.cx = mix(tall ? vw * .5 : vw * .635, cover ? photo.x : vw / 2, z); pose.cy = mix(tall ? vh * .40 : vh * .45, cover ? photo.y : vh / 2, z);
    pose.sky = smooth(.20, .50, e); pose.ex = ex; pose.trees = smooth(.42, .70, e); pose.mark = 1 - smooth(.34, .56, e); pose.trail = 1 - smooth(.90, .985, t); pose.spot = spots.indexOf(spot); pose.level = 1;
  }
  /** On from spot i to spot j, straight there. t has its own easing already. In a wide turn the lens opens up, so that the scene never sweeps past. */
  function travel(i, j, t, size) {
    const a = spots[i], b = spots[j], { vw, vh, photo } = size, hop = way(i, j), mid = Math.sin(clamp(t) * PI), k0 = lens(a, size), k1 = lens(b, size);
    pose.pos.lerpVectors(a.pos, b.pos, t).multiplyScalar(U); pose.pos.y += mid ** hop.p * hop.h * U;
    if (t <= 0 || t >= 1) pose.quat.copy(t > 0 ? b.quat : a.quat); else pose.quat.copy(look(v(), dirOf(a.yaw + hop.turn * t, mix(a.pitch, b.pitch, t)))); // turning about the upright, so the horizon stays level
    const cx = i ? vw / 2 : photo.x, cy = i ? vh / 2 : photo.y; pose.k = mix(k0, k1, k1 > k0 ? 1 - (1 - t) ** 2 : t * t) + hop.wide * mid * LOOK.turnLens / (Math.max(vw, vh * .9) / 2); pose.cx = mix(cx, j ? vw / 2 : photo.x, t); pose.cy = mix(cy, j ? vh / 2 : photo.y, t);
    pose.sky = 1; pose.ex = 1; pose.trees = 1; pose.mark = 0; pose.trail = 0; pose.spot = t < .5 ? i : j; pose.level = a.mirror === b.mirror ? 1 : smooth(.04, .25, Math.abs(t - .5));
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
  return { at, clearance, spots, scale };
}
