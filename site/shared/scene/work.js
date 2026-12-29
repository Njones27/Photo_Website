// Hands jobs to the worker, and paces what is left for the page itself.
let worker, id = 0; const waiting = new Map(); // worker: undefined not started, null this browser has none
function start() {
  let up = false; const fail = () => { if (up) return; worker?.terminate(); worker = null; for (const w of waiting.values()) w.here(); waiting.clear(); }; // no module workers: do it on the page
  try { worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }); } catch { worker = null; return; }
  worker.onerror = fail; worker.onmessage = ({ data: m }) => { if (m.ready) return void (up = true); const w = waiting.get(m.id); waiting.delete(m.id); if ('error' in m) w?.no(new Error(m.error)); else if (w) w.ok(m.result); };
}
export function work(job, args, signal = new AbortController().signal) {
  if (worker === undefined) start();
  const here = () => import('./prepare.js').then(m => m.jobs[job](args, signal)); if (!worker) return here();
  return new Promise((ok, no) => {
    const mine = ++id; signal.throwIfAborted(); waiting.set(mine, { ok, no, here: () => here().then(ok, no) });
    signal.addEventListener('abort', () => { if (waiting.has(mine)) worker?.postMessage({ id: mine, stop: true }); no(signal.reason); }, { once: true }); // the result, if any, is still received and dropped
    worker.postMessage({ id: mine, job, args });
  });
}
/** Wait until the page has drawn its next frame, then carry on in the time left before the one after. */
export const nextFrame = () => new Promise(r => { if (document.hidden) return setTimeout(r, 16); let done = false; const go = () => { if (!done) { done = true; setTimeout(r); } }; requestAnimationFrame(go); setTimeout(go, 250); }); // 250: the page may be hidden meanwhile
