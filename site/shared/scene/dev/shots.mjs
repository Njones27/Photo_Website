// Pictures of one or more places along the way: node shots.mjs <output folder> <place,place> [desktop|portrait|landscape] [only names matching this]
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { chrome, serve } from './tools.mjs';
const [out, places, screen = 'desktop', only = ''] = process.argv.slice(2); await mkdir(out, { recursive: true });
const size = { desktop: { width: 1200, height: 750 }, portrait: { width: 390, height: 844, scale: 2, phone: true }, landscape: { width: 844, height: 390, scale: 2, phone: true } }[screen];
const site = await serve(), browser = await chrome(), page = await browser.page(size);
try {
  await page.open(site.url + `/shared/scene/dev/index.html?place=${places.split(',')[0]}&force&bar=0`); await page.until('window.ready');
  for (const id of places.split(',')) {
    await page.run(`go('${id}').then(() => 1)`); if (!await page.run('flight.stage?.place?.meta.story === ' + JSON.stringify(id))) throw new Error(page.errors.join());
    await page.run(`(async () => { await new Promise(r => setTimeout(r, 1000)); window.requestAnimationFrame = () => 1; await new Promise(r => setTimeout(r, 100)); document.querySelector('main').style.visibility = 'hidden'; document.head.insertAdjacentHTML('beforeend', '<style>main * { visibility: hidden !important } #scene { opacity: 1 !important; transition: none !important }</style>'); })()`);
    const n = await page.run('flight.stage.place.meta.spots.length'), S = { over: [0, 0, 0], dive: [.45, 0, 0], low: [.72, 0, 0], late: [.88, 0, 0], arrive: [1, 0, 0], out: [1, n - 1, .55] };
    for (let i = 1; i < n; i++) { S[`hop${i}`] = [1, i - .5, 0]; S[`spot${i}`] = [1, i, 0]; }
    for (const [name, [dive, leg, lift]] of Object.entries(S)) {
      if (!new RegExp(only).test(name)) continue; await page.run(`for (let i = 0; i < 80; i++) flight.stage.draw({ dive: ${dive}, leg: ${leg}, lift: ${lift}, hold: 0 }, 0, .016)`); await new Promise(r => setTimeout(r, 150)); await writeFile(join(out, `${id}-${screen}-${name}.png`), await page.shot({ format: 'png' })); }
    await page.run(`location.reload()`).catch(() => {}); await new Promise(r => setTimeout(r, 300)); await page.until('window.ready');
  }
  console.log(page.errors.length ? page.errors : 'no errors');
} finally { await browser.close(); site.close(); }
