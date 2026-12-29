// Pictures of the home page along its way out: PHOTOS=<folder with p/ and t/> node home.mjs <output folder> [desktop|portrait|landscape|short] [screens from the top, comma separated]
// node home.mjs still   draws the still version's two maps, without lights, into loc/atlas/, and writes the camera of each into atlas.json so that the page can put the lights on them
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { SITE, chrome, serve, wait } from './tools.mjs';
const [out, screen = 'desktop', steps = '0,.5,.8,1.3,1.8,2.2,2.6,3,3.4,3.8,4.1,4.3,4.7'] = process.argv.slice(2), P = process.env.PHOTOS ?? SITE;
const lights = spawnSync(process.execPath, [join(SITE, '../scripts/map_lights.mjs'), ...(process.env.LOCATIONS ? [process.env.LOCATIONS] : [])]); if (lights.status) throw new Error(String(lights.stderr));
const site = await serve({ '/p/': join(P, 'p'), '/k/': join(P, 'k'), '/t/': join(P, 't') }), browser = await chrome();
const ready = page => page.until('typeof atlas !== "undefined" && atlas?.ready', 40000);
try {
  if (out === 'still') {
    const dir = join(SITE, 'loc/atlas'), still = {};
    for (const [shape, width, height, name] of [['wide', 1600, 900, 'still'], ['tall', 900, 1200, 'still-tall']]) {
      const page = await browser.page({ width, height }); await page.open(site.url + '/gallery.html?force'); await ready(page);
      await page.run(`document.head.insertAdjacentHTML('beforeend', '<style>.top, .hero-in, .map-copy, .map-data, .hero-pin::before, .hero-pin::after { display: none !important } .lights { opacity: 0 }</style>'); atlas.land.u.uL.value.forEach(l => l.set(1e5, 1e5)); scrollTo({ top: innerHeight * 4.6, behavior: 'instant' })`); await wait(2500);
      const png = join(dir, name + '.png'); await writeFile(png, await page.shot({ format: 'png' }));
      const r = spawnSync('python3', ['-c', `import sys, os; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[1][:-3] + 'webp', quality=80, method=6); os.remove(sys.argv[1])`, png]); if (r.status) throw new Error(String(r.stderr));
      still[shape] = await page.run(`(() => { const { cam, land } = atlas; return { m: cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse).toArray().map(v => +v.toPrecision(8)), ex: +land.u.uEx.value.toFixed(3) }; })()`); await page.close();
    }
    const f = join(dir, 'atlas.json'), meta = JSON.parse(await readFile(f)); meta.still = still; await writeFile(f, JSON.stringify(meta)); console.log(still);
  } else {
    await mkdir(out, { recursive: true });
    const page = await browser.page({ desktop: { width: 1440, height: 900 }, portrait: { width: 390, height: 760, phone: true }, landscape: { width: 844, height: 390, phone: true }, short: { width: 1280, height: 640 } }[screen]);
    await page.open(site.url + '/gallery.html?force'); await ready(page);
    for (const t of steps.split(',')) { await page.run(`scrollTo({ top: innerHeight * ${t}, behavior: 'instant' })`); await wait(1500); await writeFile(join(out, `home-${screen}-${t}.png`), await page.shot({ format: 'png' })); }
    console.log(await page.run('document.documentElement.scrollWidth - innerWidth'), 'px too wide;', page.errors.length ? page.errors : 'no errors');
  }
} finally { await browser.close(); site.close(); }
process.exit(); // Chrome's debugging socket can keep Node waiting
