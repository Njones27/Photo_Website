// How smooth the first scroll is, from a cold load on a slowed-down processor:
// PHOTOS=<folder with p/ t/ k/> PLACES=<folder with w/> [SCENE=<another copy of shared/scene, to compare>] [NET=<Mbit a second, for the page but not its worker>] [NOWORKER=1] node first.mjs [page, such as home or a collection's id] [desktop|phone] [times slower] [seconds before scrolling] [profile]
// Prints every pause over 50 ms with what the page was doing, and how soon the 3D came in. Each run is a new browser with nothing cached.
import { join } from 'node:path';
import { SITE, chrome, serve, wait } from './tools.mjs';
const [hash = 'home', screen = 'desktop', slower = '6', before = '1.5', profile] = process.argv.slice(2), P = process.env.PHOTOS ?? SITE;
const site = await serve({ '/p/': join(P, 'p'), '/k/': join(P, 'k'), '/t/': join(P, 't') }), browser = await chrome();
try {
  const page = await browser.page(screen === 'phone' ? { width: 390, height: 844, scale: 3, phone: true } : { width: 1512, height: 860, scale: 1 }), { cmd, run } = page;
  await cmd('Page.addScriptToEvaluateOnNewDocument', { source: `${process.env.NOWORKER ? 'delete window.Worker;' : ''} window.__f = []; window.__l = []; window.__m = []; { let last = 0; const tick = t => { const n = performance.now(); if (last) __f.push([last, n - last, scrollY]); last = n; requestAnimationFrame(tick); }; requestAnimationFrame(tick);
    new PerformanceObserver(l => __l.push(...l.getEntries().map(e => [e.startTime, e.duration]))).observe({ entryTypes: ['longtask'] });
    new MutationObserver(l => { for (const c of ['has-scene', 'atlas-live', 'still']) if (document.documentElement?.classList.contains(c) && !__m.some(m => m[0] === c)) __m.push([c, performance.now(), scrollY]); }).observe(document, { subtree: true, attributes: true, attributeFilter: ['class'] }); }` });
  await cmd('Emulation.setCPUThrottlingRate', { rate: +slower });
  if (process.env.NET) { await cmd('Network.enable'); const down = process.env.NET * 125000; await cmd('Network.emulateNetworkConditions', { offline: false, latency: 40, downloadThroughput: down, uploadThroughput: down / 4 }); }
  if (profile) { await cmd('Profiler.enable'); await cmd('Profiler.setSamplingInterval', { interval: 500 }); await cmd('Profiler.start'); }
  await page.open(`${site.url}/gallery.html${process.env.QUERY ?? ''}${hash === 'home' ? '' : '#' + hash}`); await page.until('document.readyState === "complete"'); await wait(before * 1000);
  const began = await run('performance.now()'), x = 300, y = 300; // steady turns of a mouse wheel, for 14 seconds
  for (const t = Date.now(); Date.now() - t < 14000;) { cmd('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY: 60 }); await wait(60); }
  const r = JSON.parse(await run('JSON.stringify({ f: __f, l: __l, m: __m, y: scrollY })')), seen = r.f.filter(f => f[0] >= began - 50), gaps = seen.map(f => f[1]).sort((a, b) => a - b);
  console.log(`${hash} ${screen} ${slower}x, scrolling from ${Math.round(began)} ms: ${gaps.length} frames, median ${gaps[gaps.length >> 1].toFixed(0)} ms, 95% under ${gaps[gaps.length * .95 | 0].toFixed(0)}, worst ${gaps.at(-1).toFixed(0)}; ${gaps.filter(g => g > 50).length} pauses over 50 ms, ${gaps.filter(g => g > 100).length} over 100, ${Math.round(gaps.filter(g => g > 50).reduce((a, g) => a + g, 0))} ms in all; ${r.m.map(m => m[0] + ' at ' + Math.round(m[1])).join(', ')}; reached ${Math.round(r.y)} px`);
  console.log('  pauses, at:ms ', seen.filter(f => f[1] > 50).map(f => Math.round(f[0]) + ':' + Math.round(f[1])).join(' ')); if (page.errors.length) console.log(page.errors.join('\n').slice(0, 600));
  if (profile) {
    const { profile: p } = await cmd('Profiler.stop'), nodes = new Map(p.nodes.map(n => [n.id, n])), up = new Map(); for (const n of p.nodes) for (const c of n.children ?? []) up.set(c, n.id);
    const self = {}, total = {}; let t = p.startTime; p.samples.forEach((id, i) => { t += p.timeDeltas[i]; const ms = p.timeDeltas[i] / 1000, seenHere = new Set(); let n = id, first = true; while (n) { const { callFrame: c } = nodes.get(n), name = c.functionName + ' ' + c.url.split('/').pop() + ':' + (c.lineNumber + 1); if (first) self[name] = (self[name] ?? 0) + ms; first = false; if (!seenHere.has(name)) total[name] = (total[name] ?? 0) + ms; seenHere.add(name); n = up.get(n); } });
    const top = (o, k) => Object.entries(o).filter(([n]) => !/^\((idle|program|root)/.test(n)).sort((a, b) => b[1] - a[1]).slice(0, k).map(([n, v]) => `    ${v.toFixed(0).padStart(6)}  ${n}`).join('\n'); console.log('  own time, ms\n' + top(self, 22) + '\n  with everything it calls\n' + top(total, 45));
  }
} finally { await browser.close(); site.close(); }
process.exit();
