// Checks a story that shares its page with others: node rest.mjs
// It sleeps out of view, wakes on the way back, lifts out from the last photo shown, and tells the page when it goes still.
import { chrome, serve } from './tools.mjs';
const site = await serve(), browser = await chrome(); let bad = 0;
const check = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) bad++; };
const open = async q => { const page = await browser.page(); await page.open(`${site.url}/shared/scene/dev/index.html?force&patient&bar=0&${q}`); await page.until('window.ready'); return page; };
const wait = ms => `new Promise(r => setTimeout(r, ${ms}))`;
try {
  let page = await open('place=city-day&around=4&stops=1');
  // page frames asked for and scene pictures drawn while the page sits at y
  await page.run(`window.asked = 0; { const raf = requestAnimationFrame; window.requestAnimationFrame = f => { asked++; return raf(f); }; } window.rest = async (y, settle = 1500) => { scrollTo(0, y); await ${wait('settle')}; const a = asked, d = flight.stage.renderer.info.render.frame; await ${wait(600)}; return [asked - a, flight.stage.renderer.info.render.frame - d]; }`);
  const at = async y => page.run(`(async () => { const b = flight.box; return rest(${y}); })()`), none = r => r[0] === 0 && r[1] === 0;
  let r = await at('0'); check(none(r), `asleep above the story (${r})`);
  r = await at('b.fly'); check(r[0] > 2 && r[1] > 2, `the overview turns when in view (${r})`);
  r = await at('b.fly - b.vh * 1.5'); check(none(r) && await page.run('!flight.stage.rough'), `one screen before it a picture is ready, and nothing turns yet (${r})`);
  await at('b.fly'); await page.run(wait(21000)); r = await page.run('rest(scrollY)'); check(none(r), `the overview comes to rest when nobody scrolls (${r})`);
  await at('b.fly + b.flyLen * .3'); await at('b.fly'); r = await page.run('rest(scrollY)'); check(r[1] > 2, `and turns again after a scroll (${r})`);
  r = await at('b.lift + b.liftLen + b.vh * 1.2'); check(none(r), `asleep below the story (${r})`);
  await page.run(`dispatchEvent(new Event('resize')); ${wait(500)}`); r = await at('scrollY'); check(none(r), `asleep again after a resize (${r})`);
  await page.run(`(async () => { const d = flight.stage.renderer.info.render.frame; for (let i = 0; i < 20; i++) { scrollBy(0, 10); await ${wait(30)}; } window.moved = flight.stage.renderer.info.render.frame - d; })()`); check(await page.run('moved') === 0, 'scrolling past other stories draws nothing');
  r = await at('b.lift + b.liftLen'); check(r[1] > 2, `awake again on the way back (${r})`);
  await page.run(`scrollTo(0, 0); ${wait(1500)}`); await page.run(`go('city-night').then(() => 1)`); check(await page.run(`flight.stage.place.meta.story`) === 'city-night', 'changing place while asleep still works');
  await page.run(`go('not-there').then(() => 1)`); check(await page.run(`stills.length === 1 && stills[0][0] === 'not-there' && !!stills[0][1]`), `a place that will not load tells the page once (${await page.run('JSON.stringify(stills)')})`);
  await page.run(`go('city-day').then(() => 1)`); await page.run(`flight.stage.renderer.getContext().getExtension('WEBGL_lose_context').loseContext(); ${wait(300)}`); check(await page.run(`stills.length === 2 && stills[1][0] === 'city-day'`), `so does losing the graphics card (${await page.run('JSON.stringify(stills)')})`);
  check((await (await open('place=city-day&still')).run('JSON.stringify(stills)')).includes('city-day'), 'so does a device that cannot run it');

  // the camera just before and just after the lift starts
  for (const stops of ['1', '', '2,1', '1,1,2']) {
    page = await open(`place=city-day&stops=${stops}`);
    const jump = await page.run(`(async () => { const { box, stage, stateAt } = flight, { path } = stage.place, y = box.lift - box.vh * .15, pose = s => { const p = path.at(s, 0, box); return [p.pos.x, p.pos.y, p.pos.z, p.k * 100]; }; const a = pose(stateAt(y - 1)), b = pose({ ...stateAt(y + 1), lift: 1e-6 }); return Math.max(...a.map((v, i) => Math.abs(v - b[i]))); })()`);
    check(jump < .01, `no jump at the lift with stops [${stops}] (${jump.toExponential(1)})`);
  }
} finally { await browser.close(); site.close(); }
process.exitCode = bad ? 1 : 0;
