// The way out of the home photo as a short clip, drawn beforehand from the 3D (dev/home.mjs film). It follows the scroll, the way Apple's pages do: nothing heavy happens
// while the visitor scrolls. player.js downloads, decodes and draws it, in a worker of its own where the browser can, so that it never waits for the page nor the page for it.
// This file is the page's side: it says which view to draw, and knows where on the screen a point of the map is in that view.
//
// Only one picture of the clip is ever on screen. Two of them blended show two camera positions at once, which looks blurred and slow. Between two pictures the nearer
// one is moved, turned and scaled the way the view goes on to the next, so that a slow scroll has no steps either. Where the scroll rests, over the block and over the
// whole map, a sharp still picture of the same view takes its place.
//
// film-wide.bin and film-tall.bin: the length of the index as four bytes, the index as JSON, then the pictures as H.264 in their order, without a container, then the stills as WebP.
// index: { w, h, scale, photo, hfov, codec, setup, gop, frames: [{ at, to, m, ex, size }], stills: [{ at, size }] }, `at` runs from 0 at the photo over 1 at the block to 2 at the whole map.
// Every `gop`th picture can be decoded without the ones before it. `to` = [a, b, x, y] moves a point of this picture to where it is in the next: x' = a x - b y + x, y' = b x + a y + y.
// `m` and `ex` place the lights on the map: the camera, and how much taller than life the ground is. setup: what the decoder has to know, in base64.
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const rad = d => d * Math.PI / 180, LENS = .61;

/** The lens and the middle of the view between a place's overview (e = 0) and a photo spot (e = 1): size of a pixel at distance 1, and where on the screen the camera points. kP, x, y: the same for the photo. */
export function framing(e, { vw, vh }, kP, x, y) {
  const tall = vw < vh, kO = Math.tan(rad(17)) / Math.min(vh * .5, vw * (tall ? .56 : .32)), z = smooth(.15, .85, e);
  return { k: Math.exp(mix(Math.log(kO), Math.log(kP), z)), cx: mix(tall ? vw * .5 : vw * .635, x, z), cy: mix(tall ? vh * .40 : vh * .45, y, z) };
}
/** The same from an overview (e = 0) to the whole map (e = 1). */
export const framingOut = (e, { vw, vh }, from) => ({ k: Math.exp(mix(Math.log(from.k), Math.log(LENS / Math.max(vw * .62, vh)), e)), cx: mix(from.cx, vw / 2, e), cy: mix(from.cy, vh / 2, e) });
/** How far along each of the two ways is, for the scroll's own share t of it. */
export const down = t => smooth(0, 1, t), out = t => smooth(0, 1, t) * .6 + t * .4;

const lensAt = (at, size, hfov) => { const kP = Math.tan(rad(hfov / 2)) / (size.photo.w / 2); return at <= 1 ? framing(down(1 - at), size, kP, size.photo.x, size.photo.y) : framingOut(out(at - 1), size, framing(0, size, kP, size.photo.x, size.photo.y)); };


/** The two pictures a view lies between, and how far along. */
export function between(index, at) { const f = index.frames; let i = f.findIndex(f => f.at > at) - 1; if (i < 0) i = at < f[0].at ? 0 : f.length - 2; return { i, t: clamp((at - f[i].at) / (f[i + 1].at - f[i].at)) }; }
/** How the clip lies on the screen for the view at `at`: its own lens against the one this screen needs. end: how the whole map has to lie, so that every light is on the screen. */
export function lay(index, at, box, end) {
  const l = lensAt(at, box, index.hfov), own = lensAt(at, { vw: index.w, vh: index.h, photo: index.photo }, index.hfov); let q = own.k / l.k;
  // no bare edges on a screen of another shape, except around the overview, where there is nothing but dark to see
  const need = Math.max(l.cx / own.cx, (box.vw - l.cx) / (index.w - own.cx), l.cy / own.cy, (box.ch - l.cy) / (index.h - own.cy)); if (need > q) q = mix(q, need, 1 - smooth(.35, .1, Math.abs(1 - at)));
  const way = { q, x: l.cx - own.cx * q, y: l.cy - own.cy * q }, e = end ? smooth(1.3, 2, at) : 0; if (!e) return way;
  const z = Math.exp(mix(Math.log(q), Math.log(end.q), e)), mid = (a, b, n) => mix(a + n / 2 * q, b + n / 2 * end.q, e) - n / 2 * z; return { q: z, x: mid(way.x, end.x, index.w), y: mid(way.y, end.y, index.h) };
}

/** Start downloading. changed(): called when the first picture is here, when more of the clip is, and when it turns out that there will be none. */
export function createFilm({ url, changed }) {
  const canvas = document.createElement('canvas'); canvas.setAttribute('aria-hidden', 'true');
  let index = null, have = 0, first = false, gone = false, failed = null, last = '', send, end = null;
  const hear = m => { if (gone) return; if (m.index) index = m.index; if (m.have) have = m.have; if (m.first) first = true; if (m.failed) { failed = m.failed; console.warn('no clip of the way out:', failed); film.free(); } last = ''; changed(); };
  const here = surface => { let player, early = []; send = m => player ? player.hear(m) : early.push(m); import('./player.js').then(m => { player = m.createPlayer(surface, new URL(url, location.href).href, hear); early.forEach(player.hear); }, e => hear({ failed: e.message })); };
  let worker = null; if (self.Worker && self.OffscreenCanvas && canvas.transferControlToOffscreen) try { worker = new Worker(new URL('./film.worker.js', import.meta.url), { type: 'module' }); } catch { /* then on the page */ }
  if (worker) {
    const surface = canvas.transferControlToOffscreen();
    worker.onmessage = e => hear(e.data); worker.onerror = e => { if (!first) hear({ failed: e.message || 'its worker did not start' }); };
    worker.postMessage({ surface, url: new URL(url, location.href).href }, [surface]); send = m => { worker.postMessage(m); if (m.free) setTimeout(() => worker.terminate(), 500); };
  } else here(canvas);

  /** As far along as the clip has been downloaded. */
  const where = s => Math.min(s.out > 0 ? 1 + s.out : 1 - s.dive, index.frames[Math.max(0, have - 1)].at);
  /** Where a point of the map is in the clip's own picture, for a view between picture i and the next. */
  function inClip(spot, i, t) {
    const on = f => { if (!f.m) return null; const [x, y, z] = spot(f.ex), m = f.m, w = m[3] * x + m[7] * y + m[11] * z + m[15]; return [((m[0] * x + m[4] * y + m[8] * z + m[12]) / w * .5 + .5) * index.w, (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w * .5) * index.h]; };
    const b = on(index.frames[i + 1]), a = on(index.frames[i]) ?? b; return b && [mix(a[0], b[0], t), mix(a[1], b[1], t)];
  }
  const film = {
    canvas,
    /** There is something to follow the scroll with. */
    get ready() { return !gone && first; },
    /** Why there will be no clip, or null. */
    get failed() { return failed; },
    get index() { return index; },
    /** Whether it suits this shape of screen. */
    fits: box => !!index && (index.w < index.h) === (box.vw < box.vh),
    /** How the whole map lies on the screen from now on: { q, x, y }, a size and a place for the clip's picture. */
    setEnd(e) { end = e; last = ''; },
    /** Draw the view for a state from opening.js. */
    draw(s, box) { if (!film.ready) return; const at = where(s), key = [at, box.vw, box.ch].join(); if (key === last) return; last = key; send({ draw: { at, box: { vw: box.vw, vh: box.vh, ch: box.ch, photo: box.photo }, end, dpr: devicePixelRatio || 1 } }); },
    /** Where on the screen a point of the map is, in the picture drawn for this state. spot(ex) gives the point in the scene's units. */
    toScreen(spot, s, box) { const at = where(s), { i, t } = between(index, at), p = inClip(spot, i, t); if (!p) return { x: -999, y: -999 }; const { q, x, y } = lay(index, at, box, end); return { x: x + p[0] * q, y: y + p[1] * q }; },
    /** Where it is in the clip's picture of the whole map. */
    atEnd(spot) { const p = inClip(spot, index.frames.length - 2, 1); return { x: p[0], y: p[1] }; },
    free() { if (gone) return; gone = true; send({ free: true }); canvas.remove(); },
  };
  return film;
}
