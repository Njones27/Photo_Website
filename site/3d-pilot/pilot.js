// Cave Run 3D pilot: turns the page's scroll position into a camera path. The photos are ordinary images over the canvas.
const root = document.documentElement, $ = s => document.querySelector(s);
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const q = new URLSearchParams(location.search); // ?still forces the fallback, ?force skips the weak-device check (for testing)

/** Reduced motion, data saver, little memory, or no real WebGL2: keep the poster and the plain gallery. */
function canRun() {
  if (q.has('still') || matchMedia('(prefers-reduced-motion: reduce)').matches) return false;
  if (navigator.connection?.saveData) return false;
  const gl = document.createElement('canvas').getContext('webgl2', q.has('force') ? {} : { failIfMajorPerformanceCaveat: true });
  if (!gl) return false;
  const ok = q.has('force') || !((navigator.deviceMemory ?? 8) <= 2 || (navigator.hardwareConcurrency ?? 8) <= 2);
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return ok;
}

const fly = $('#fly'), cover = $('#cover'), label = $('#opening .label'), intro = $('#intro'), outro = $('#outro'), lift = $('#lift');
const hangs = [...document.querySelectorAll('.hang')];

function goStill() {
  root.classList.remove('live', 'has-scene', 'holding'); root.classList.add('still');
  for (const el of [cover, label, intro, outro]) el.removeAttribute('style');
}

if (!canRun()) goStill();
else start().catch(err => { console.warn('3D scene off:', err); goStill(); });

async function start() {
  root.classList.add('live');
  let box = {}, scene = null, ys = scrollY, last = 0, raf = 0, slow = 0, turn = 0;

  /** Layout in page pixels, measured once per resize so scrolling never forces a reflow. */
  function measure() {
    const vh = $('.pin').offsetHeight, c = $('#backdrop'), top = el => el.getBoundingClientRect().top + scrollY;
    const cr = cover.getBoundingClientRect(), pr = cover.closest('.pin').getBoundingClientRect();
    box = {
      vw: root.clientWidth, vh, ch: c.offsetHeight, fly: top(fly), flyLen: fly.offsetHeight - vh, lift: top(lift), liftLen: lift.offsetHeight - vh,
      photo: { x: cr.left + cr.width / 2, y: cr.top - pr.top + cr.height / 2, w: cr.width, h: cr.height },
      hangs: hangs.map(h => { const s = h.querySelector('.shot'); return { top: top(s), h: s.offsetHeight }; }),
    };
    scene?.resize(box);
  }

  /** Where in the story a scroll position falls. Everything on screen follows from this. */
  function stateAt(y) {
    const p = clamp((y - box.fly) / box.flyLen), { vh, hangs: H } = box;
    const s = { dive: clamp((p - .05) / .57), open: clamp((p - .64) / .17), leg: 0, lift: clamp((y - box.lift + vh * .15) / (box.liftLen * .82)), hold: 0 };
    // a photo "holds" the scene while any real part of it is on screen: dim, soft and still
    let hold = smooth(.1, .8, s.open) * (1 - smooth(.55, .95, (y - box.fly - box.flyLen) / vh));
    let from = box.fly + box.flyLen + vh * .62; // the cover has mostly left the screen
    H.forEach((h, i) => {
      const enter = h.top - vh * .94;                       // the next photo is about to appear
      s.leg += smooth(0, 1, (y - from) / (enter - from));   // glide in the gap only
      const seen = (y + vh - h.top) / h.h, left = (h.top + h.h - y) / h.h;
      hold = Math.max(hold, smooth(.0, .5, seen) * smooth(.05, .5, left));
      from = h.top + h.h - vh * .3;
    });
    s.hold = hold; s.p = p;
    return s;
  }

  function paintPage(s) {
    // the photo opens as a growing window. It is already lined up with the terrain behind it, so the real view replaces the model in place
    const o = s.open, e = 1 - (1 - o) ** 3, inX = (1 - e) * 42, inY = (1 - e) * 40;
    cover.style.visibility = o > 0 ? 'visible' : 'hidden';
    cover.style.opacity = smooth(0, .22, o);
    cover.style.clipPath = o < 1 ? `inset(${inY}% ${inX}% round ${(1 - e) * 14}px)` : 'none';
    label.style.opacity = smooth(.8, 1, o); root.classList.toggle('holding', s.hold > .3);
    intro.style.opacity = 1 - smooth(.02, .16, s.dive); intro.style.visibility = s.dive > .17 ? 'hidden' : 'visible';
    outro.style.opacity = smooth(.72, .95, s.lift); outro.style.visibility = s.lift < .7 ? 'hidden' : 'visible';
  }

  /** One loop, awake only while something moves. The overview turns slowly by itself; everywhere else a still page draws nothing. */
  function frame(now) {
    raf = 0;
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now;
    const target = scrollY, gap = target - ys;
    ys = Math.abs(gap) < .4 ? target : Math.abs(gap) > box.vh * 5 ? target : ys + gap * (1 - Math.exp(-dt * 8));
    const s = stateAt(ys); paintPage(s);
    const idle = s.dive === 0 || s.lift > .97;
    if (idle) turn += dt;
    if (scene) {
      const settling = scene.draw(s, turn, dt);
      // sustained slow frames (30 a second is fine, phones saving power run at that): lower the resolution, and give up on 3D if that is not enough
      slow = dt > .042 ? slow + 1 : Math.max(0, slow - .5);
      if (slow > 45) { slow = 0; if (!scene.lighten()) { cancelAnimationFrame(raf); scene.dispose(); scene = null; return goStillKeepPlace(); } }
      if (settling || idle || ys !== target) wake();
    } else if (ys !== target) wake();
  }
  function goStillKeepPlace() { removeEventListener('scroll', wake); goStill(); }
  const wake = () => { if (raf || document.hidden || !root.classList.contains('live')) return; if (performance.now() - last > 200) last = performance.now() - 16; raf = requestAnimationFrame(frame); };

  measure(); paintPage(stateAt(ys));
  addEventListener('scroll', wake, { passive: true });
  document.addEventListener('visibilitychange', wake);
  let rt; new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(() => { measure(); wake(); }, 60); }).observe(document.body);
  addEventListener('resize', () => { measure(); wake(); });

  // the cover and the poster come first; the 3D code and its data only after both are on screen or ready
  await Promise.allSettled([$('#poster').decode(), cover.querySelector('img').decode()]);
  const { createScene } = await import('./scene.js');
  const made = await createScene($('#scene'), box);
  if (!root.classList.contains('live')) return made.dispose();
  scene = made; scene.resize(box);
  $('#scene').addEventListener('webglcontextlost', () => { scene = null; goStillKeepPlace(); });
  scene.draw(stateAt(ys), turn, .016); root.classList.add('has-scene'); last = performance.now(); wake();
  if (q.has('debug')) window.pilot = { get box() { return box; }, stateAt, scene };
}
