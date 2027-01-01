// Downloads, decodes and draws the home page's clip (film.js says what it is). The phone's video decoder hands its pictures straight to the graphics chip: nothing copies them in between, no
// worker hands a canvas over, and the canvas keeps its size for as long as the screen does. An iPhone stuttered, and lost the picture at the end, when it was done in any of those ways.
// Out of it, through tell(): { index }, { have: pictures downloaded }, { first } once something can be drawn, { failed: why }.
import { between, lay } from './film.js';
const AROUND = 1; // groups of pictures kept decoded on either side of the view. All of them would fill a phone's memory
const SMALL = 1 / 3; // and a small copy of every picture, for a jump that is faster than the decoder. Made only while nothing moves

/** Share t of the way from picture i to the next, for a point of picture i (from = 0) or of the next one (from = 1). */
function going(index, i, t, from) {
  const [a, b, x, y] = index.frames[i].to, ln = Math.log(Math.hypot(a, b)), an = Math.atan2(b, a), r = Math.exp(ln * t), A = r * Math.cos(an * t), B = r * Math.sin(an * t), d = (a - 1) ** 2 + b * b;
  const vx = d < 1e-7 ? t : ((A - 1) * (a - 1) + B * b) / d, vy = d < 1e-7 ? 0 : (B * (a - 1) - (A - 1) * b) / d, X = vx * x - vy * y, Y = vx * y + vy * x; if (!from) return [A, B, X, Y];
  const q = a * a + b * b, c = (A * a + B * b) / q, s = (B * a - A * b) / q; return [c, s, X - (c * x - s * y), Y - (s * x + c * y)];
}

const BARE = [10, 10, 11].map(v => v / 255), MOST = 4.6e6; // the color around the picture, and pixels of the canvas
const VERTEX = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }`;
// Every point of the screen looks up its place in the picture: at = where the picture lies { size, x, y }, move = how this picture has to be shifted to suit the view.
// Where the picture ends on the screen, it runs out into the dark around it.
const FRAGMENT = `#version 300 es
precision highp float; uniform sampler2D tex; uniform vec2 size, room; uniform vec3 at, bare; uniform vec4 move, ends; uniform float deep; out vec4 color;
void main() {
  vec2 s = vec2(gl_FragCoord.x, room.y - gl_FragCoord.y), u = (s - at.yz) / at.x, d = u - move.zw, m = vec2(move.x * d.x + move.y * d.y, move.x * d.y - move.y * d.x) / dot(move.xy, move.xy);
  if (any(lessThan(m, vec2(0.))) || any(greaterThan(m, size))) m = u;
  vec4 near = mix(vec4(1.), smoothstep(0., 1., vec4(u, size - u) / deep), ends); vec3 c = texture(tex, m / size, -.5).rgb;
  if (any(lessThan(u, vec2(0.))) || any(greaterThan(u, size))) c = bare;
  color = vec4(mix(bare, c, near.x * near.y * near.z * near.w), 1.);
}`;

export function createPlayer(canvas, url, tell) {
  const stop = new AbortController(), pictures = new Map(), small = new Map(), stills = new Map(), todo = new Map();
  let index = null, chunks = [], all = false, gone = false, want = 0, view = null, exact = true, decoder = null, got = null, busy = false, told = false, moved = 0, timer = 0, again = 0;
  let g = null, uniform = null, now = null, shown = null, less = null, more = null;
  const cost = { decode: [], draw: [], missed: 0, drawn: 0 };

  function setUp() {
    g = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!g) throw new Error('this browser cannot draw it');
    const program = g.createProgram(); for (const [kind, code] of [[g.VERTEX_SHADER, VERTEX], [g.FRAGMENT_SHADER, FRAGMENT]]) { const s = g.createShader(kind); g.shaderSource(s, code); g.compileShader(s); g.attachShader(program, s); }
    g.linkProgram(program); if (!g.getProgramParameter(program, g.LINK_STATUS) && !g.isContextLost()) throw new Error('its shader does not work: ' + g.getProgramInfoLog(program)); g.useProgram(program);
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); const p = g.getAttribLocation(program, 'p'); g.enableVertexAttribArray(p); g.vertexAttribPointer(p, 2, g.FLOAT, false, 0, 0);
    uniform = Object.fromEntries(['size', 'room', 'at', 'bare', 'move', 'ends', 'deep'].map(n => [n, g.getUniformLocation(program, n)])); g.uniform3fv(uniform.bare, BARE);
    now = texture(); shown = null; less = g.createFramebuffer(); more = g.createFramebuffer(); small.clear(); for (const s of stills.values()) s.texture = null;
  }
  function texture(mips) { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); for (const [k, v] of [['WRAP_S', 'CLAMP_TO_EDGE'], ['WRAP_T', 'CLAMP_TO_EDGE'], ['MAG_FILTER', 'LINEAR'], ['MIN_FILTER', mips ? 'LINEAR_MIPMAP_LINEAR' : 'LINEAR']]) g.texParameteri(g.TEXTURE_2D, g['TEXTURE_' + k], g[v]); return t; }
  const load = (t, picture) => { g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, picture); };
  const lost = e => { e.preventDefault(); shown = null; }, back = () => { if (gone) return; try { setUp(); draw(); work(); } catch (e) { fail(e); } }; // a phone may take the graphics away while the page is in the background
  canvas.addEventListener('webglcontextlost', lost); canvas.addEventListener('webglcontextrestored', back);

  (async () => {
    if (!self.VideoDecoder) throw new Error('this browser cannot decode it'); setUp();
    const r = await fetch(url, { signal: stop.signal }); if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const reader = r.body.getReader(); let parts = [], have = 0;
    const take = async n => { // the next n bytes, as soon as they are here
      while (have < n) { const { done, value } = await reader.read(); if (done) throw new Error('it ends too early'); parts.push(value); have += value.length; }
      const out = new Uint8Array(n); let k = 0; while (k < n) { const p = parts[0], m = Math.min(p.length, n - k); out.set(p.subarray(0, m), k); k += m; if (m === p.length) parts.shift(); else parts[0] = p.subarray(m); } have -= n; return out;
    };
    const head = JSON.parse(new TextDecoder().decode(await take(new DataView((await take(4)).buffer).getUint32(0, true))));
    head.config = { codec: head.codec, codedWidth: Math.round(head.w * head.scale), codedHeight: Math.round(head.h * head.scale), description: Uint8Array.from(atob(head.setup), c => c.charCodeAt(0)) };
    if (!(await VideoDecoder.isConfigSupported(head.config)).supported) throw new Error('this browser cannot decode it'); if (gone) return; index = head; tell({ index });
    for (const f of index.frames) { const data = await take(f.size); if (gone) return; chunks.push(data); if (chunks.length % index.gop === 0 || chunks.length === index.frames.length) { tell({ have: chunks.length }); decode(); } }
    for (const s of index.stills) { const p = await createImageBitmap(new Blob([await take(s.size)], { type: 'image/webp' })); if (gone) return p.close(); stills.set(s.at, { p, texture: null }); work(); }
    all = true; decode(); work();
  })().catch(fail);
  function fail(e) { if (gone) return; free(); tell({ failed: e.message }); }

  /** Decode what the view needs next: its own group of pictures, then the ones on either side, then, while nothing moves, whatever has no small copy yet. */
  async function decode() {
    if (busy || gone) return; busy = true;
    try {
      for (let tries = 0; !gone;) {
        const n = index.gop, here = Math.floor(want / n), groups = Math.ceil(index.frames.length / n), lastOf = k => Math.min((k + 1) * n, index.frames.length) - 1, close = k => Math.abs(k - here) <= AROUND, near = [...Array(groups).keys()].filter(close).sort((a, b) => Math.abs(a - here) - Math.abs(b - here));
        for (const [i, p] of pictures) if (!close(Math.floor(i / n))) { pictures.delete(i); if (todo.get(i) !== p) p.close(); }
        const k = near.find(k => lastOf(k) < chunks.length && !pictures.has(lastOf(k))) ?? (all && still() && todo.size < n ? [...Array(groups).keys()].find(k => !small.has(lastOf(k)) && !todo.has(lastOf(k))) : undefined); if (k === undefined) break;
        let last = false; got = f => { if (keep(f) === lastOf(k)) last = true; }; const t0 = performance.now();
        try {
          if (decoder?.state !== 'configured') { decoder = new VideoDecoder({ output: f => got(f), error: () => {} }); decoder.configure(index.config); }
          for (let i = k * n; i <= lastOf(k); i++) decoder.decode(new EncodedVideoChunk({ type: i % n ? 'delta' : 'key', timestamp: i * 1e4, data: chunks[i] }));
          await decoder.flush(); if (!last && !gone) throw new Error('a picture is missing'); tries = 0; cost.decode.push((performance.now() - t0) / (lastOf(k) - k * n + 1));
        } catch (e) { if (decoder && decoder.state !== 'closed') decoder.close(); decoder = null; if (gone) return; if (++tries > 2) throw e; } // a phone may take the decoder away while the page is in the background
      }
    } catch (e) { fail(e); } finally { busy = false; }
  }
  const still = () => performance.now() - moved > 200;
  function keep(f) {
    const i = Math.round(f.timestamp / 1e4); if (gone) { f.close(); return i; }
    const near = Math.abs(Math.floor(i / index.gop) - Math.floor(want / index.gop)) <= AROUND, held = near && !pictures.has(i), owed = !small.has(i) && !todo.has(i);
    if (held) pictures.set(i, f); if (owed) { todo.set(i, f); work(); } if (!held && !owed) f.close();
    if (!told) { told = true; tell({ first: true }); } if (!exact && Math.abs(i - want) < 2) draw(); return i;
  }
  /** What can wait until nothing moves, a little at a time: the stills' textures and the small copies. */
  function work() {
    if (timer || gone) return; timer = setTimeout(() => {
      timer = 0; if (gone || !g || g.isContextLost()) return; if (!still()) return work();
      const s = [...stills].find(([, s]) => !s.texture);
      if (s) { s[1].texture = texture(true); load(s[1].texture, s[1].p); g.generateMipmap(g.TEXTURE_2D); if (view?.at === s[0]) draw(); return work(); }
      const [i, f] = todo.entries().next().value ?? []; if (f) {
        const w = f.displayWidth, h = f.displayHeight, t = texture(), W = Math.round(w * SMALL), H = Math.round(h * SMALL), big = texture(); load(big, f); g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, W, H, 0, g.RGBA, g.UNSIGNED_BYTE, null);
        g.bindFramebuffer(g.READ_FRAMEBUFFER, more); g.framebufferTexture2D(g.READ_FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, big, 0); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, less); g.framebufferTexture2D(g.DRAW_FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0);
        g.blitFramebuffer(0, 0, w, h, 0, 0, W, H, g.COLOR_BUFFER_BIT, g.LINEAR); g.bindFramebuffer(g.FRAMEBUFFER, null); g.deleteTexture(big); small.set(i, t); todo.delete(i); if (pictures.get(i) !== f) f.close(); work();
      }
      if (todo.size < index?.gop) decode();
    }, still() ? 6 : 120);
  }

  function draw() {
    if (gone || !view || !index || !g || g.isContextLost()) return; const t0 = performance.now(), { at, box, end, dpr } = view, { q, x, y } = lay(index, at, box, end), sharp = stills.get(at)?.texture;
    const k = Math.min(dpr, Math.sqrt(MOST / box.vw / box.ch)), W = Math.round(box.vw * k), H = Math.round(box.ch * k); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    const { i, t } = between(index, at), out = Math.hypot(...index.frames[i].to.slice(0, 2)) < .985, next = out ? t > 0 : t > .5; want = i + next; // while the view opens up, the picture that shows more of it
    let move = [1, 0, 0, 0]; cost.drawn++;
    if (sharp) { g.bindTexture(g.TEXTURE_2D, sharp); exact = true; }
    else {
      const other = next ? i : i + 1, n = [pictures, small].flatMap(m => [want, other].filter(n => m.has(n)))[0] ?? [...pictures.keys(), ...small.keys()].reduce((a, n) => Math.abs(n - want) < Math.abs(a - want) ? n : a, Infinity), full = pictures.get(n);
      exact = n === want && !!full; if (!exact) cost.missed++; if (!full && !small.has(n)) return void decode();
      if (full) { if (shown !== full) { load(now, full); shown = full; } else g.bindTexture(g.TEXTURE_2D, now); } else g.bindTexture(g.TEXTURE_2D, small.get(n));
      if (n === i || n === i + 1) move = going(index, i, t, n - i);
    }
    const { w, h } = index, X = x * k, Y = y * k, Q = q * k; g.viewport(0, 0, W, H); g.uniform2f(uniform.size, w, h); g.uniform2f(uniform.room, W, H); g.uniform3f(uniform.at, Q, X, Y); g.uniform4f(uniform.move, ...move); g.uniform1f(uniform.deep, Math.min(w, h) * .14);
    g.uniform4f(uniform.ends, X > .5, Y > .5, X + w * Q < W - .5, Y + h * Q < H - .5); g.drawArrays(g.TRIANGLES, 0, 3); cost.draw.push(performance.now() - t0);
    decode(); // last, because it lets go of pictures that are far from this view
  }
  function free() {
    if (gone) return; gone = true; stop.abort(); clearTimeout(timer); clearTimeout(again); if (decoder && decoder.state !== 'closed') decoder.close(); for (const f of new Set([...pictures.values(), ...todo.values()])) f.close(); for (const s of stills.values()) s.p.close();
    for (const m of [pictures, todo, small, stills]) m.clear(); chunks = []; canvas.removeEventListener('webglcontextlost', lost); canvas.removeEventListener('webglcontextrestored', back); g?.getExtension('WEBGL_lose_context')?.loseContext();
  }
  return {
    /** For tests and for meter.js: whether the picture drawn last was the right one in full size, and what the work costs, in ms. */
    get exact() { return exact; }, get view() { return view; }, cost,
    /** Draw a view at once. It is drawn once more when nothing has moved for a moment, so that the picture that stays is surely on the screen. */
    draw(v) { view = v; moved = performance.now(); draw(); clearTimeout(again); again = setTimeout(() => { draw(); work(); }, 260); }, free,
  };
}
