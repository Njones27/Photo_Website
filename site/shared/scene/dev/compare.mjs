// Side by side with the pilot: node compare.mjs <folder for the pictures> [only stops matching this]. Same scroll positions, same screen, pilot left and this module right.
// Set PILOT_PHOTOS to the folder with the pilot's photos if this checkout lacks them.
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { chrome, serve } from './tools.mjs';
const out = process.argv[2], only = new RegExp(process.argv[3] ?? ''); if (!out) throw new Error('usage: node compare.mjs <output folder>'); await mkdir(out, { recursive: true });
const SCREENS = { desktop: { width: 1440, height: 900 }, portrait: { width: 390, height: 844, scale: 2, phone: true }, landscape: { width: 844, height: 390, scale: 2, phone: true } };
// share of the page's own journey: overview, dive, arrival, cover open, each later photo and the glides between, the way out
const STOPS = `(b => { const m = (a, c) => (a + c) / 2, h = b.H, v = b.vh, end = t => t.top + t.h - v * .3; return { overview: 0, dive1: b.fly + b.flyLen * .25, dive2: b.fly + b.flyLen * .4, dive3: b.fly + b.flyLen * .52, arrive: b.fly + b.flyLen * .625, opening: b.fly + b.flyLen * .7, cover: b.fly + b.flyLen * .9,
  glide1: m(b.fly + b.flyLen + v * .62, h[0].top - v * .94), photo2: h[0].top - v * .1, glide2: m(end(h[0]), h[1].top - v * .94), photo3: h[1].top - v * .1, glide3: m(end(h[1]), h[2].top - v * .94), photo4: h[2].top - v * .1, lift1: b.lift + b.liftLen * .3, lift2: b.lift + b.liftLen * .55, out: b.lift + b.liftLen }; })`;
const site = await serve(), browser = await chrome();
try {
  for (const [screen, size] of Object.entries(SCREENS)) for (const who of ['pilot', 'module']) {
    const page = await browser.page(size), mine = who === 'module';
    await page.open(site.url + (mine ? '/shared/scene/dev/index.html?place=cave-run&force&bar=0' : '/3d-pilot/index.html?debug&force'));
    await page.until(mine ? 'window.ready && document.documentElement.classList.contains("has-scene")' : 'window.pilot'); await page.run('document.fonts.ready.then(() => 1)');
    // the header differs between the two pages, and the slow turn of the overview would never match: hide one, freeze the other
    await page.run(`document.head.insertAdjacentHTML('beforeend', '<style>.top, .copy p, .label { display: none !important }</style>'); window.S = ${mine ? 'flight.stage' : 'pilot.scene'}; window.A = ${mine ? 'flight' : 'pilot'}; 1`); await new Promise(r => setTimeout(r, 400));
    const stops = await page.run(`${STOPS}({ ...A.box, H: A.box.${mine ? 'stops' : 'hangs'} })`);
    for (const [name, y] of Object.entries(stops)) {
      if (!only.test(name)) continue;
      // a jump of more than five screens snaps instead of easing, so come from far away
      await page.run(`(async () => { const beat = n => new Promise(r => setTimeout(r, n)), far = innerHeight * 7; scrollTo(0, ${y} > far ? ${y} - far : ${y} + far); await beat(120); scrollTo(0, ${y}); await beat(250);
        await Promise.all([...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; }).map(i => i.decode().catch(() => {}))); })()`);
      await page.run(`(() => { window.raf ??= requestAnimationFrame; window.held = []; window.requestAnimationFrame = f => { held.push(f); return 1; }; return new Promise(r => raf(() => { for (let i = 0; i < 90; i++) S.draw({ ...A.stateAt(scrollY), fade: 1 }, 0, .016); raf(() => raf(r)); })); })().then(() => 1)`);
      await writeFile(join(out, `${screen}-${name}-${who}.png`), await page.shot({ format: 'png' }));
      await page.run(`window.requestAnimationFrame = raf; held.forEach(f => raf(f)); 1`);
    }
    console.log(screen, who, page.errors.length ? page.errors : 'no errors'); await page.close();
  }
} finally { await browser.close(); site.close(); }
