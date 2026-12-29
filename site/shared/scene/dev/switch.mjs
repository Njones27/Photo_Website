// Goes from place to place and checks that nothing is left behind: node switch.mjs [switches, default 10]
// Also checks that a newer choice wins over one still loading, that a photo stops the drawing, and that a broken place falls back to the still version.
import { chrome, serve } from './tools.mjs';
const N = +(process.argv[2] ?? 10), PLACES = ['show-golden', 'city-day', 'city-night', 'city-golden'], site = await serve(), browser = await chrome(); let bad = 0;
const check = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) bad++; };
try {
  const page = await browser.page(); await page.cmd('HeapProfiler.enable'); await page.open(site.url + '/shared/scene/dev/index.html?place=show-golden&force&bar=0'); await page.until('window.ready');
  const read = async () => { await page.cmd('HeapProfiler.collectGarbage'); await page.cmd('HeapProfiler.collectGarbage'); const { usedSize, backingStorageSize = 0 } = await page.cmd('Runtime.getHeapUsage'); return { ...await page.run('(({ memory, programs }) => ({ geometries: memory.geometries, textures: memory.textures, programs: programs.length }))(flight.stage.renderer.info)'), MB: +((usedSize + backingStorageSize) / 1048576).toFixed(1) }; };
  const seen = {}, note = async id => { const r = await read(); (seen[id] ??= []).push(r); console.log(id.padEnd(12), JSON.stringify(r)); };
  await note('show-golden');
  for (let i = 1; i <= N; i++) { const id = PLACES[i % PLACES.length]; await page.run(`go('${id}').then(() => 1)`); await page.run('new Promise(r => setTimeout(r, 300))'); await note(id); }
  if (N % PLACES.length) { await page.run(`go('show-golden').then(() => 1)`); await note('show-golden'); }
  for (const [id, r] of Object.entries(seen)) { const a = r[0], z = r.at(-1); check(['geometries', 'textures', 'programs'].every(k => id === 'show-golden' ? z[k] <= r[1][k] : z[k] <= a[k]) && z.MB < a.MB + 4, `${id}: same after ${r.length} visits (${a.MB} MB, then ${z.MB} MB)`); }

  await page.run(`go('city-day'); go('city-night'); go('city-dusk').then(() => 1)`); await page.run('new Promise(r => setTimeout(r, 1200))');
  check(await page.run('flight.stage.place.meta.story') === 'city-dusk', 'the newest of three quick choices is the one shown');
  const after = await read(); check(after.textures <= seen['city-day'][0].textures + 1, `quick choices leave nothing behind (${JSON.stringify(after)})`);

  await page.run(`scrollTo(0, flight.box.fly + flight.box.flyLen * .9); new Promise(r => setTimeout(r, 2500))`);
  const calls = () => page.run('flight.stage.renderer.info.render.frame'), a = await calls(); await page.run('scrollBy(0, 40); new Promise(r => setTimeout(r, 900))'); check(await calls() === a, 'nothing is drawn while scrolling behind an open photo');

  const errors = page.errors.length; check(errors === 0, `no errors or warnings ${page.errors}`);
  await page.run(`go('not-there').then(() => 1)`); check(await page.run('document.documentElement.classList.contains("still")'), 'a place that will not load falls back to the still version');
  await page.run(`go('city-day').then(() => 1)`); check(await page.run('document.documentElement.classList.contains("has-scene")'), 'and the next place still works');
  await page.run('flight.stage.renderer.getContext().getExtension("WEBGL_lose_context").loseContext(); new Promise(r => setTimeout(r, 300))'); check(await page.run('document.documentElement.classList.contains("still")'), 'losing the graphics card falls back to the still version');
} finally { await browser.close(); site.close(); }
process.exitCode = bad ? 1 : 0;
