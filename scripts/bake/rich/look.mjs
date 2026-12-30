// Pictures of a place as the site draws it, on a software GPU: node look.mjs <folder> <album id> <view,view> [width height] [phone]
// Views: cover, over, dive, low, late, spot1, near1, hop1 ..., out, d<0 to 1: how far down> l<leg, such as 2.4: between spot 2 and 3> or o<0 to 1: how far back out>
import { createRequire } from 'node:module'; import { mkdirSync } from 'node:fs';
const require = createRequire('/usr/lib/node_modules/'); let pw; try { pw = require('playwright'); } catch { pw = createRequire('/opt/')('playwright'); }
const { serve } = await import('../../../site/shared/scene/dev/tools.mjs');
const [out, id, views, W = 1200, H = 750, ph = ''] = process.argv.slice(2); mkdirSync(out, { recursive: true });
const site = await serve(), b = await pw.chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-gpu'] });
const ctx = await b.newContext({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1, reducedMotion: 'no-preference', ...(ph && { isMobile: true, hasTouch: true, screen: { width: +W, height: +H } }) }), page = await ctx.newPage(); page.setDefaultTimeout(400000);
page.on('console', m => /error|warn/.test(m.type()) && !/GPU stall|ReadPixels/.test(m.text()) && console.log('·', m.text().slice(0, 600))); page.on('pageerror', e => console.log('!', e.message.slice(0, 900)));
await page.route('**/scene/settings.js', async r => { const t = await (await r.fetch()).text(); r.fulfill({ contentType: 'text/javascript', body: t.replace(/tries: 24/, 'tries: 0').replace(/hopeless: 200/, 'hopeless: 1e9').replace(/patience: 45/, 'patience: 1e9') }); });
const t0 = Date.now(); await page.goto(site.url + `/shared/scene/dev/index.html?place=${id}&force&bar=0&shaders=1`); await page.waitForFunction('window.ready');
await page.evaluate(async id => { await go(id); const g = flight.stage; if (g) { g.__draw = g.draw; g.draw = () => false; } }, id); await page.waitForFunction(() => { const p = flight.stage?.place; return p && (!p.meta.rich || p.meta.spots.every((s, i) => s.sky || p.tex['around' + i]) && (!p.meta.rich.flights || p.jets?.ready >= p.meta.rich.flights.length)); }, null, { timeout: 110000 }); await page.evaluate(() => { const g = flight.stage; g.draw = g.__draw; });
if (await page.evaluate(() => !flight.stage)) { console.log('NO 3D'); process.exit(1); }
await page.waitForFunction(id => flight.stage?.place?.meta.story === id, id);
console.log('ready', (Date.now() - t0) / 1000);
await page.evaluate(async () => { window.requestAnimationFrame = () => 1; await new Promise(r => setTimeout(r, 300)); document.querySelector('main').style.visibility = 'hidden'; document.head.insertAdjacentHTML('beforeend', '<style>main * { visibility: hidden !important } #scene { opacity: 1 !important; transition: none !important }</style>'); });
const n = await page.evaluate('flight.stage.place.meta.spots.length'), S = { cover: [1, 0, 0], over: [0, 0, 0], dive: [.45, 0, 0], low: [.72, 0, 0], late: [.88, 0, 0], arrive: [1, 0, 0], out: [1, n - 1, .55] };
for (let i = 1; i < n; i++) { S[`hop${i}`] = [1, i - .5, 0]; S[`spot${i}`] = [1, i, 0]; S[`near${i}`] = [1, i - .08, 0]; }
for (const v of views.split(',')) { const s = S[v] ?? (v.startsWith('d') ? [+v.slice(1), 0, 0] : v.startsWith('l') ? [1, +v.slice(1), 0] : v.startsWith('o') ? [1, n - 1, +v.slice(1)] : null); if (!s) { console.log('no view', v); continue; }
  await page.evaluate(([dive, leg, lift]) => { for (let i = 0; i < 2; i++) flight.stage.draw({ dive, leg, lift, hold: 0 }, i * 1e-4, 100); }, s); await page.waitForTimeout(100); await page.screenshot({ path: `${out}/${id}-${v}.png` }); }
console.log('info', await page.evaluate(() => JSON.stringify(flight.stage.renderer.info.render)), (Date.now() - t0) / 1000); await b.close(); site.close();
