// The home page's way out: the cover photo closes onto the place it shows, the view lifts out of that place, and keeps going until the block is one light on a dark
// topographic map of the country, among a light for every other place. It is a clip drawn beforehand (film.js) that follows the scroll. No 3D runs here, so nothing can hold a scroll up.
//
//   const opening = createOpening({ film, section, pin, img, copy, block, map, lights, zones, ground, still, turned });
//
// section: the tall part of the page, pin: what sticks to the screen in it, img: the cover photo filling the pin (object-fit: cover).
// copy, block, map: the words over the photo, over the block and over the map. lights: [{ x, y, el }], a link for each light, with its km on the map (toKm in earth.js), placed here.
// zones: the same for the names of the grid zones, which show only where nothing else is.
// ground(x, y): the map's heights in km, or null as long as they are not here. still(): called when this browser cannot show the clip, turned(): when the screen is now upright or wide and the clip for the other shape is needed.
import { nameBox, onEarth, placeNames, zonesWithRoom } from './earth.js';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); }, over = (a, b, v) => clamp((v - a) / (b - a));
const FASTEST = 1.5, FOLLOW = 12; // the view never flies faster than this many screens of scroll a second, so that a hard flick is a glide and not a rush that makes one dizzy; and how closely it follows below that: 1 / FOLLOW seconds behind

/** Where the scroll is, in screen heights from the top of the section. The section is 5.2 screens tall.
    From the block to the map is one move that plays by itself: it starts once the scroll is past out[1], goes back once it is before out[0], and never stops halfway.
    The map then stays exactly where it is until the section ends. */
export const STEPS = { words: [.02, .42], close: [.10, .85], lift: [.66, 2.45], name: [2.1, 2.45], out: [2.7, 2.8], keep: 2.5 };
const FLY = { out: 2.6, back: 1.8 }; // seconds

export function createOpening({ film, section, pin, img, copy, block, map, lights, zones = [], ground = () => null, still, turned }) {
  let box = null, gone = false, raf = 0, last = 0, ys = 0, waited = 0, behind = true, fly = 0, goal = 0, sides = null, seen = [];

  function measure() {
    const r = section.getBoundingClientRect(), vw = pin.clientWidth, ch = pin.offsetHeight, ar = img.naturalWidth / img.naturalHeight || 16 / 9, w = Math.max(vw, ch * ar), [px, py] = getComputedStyle(img).objectPosition.split(' ').map(s => parseFloat(s) / 100);
    const vh = copy.parentElement.offsetHeight; // the part of the screen that is always in view; the pin may run on under a phone's toolbar
    box = { vw, vh, ch, top: r.top + scrollY, photo: { x: (vw - w) * px + w / 2, y: (ch - w / ar) * py + w / ar / 2, w, h: w / ar } }; sides = null;
  }
  const stateAt = y => { const t = (y - box.top) / box.vh, S = STEPS, on = k => over(...S[k], t); return { t, words: 1 - smooth(...S.words, t), open: 1 - on('close'), dive: 1 - on('lift'), name: smooth(...S.name, t) * (1 - smooth(0, .3, fly)), out: smooth(0, 1, fly), lights: smooth(.78, 1, fly) }; };
  const spot = l => ex => onEarth(l.x, l.y, ground(l.x, l.y) * ex);

  /** Fit the whole map to this screen: every light and its name on it, clear of the top bar and the words below. */
  function fitMap() {
    const { vw, vh, ch } = box, low = vw >= vh && vh < 500, tall = vw < vh, { w, h } = film.index, room = [14, low ? 58 : vh < 700 ? 68 : 84, vw - 14, vh - (tall ? vh > 600 ? 166 : 112 : low ? 24 : 56)];
    const names = lights.map(l => ({ ...film.atEnd(spot(l)), w: l.el.querySelector('span').offsetWidth })), put = e => names.map(n => ({ x: e.x + n.x * e.q, y: e.y + n.y * e.q, w: n.w }));
    const cover = Math.max(vw / w, ch / h); let e = { q: cover, x: (vw - w * cover) / 2, y: (ch - h * cover) / 2 };
    for (let i = 0; i < 40; i++) {
      const on = put(e); if (i % 10 === 0) sides = placeNames(on, room);
      const all = on.map((p, n) => nameBox(p, sides[n])), l = Math.min(...on.map(p => p.x - 9), ...all.map(a => a[0])), r = Math.max(...on.map(p => p.x + 9), ...all.map(a => a[2])), t = Math.min(...on.map(p => p.y - 14), ...all.map(a => a[1])), b = Math.max(...on.map(p => p.y + 14), ...all.map(a => a[3]));
      const z = clamp(Math.min((room[2] - room[0]) / (r - l), (room[3] - room[1]) / (b - t)), .9, 1.1), q = Math.max(e.q * z, 0), cx = (l + r) / 2, cy = (t + b) / 2, X = (room[0] + room[2]) / 2, Y = (room[1] + room[3]) / 2, k = q / e.q;
      e = { q, x: X + (e.x - cx) * k, y: Y + (e.y - cy) * k };
      // no bare edge where the lights leave a choice
      const free = (v, size, from, to, a, c) => { const min = a - from, max = c - to, want = clamp(0, size - v.n * q - v.p, -v.p); return want < min ? min : want > max ? max : want; };
      const spare = put(e), bx = spare.map((p, n) => nameBox(p, sides[n])); e.x += free({ n: w, p: e.x }, vw, Math.min(...bx.map(a => a[0]), ...spare.map(p => p.x - 9)), Math.max(...bx.map(a => a[2]), ...spare.map(p => p.x + 9)), room[0], room[2]); e.y += free({ n: h, p: e.y }, ch, Math.min(...bx.map(a => a[1]), ...spare.map(p => p.y - 14)), Math.max(...bx.map(a => a[3]), ...spare.map(p => p.y + 14)), room[1], room[3]);
    }
    film.setEnd(e); lights.forEach((l, i) => { l.el.dataset.side = sides[i]; });
    const marks = zones.map(z => { const p = film.atEnd(spot(z)); return { x: e.x + p.x * e.q, y: e.y + p.y * e.q, w: z.el.offsetWidth }; }), words = map.querySelector('.map-copy')?.getBoundingClientRect(), pinned = pin.getBoundingClientRect();
    const free = zonesWithRoom(marks, put(e), sides, [0, room[1], vw, vh - 40], words ? [[words.left - 20, words.top - pinned.top - 12, words.right + 20, vh]] : []); seen = zones.filter((z, i) => { z.el.hidden = !free[i]; return free[i]; });
  }
  function paint(s) {
    const o = s.open, e = 1 - (1 - o) ** 3, inX = (1 - e) * 42, inY = (1 - e) * 40, put = (el, a) => { el.style.opacity = a; el.style.visibility = a > .01 ? 'visible' : 'hidden'; };
    put(img, smooth(0, .22, o)); img.style.clipPath = o < 1 ? `inset(${inY}% ${inX}% round ${(1 - e) * 14}px)` : 'none';
    pin.style.setProperty('--veil', smooth(.55, 1, o)); put(copy, s.words); put(block, s.name); put(map, s.lights);
    if (s.lights > 0 && sides) for (const l of [...lights, ...seen]) { const { x, y } = film.toScreen(spot(l), s, box); l.el.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`; }
  }

  function frame(now) {
    raf = 0; if (gone || !box) return; if (film.failed) return giveUp();
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; const moving = film.ready && film.fits(box);
    if (moving && !sides && ground(0, 0) !== null) fitMap();
    const target = moving ? scrollY : box.top, gap = target - ys, below = target > box.top + section.offsetHeight; // until then the photo simply stays
    if (!moving && scrollY > box.top + box.vh * .3) { waited += dt; if (waited > 14) return giveUp(); }
    if (Math.abs(gap) < box.vh * .1) behind = !moving; const step = gap * (1 - Math.exp(-dt * FOLLOW)), most = box.vh * FASTEST * dt; // behind: scrolled on before there was anything to show
    ys = below || Math.abs(gap) < .4 ? target : !behind && Math.abs(gap) > box.vh * 5 ? target : ys + clamp(step, -most, most);
    const at = (ys - box.top) / box.vh, S = STEPS; goal = at > S.out[1] ? 1 : at < S.out[0] ? 0 : goal;
    fly = below || !moving ? goal : goal ? Math.min(1, fly + dt / FLY.out) : Math.max(0, fly - dt / FLY.back);
    if (fly > 0 && !below) ys = Math.max(ys, box.top + S.keep * box.vh); // on the way back the block waits for the camera before it moves on
    const s = stateAt(ys); if (behind) s.words = Math.min(s.words, stateAt(scrollY).words); // the words answer the scroll at once, the photo stays until there is something behind it
    if (moving && !below) film.draw(s, box); paint(s);
    if (!moving && scrollY > box.top + box.vh * .3 || ys !== target || fly !== goal) wake();
  }
  const wake = () => { if (raf || gone || document.hidden) return; if (performance.now() - last > 200) last = performance.now() - 16; raf = requestAnimationFrame(frame); };
  let rt = 0; const remeasure = () => { clearTimeout(rt); rt = setTimeout(() => { if (gone) return; measure(); if (film.index && !film.fits(box)) { dispose(); return turned?.(); } wake(); }, 60); };
  addEventListener('scroll', wake, { passive: true }); addEventListener('resize', remeasure); document.addEventListener('visibilitychange', wake);

  function dispose() {
    if (gone) return; gone = true; film.free(); cancelAnimationFrame(raf); clearTimeout(rt);
    removeEventListener('scroll', wake); removeEventListener('resize', remeasure); document.removeEventListener('visibilitychange', wake);
    for (const el of [img, copy, block, map]) for (const k of ['opacity', 'visibility', 'clip-path']) el.style.removeProperty(k); pin.style.removeProperty('--veil');
    for (const { el } of [...lights, ...zones]) el.style.removeProperty('translate');
  }
  function giveUp() { if (gone) return; dispose(); still?.(); }
  measure(); ys = box.top; paint(stateAt(ys)); wake();
  return { wake, dispose, get box() { return box; }, get state() { return stateAt(ys); } };
}
