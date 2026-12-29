// Small helpers for the scripts here: a file server for site/, and a headless Chrome driven over its debugging port. No packages needed (Node 24).
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const DEV = dirname(fileURLToPath(import.meta.url)), SITE = join(DEV, '../../..');
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg' };
export const wait = ms => new Promise(r => setTimeout(r, ms));

/** What build_dist.mjs writes into the page, besides its first lines: every album with a place, and its name if it is only shown from high above. */
const placesIn = async dir => Object.fromEntries((await Promise.all((await readdir(dir)).map(async k => { try { const m = JSON.parse(await readFile(join(dir, k, 'place.json'))); return [k, m.wide ? m.name ?? m.place ?? '' : '']; } catch { return null; } }))).filter(Boolean));

/** Serve site/ plus extra folders: { '/loc-test/': '/abs/folder' }. PILOT_PHOTOS points at the pilot's photos, which are not in git; LOC at the real places; PLACES at the folder that holds their heavy files in w/; SCENE at another copy of this folder, to compare. LATE holds each heavy file back that many milliseconds. */
export async function serve(extra = {}, port = 0) {
  const roots = { '/3d-pilot/photos/': process.env.PILOT_PHOTOS, '/shared/scene/dev/loc/': process.env.LOC ?? join(SITE, 'loc'), '/pilot-photos/': process.env.PILOT_PHOTOS ?? join(SITE, '3d-pilot/photos'), '/w/': join(process.env.PLACES ?? SITE, 'w'), ...(process.env.SCENE && { '/shared/scene/': process.env.SCENE }), ...extra, '/': SITE };
  const server = createServer(async (req, res) => {
    const path = decodeURIComponent(new URL(req.url, 'http://x').pathname), at = Object.keys(roots).find(k => roots[k] && path.startsWith(k)), root = normalize(roots[at] + sep), file = normalize(join(root, path.slice(at.length)));
    if (path.startsWith('/w/') && process.env.LATE) await wait(+process.env.LATE);
    try { if (!file.startsWith(root)) throw 0; let body = await readFile(file); if (path === '/gallery.html') body = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' + String(body).replace('const PLACES = {};', `const PLACES = ${JSON.stringify(await placesIn(join(SITE, 'loc')))};`); res.writeHead(200, { 'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream', 'Cache-Control': 'no-store' }).end(body); } catch { res.writeHead(404).end(); }
  });
  await new Promise(r => server.listen(port, '127.0.0.1', r));
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => { server.closeAllConnections(); server.close(); } };
}

export async function chrome() {
  const dir = await mkdtemp(join(tmpdir(), 'scene-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, `--use-angle=${process.env.ANGLE ?? 'metal'}`, '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', '--no-first-run', '--mute-audio', '--js-flags=--expose-gc', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const ws = await new Promise((ok, no) => { let t = ''; proc.stderr.on('data', d => { t += d; const m = t.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); proc.on('exit', () => no(new Error('Chrome did not start: ' + t))); });
  const sock = new WebSocket(ws), calls = new Map(), listeners = []; let id = 0; await new Promise(r => sock.onopen = r);
  sock.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) { const c = calls.get(m.id); calls.delete(m.id); m.error ? c.no(new Error(m.error.message)) : c.ok(m.result); } else listeners.forEach(f => f(m)); };
  const send = (method, params = {}, sessionId) => new Promise((ok, no) => { calls.set(++id, { ok, no }); sock.send(JSON.stringify({ id, method, params, sessionId })); });
  /** A page of a given size. phone: pretend to be a touch phone, so the scene picks its phone settings. */
  async function page({ width = 1440, height = 900, scale = 1, phone = false } = {}) {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank' }), { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true }), cmd = (m, p) => send(m, p, sessionId), errors = [];
    listeners.push(m => { if (m.sessionId !== sessionId) return; if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text); if (m.method === 'Runtime.consoleAPICalled' && /error|warning/.test(m.params.type)) errors.push(m.params.args.map(a => a.value ?? a.description).join(' '));
      if (m.method === 'Log.entryAdded' && m.params.entry.source === 'rendering') errors.push(m.params.entry.text); }); // what the graphics card's driver has to say
    await cmd('Runtime.enable'); await cmd('Page.enable'); await cmd('Log.enable');
    // the screen size too: headless Chrome otherwise reports 800x600
    await cmd('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: scale, mobile: phone, screenWidth: width, screenHeight: height });
    await cmd('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] }); // Windows servers have animations off
    if (phone) await cmd('Emulation.setTouchEmulationEnabled', { enabled: true });
    /** Calls hear(event, its values, a name for the request) for what the page and its workers download. The heavy files are all loaded by a worker. */
    const network = async hear => {
      const from = new Set([sessionId]);
      listeners.push(m => {
        if (m.method === 'Target.attachedToTarget' && from.has(m.sessionId)) { const s = m.params.sessionId; from.add(s); send('Network.enable', {}, s).catch(() => {}); send('Runtime.runIfWaitingForDebugger', {}, s).catch(() => {}); }
        else if (from.has(m.sessionId) && m.method.startsWith('Network.')) hear(m.method.slice(8), m.params, m.sessionId + m.params.requestId);
      });
      await cmd('Network.enable'); await cmd('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: true, flatten: true });
    };
    const run = async code => { const r = await Promise.race([cmd('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true }), wait(30000).then(() => { throw new Error('no answer in 30 s: ' + code.slice(0, 200)); })]); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
    const until = async (code, ms = 60000) => { for (const t = Date.now(); Date.now() - t < ms; await wait(100)) { if (await run(code).catch(() => false)) return; const e = errors.find(t => /Error/.test(t)); if (e) throw new Error(e); } throw new Error(`timed out waiting for ${code}; ${errors.join(' | ')}`); };
    return { cmd, run, until, errors, network, open: url => cmd('Page.navigate', { url }), shot: async (o = {}) => Buffer.from((await cmd('Page.captureScreenshot', o)).data, 'base64'), close: () => send('Target.closeTarget', { targetId }) };
  }
  async function close() { const over = new Promise(r => proc.on('exit', r)); await Promise.race([send('Browser.close').catch(() => {}), wait(2000)]); await Promise.race([over, wait(4000)]); proc.kill('SIGKILL'); await rm(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }
  return { page, close };
}
