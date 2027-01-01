// Opens the site the way a phone does on its first visit, touches nothing, and adds up what it and its workers download. Fails over the limits:
// one for what the visitor waits for, the page with its photos, and one for everything, with the 3D that is prepared quietly after that.
//
//   node scripts/check_weight.mjs https://dev.nathanjonesphoto.co 3 7      (address, the two limits in MB; default 3 and 7)
//
// The deploy workflow runs it on each stage after a release. Needs Chrome (CHROME=/path/to/chrome) and no packages.
import { chrome, wait } from '../site/shared/scene/dev/tools.mjs';

const [address, limit = '3', limitAll = '7'] = process.argv.slice(2);
if (!address || !(+limit > 0) || !(+limitAll > 0)) { console.error('Usage: node scripts/check_weight.mjs <address> [MB] [MB with the 3D]'); process.exit(64); }
const QUIET = 4000, LONGEST = 60000; // done once nothing has been downloading for this long

const browser = await chrome();
let failed = false;
try {
  const page = await browser.page({ width: 390, height: 844, scale: 3, phone: true });
  const files = new Map(); let last = Date.now(), first = 0;
  await page.network((event, p, id) => {
    if (event === 'requestWillBeSent' && /^https?:/.test(p.request.url)) { first ||= p.timestamp; files.set(id, { url: p.request.url, bytes: 0, open: true }); last = Date.now(); }
    const file = files.get(id); if (!file) return;
    if (event === 'responseReceived') { file.status = p.response.status; file.type = p.type; }
    if (event === 'dataReceived') { file.bytes += p.encodedDataLength; last = Date.now(); }
    if (event === 'loadingFinished') { file.bytes = p.encodedDataLength; file.open = false; file.after = p.timestamp - first; last = Date.now(); }
    if (event === 'loadingFailed') { file.open = false; last = Date.now(); }
  });
  // ?force: a server has no graphics card, and the page would then leave out the 3D and pass without being tried
  const url = new URL(address); url.searchParams.set('force', ''); await page.open(url.href);
  for (const from = Date.now(); Date.now() - from < LONGEST && (Date.now() - last < QUIET || [...files.values()].some((f) => f.open)); ) await wait(200);

  const all = [...files.values()].sort((a, b) => b.bytes - a.bytes), size = (list) => list.reduce((sum, f) => sum + f.bytes, 0) / 1e6, quiet = (f) => /\/w\/(?!photos)[^/]+\/[^/]+\/|\/atlas(-[^/]*)?\/(wide|east|near)|\/tex(-[^/]*)?\//.test(new URL(f.url).pathname), total = size(all), mb = size(all.filter((f) => !quiet(f)));
  for (const f of all.slice(0, 15)) console.log(`${String(Math.round(f.bytes / 1000)).padStart(6)} KB  ${f.after?.toFixed(1) ?? '   '} s  ${f.url.replace(url.origin, '').slice(0, 110)}`);
  const photos = all.filter((f) => f.type === 'Image' && f.status === 200),
    // not the Cinematics switch: a server draws the 3D with its processor, and the page may have turned it off as too slow by now
    place = all.some((f) => f.status === 200 && /\/w\/(?!photos)[^/]+\/[^/]+\/place\.bin$/.test(new URL(f.url).pathname));
  console.log(`${all.length} files before scrolling, ${mb.toFixed(2)} MB for the page (limit ${limit} MB), ${total.toFixed(2)} MB with the 3D (limit ${limitAll} MB)`);
  const wrong = [
    mb > +limit && `a first visit on a phone downloads ${mb.toFixed(2)} MB before scrolling, over the ${limit} MB limit`,
    total > +limitAll && `a first visit on a phone downloads ${total.toFixed(2)} MB with the 3D, over the ${limitAll} MB limit`,
    !photos.length && 'the page showed no photo, so its size says nothing',
    !place && 'the 3D was not downloaded, so its size says nothing',
    ...all.filter((f) => f.status >= 400).map((f) => `${f.url} answered ${f.status}`),
  ].filter(Boolean);
  for (const text of wrong) console.log(`${process.env.GITHUB_ACTIONS ? '::error::' : 'FAIL '}${text}`);
  failed = wrong.length > 0;
} finally { await browser.close(); }
process.exit(failed ? 1 : 0);
