// Downloads, decodes and draws the home page's clip (film.js says what it is), in film.worker.js or, where a browser cannot draw in a worker, on the page.
// Messages in: { draw: { at, box, end, dpr } }, { free }. Out, through tell(): { index }, { have: pictures downloaded }, { first } once something can be drawn, { failed: why }.
import { between, lay } from './film.js';
const AROUND = 1; // groups of pictures kept decoded on either side of the view. All of them would fill a phone's memory
const SMALL = 1 / 3; // and a small copy of every picture, for a flick that is faster than the decoder

/** Share t of the way from picture i to the next, for a point of picture i (from = 0) or of the next one (from = 1). */
function going(index, i, t, from) {
  const [a, b, x, y] = index.frames[i].to, ln = Math.log(Math.hypot(a, b)), an = Math.atan2(b, a), r = Math.exp(ln * t), A = r * Math.cos(an * t), B = r * Math.sin(an * t), d = (a - 1) ** 2 + b * b;
  const vx = d < 1e-7 ? t : ((A - 1) * (a - 1) + B * b) / d, vy = d < 1e-7 ? 0 : (B * (a - 1) - (A - 1) * b) / d, X = vx * x - vy * y, Y = vx * y + vy * x; if (!from) return [A, B, X, Y];
  const q = a * a + b * b, c = (A * a + B * b) / q, s = (B * a - A * b) / q; return [c, s, X - (c * x - s * y), Y - (s * x + c * y)];
}

export function createPlayer(canvas, url, tell) {
  const stop = new AbortController(), g = canvas.getContext('2d', { alpha: false }), pictures = new Map(), small = new Map(), stills = new Map();
  let index = null, chunks = [], all = false, gone = false, want = 0, view = null, exact = true, decoder = null, got = null, busy = false, told = false, due = false;
  const room = (w, h) => { if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } };

  (async () => {
    if (!self.VideoDecoder) throw new Error('this browser cannot decode it');
    const r = await fetch(url, { signal: stop.signal }); if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const from = r.body.getReader(); let parts = [], have = 0;
    const take = async n => { // the next n bytes, as soon as they are here
      while (have < n) { const { done, value } = await from.read(); if (done) throw new Error('it ends too early'); parts.push(value); have += value.length; }
      const all = parts.length === 1 ? parts[0] : new Uint8Array(await new Blob(parts).arrayBuffer()); parts = [all.subarray(n)]; have -= n; return all.slice(0, n);
    };
    const head = JSON.parse(new TextDecoder().decode(await take(new DataView((await take(4)).buffer).getUint32(0, true))));
    head.config = { codec: head.codec, codedWidth: Math.round(head.w * head.scale), codedHeight: Math.round(head.h * head.scale), description: Uint8Array.from(atob(head.setup), c => c.charCodeAt(0)) };
    if (!(await VideoDecoder.isConfigSupported(head.config)).supported) throw new Error('this browser cannot decode it'); if (gone) return; index = head; tell({ index: { ...head, config: undefined } });
    for (const f of index.frames) { const data = await take(f.size); if (gone) return; chunks.push(data); if (chunks.length % index.gop === 0 || chunks.length === index.frames.length) { tell({ have: chunks.length }); decode(); } }
    for (const s of index.stills) { const p = await createImageBitmap(new Blob([await take(s.size)], { type: 'image/webp' })); if (gone) return p.close(); stills.set(s.at, p); if (view?.at === s.at) draw(); }
    all = true; decode();
  })().catch(fail);
  function fail(e) { if (gone) return; free(); tell({ failed: e.message }); }

  /** Decode what the view needs next: its own group of pictures, then the ones on either side, then whatever has no small copy yet. */
  async function decode() {
    if (busy || gone) return; busy = true;
    try {
      for (let tries = 0; !gone;) {
        const n = index.gop, here = Math.floor(want / n), groups = Math.ceil(index.frames.length / n), lastOf = k => Math.min((k + 1) * n, index.frames.length) - 1, close = k => Math.abs(k - here) <= AROUND, near = [...Array(groups).keys()].filter(close).sort((a, b) => Math.abs(a - here) - Math.abs(b - here));
        for (const [i, p] of pictures) if (!close(Math.floor(i / n))) { p.close(); pictures.delete(i); }
        const k = near.find(k => lastOf(k) < chunks.length && !pictures.has(lastOf(k))) ?? (all ? [...Array(groups).keys()].find(k => !small.has(lastOf(k))) : undefined); if (k === undefined) break;
        const waiting = []; got = f => waiting.push(keep(f));
        try {
          if (decoder?.state !== 'configured') { decoder = new VideoDecoder({ output: f => got(f), error: () => {} }); decoder.configure(index.config); }
          for (let i = k * n; i <= lastOf(k); i++) decoder.decode(new EncodedVideoChunk({ type: i % n ? 'delta' : 'key', timestamp: i * 1e4, data: chunks[i] }));
          await decoder.flush(); await Promise.all(waiting); if (!small.has(lastOf(k)) && !gone) throw new Error('a picture is missing'); tries = 0;
        } catch (e) { await Promise.allSettled(waiting); if (decoder?.state !== 'closed') decoder?.close(); decoder = null; if (gone) return; if (++tries > 2) throw e; } // a phone may take the decoder away while the page is in the background
      }
    } catch (e) { fail(e); } finally { busy = false; }
  }
  async function keep(f) {
    const i = Math.round(f.timestamp / 1e4); let p; try { p = await createImageBitmap(f); } finally { f.close(); }
    if (!small.has(i)) { const s = await createImageBitmap(p, { resizeWidth: Math.round(p.width * SMALL), resizeHeight: Math.round(p.height * SMALL) }); if (gone || small.has(i)) s.close(); else small.set(i, s); }
    if (gone || pictures.has(i) || Math.abs(Math.floor(i / index.gop) - Math.floor(want / index.gop)) > AROUND) return p.close();
    pictures.set(i, p); if (!told) { told = true; tell({ first: true }); } if (!exact && Math.abs(i - want) < 2) draw();
  }

  function draw() {
    if (gone || !view) return; const { at, box, end, dpr } = view, { q, x, y } = lay(index, at, box, end), still = stills.get(at);
    if (still) { const k = Math.min(dpr, still.width / index.w / q * 1.1); room(Math.round(box.vw * k), Math.round(box.ch * k)); paint(still, q * k, x * k, y * k); want = between(index, at).i + 1; exact = true; return void decode(); }
    const { i, t } = between(index, at), out = Math.hypot(...index.frames[i].to.slice(0, 2)) < .985, next = out ? t > 0 : t > .5; want = i + next; // while the view opens up, the picture that shows more of it
    const other = next ? i : i + 1, p = pictures.get(want) ?? pictures.get(other) ?? small.get(want) ?? small.get(other); exact = p !== undefined && p === pictures.get(want);
    let n = p === pictures.get(want) || p === small.get(want) ? want : other, use = p; if (!use) { n = [...small.keys()].reduce((a, k) => Math.abs(k - want) < Math.abs(a - want) ? k : a, Infinity); use = small.get(n); } if (!use) return void decode();
    const k = Math.min(dpr, Math.max(1, index.w * index.scale / box.vw)); room(Math.round(box.vw * k), Math.round(box.ch * k)); paint(use, q * k, x * k, y * k, p && going(index, i, t, n - i));
    decode(); // last, because it lets go of pictures that are far from this view
  }
  function paint(p, k, x, y, move) {
    const { w, h } = index, W = canvas.width, H = canvas.height; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#0a0a0b';
    if (x > 0 || y > 0 || x + w * k < W || y + h * k < H) g.fillRect(0, 0, W, H);
    g.setTransform(k, 0, 0, k, x, y); if (!move) { g.drawImage(p, 0, 0, w, h); return soften(k, x, y); } const [a, b, X, Y] = move;
    const inside = [[0, 0], [W, 0], [0, H], [W, H]].every(([u, v]) => { const d = a * a + b * b, s = (u - x) / k - X, r = (v - y) / k - Y, i = (a * s + b * r) / d, j = (a * r - b * s) / d; return i >= 0 && j >= 0 && i <= w && j <= h; });
    if (!inside) g.drawImage(p, 0, 0, w, h); // under the moved one: it fills the few pixels that one leaves bare at the edge
    g.transform(a, b, -b, a, X, Y); g.drawImage(p, 0, 0, w, h); soften(k, x, y);
  }
  /** Where the picture ends on the screen, let it run out into the dark around it. */
  function soften(k, x, y) {
    const W = canvas.width, H = canvas.height, R = x + index.w * k, B = y + index.h * k, deep = Math.min(index.w, index.h) * k * .14; g.setTransform(1, 0, 0, 1, 0, 0);
    for (const [bare, x0, y0, x1, y1] of [[x > .5, x, 0, x + deep, 0], [R < W - .5, R, 0, R - deep, 0], [y > .5, 0, y, 0, y + deep], [B < H - .5, 0, B, 0, B - deep]]) if (bare) {
      const f = g.createLinearGradient(x0, y0, x1, y1); for (let i = 0; i <= 8; i++) { const t = i / 8; f.addColorStop(t, `rgba(10, 10, 11, ${1 - t * t * (3 - 2 * t)})`); } g.fillStyle = f; g.fillRect(0, 0, W, H);
    }
  }
  function free() { if (gone) return; gone = true; stop.abort(); if (decoder && decoder.state !== 'closed') decoder.close(); for (const m of [pictures, small, stills]) { for (const p of m.values()) p.close(); m.clear(); } chunks = []; }
  return {
    /** Whether the picture drawn last was the right one in full size, for tests. */ get exact() { return exact; }, get view() { return view; }, hear(m) { if (m.free) return free(); view = m.draw; if (due || gone) return; due = true; /* one picture per frame, always for the newest view: drawn one by one, a slow device would fall further and further behind */ let late = 0; const go = () => { if (!due) return; due = false; clearTimeout(late); draw(); }; late = setTimeout(go, 50); self.requestAnimationFrame?.(go); } };
}
