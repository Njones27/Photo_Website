// Pictures of the home page along its way out: PHOTOS=<folder with p/ and t/> node home.mjs <output folder> [desktop|portrait|landscape|short] [screens from the top, comma separated]
// node home.mjs still   draws the still version's two maps, without lights, into loc/atlas/, and writes the camera of each into atlas.json so that the page can put the lights on them
// node home.mjs film [wide|tall]   draws the way out as a clip, which the page shows until the 3D is ready, into loc/atlas/film-*.bin (see film.js). Needs ffmpeg with x264 and Python with OpenCV. KEEP=<folder> keeps the pictures there, and uses them if they are there already. Run it again after any change to how Cave Run or the map looks from above
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { down, out as outward } from '../film.js';
import { DEV, SITE, chrome, serve, wait } from './tools.mjs';
const [out, screen = 'desktop', steps = '0,.5,.8,1.3,1.8,2.2,2.6,3,4.2'] = process.argv.slice(2), P = process.env.PHOTOS ?? SITE;
const site = await serve({ '/p/': join(P, 'p'), '/k/': join(P, 'k'), '/t/': join(P, 't') }), browser = await chrome();
const ready = async page => { await page.until('document.readyState === "complete"'); await page.run('dispatchEvent(new Event("keydown"))'); /* the 3D waits for a sign of the visitor */ await page.until('typeof atlas !== "undefined" && atlas?.ready', 40000); };
try {
  if (out === 'still') {
    const dir = join(SITE, 'loc/atlas'), still = {};
    for (const [shape, width, height, name, scale] of [['wide', 1600, 900, 'still', 1], ['tall', 432, 768, 'still-tall', 2]]) {
      const page = await browser.page({ width, height, scale }); await page.open(site.url + '/gallery.html?force'); await ready(page);
      await page.run(`document.head.insertAdjacentHTML('beforeend', '<style>.top, .hero-in, .map-copy, .map-data, .hero-pin::before, .hero-pin::after { display: none !important } .lights { opacity: 0 }</style>'); atlas.land.u.uL.value.forEach(l => l.set(1e5, 1e5)); scrollTo({ top: innerHeight * 3.6, behavior: 'instant' })`); await wait(4000);
      const png = join(dir, name + '.png'); await writeFile(png, await page.shot({ format: 'png' }));
      const r = spawnSync('python3', ['-c', `import sys, os; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[1][:-3] + 'webp', quality=80, method=6); os.remove(sys.argv[1])`, png]); if (r.status) throw new Error(String(r.stderr));
      still[shape] = await page.run(`(() => { const { cam, land } = atlas; return { m: cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse).toArray().map(v => +v.toPrecision(8)), ex: +land.u.uEx.value.toFixed(3) }; })()`); await page.close();
    }
    const f = join(dir, 'atlas.json'), meta = JSON.parse(await readFile(f)); meta.still = still; await writeFile(f, JSON.stringify(meta)); console.log(still);
  } else if (out === 'film') {
    for (const [shape, width, height, scale, near, far, quality] of [['wide', 1440, 810, 8 / 9, 90, 60, 31], ['tall', 392, 800, 1.75, 90, 60, 33]].filter(f => !process.argv[3] || f[0] === screen)) {
      const GOP = 12, dir = process.env.KEEP ? join(process.env.KEEP, shape) : await mkdtemp(join(tmpdir(), 'film-')), list = join(dir, 'frames.json'); await mkdir(dir, { recursive: true });
      let drawn = await readFile(list, 'utf8').then(JSON.parse, () => null);
      if (!drawn) {
        const page = await browser.page({ width, height, scale }); await page.open(site.url + '/gallery.html?force'); await ready(page); await page.run(`import('./shared/scene/settings.js').then(m => { m.LOOK.blurMax = 0; })`);
        // evenly spaced along the camera's own way, not along the scroll
        const undo = (f, v) => { let a = 0, b = 1; for (let i = 0; i < 40; i++) { const m = (a + b) / 2; f(m) < v ? a = m : b = m; } return (a + b) / 2; }, ats = [...Array.from({ length: near }, (_, i) => 1 - undo(down, 1 - i / near)), ...Array.from({ length: far }, (_, i) => 1 + (i && undo(outward, i / (far - 1))))], frames = [];
        for (const [i, at] of ats.entries()) {
          const s = { words: 0, open: 0, name: 0, lights: 0, dive: Math.max(0, 1 - at), out: Math.max(0, at - 1) };
          const r = await page.run(`(() => { const s = ${JSON.stringify(s)}; for (let i = 0; i < 6 && atlas.draw(s, .016); i++); const { cam, land, stage } = atlas; return { png: stage.renderer.domElement.toDataURL('image/png'), m: s.out && cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse).toArray().map(v => +v.toPrecision(8)), ex: +land.u.uEx.value.toFixed(3) }; })()`);
          await writeFile(join(dir, String(i).padStart(3, '0') + '.png'), Buffer.from(r.png.split(',')[1], 'base64')); frames.push({ at: +at.toFixed(5), ...(r.m && { m: r.m, ex: r.ex }) });
        }
        drawn = { frames, ...await page.run('({ photo: atlas.box.photo, hfov: atlas.stage.place.meta.spots[0].hfov })') }; await writeFile(list, JSON.stringify(drawn)); await page.close();
      }
      const { frames, photo, hfov } = drawn, tell = r => { if (r.status) throw new Error(String(r.stderr)); return r.stdout; };
      const moves = JSON.parse(tell(spawnSync('python3', [join(DEV, 'moves.py'), dir, String(scale)]))); frames.forEach((f, i) => { f.to = moves[i] ?? [1, 0, 0, 0]; });
      const raw = tell(spawnSync('ffmpeg', ['-v', 'error', '-framerate', '30', '-i', join(dir, '%03d.png'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'veryslow', '-crf', String(quality), '-bf', '0', '-g', String(GOP), '-keyint_min', String(GOP), '-sc_threshold', '0',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'tv', '-x264-params', 'aud=1', '-f', 'h264', '-'], { maxBuffer: 1e9 }));
      // apart at the start codes, and together again with each part's length in front, as browsers want it
      const nals = []; let from = -1; for (let i = 0; i + 3 <= raw.length; i++) if (!raw[i] && !raw[i + 1] && raw[i + 2] === 1) { if (from >= 0) nals.push(raw.subarray(from, raw[i - 1] ? i : i - 1)); from = i += 3; i--; } nals.push(raw.subarray(from));
      const files = [], kind = n => n[0] & 31, sps = nals.find(n => kind(n) === 7), pps = nals.find(n => kind(n) === 8), long = n => { const b = Buffer.alloc(2); b.writeUInt16BE(n); return b; };
      for (const n of nals) { if (kind(n) === 9) files.push([]); else if (kind(n) === 1 || kind(n) === 5) files.at(-1).push(Buffer.from([n.length >>> 24, n.length >>> 16 & 255, n.length >>> 8 & 255, n.length & 255]), n); } const data = files.map(f => Buffer.concat(f)); if (data.length !== frames.length) throw new Error(`${data.length} pictures in the clip, ${frames.length} drawn`);
      const setup = Buffer.concat([Buffer.from([1, sps[1], sps[2], sps[3], 255, 225]), long(sps.length), sps, Buffer.from([1]), long(pps.length), pps, Buffer.from([0xfd, 0xf8, 0xf8, 0])]).toString('base64'), codec = 'avc1.' + sps.subarray(1, 4).toString('hex');
      const index = Buffer.from(JSON.stringify({ w: width, h: height, scale, photo, hfov, codec, setup, gop: GOP, frames: frames.map((f, i) => ({ ...f, size: data[i].length })) })), head = Buffer.alloc(4); head.writeUInt32LE(index.length);
      await writeFile(join(SITE, `loc/atlas/film-${shape}.bin`), Buffer.concat([head, index, ...data])); console.log(`${shape}: ${data.length} pictures, ${Math.round(data.reduce((a, f) => a + f.length, 0) / 1000)} KB and ${Math.round(index.length / 1000)} KB about them`); if (!process.env.KEEP) await rm(dir, { recursive: true });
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
