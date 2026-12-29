// Runs the jobs in prepare.js away from the page. See work.js for the other end.
import { jobs } from './prepare.js';
const running = new Map();
/** Everything in a result that can be handed over instead of copied. */
function handOver(x, found = new Set()) {
  if (ArrayBuffer.isView(x)) found.add(x.buffer); else if (x instanceof ImageBitmap) found.add(x); else if (x && typeof x === 'object') for (const v of Object.values(x)) handOver(v, found); return found;
}
onmessage = async ({ data: { id, job, args, stop } }) => {
  if (stop) return running.get(id)?.abort();
  const mine = new AbortController(); running.set(id, mine);
  try { const result = await jobs[job](args, mine.signal); postMessage({ id, result }, [...handOver(result)]); } catch (e) { postMessage({ id, error: String(e?.message ?? e) }); } finally { running.delete(id); }
};
postMessage({ ready: true });
