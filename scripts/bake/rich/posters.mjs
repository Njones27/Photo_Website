// Stand-in posters of a place, shown before its 3D is there: node posters.mjs <album id>. Writes site/loc/<album id>/poster.webp and poster-tall.webp.
import { createRequire } from 'node:module'; import { execFileSync } from 'node:child_process'; const id = process.argv[2], to = new URL(`../../../site/loc/${id}`, import.meta.url).pathname;
const require = createRequire('/usr/lib/node_modules/'); let pw; try { pw = require('playwright'); } catch { pw = createRequire('/opt/')('playwright'); }
const { serve } = await import('../../../site/shared/scene/dev/tools.mjs');
const site = await serve(), b = await pw.chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-gpu'] });
await Promise.all([['poster', 1280, 800, 1.25], ['poster-tall', 450, 800, 2]].map(async ([n, width, height, deviceScaleFactor]) => {
  const p = await (await b.newContext({ viewport: { width, height }, deviceScaleFactor })).newPage(); p.setDefaultTimeout(105000);
  await p.route('**/scene/settings.js', async r => { const t = await (await r.fetch()).text(); r.fulfill({ contentType: 'text/javascript', body: t.replace(/tries: 24/, 'tries: 0').replace(/hopeless: 200/, 'hopeless: 1e9').replace(/patience: 45/, 'patience: 1e9') }); });
  await p.goto(site.url + '/shared/scene/dev/poster.html?place=/loc/' + id + '/'); await p.waitForFunction('window.done'); console.log(n, await p.evaluate('window.done')); await p.screenshot({ path: `/tmp/${id}-${n}.png`, timeout: 60000 }); execFileSync('python3', ['-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=72, method=6)', `/tmp/${id}-${n}.png`, `${to}/${n}.webp`]);
})); await b.close(); site.close();
