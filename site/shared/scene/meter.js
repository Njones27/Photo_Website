// A small readout over the home page's opening, for finding out what a real phone does: open the page with ?meter at the end of its address, scroll, and read it. Nobody else downloads it.
const sorted = a => [...a].sort((x, y) => x - y), at = (a, q) => a.length ? sorted(a)[Math.min(a.length - 1, Math.floor(a.length * q))].toFixed(1) : '?';

export function meter(film) {
  document.querySelector('#meter')?.remove(); const el = document.createElement('pre'); el.id = 'meter';
  el.style.cssText = 'position:fixed;z-index:99;left:8px;top:calc(env(safe-area-inset-top, 0px) + 84px);margin:0;padding:8px 10px;font:600 12px/1.45 ui-monospace,Menlo,monospace;color:#d8ffd0;background:rgba(0,0,0,.72);border-radius:6px;pointer-events:none;white-space:pre'; document.body.append(el);
  const gaps = [], holds = []; let last = 0, y = scrollY, moved = 0, held = 0, written = 0, drawn = 0;
  const tick = t => {
    if (!film.canvas.isConnected) return el.remove(); const gap = t - last, c = film.player?.cost, now = c?.drawn ?? 0; last = t;
    if (scrollY !== y) moved = t; y = scrollY;
    if (t - moved < 150 && gap < 1000) { gaps.push(gap); if (now === drawn) held += gap; else { holds.push(held); held = 0; } } else held = 0; drawn = now; // held: the page moves and its picture does not
    if (t - written > 400) { written = t; const d = c ?? { decode: [], draw: [], missed: 0, drawn: 0 };
      el.textContent = `frame   ${at(gaps, .5)} ms, 95% ${at(gaps, .95)}, worst ${at(gaps, 1)}\nslow    ${gaps.filter(g => g > 25).length} of ${gaps.length} frames over 25 ms\nheld    worst ${at(holds, 1)} ms\nsoft    ${d.missed} of ${d.drawn} pictures\ndecode  ${at(d.decode, .5)} ms, worst ${at(d.decode, 1)}\ndraw    ${at(d.draw, .5)} ms, 95% ${at(d.draw, .95)}, worst ${at(d.draw, 1)}\ncanvas  ${film.canvas.width} x ${film.canvas.height}, screen ${innerWidth} x ${innerHeight} x ${devicePixelRatio}${film.failed ? '\nfailed  ' + film.failed : ''}`; }
    requestAnimationFrame(tick);
  }; requestAnimationFrame(tick);
}
