// A small read-out for testing on real devices, loaded only when the address has ?stats. One screenshot of it says how the scene runs there.
let shownBox = null;
function box(about) {
  shownBox?.remove(); const el = document.createElement('pre');
  el.style.cssText = 'position:fixed;z-index:99;left:max(8px,env(safe-area-inset-left));top:max(8px,env(safe-area-inset-top));margin:0;padding:8px 10px;font:12px/1.45 ui-monospace,monospace;color:#fff;background:rgba(0,0,0,.72);border-radius:6px;pointer-events:none;white-space:pre-wrap;max-width:min(92vw,420px)';
  el.dataset.about = about; document.body.append(el); return shownBox = el;
}
/** The same box for a page without 3D: why it is off, and what the device says about itself. '' takes it away, once the 3D is on. */
export function showWhy(why) {
  if (!why) { if (shownBox?.dataset.about === 'why') shownBox.remove(); return; }
  const gl = document.createElement('canvas').getContext('webgl2'), dbg = gl?.getExtension('WEBGL_debug_renderer_info'), yes = v => v ? 'yes' : 'no';
  box('why').textContent = `3D is off: ${why}\nasks for less motion: ${yes(matchMedia('(prefers-reduced-motion: reduce)').matches)}\ndata saver: ${yes(navigator.connection?.saveData)}\nmemory ${navigator.deviceMemory ?? '?'} GB, ${navigator.hardwareConcurrency ?? '?'} processor threads\n${gl ? gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER) : 'no WebGL2'}\n${navigator.userAgent}`;
  gl?.getExtension('WEBGL_lose_context')?.loseContext();
}
export function createStats() {
  const el = box('speed'), frames = []; let longest = 0, over = 0, all = 0, shown = 0;
  /** After each frame drawn. dt: seconds since the one before; ms: how long the page itself worked on it. first: the scene was asleep before, so dt says nothing. */
  return (stage, dt, ms, first) => {
    if (!first) { frames.push([dt * 1000, ms]); if (frames.length > 120) frames.shift(); all++; longest = Math.max(longest, dt * 1000); if (dt > .0335) over++; }
    const now = performance.now(); if (now - shown < 250 || !frames.length) return; shown = now;
    const mean = k => frames.reduce((a, f) => a + f[k], 0) / frames.length, { renderer: r, can, bright, phone } = stage, { render } = r.info, gl = r.getContext(), dbg = gl.getExtension('WEBGL_debug_renderer_info'), given = Object.keys(can).filter(k => !can[k]);
    el.textContent = `frame ${mean(0).toFixed(1)} ms, worst ${Math.max(...frames.map(f => f[0])).toFixed(0)} (ever ${longest.toFixed(0)}), ${over} of ${all} over 33 ms\npage work ${mean(1).toFixed(1)} ms\ndrawn ${r.domElement.width} x ${r.domElement.height} on ${innerWidth} x ${innerHeight} at ${devicePixelRatio}\n${render.calls} draw calls, ${render.triangles.toLocaleString('en-US')} triangles\n${phone ? 'phone' : 'computer'} settings${bright ? ', bright light on' : ', no bright light'}${given.length ? ', gave up: ' + given.join(', ') : ''}\n${gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER)}\n${navigator.userAgent}`;
  };
}
