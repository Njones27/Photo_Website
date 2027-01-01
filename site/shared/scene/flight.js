// Ties a story page to the 3D scene: scrolling moves the camera, photos open over it, and one story hands over to the next.
// The photos are ordinary images above the canvas; this file only moves and clips them.
//
//   const flight = createFlight({ canvas, backdrop });
//   await flight.to(story);           // again with another story to change places
//
// story: {
//   place: '/loc/cr24/',              // folder of the place files; leave out for a story without 3D
//   poster,                           // <img> behind the canvas showing that place's opening view (optional)
//   fly, lift,                        // the tall sections for the way in and the way out, each holding a sticky .pin
//   cover, label, intro, outro,       // the cover photo's box, its label, and the opening and closing words
//   stops: [{ el, spot }],            // the later photos in order, with the number of the spot each was taken from (0 is the cover's)
//                                     // leave out lift, cover, label and outro for a place shown without a photo: scrolling ends on the view from its first spot
//   enter(),                          // optional: called once the last story is out of sight, to put this one's markup in
//   still(why),                       // optional: called when this story ends up without 3D, after the classes and inline styles are cleared
// }
// <html> gets these classes for the page's own styles: live (3D is on), has-scene (the canvas has a picture), holding (a photo is up), still (no 3D).
import { PACE, SLOW } from './settings.js';
const root = document.documentElement;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const LEAVE = .35; // seconds to fade out of a place

/** What the visitor chose with the page's own switch: 'on', 'off', or null for whatever suits the device. */
export const CHOICE = 'nj-3d', choice = () => { try { return localStorage.getItem(CHOICE); } catch { return null; } };
/** Why a page should keep the poster and the plain gallery, or '' when the 3D can run. A visitor who turned the 3D on goes before 'motion', 'data' and 'weak'; nothing helps against 'graphics'. */
export function whyStill({ force = false, chosen = choice() } = {}) {
  if (chosen === 'off') return 'off';
  if (chosen !== 'on') { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return 'motion'; if (navigator.connection?.saveData) return 'data'; }
  const gl = document.createElement('canvas').getContext('webgl2', force ? {} : { failIfMajorPerformanceCaveat: true });
  if (!gl) return 'graphics'; // no WebGL2, or only a processor pretending to be a graphics card: mostly a browser with graphics acceleration turned off
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return !force && chosen !== 'on' && ((navigator.deviceMemory ?? 8) <= 2 || (navigator.hardwareConcurrency ?? 8) <= 2) ? 'weak' : '';
}
export const canRun = o => !whyStill(o);

export function createFlight({ canvas, backdrop, still = false, force = false }) {
  let able = !still && canRun({ force }), stage = null, story = null, box = null, job = null, shown = false;
  let ys = scrollY, last = 0, raf = 0, turn = 0, fade = 1, fadeTo = 1, onDark = null, rested = false, told = null, early = null, calm = false, stood = 0; // calm: only the overview turns; stood: seconds since the last scroll

  /** Layout in page pixels, measured once per resize so scrolling never forces a reflow. */
  function measure() {
    if (!story || !root.classList.contains('live')) return;
    const { fly, lift, cover } = story, pin = fly.querySelector('.pin'), vh = pin.offsetHeight, top = el => el.getBoundingClientRect().top + scrollY;
    const cr = (cover ?? pin).getBoundingClientRect(), pr = pin.getBoundingClientRect();
    box = {
      vw: root.clientWidth, vh, ch: backdrop.offsetHeight, fly: top(fly), flyLen: fly.offsetHeight - vh, lift: lift && top(lift), liftLen: lift && lift.offsetHeight - vh, end: lift ? top(lift) + lift.offsetHeight - vh : top(fly) + fly.offsetHeight - vh,
      photo: { x: cr.left + cr.width / 2, y: cr.top - pr.top + cr.height / 2, w: cover ? cr.width : Math.max(cr.width, vh * .9), h: cr.height },
      stops: story.stops.map(({ el, spot }) => ({ top: top(el), h: el.offsetHeight, spot })),
    };
    stage?.resize(box);
  }

  /** Where in the story a scroll position falls. Everything on screen follows from this. */
  function stateAt(y) {
    const p = clamp((y - box.fly) / box.flyLen), { vh, stops } = box;
    const s = { dive: clamp((p - .05) / (story.cover ? .57 : .85)), open: story.cover ? clamp((p - .64) / .17) : 0, leg: 0, lift: box.liftLen ? clamp((y - box.lift + vh * .15) / (box.liftLen * .82)) : 0, end: stops.at(-1)?.spot ?? 0, hold: 0, fade };
    // a photo "holds" the scene while any real part of it is on screen: dim, soft and still
    let hold = smooth(.1, .8, s.open) * (1 - smooth(.55, .95, (y - box.fly - box.flyLen) / vh));
    let from = box.fly + box.flyLen + vh * .62, spot = 0; // the cover has mostly left the screen
    for (const h of stops) {
      const enter = h.top - vh * .94;                                         // the next photo is about to appear
      const t = smooth(0, 1, (y - from) / (enter - from)); s.leg += (h.spot - spot) * t; if (t > 0 && h.spot !== spot) s.hop = [spot, h.spot, t];   // travel in the gap only, straight to the next spot
      const seen = (y + vh - h.top) / h.h, left = (h.top + h.h - y) / h.h;
      hold = Math.max(hold, smooth(.0, .5, seen) * smooth(.05, .5, left));
      from = h.top + h.h - vh * .3; spot = h.spot;
    }
    s.hold = hold; return s;
  }

  /** The whole story is off screen: nothing from one screen before the way in to the end of the way out is in view. */
  const away = y => y + box.vh < box.fly - box.vh || y > box.end + box.vh;

  function paintPage(s) {
    // the photo opens as a growing window. It is already lined up with the terrain behind it, so the real view replaces the model in place
    const { cover, label, intro, outro } = story, o = s.open, e = 1 - (1 - o) ** 3, inX = (1 - e) * 42, inY = (1 - e) * 40;
    if (cover) {
      cover.style.visibility = o > 0 ? 'visible' : 'hidden';
      cover.style.opacity = smooth(0, .22, o);
      cover.style.clipPath = o < 1 ? `inset(${inY}% ${inX}% round ${(1 - e) * 14}px)` : 'none';
      label.style.opacity = smooth(.8, 1, o);
    }
    root.classList.toggle('holding', s.hold > .3);
    intro.style.opacity = 1 - smooth(.02, .16, s.dive); intro.style.visibility = s.dive > .17 ? 'hidden' : 'visible';
    if (outro) outro.style.opacity = smooth(.72, .95, s.lift), outro.style.visibility = s.lift < .7 ? 'hidden' : 'visible';
  }

  /** One loop, awake only while something moves, and no faster than PACE allows. The overview turns slowly by itself for a while after the last scroll; everywhere else a still page draws nothing, and out of view it sleeps on its last picture. */
  function frame(now) {
    raf = 0; if (!story || !box || !root.classList.contains('live')) return onDark?.();
    if (now - last < (calm && scrollY === ys ? PACE.idle : PACE.moving)) return wake();
    const gapT = (now - last) / 1000, dt = Math.min(.05, gapT || .016); last = now;
    const target = scrollY, gap = target - ys, out = away(target); if (!out) rested = false; else if (rested && fade === fadeTo && !onDark) { ys = target; return; }
    stood = gap || fade !== fadeTo ? 0 : stood + Math.min(gapT, 1);
    ys = out || Math.abs(gap) < .4 ? target : Math.abs(gap) > box.vh * 5 ? target : ys + gap * (1 - Math.exp(-dt * 8));
    fade = fadeTo > fade ? Math.min(fadeTo, fade + dt / LEAVE) : Math.max(fadeTo, fade - dt / LEAVE);
    const s = stateAt(ys); paintPage(s);
    const idle = shown && !out && ys > box.fly - box.vh && stood < PACE.spin && (s.dive === 0 || s.lift > .97); if (idle) turn += dt * (1 - smooth(PACE.spin - 4, PACE.spin, stood));
    let settling = false;
    if (stage && shown) {
      const began = performance.now(); settling = stage.draw(s, turn, dt); stats?.(stage, gapT, performance.now() - began, woke); woke = false;
      const ok = stage.keepUp(calm ? dt - 1 / 60 : dt); if (!ok) return giveUp('too slow'); if (ok === 'lighter') settling = true; // lightening clears the canvas, so draw once more
      rested = out && !settling;
    }
    if (fade === 0 && onDark) onDark();
    calm = idle && !settling && ys === target && fade === fadeTo;
    if (settling || idle || ys !== target || fade !== fadeTo) wake();
  }
  let woke = true, stats = null; if (new URLSearchParams(location.search).has('stats')) import('./stats.js').then(m => { stats = m.createStats(); });
  const wake = () => { if (raf || document.hidden || !root.classList.contains('live')) return; if (performance.now() - last > 200) woke = true, last = performance.now() - 16; raf = requestAnimationFrame(frame); };
  const remeasure = () => { measure(); rested = false; wake(); };

  function goStill(why) {
    shown = false; root.classList.remove('live', 'has-scene', 'holding'); root.classList.add('still');
    if (story) for (const el of [story.cover, story.label, story.intro, story.outro]) el?.removeAttribute('style');
    if (story && told !== story) { told = story; story.still?.(String(why?.message ?? why)); } // once per visit
  }
  /** This device can't do it: free everything and stay with the still version from here on. */
  function giveUp(why) { console.warn('3D scene off:', why); able = false; job?.abort(); early?.stop.abort(); cancelAnimationFrame(raf); raf = 0; stage?.dispose(); stage = null; goStill(why); onDark?.(); }

  /** Fetch the files of the place likely to come next, once the one on screen is up. */
  function ahead(place) {
    if (!shown || early?.place === place) return;
    early?.stop.abort(); const mine = early = { place, stop: new AbortController() };
    stage.ahead(place, mine.stop.signal).catch(e => { if (!mine.stop.signal.aborted) console.warn('could not fetch ahead:', e); });
  }

  /** Go to a story. A newer call replaces one still loading. */
  async function to(next) {
    if (early?.place !== next.place) { early?.stop.abort(); early = null; }
    job?.abort(); const mine = job = new AbortController(), stale = () => mine.signal.aborted;
    if (shown && stage) { // leave the last place first
      await new Promise(done => { onDark = done; fadeTo = 0; mine.signal.addEventListener('abort', done); wake(); if (document.hidden) done(); });
      if (stale()) return; onDark = null; // a newer call may already be waiting here
    }
    shown = false; root.classList.remove('has-scene', 'holding');
    story = null; next.enter?.(); story = next; ys = scrollY; turn = stood = 0; rested = false; told = null;
    if (!able || !next.place) return goStill(able ? 'no place' : 'not on this device');
    root.classList.remove('still'); root.classList.add('live'); measure(); paintPage(stateAt(ys));
    try {
      // the poster comes first, then the 3D code and its data. The cover is on its way by now, and is not seen before the camera is down
      next.cover?.querySelector('img')?.decode().catch(() => {}); await next.poster?.decode().catch(() => {}); if (stale()) return;
      const { createStage } = await import('./scene.js'); if (stale()) return;
      if (!stage) { stage = createStage(canvas, box); canvas.addEventListener('webglcontextlost', () => stage && giveUp('graphics context lost'), { once: true }); }
      const place = await stage.load(next.place, mine.signal); if (stale() || !stage) return place.free();
      measure(); await stage.show(place, mine.signal); if (stale() || !stage) return; measure(); fade = fadeTo = 1; ys = scrollY; stood = 0;
      stage.draw(stateAt(ys), turn, .016); shown = true; root.classList.add('has-scene'); last = performance.now(); wake();
      stage.finish(mine.signal).then(wake, e => stale() || !stage || console.warn('3D scene left unfinished:', e));
    } catch (e) {
      if (stale()) return;
      if (!stage || /too slow/.test(e.message)) return giveUp(e.message); // no graphics to speak of
      console.warn('no 3D for this story:', e); goStill(e);
    }
  }

  addEventListener('scroll', wake, { passive: true }); document.addEventListener('visibilitychange', wake); addEventListener('resize', remeasure);
  let rt; const seen = new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(remeasure, 60); }); seen.observe(document.body);
  function dispose() {
    job?.abort(); early?.stop.abort(); cancelAnimationFrame(raf); clearTimeout(rt); seen.disconnect();
    removeEventListener('scroll', wake); document.removeEventListener('visibilitychange', wake); removeEventListener('resize', remeasure);
    const s = stage; stage = null; s?.dispose(); story = null; root.classList.remove('live', 'has-scene', 'holding', 'still');
  }
  return { to, ahead, dispose, stateAt, get box() { return box; }, get stage() { return stage; } };
}
