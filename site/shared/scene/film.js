// The way out of the home photo as a short clip, drawn beforehand from the 3D itself (dev/home.mjs film). It follows the scroll from the first second, while the 3D
// is still being downloaded and prepared, and atlas.js fades it into the 3D once that is ready. It uses no WebGL, and draws only when it is asked to.
//
// Only one picture of the clip is ever on screen. Two of them blended show two camera positions at once, which looks blurred and slow. Between two pictures the nearer
// one is moved, turned and scaled the way the view goes on to the next, so that a slow scroll has no steps either.
//
// film-wide.bin and film-tall.bin: the length of the index as four bytes, the index as JSON, then the pictures as H.264 in their order, without a container.
// index: { w, h, photo, hfov, codec, setup, gop, frames: [{ at, to, m, ex, size }] }, `at` runs from 0 at the photo over 1 at the overview to 2 at the whole map. Every `gop`th picture
// can be decoded without the ones before it. `to` = [a, b, x, y] moves a point of this picture to where it is in the next: x' = a x - b y + x, y' = b x + a y + y.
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

/** Start downloading. changed(): called whenever there is more to show. */
export function createFilm({ url, changed }) {
  const stop = new AbortController(), canvas = document.createElement('canvas'), g = canvas.getContext('2d', { alpha: false }); canvas.setAttribute('aria-hidden', 'true');
  let index = null, chunks = [], gone = false, last = '', want = 0, exact = false, decoder = null, got = null, busy = false; const pictures = new Map(); // decoded, by number. Only those around the view are kept: all of them would fill a phone's memory

  const whole = (async () => {
    if (!self.VideoDecoder) throw new Error('this browser cannot decode them');
    const r = await fetch(url, { signal: stop.signal }); if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const from = r.body.getReader(); let parts = [], have = 0;
    const take = async n => { // the next n bytes, as soon as they are here
      while (have < n) { const { done, value } = await from.read(); if (done) throw new Error('the clip ends too early'); parts.push(value); have += value.length; }
      const all = parts.length === 1 ? parts[0] : new Uint8Array(await new Blob(parts).arrayBuffer()); parts = [all.subarray(n)]; have -= n; return all.slice(0, n);
    };
    const head = JSON.parse(new TextDecoder().decode(await take(new DataView((await take(4)).buffer).getUint32(0, true))));
    head.config = { codec: head.codec, codedWidth: Math.round(head.w * head.scale), codedHeight: Math.round(head.h * head.scale), ...(head.setup && { description: Uint8Array.from(atob(head.setup), c => c.charCodeAt(0)) }) };
    if (!(await VideoDecoder.isConfigSupported(head.config)).supported) throw new Error('this browser cannot decode them'); if (gone) return; index = head;
    for (const f of index.frames) { const data = await take(f.size); if (gone) return; chunks.push(data); if (chunks.length % index.gop === 0 || chunks.length === index.frames.length) decode(); }
  })().catch(fail);
  function fail(e) { if (gone) return; console.warn('no clip of the way out:', e.message); film.free(); changed(); }

  /** Decode what the view needs next: its own group of pictures, then the ones on either side. */
  async function decode() {
    if (busy || gone) return; busy = true;
    try {
      for (let tries = 0; !gone;) {
        const n = index.gop, here = Math.floor(want / n), near = [here, here + 1, here - 1], lastOf = k => Math.min((k + 1) * n, index.frames.length) - 1;
        for (const [i, p] of pictures) if (!near.includes(Math.floor(i / n))) { p.close(); pictures.delete(i); }
        const k = near.find(k => k >= 0 && k * n < index.frames.length && lastOf(k) < chunks.length && !pictures.has(lastOf(k))); if (k === undefined) break;
        const waiting = []; got = f => waiting.push(createImageBitmap(f).then(p => { const i = Math.round(f.timestamp / 1e4); f.close(); if (gone || pictures.has(i)) return p.close(); pictures.set(i, p); if (Math.abs(i - want) < 2 && !exact) { last = ''; changed(); } }, e => { f.close(); throw e; }));
        try {
          if (decoder?.state !== 'configured') { decoder = new VideoDecoder({ output: f => got(f), error: () => {} }); decoder.configure(index.config); }
          for (let i = k * n; i <= lastOf(k); i++) decoder.decode(new EncodedVideoChunk({ type: i % n ? 'delta' : 'key', timestamp: i * 1e4, data: chunks[i] }));
          await decoder.flush(); await Promise.all(waiting); if (!pictures.has(lastOf(k)) && !gone) throw new Error('a picture is missing'); tries = 0;
        } catch (e) { await Promise.allSettled(waiting); if (decoder?.state !== 'closed') decoder?.close(); decoder = null; if (gone) return; if (++tries > 2) throw e; } // a phone may take the decoder away while the page is in the background
      }
    } catch (e) { fail(e); } finally { busy = false; }
  }

  /** The two pictures the view lies between, and how far along. */
  function between(at) { const f = index.frames; let i = f.findIndex(f => f.at > at) - 1; if (i < 0) i = at < f[0].at ? 0 : f.length - 2; return { i, t: clamp((at - f[i].at) / (f[i + 1].at - f[i].at)) }; }
  /** Share t of the way from picture i to the next, for a point of picture i (from = 0) or of the next one (from = 1). */
  function going(i, t, from) {
    const [a, b, x, y] = index.frames[i].to, ln = Math.log(Math.hypot(a, b)), an = Math.atan2(b, a), r = Math.exp(ln * t), A = r * Math.cos(an * t), B = r * Math.sin(an * t), d = (a - 1) ** 2 + b * b;
    const vx = d < 1e-7 ? t : ((A - 1) * (a - 1) + B * b) / d, vy = d < 1e-7 ? 0 : (B * (a - 1) - (A - 1) * b) / d, X = vx * x - vy * y, Y = vx * y + vy * x; if (!from) return [A, B, X, Y];
    const q = a * a + b * b, c = (A * a + B * b) / q, s = (B * a - A * b) / q; return [c, s, X - (c * x - s * y), Y - (s * x + c * y)];
  }
  /** How the clip lies on the screen for the view at `at`: its own lens against the one this screen needs. */
  function lay(at, box) {
    const l = lensAt(at, box, index.hfov), own = lensAt(at, { vw: index.w, vh: index.h, photo: index.photo }, index.hfov); let q = own.k / l.k;
    // no bare edges on a screen of another shape, except around the overview, where there is nothing but dark to see
    const need = Math.max(l.cx / own.cx, (box.vw - l.cx) / (index.w - own.cx), l.cy / own.cy, (box.ch - l.cy) / (index.h - own.cy)); if (need > q) q = mix(q, need, 1 - smooth(.35, .1, Math.abs(1 - at)));
    return { q, x: l.cx - own.cx * q, y: l.cy - own.cy * q };
  }
  /** As far along as the clip has been downloaded. */
  const where = s => Math.min(s.out > 0 ? 1 + s.out : 1 - s.dive, index.frames[Math.max(0, chunks.length - (chunks.length < index.frames.length ? chunks.length % index.gop : 0) - 1)].at);

  const film = {
    canvas,
    /** Resolves once all of it is here, or will not come. */
    whole,
    /** There is something to follow the scroll with. */
    get ready() { return !gone && pictures.size > 0; },
    /** Whether the picture drawn last is the right one for its view, and not just the nearest one decoded so far. */
    get exact() { return exact; },
    /** Whether it suits this shape of screen. */
    fits: box => !!index && (index.w < index.h) === (box.vw < box.vh),
    /** Draw the view for a state from atlas.js. */
    draw(s, box) {
      if (!film.ready) return;
      const at = where(s), key = [at, box.vw, box.ch].join(); if (key === last) return; last = key;
      const { i, t } = between(at), out = Math.hypot(...index.frames[i].to.slice(0, 2)) < .985, next = out ? t > 0 : t > .5; want = i + next; // while the view opens up, the picture that shows more of it
      let n = want; if (!pictures.has(n)) n = pictures.has(i) ? i : pictures.has(i + 1) ? i + 1 : [...pictures.keys()].reduce((a, k) => Math.abs(k - want) < Math.abs(a - want) ? k : a, Infinity); if (n === Infinity) return void decode();
      const near = n === i || n === i + 1; exact = near && at === (s.out > 0 ? 1 + s.out : 1 - s.dive);
      const scale = Math.min(devicePixelRatio || 1, Math.max(1, index.w * index.scale * 1.2 / box.vw)), w = Math.round(box.vw * scale), h = Math.round(box.ch * scale); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      const { q, x, y } = lay(at, box), [a, b, X, Y] = near ? going(i, t, n - i) : [1, 0, 0, 0], p = pictures.get(n), k = q * scale;
      g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#100d0b'; g.fillRect(0, 0, w, h); g.setTransform(k, 0, 0, k, x * scale, y * scale);
      g.drawImage(p, 0, 0, index.w, index.h); // under the moved one: it fills the few pixels that one leaves bare at the edge
      if (near) { g.transform(a, b, -b, a, X, Y); g.drawImage(p, 0, 0, index.w, index.h); }
      decode(); // last, because it lets go of pictures that are far from this view
    },
    /** Where on the screen a point of the map is, in the picture drawn for this state, or with `ahead` in the one that will be. spot(ex) gives the point in the scene's units. */
    toScreen(spot, s, box, ahead) {
      const at = ahead ? 1 + s.out : where(s), { i, t } = between(at), { q, x, y } = lay(at, box), on = f => { if (!f.m) return null; const [x, y, z] = spot(f.ex), m = f.m, w = m[3] * x + m[7] * y + m[11] * z + m[15]; return [((m[0] * x + m[4] * y + m[8] * z + m[12]) / w * .5 + .5) * index.w, (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w * .5) * index.h]; };
      const b = on(index.frames[i + 1]), a = on(index.frames[i]) ?? b; if (!b) return { x: -999, y: -999 }; return { x: x + mix(a[0], b[0], t) * q, y: y + mix(a[1], b[1], t) * q };
    },
    free() { if (gone) return; gone = true; stop.abort(); if (decoder && decoder.state !== 'closed') decoder.close(); for (const p of pictures.values()) p.close(); pictures.clear(); chunks = []; canvas.remove(); canvas.width = 1; },
  };
  return film;
}
