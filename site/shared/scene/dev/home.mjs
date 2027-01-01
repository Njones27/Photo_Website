// Pictures of the home page along its way out: PHOTOS=<folder with p/ and t/> node home.mjs <output folder> [desktop|portrait|landscape|short] [screens from the top, comma separated]
// node home.mjs still   draws the still version's two maps, without lights, into loc/atlas/, and writes the camera of each into atlas.json so that the page can put the lights on them
// node home.mjs film [wide|tall]   draws the way out as pictures, which the page shows until the 3D is ready, into loc/atlas/film-*.bin (see film.js). Run it again after any change to how Cave Run or the map looks from above
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { down, out as outward } from '../film.js';
import { SITE, chrome, serve, wait } from './tools.mjs';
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
    for (const [shape, width, height, near, far, quality] of [['wide', 1088, 612, 26, 18, 42], ['tall', 440, 900, 22, 14, 36]].filter(f => !process.argv[3] || f[0] === screen)) {
      const page = await browser.page({ width, height }); await page.open(site.url + '/gallery.html?force'); await ready(page); await page.run(`import('./shared/scene/settings.js').then(m => { m.LOOK.blurMax = 0; })`);
      // evenly spaced along the camera's own way, not along the scroll
      const undo = (f, v) => { let a = 0, b = 1; for (let i = 0; i < 40; i++) { const m = (a + b) / 2; f(m) < v ? a = m : b = m; } return (a + b) / 2; }, ats = [...Array.from({ length: near }, (_, i) => 1 - undo(down, 1 - i / near)), ...Array.from({ length: far + 1 }, (_, i) => 1 + (i && undo(outward, i / far)))];
      const frames = [], dir = await mkdtemp(join(tmpdir(), 'film-'));
      for (const [i, at] of ats.entries()) {
        const s = { words: 0, open: 0, name: 0, lights: 0, dive: Math.max(0, 1 - at), out: Math.max(0, at - 1) };
        const r = await page.run(`(() => { const s = ${JSON.stringify(s)}; for (let i = 0; i < 6 && atlas.draw(s, .016); i++); const { cam, land, stage, far } = atlas; return { png: stage.renderer.domElement.toDataURL('image/png'), m: s.out && cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse).toArray().map(v => +v.toPrecision(8)), ex: +land.u.uEx.value.toFixed(3), far }; })()`);
        await writeFile(join(dir, i + '.png'), Buffer.from(r.png.split(',')[1], 'base64'));
        // how far the camera is from what it looks at. Close to the photo it moves through the view more than away from it, so the pictures stop growing there
        const start = Math.log(208), away = start - Math.log(417) * Math.min(.6, down(s.dive)); frames.push({ i, at: +at.toFixed(5), far: +(s.out ? Math.log(r.far) : away).toFixed(4), ...(r.m && { m: r.m, ex: r.ex }) });
      }
      const r = spawnSync('python3', ['-c', `import sys, os\nfrom PIL import Image\nfor f in os.listdir(sys.argv[1]): Image.open(os.path.join(sys.argv[1], f)).convert('RGB').save(os.path.join(sys.argv[1], f[:-3] + 'webp'), quality=int(sys.argv[2]), method=6)`, dir, String(quality)]); if (r.status) throw new Error(String(r.stderr));
      // the first pictures are spread over the whole way: every eighth, then those halfway between, and so on
      const order = [...new Set([frames[0], frames.at(-1), ...[8, 4, 2, 1].flatMap(n => frames.filter((_, i) => i % n === 0))])];
      const files = await Promise.all(order.map(f => readFile(join(dir, f.i + '.webp')))), { photo, hfov } = await page.run('({ photo: atlas.box.photo, hfov: atlas.stage.place.meta.spots[0].hfov })');
      const index = Buffer.from(JSON.stringify({ w: width, h: height, photo, hfov, frames: order.map(({ i, ...f }, k) => ({ ...f, size: files[k].length })) })), head = Buffer.alloc(4); head.writeUInt32LE(index.length);
      const kb = list => Math.round(list.reduce((a, f) => a + f.length, 0) / 1000); await writeFile(join(SITE, `loc/atlas/film-${shape}.bin`), Buffer.concat([head, index, ...files])); console.log(`${shape}: ${order.length} pictures, ${kb(files)} KB; the first ${kb(files.slice(0, 7))} KB show the whole way`); await rm(dir, { recursive: true }); await page.close();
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
