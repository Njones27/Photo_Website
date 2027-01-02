// The way out of the home photo as a small set of pictures, drawn beforehand from the 3D itself (dev/home.mjs film). It follows the scroll from the first second,
// while the 3D is still being downloaded and prepared, and atlas.js fades it into the 3D once that is ready. It uses no graphics card code, and draws only when it is asked to.
//
// film-wide.bin and film-tall.bin: the length of the index as four bytes, the index as JSON, then the pictures one after another. The first few are spread over the
// whole way and the rest fill in between, so that the way can be followed long before the last one is here.
// index: { w, h, photo, hfov, frames: [{ at, far, m, ex, size }] }, `at` runs from 0 at the photo over 1 at the overview to 2 at the whole map,
// `far` is the logarithm of the camera's distance, and `m` and `ex` place the lights on the map: the camera, and how much taller than life the ground is.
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

/** Start downloading. changed(): called whenever there is more to show. */
export function createFilm({ url, changed }) {
  const stop = new AbortController(), canvas = document.createElement('canvas'), g = canvas.getContext('2d', { alpha: false }), over = document.createElement('canvas'), o = over.getContext('2d'); canvas.setAttribute('aria-hidden', 'true');
  let index = null, frames = [], gone = false, last = '';

  (async () => {
    const r = await fetch(url, { signal: stop.signal }); if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const from = r.body.getReader(); let parts = [], have = 0;
    const take = async n => { // the next n bytes, as soon as they are here
      while (have < n) { const { done, value } = await from.read(); if (done) throw new Error('the pictures end too early'); parts.push(value); have += value.length; }
      const all = parts.length === 1 ? parts[0] : new Uint8Array(await new Blob(parts).arrayBuffer()); parts = [all.subarray(n)]; have -= n; return all.slice(0, n);
    };
    index = JSON.parse(new TextDecoder().decode(await take(new DataView((await take(4)).buffer).getUint32(0, true))));
    for (const f of index.frames) {
      const p = await createImageBitmap(new Blob([await take(f.size)], { type: 'image/webp' })); if (gone) return p.close();
      frames = [...frames, { ...f, p }].sort((a, b) => a.at - b.at); last = ''; if (film.ready) changed();
    }
  })().catch(e => { if (!gone) { console.warn('no pictures of the way out:', e.message); stop.abort(); } });

  /** Between which two pictures the view lies, and how far along. */
  function between(at) { let i = frames.findIndex(f => f.at >= at); if (i < 0) i = frames.length - 1; const b = frames[i], a = b.at > at && i ? frames[i - 1] : b; return { a, b, t: a === b ? 0 : (at - a.at) / (b.at - a.at) }; }
  /** Where picture f lies on the screen for the view at `at`: its own lens against the one this screen needs, and moved along with the camera. */
  function rect(f, at, far, box) {
    const l = lensAt(at, box, index.hfov), own = lensAt(f.at, { vw: index.w, vh: index.h, photo: index.photo }, index.hfov); let q = own.k / l.k * clamp(Math.exp(f.far - far), 1 / 3, 3);
    // no bare edges on a screen of another shape, except around the overview, where there is nothing but dark to see
    const need = Math.max(l.cx / own.cx, (box.vw - l.cx) / (index.w - own.cx), l.cy / own.cy, (box.ch - l.cy) / (index.h - own.cy)); if (f.far >= far - 1e-6 && need > q) q = mix(q, need, 1 - smooth(.35, .1, Math.abs(1 - at)));
    return [l.cx - own.cx * q, l.cy - own.cy * q, index.w * q, index.h * q];
  }
  const where = s => s.out > 0 ? 1 + s.out : 1 - s.dive;

  const film = {
    canvas,
    /** Enough is here to follow the scroll all the way. */
    get ready() { return !gone && frames.length > 4; },
    /** Whether its pictures suit this shape of screen. */
    fits: box => !!index && (index.w < index.h) === (box.vw < box.vh),
    /** Draw the view for a state from atlas.js. */
    draw(s, box) {
      const at = where(s), key = [at, box.vw, box.ch].join(); if (key === last) return; last = key;
      const scale = Math.min(devicePixelRatio || 1, Math.max(1, index.w * 1.2 / box.vw)), w = Math.round(box.vw * scale), h = Math.round(box.ch * scale); for (const c of [canvas, over]) if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
      const { a, b, t } = between(at), far = mix(a.far, b.far, t), put = (c, f) => { const r = rect(f, at, far, box); c.drawImage(f.p, ...r.map(v => v * scale)); return r; };
      g.globalAlpha = 1; g.fillStyle = '#100d0b'; g.fillRect(0, 0, w, h); put(g, b); if (a === b) return;
      // the nearer picture shrinks into the farther one. Its edges are softened, so that no frame shows
      o.globalCompositeOperation = 'source-over'; o.clearRect(0, 0, w, h); const [x, y, rw, rh] = put(o, a).map(v => v * scale), edge = Math.min(w, h) * .12; o.globalCompositeOperation = 'destination-out';
      for (const [x0, y0, x1, y1, bare] of [[x, 0, x + edge, 0, x > 0], [x + rw, 0, x + rw - edge, 0, x + rw < w], [0, y, 0, y + edge, y > 0], [0, y + rh, 0, y + rh - edge, y + rh < h]]) if (bare) { const f = o.createLinearGradient(x0, y0, x1, y1); f.addColorStop(0, '#000'); f.addColorStop(1, 'transparent'); o.fillStyle = f; o.fillRect(0, 0, w, h); }
      g.globalAlpha = 1 - t; g.drawImage(over, 0, 0); g.globalAlpha = 1;
    },
    /** Where on the screen a point of the map is, in the picture drawn for this state. spot(ex) gives the point in the scene's units. */
    toScreen(spot, s, box) {
      const at = where(s), { a, b, t } = between(at), far = mix(a.far, b.far, t), on = f => { if (!f.m) return null; const [x, y, z] = spot(f.ex), m = f.m, q = m[3] * x + m[7] * y + m[11] * z + m[15], r = rect(f, at, far, box); return [r[0] + ((m[0] * x + m[4] * y + m[8] * z + m[12]) / q * .5 + .5) * r[2], r[1] + (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / q * .5) * r[3]]; };
      const q = on(b), p = on(a) ?? q; return { x: mix(p[0], q[0], t), y: mix(p[1], q[1], t) };
    },
    free() { if (gone) return; gone = true; stop.abort(); for (const f of frames) f.p.close(); frames = []; canvas.remove(); canvas.width = over.width = 1; },
  };
  return film;
}
