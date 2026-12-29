// Does every surface draw on Windows? There the browser turns the shaders into Direct3D ones, some of them only when they are first drawn,
// and one that Direct3D refuses takes the whole canvas down ("graphics context lost"). A Mac never shows this.
//   ANGLE=d3d11-warp CHROME="C:/Program Files/Google/Chrome/Application/chrome.exe" node direct3d.mjs [places, comma separated] [address of a page to try as well]
// d3d11-warp is Direct3D on the processor, so it runs on a Windows computer without a graphics card (.github/workflows/windows-3d.yml). Needs the made-up places: python3 fixtures.py
import { chrome, serve, wait } from './tools.mjs';
const [places = 'show-golden,show-night,show-wide,city-day,city-golden', page] = process.argv.slice(2), PLACES = places.split(',').filter(Boolean), site = await serve(), browser = await chrome(); let bad = 0;
const say = (name, wrong) => { console.log(wrong.length ? 'FAIL' : 'ok  ', name); for (const w of wrong) console.log('    ', w.slice(0, 1500)); bad += wrong.length ? 1 : 0; };
try {
  for (const id of PLACES) {
    const p = await browser.page({ width: 480, height: 300 }), quiet = () => p.errors.filter(e => !/GPU stall due to ReadPixels|Context has been lost/.test(e));
    try {
      await p.open(`${site.url}/shared/scene/dev/index.html?place=${id}&force&patient&bar=0`); await p.until('window.ready || window.stills', 240000);
      if (id === PLACES[0]) console.log(await p.run(`(() => { const gl = document.createElement('canvas').getContext('webgl2'), d = gl.getExtension('WEBGL_debug_renderer_info'); return gl.getParameter(d.UNMASKED_RENDERER_WEBGL); })()`));
      for (const y of [.2, .5, .62, .9]) { await p.run(`scrollTo(0, flight.box ? flight.box.fly + flight.box.flyLen * ${y} : 0)`); await wait(1500); }
      const stills = await p.run('JSON.stringify(window.stills ?? [])'); say(id, [...(stills === '[]' ? [] : ['no 3D: ' + stills]), ...quiet()]);
    } catch (e) { say(id, [e.message, ...quiet()]); }
    await p.close();
  }
  if (page) { // a real page: too slow is to be expected without a graphics card, a lost context is not
    const p = await browser.page({ width: 480, height: 300 }); await p.open(page); await wait(5000); await p.cmd('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 200, y: 150, deltaX: 0, deltaY: 60 }); await wait(60000);
    console.log(p.errors.join('\n').slice(0, 4000)); say(page, p.errors.filter(e => /context|D3D|compil/i.test(e))); await p.close();
  }
} finally { await browser.close(); site.close(); }
process.exit(bad ? 1 : 0); // Chrome's debugging socket can keep Node waiting
