// The heavy files of the 3D places and the phone sized photos (site/w) are not in git. They are kept in a GitHub release of this repo, one .tar per
// folder, and content/places.json lists each .tar with its SHA-256. The deploy workflow downloads and checks them.
//
//   node scripts/places.mjs pack      on Nathan's Mac: release what the place.json files and portfolio.js need and list it
//   node scripts/places.mjs fetch     anywhere: download what site/w lacks, checked against the list
//                                     (fetch dc: only what that place shows now)
//   node scripts/places.mjs check     every folder they need is on the list (needs no download)
//
// `pack` needs `gh` signed in. A folder is named after its content, so a released file never changes and is never replaced.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const HEAVY = join(ROOT, 'site', 'w');
const LIST = join(ROOT, 'content', 'places.json');
const REPO = 'Njones27/Photo_Website';
const RELEASE = 'places';

const sha256 = (data) => createHash('sha256').update(data).digest('hex');
const readList = () => (existsSync(LIST) ? JSON.parse(readFileSync(LIST, 'utf8')) : {});

/** Only places that are in git: a place that must stay on Nathan's Mac is baked there too, and must never be released or built. */
export function placesInGit() {
  return execFileSync('git', ['ls-files', 'site/loc'], { cwd: ROOT, encoding: 'utf8' }).split('\n').map((f) => f.match(/^site\/loc\/([^/]+)\/place\.json$/)?.[1]).filter(Boolean).sort();
}

/** Places that also keep the look they had before, in present/, so that both can be compared on beta. */
export function comparedPlaces() {
  return placesInGit().filter((id) => existsSync(join(ROOT, 'site', 'loc', id, 'present', 'place.json')));
}

/** The phone sized copies portfolio.js names (made by scripts/small_photos.py), by folder. */
function photoFolders() {
  const { photos, small = {} } = JSON.parse(readFileSync(join(ROOT, 'site', 'portfolio.js'), 'utf8').replace(/^[^{]*/, '').replace(/[^}]*$/, ''));
  const folders = {};
  for (const { id, album, sm, md } of photos) {
    if (!sm) continue;
    const [, folder] = small[album]?.match(/^w\/(photos-[\w-]+\/[0-9a-f]+)\/$/) ?? [];
    if (!folder) throw new Error(`[places] portfolio.js has no folder for the small photos of ${album}`);
    (folders[folder] ??= []).push(`${id}.webp`, ...(md ? [`${id}-cover.webp`] : []));
  }
  return folders;
}

/** The files under site/w that the place.json files and portfolio.js name, by folder: `{ 'f22/1a2b3c4d': ['place.bin'] }`. `only`: one place, without photos. */
export function neededFolders(only) {
  const folders = only ? {} : photoFolders();
  for (const id of only ? [only] : [...placesInGit(), ...comparedPlaces().map((id) => `${id}/present`)]) {
    const place = JSON.parse(readFileSync(join(ROOT, 'site', 'loc', id, 'place.json'), 'utf8'));
    for (const path of [...(place.files ? [`${place.files}place.bin`] : []), ...(place.models ?? []).flatMap((m) => [m.file, ...(m.lite ? [m.lite] : [])])]) {
      const [, folder, name] = path.match(/^\/w\/([\w-]+\/[0-9a-f]+)\/([\w.-]+)$/) ?? [];
      if (!folder) throw new Error(`[places] ${id}/place.json has an odd path: ${path}`);
      (folders[folder] ??= []).push(name);
    }
  }
  return folders;
}

/** The list, once every folder a place needs is on it. */
export function checkedList() {
  const list = readList();
  const missing = Object.keys(neededFolders()).filter((folder) => !list[folder]);
  if (missing.length) throw new Error(`[places] not released yet: ${missing.join(', ')}. Run: node scripts/places.mjs pack`);
  return list;
}

function pack() {
  const list = {};
  const old = readList();
  const temp = mkdtempSync(join(tmpdir(), 'places-'));
  try {
    const fresh = [];
    for (const [folder, names] of Object.entries(neededFolders())) {
      if (old[folder]) { list[folder] = old[folder]; continue; }
      for (const name of names) if (!existsSync(join(HEAVY, folder, name))) throw new Error(`[places] site/w/${folder}/${name} is missing: bake that place again, or for photos run scripts/small_photos.py`);
      const file = `${folder.replace('/', '-')}.tar`;
      const flags = process.platform === 'darwin' ? ['--no-mac-metadata', '--no-xattrs'] : [];
      execFileSync('tar', [...flags, '--exclude', '.DS_Store', '-cf', join(temp, file), folder], { cwd: HEAVY });
      const data = readFileSync(join(temp, file));
      list[folder] = { file, bytes: data.length, sha256: sha256(data) };
      fresh.push(join(temp, file));
    }
    if (fresh.length) {
      const gh = (...args) => execFileSync('gh', [...args, '-R', REPO], { stdio: ['ignore', 'inherit', 'inherit'] });
      try { execFileSync('gh', ['release', 'view', RELEASE, '-R', REPO], { stdio: 'ignore' }); } catch {
        gh('release', 'create', RELEASE, '--target', 'main', '--prerelease', '--title', 'Files of the 3D places', '--notes', 'Ground pictures, buildings and trees of the 3D places on the site. The deploy workflow downloads them and checks them against content/places.json. Not a version of the site.');
      }
      for (const file of fresh) gh('release', 'upload', RELEASE, file);      // no --clobber: a released file never changes
    }
    writeFileSync(LIST, `${JSON.stringify(Object.fromEntries(Object.entries(list).sort()), null, 1)}\n`);
    console.log(`Released ${fresh.length} new folders, ${Object.keys(list).length} on the list`);
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
}

async function download(url) {
  for (let turn = 1; ; turn++) {
    try {
      const answer = await fetch(url);
      if (!answer.ok) throw new Error(`${answer.status} for ${url}`);
      return Buffer.from(await answer.arrayBuffer());
    } catch (error) {
      if (turn === 4) throw error;
      await new Promise((done) => setTimeout(done, 2000 * turn));
    }
  }
}

async function fetchAll(only) {
  mkdirSync(HEAVY, { recursive: true });
  let count = 0;
  const list = checkedList(), needed = neededFolders(only);
  for (const [folder, { file, bytes, sha256: want }] of Object.entries(list)) {
    if ((only && !needed[folder]) || existsSync(join(HEAVY, folder))) continue;
    const waiting = join(ROOT, 'content', 'unreleased', file); // baked away from Nathan's Mac and not in the release yet
    const data = existsSync(waiting) ? readFileSync(waiting) : await download(`https://github.com/${REPO}/releases/download/${RELEASE}/${file}`);
    if (data.length !== bytes || sha256(data) !== want) throw new Error(`[places] ${file} is not the file content/places.json lists`);
    // Unpacked next door and moved into place, so a run that stops half-way never leaves half a folder.
    const temp = mkdtempSync(join(HEAVY, '.fetch-'));
    try {
      writeFileSync(join(temp, 'folder.tar'), data);
      execFileSync('tar', ['-xf', 'folder.tar', folder], { cwd: temp });
      mkdirSync(dirname(join(HEAVY, folder)), { recursive: true });
      renameSync(join(temp, folder), join(HEAVY, folder));
    } finally {
      rmSync(temp, { recursive: true, force: true });
    }
    count += 1;
  }
  for (const [folder, names] of Object.entries(needed)) {
    for (const name of names) if (!statSync(join(HEAVY, folder, name)).size) throw new Error(`[places] site/w/${folder}/${name} is empty`);
  }
  console.log(`Downloaded ${count} folders, ${Object.keys(list).length} on the list`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const run = { pack, fetch: fetchAll, check: checkedList }[process.argv[2]];
  if (!run) { console.error('Usage: node scripts/places.mjs pack|fetch|check'); process.exit(64); }
  await run(process.argv[3]);
}
