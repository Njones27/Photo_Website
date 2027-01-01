// Copies the files the live site needs from site/ into dist/, which the Web stack uploads to the site bucket.
// Only files in git are copied: the generated photos (site/p, site/k, site/t) go to the media bucket instead, through
// infra/script/publish_photos.sh, and site/ on Nathan's Mac also holds design experiments that are not the site.
// The heavy files of the 3D places and the phone sized photos (site/w, from `node scripts/places.mjs fetch`) go into dist-w/, which the Web stack uploads
// to the media bucket. Without them dist-w/ is left out: the site still builds, but the 3D places have no files to load.
//
//   npm run build            (APP_VERSION=<sha> stamps the build, as CI does)
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkLights } from './map_lights.mjs';
import { checkedList, comparedPlaces, placesInGit } from './places.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SITE = join(ROOT, 'site');
const DIST = join(ROOT, 'dist');
const DIST_HEAVY = join(ROOT, 'dist-w');

// Beta only: places that can be switched between their new look and the present one
const compared = /app-config-beta\.json$/.test(process.env.APP_CONFIG ?? '') ? comparedPlaces() : [];

/** Everything the page loads from the site bucket. Keep in step with the <script>/<link> tags in gallery.html. */
const FILES = [
  'gallery.html',
  'portfolio.js',
  'shared/core.css',
  'shared/core.js',
  'favicon.ico',
  'favicon-32x32.png',
  'apple-touch-icon.png',
  'est/headshots.jpg',
  'est/portraits.jpg',
  'est/senior.jpg',
  'est/engagement.jpg',
  'est/events.jpg',
  // the 3D places behind some stories
  ...placesInGit().flatMap((id) => ['place.json', 'poster.webp', 'poster-tall.webp'].map((name) => `loc/${id}/${name}`)),
  ...compared.map((id) => `loc/${id}/present/place.json`),
];

/** Files under a folder of site/ whose names match. dev/ folders are left out. */
function listFiles(folder, wanted) {
  return readdirSync(join(SITE, folder), { withFileTypes: true }).flatMap((entry) => {
    const path = `${folder}/${entry.name}`;
    if (entry.isDirectory()) return entry.name === 'dev' ? [] : listFiles(path, wanted);
    return wanted.test(entry.name) ? [path] : [];
  });
}

/** Copies a folder of site/ to dist/f/<name>-<hash of its content>/, and returns that path. The Web stack lets browsers keep everything in
 * f/ for a year without asking again, so a returning visitor downloads only what changed. `edit` changes a file on its way. */
function permanent(name, folder, wanted, edit = (_, data) => data) {
  const files = listFiles(folder, wanted).sort().map((path) => [path.slice(folder.length + 1), edit(path, readFileSync(join(SITE, path)))]);
  const hash = createHash('sha256');
  for (const [path, data] of files) hash.update(`${path}\0${data.length}\0`).update(data);
  const to = `f/${name}-${hash.digest('hex').slice(0, 10)}`;
  for (const [path, data] of files) {
    mkdirSync(dirname(join(DIST, to, path)), { recursive: true });
    writeFileSync(join(DIST, to, path), data);
  }
  return to;
}
/** `text` with every `from` replaced, which must be there. */
function swap(text, from, to) {
  if (!text.includes(from)) throw new Error(`[build] nothing to replace: ${from}`);
  return text.replaceAll(from, to);
}

rmSync(DIST, { recursive: true, force: true });
for (const file of FILES) {
  const from = join(SITE, file);
  if (!existsSync(from)) throw new Error(`[build] site/${file} is missing`);
  mkdirSync(dirname(join(DIST, file)), { recursive: true });
  cpSync(from, join(DIST, file));
}

// gallery.html is written as a fragment for the artifact host, which adds the document skeleton. On S3 nothing does,
// so add it here: without the charset the browser may decode the page as Latin-1 (and the CSP script hash no longer
// matches), and without the viewport phones render it at desktop width.
const page = join(DIST, 'gallery.html');
const source = readFileSync(page, 'utf8');
if (!/^\s*<!doctype/i.test(source)) {
  const head = [
    '<!doctype html>',
    '<html lang="en">',
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
    '<meta name="description" content="Nathan Jones Photography: aviation, landscapes, portraits, cities and events from Kentucky and beyond.">',
  ].join('\n');
  writeFileSync(page, `${head}\n${source.replace(/^\s*<meta name="claude:[^>]*>\n?/m, '')}`);
}

// Tell the page which albums have a 3D place: every folder in site/loc/ with a place.json, so that a new bake needs no edit there.
// The value is the town or area to show for a place that may only be seen from high above, and empty for the others. It comes from the
// lights on the map (scripts/map_lights.mjs), which name the same albums. A place that shows more or less than that stops the build.
const lights = JSON.parse(readFileSync(join(SITE, 'loc/atlas/lights.json'), 'utf8'));
checkLights(lights, placesInGit());
const areas = Object.assign({}, ...lights.map((light) => light.near));
const { photos } = JSON.parse(readFileSync(join(SITE, 'portfolio.js'), 'utf8').replace(/^[^{]*/, '').replace(/[^}]*$/, ''));
const places = {}, elsewhere = [];
for (const file of FILES.filter((path) => /^loc\/[^/]+\/place\.json$/.test(path))) {
  const id = file.split('/')[1];
  const { wide, spots } = JSON.parse(readFileSync(join(SITE, file), 'utf8'));
  for (const poster of ['poster.webp', 'poster-tall.webp']) {
    if (!FILES.includes(`loc/${id}/${poster}`)) throw new Error(`[build] site/loc/${id}/${poster} is missing: make it with site/shared/scene/dev/poster.mjs`);
  }
  if (Boolean(wide) !== id in areas) throw new Error(`[build] site/loc/${id}/ is ${wide ? 'a wide place, but no area for it is' : 'not a wide place, but only an area for it is'} in site/loc/atlas/lights.json`);
  if (wide && spots.some((spot) => spot.arrive !== 'over')) throw new Error(`[build] site/loc/${id}/ may only be seen from high above, but has a spot at street level`);
  places[id] = areas[id] ?? '';
  if (wide) elsewhere.push(...photos.filter((photo) => photo.album === id && !spots.some((spot) => spot.photos.includes(photo.id))).map((photo) => photo.id));
}
let filled = readFileSync(page, 'utf8');
for (const [empty, full] of [['const PLACES = {};', `const PLACES = ${JSON.stringify(places)};`], ['const ELSEWHERE = [];', `const ELSEWHERE = ${JSON.stringify(elsewhere)};`], ['const COMPARED = [];', `const COMPARED = ${JSON.stringify(compared)};`]]) {
  if (!filled.includes(empty)) throw new Error(`[build] gallery.html has no "${empty}" to fill in`);
  filled = filled.replace(empty, () => full);
}
// The 3D code, its pictures and the map get permanent addresses. The pictures have their own, so a change to the code keeps them.
const tex = permanent('tex', 'shared/scene/tex', /\.(webp|bin)$/);
const TEX_URL = /new URL\('tex\/([^']*)'/g; // how the 3D code asks for them, with the name of the file or the name added later
let asked = 0;
const code = permanent('scene', 'shared/scene', /\.js$/, (path, data) => String(data).replace(TEX_URL, (_, name) => {
  if (name && !existsSync(join(DIST, tex, name))) throw new Error(`[build] ${path} loads tex/${name}, which is not in ${tex}`);
  asked += 1;
  return `new URL('../${tex.slice(2)}/${name}'`;
}));
if (!asked) throw new Error('[build] the 3D code asks for nothing in tex/');
const atlas = permanent('atlas', 'loc/atlas', /(?<!-height|-lines)\.(json|bin|webp|png)$/); // not what only the clip is drawn from
filled = swap(swap(filled, './shared/scene/', `./${code}/`), 'loc/atlas/', `${atlas}/`);
writeFileSync(page, filled);

// The Cave Run 3D pilot goes to beta only, at /3d-pilot/index.html, so it can be tried on real devices before any of it
// joins the site. Its photos are not in git; they are the same files the site already serves from the media bucket.
if (/app-config-beta\.json$/.test(process.env.APP_CONFIG ?? '')) {
  const PILOT_PHOTOS = {
    cover: 'cr24-dji-fly-20241026-180700-0090-1729996156127-photo-enhanced-nr-2.jpg',
    shore: 'caverun-shore.jpg',
    bluff: 'cr24-dji-fly-20241026-181432-0103-1729996089145-photo.jpg',
    dam: 'cr24-dji-fly-20241026-181536-0105-1729996080266-photo.jpg',
  };
  const from = join(SITE, '3d-pilot');
  const to = join(DIST, '3d-pilot');
  cpSync(from, to, { recursive: true, filter: (path) => path !== join(from, 'photos') && !path.endsWith('.DS_Store') });
  const pilot = readFileSync(join(from, 'index.html'), 'utf8')
    .replace(/^<meta name="claude:[^>]*>\n/m, '')
    .replace(/ srcset="photos\/[^"]*" sizes="[^"]*"/g, '') // the smaller copies exist only on Nathan's Mac
    .replace(/photos\/(\w+)\.jpg/g, (_, name) => `/p/${PILOT_PHOTOS[name]}`);
  if (/photos\/|undefined/.test(pilot)) throw new Error('[build] 3d-pilot/index.html uses a photo that PILOT_PHOTOS does not list');
  writeFileSync(join(to, 'index.html'), pilot);
}

const version = process.env.APP_VERSION ?? 'local';
writeFileSync(join(DIST, 'version.json'), `${JSON.stringify({ version, built: new Date().toISOString() })}\n`);

const html = readFileSync(join(DIST, 'gallery.html'), 'utf8');
for (const [, ref] of html.matchAll(/<(?:script[^>]*\bsrc|link[^>]*\bhref)="(?!https?:)([^"?$]+)"/g)) {
  if (!existsSync(join(DIST, ref))) throw new Error(`[build] gallery.html loads ${ref}, which is not in FILES`);
}
// CloudFront does not compress application/octet-stream, so the .bin files go up compressed.
const folders = Object.keys(checkedList());
const ready = folders.length > 0 && folders.every((folder) => existsSync(join(SITE, 'w', folder)));
rmSync(DIST_HEAVY, { recursive: true, force: true });
if (ready) {
  for (const folder of folders) {
    mkdirSync(join(DIST_HEAVY, folder), { recursive: true });
    for (const name of readdirSync(join(SITE, 'w', folder)).filter((n) => /\.(bin|webp|png)$/.test(n))) {
      const data = readFileSync(join(SITE, 'w', folder, name));
      writeFileSync(join(DIST_HEAVY, folder, name), name.endsWith('.bin') ? gzipSync(data, { level: 9 }) : data);
    }
  }
}
console.log(ready ? `Built dist-w/ (${folders.length} folders of 3D places and photos)` : 'Left out dist-w/: site/w has no 3D files. Run: node scripts/places.mjs fetch');
console.log(`Built dist/ (${FILES.length} files, version ${version})`);
