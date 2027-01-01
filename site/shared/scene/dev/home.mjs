// Pictures of the home page along its way out: PHOTOS=<folder with p/ and t/> node home.mjs <output folder> [desktop|portrait|landscape|short] [screens from the top, comma separated]
// node home.mjs still   draws the still version's two maps, without lights, into loc/atlas/, and writes the camera of each into atlas.json so that the page can put the lights on them
// node home.mjs film [wide|tall]   draws the way out as a clip, with a sharp still picture for each place where the scroll rests, into loc/atlas/film-*.bin (see film.js).
//   Needs ffmpeg with x264 and Python with OpenCV, and about a quarter of an hour. KEEP=<folder> keeps the pictures there, and uses them if they are there already.
//   Run it again after any change to how Cave Run or the map looks from above
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { onEarth } from '../earth.js';
import { down, out as outward } from '../film.js';
import { DEV, SITE, chrome, serve, wait } from './tools.mjs';
const [out, screen = 'desktop', steps = '0,.5,.8,1.3,1.8,2.2,2.6,3,4.2'] = process.argv.slice(2), P = process.env.PHOTOS ?? SITE;
const site = await serve({ '/p/': join(P, 'p'), '/k/': join(P, 'k'), '/t/': join(P, 't') }), browser = await chrome();
const ready = async page => { await page.until('document.readyState === "complete"'); await page.until('typeof opening !== "undefined" && opening?.box && document.querySelector("#lights li")', 40000); };
/** A page that waits for its clip for ever, so that the clip there is now, which may be missing or out of date, does not matter for drawing the next one. */
const bare = async size => { const page = await browser.page(size); await page.cmd('Page.addScriptToEvaluateOnNewDocument', { source: `{ const W = Worker; window.Worker = function (url, o) { return /film\\.worker/.test(url) ? { postMessage() {}, terminate() {} } : new W(url, o); }; }` }); return page; };
/** The live 3D of the way out, which the page itself no longer shows, for this page's screen. */
const live = async (page, margin) => { await ready(page); await page.run(`(async () => { const [{ createAtlas }, { LOOK, COMPUTER, SLOW }] = await Promise.all([import('./shared/scene/atlas.js'), import('./shared/scene/settings.js')]), a = await getAtlas(); LOOK.blurMax = 0; SLOW.first = 1e9; /* these pictures may take their time */ COMPUTER.dpr = devicePixelRatio; COMPUTER.quick = 1;
  window.screenBox = opening.box; window.atlas = createAtlas({ canvas: Object.assign(document.createElement('canvas'), { width: 1, height: 1 }), box: opening.box, lights: a.lights.map((l, i) => ({ x: l.x, y: l.y, w: $('#lights').children[i].querySelector('span').offsetWidth })), place: 'loc/cr24/', data: 'loc/atlas/', margin: ${margin} }); atlas.ready.then(() => { window.drawn = true; }); })()`); await page.until('window.drawn', 90000); };
/** Draw one view and save it. Returns the camera. */
const shoot = async (page, at, file) => { const r = await page.run(`(() => { const s = ${JSON.stringify({ dive: Math.max(0, 1 - at), out: Math.max(0, at - 1) })}; for (let i = 0; i < 6 && atlas.draw(s); i++); const { cam, land, stage } = atlas; return { png: stage.renderer.domElement.toDataURL('image/png'), m: s.out && cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse).toArray().map(v => +v.toPrecision(8)), ex: +land.u.uEx.value.toFixed(3) }; })()`); await writeFile(file, Buffer.from(r.png.split(',')[1], 'base64')); return r; };
/** How picture a has to be moved to lie on picture b, as in moves.py, from the cameras of two views of the map, or null. */
const byCamera = (a, b, w, h) => {
  if (!a.m || !b?.m) return null; const on = (m, [x, y, z]) => { const q = m[3] * x + m[7] * y + m[11] * z + m[15]; return [((m[0] * x + m[4] * y + m[8] * z + m[12]) / q * .5 + .5) * w, (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / q * .5) * h, q]; };
  const pairs = []; for (let d = 1; d < 4000; d *= 1.25) for (let k = 0; k < 24; k++) { const p = onEarth(d * Math.cos(k * Math.PI / 12), d * Math.sin(k * Math.PI / 12), 0), u = on(a.m, p), v = on(b.m, p); if (u[2] > 0 && v[2] > 0 && Math.abs(u[0] / w - .5) < .5 && Math.abs(u[1] / h - .5) < .5) pairs.push([u, v]); }
  const n = pairs.length; if (n < 20) return null; const mid = (i, j) => pairs.reduce((t, p) => t + p[i][j], 0) / n, [ux, uy, vx, vy] = [mid(0, 0), mid(0, 1), mid(1, 0), mid(1, 1)]; let c = 0, s = 0, q = 0;
  for (const [u, v] of pairs) { const x = u[0] - ux, y = u[1] - uy, X = v[0] - vx, Y = v[1] - vy; c += x * X + y * Y; s += x * Y - y * X; q += x * x + y * y; } c /= q; s /= q; return [c, s, vx - c * ux + s * uy, vy - s * ux - c * uy].map(v => +v.toFixed(5));
};
const webp = (png, q) => { const r = spawnSync('python3', ['-c', `import sys, os; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[1][:-3] + 'webp', quality=int(sys.argv[2]), method=6); os.remove(sys.argv[1])`, png, String(q)]); if (r.status) throw new Error(String(r.stderr)); return png.slice(0, -3) + 'webp'; };
try {
  if (out === 'still') {
    const dir = join(SITE, 'loc/atlas'), still = {};
    for (const [shape, width, height, name, scale] of [['wide', 1600, 900, 'still', 1], ['tall', 432, 768, 'still-tall', 2]]) {
      const page = await bare({ width, height, scale }); await page.open(site.url + '/gallery.html?force'); await live(page, 0);
      const png = join(dir, name + '.png'), { m, ex } = await shoot(page, 2, png); webp(png, 80); still[shape] = { m, ex }; await page.close();
    }
    const f = join(dir, 'atlas.json'), meta = JSON.parse(await readFile(f)); meta.still = still; await writeFile(f, JSON.stringify(meta)); console.log(still);
  } else if (out === 'film') {
    for (const [shape, width, height, scale, sharp, near, far, quality] of [['wide', 1440, 810, 10 / 9, 2, 90, 60, 29], ['tall', 392, 800, 1.75, 3, 90, 60, 29]].filter(f => !process.argv[3] || f[0] === screen)) {
      const GOP = 12, dir = process.env.KEEP ? join(process.env.KEEP, shape) : await mkdtemp(join(tmpdir(), 'film-')), list = join(dir, 'frames.json'); await mkdir(dir, { recursive: true });
      let drawn = await readFile(list, 'utf8').then(JSON.parse, () => null);
      if (!drawn) {
        const page = await bare({ width, height, scale }); await page.open(site.url + '/gallery.html?force'); await live(page, .05);
        // evenly spaced along the camera's own way, not along the scroll
        const undo = (f, v) => { let a = 0, b = 1; for (let i = 0; i < 40; i++) { const m = (a + b) / 2; f(m) < v ? a = m : b = m; } return (a + b) / 2; }, ats = [...Array.from({ length: near }, (_, i) => 1 - undo(down, 1 - i / near)), ...Array.from({ length: far }, (_, i) => 1 + (i && undo(outward, i / (far - 1))))], frames = [];
        for (const [i, at] of ats.entries()) {
          const file = join(dir, String(i).padStart(3, '0') + '.png'), r = at < 1 && existsSync(file) ? {} : await shoot(page, at, file); /* a broken off run goes on where it was */ frames.push({ at: +at.toFixed(5), ...(r.m && { m: r.m, ex: r.ex }) });
        }
        drawn = { frames, ...await page.run('({ photo: screenBox.photo, hfov: atlas.stage.place.meta.spots[0].hfov })') }; await page.close();
        const fine = await bare({ width, height, scale: sharp }); await fine.open(site.url + '/gallery.html?force'); await live(fine, .05); for (const at of [1, 2]) await shoot(fine, at, join(dir, `still-${at}.png`)); await fine.close(); await writeFile(list, JSON.stringify(drawn));
      }
      const { frames, photo, hfov } = drawn, tell = r => { if (r.status) throw new Error(String(r.stderr)); return r.stdout; };
      const moves = JSON.parse(tell(spawnSync('python3', [join(DEV, 'moves.py'), dir, String(scale)]))); frames.forEach((f, i) => { f.to = byCamera(f, frames[i + 1], width, height) ?? moves[i] ?? [1, 0, 0, 0]; });
      const raw = tell(spawnSync('ffmpeg', ['-v', 'error', '-framerate', '30', '-i', join(dir, '%03d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'veryslow', '-crf', String(quality), '-bf', '0', '-g', String(GOP), '-keyint_min', String(GOP), '-sc_threshold', '0',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'tv', '-x264-params', `aud=1:zones=${near},${frames.length - 1},b=1.3` /* the map's thin lines break up sooner than the forest does */, '-f', 'h264', '-'], { maxBuffer: 1e9 }));
      // apart at the start codes, and together again with each part's length in front, as browsers want it
      const nals = []; let from = -1; for (let i = 0; i + 3 <= raw.length; i++) if (!raw[i] && !raw[i + 1] && raw[i + 2] === 1) { if (from >= 0) nals.push(raw.subarray(from, raw[i - 1] ? i : i - 1)); from = i += 3; i--; } nals.push(raw.subarray(from));
      const files = [], kind = n => n[0] & 31, sps = nals.find(n => kind(n) === 7), pps = nals.find(n => kind(n) === 8), long = n => { const b = Buffer.alloc(2); b.writeUInt16BE(n); return b; };
      for (const n of nals) { if (kind(n) === 9) files.push([]); else if (kind(n) === 1 || kind(n) === 5) files.at(-1).push(Buffer.from([n.length >>> 24, n.length >>> 16 & 255, n.length >>> 8 & 255, n.length & 255]), n); } const data = files.map(f => Buffer.concat(f)); if (data.length !== frames.length) throw new Error(`${data.length} pictures in the clip, ${frames.length} drawn`);
      const setup = Buffer.concat([Buffer.from([1, sps[1], sps[2], sps[3], 255, 225]), long(sps.length), sps, Buffer.from([1]), long(pps.length), pps, Buffer.from([0xfd, 0xf8, 0xf8, 0])]).toString('base64'), codec = 'avc1.' + sps.subarray(1, 4).toString('hex');
      const stills = await Promise.all([1, 2].map(async at => { const copy = join(dir, `sharp-${at}.png`); await writeFile(copy, await readFile(join(dir, `still-${at}.png`))); return { at, data: await readFile(webp(copy, 72)) }; }));
      const index = Buffer.from(JSON.stringify({ w: width, h: height, scale, photo, hfov, codec, setup, gop: GOP, frames: frames.map((f, i) => ({ ...f, size: data[i].length })), stills: stills.map(s => ({ at: s.at, size: s.data.length })) })), head = Buffer.alloc(4); head.writeUInt32LE(index.length);
      await writeFile(join(SITE, `loc/atlas/film-${shape}.bin`), Buffer.concat([head, index, ...data, ...stills.map(s => s.data)])); console.log(`${shape}: ${data.length} pictures, ${Math.round(data.reduce((a, f) => a + f.length, 0) / 1000)} KB, stills ${stills.map(s => Math.round(s.data.length / 1000)).join(' and ')} KB, ${Math.round(index.length / 1000)} KB about them`); if (!process.env.KEEP) await rm(dir, { recursive: true });
    }
  } else {
    await mkdir(out, { recursive: true });
    const page = await browser.page({ desktop: { width: 1440, height: 900 }, portrait: { width: 390, height: 760, phone: true }, landscape: { width: 844, height: 390, phone: true }, short: { width: 1280, height: 640 } }[screen]);
    await page.open(site.url + '/gallery.html?force'); await ready(page);
    for (const t of steps.split(',')) { await page.run(`scrollTo({ top: innerHeight * ${t}, behavior: 'instant' })`); await wait(3000); await writeFile(join(out, `home-${screen}-${t}.png`), await page.shot({ format: 'png' })); }
    console.log(await page.run('document.documentElement.scrollWidth - innerWidth'), 'px too wide;', page.errors.length ? page.errors : 'no errors');
  }
} finally { await browser.close(); site.close(); }
process.exit(); // Chrome's debugging socket can keep Node waiting
