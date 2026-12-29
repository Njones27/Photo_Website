// The lights on the home page's map, straight from the pins in content/locations.json. The build runs this, so a new pin shows up by itself.
//
//   node scripts/map_lights.mjs [locations.json]     writes site/loc/atlas/lights.json, for looking at the site without a build
//
// One light for each place, in the middle of its pins, or at the place's own center until it has one. Places in the same town (within 20 km) share a light.
// Positions are rounded to about a kilometre. An animal's home or any other place marked area_only never uses a pin, and one whose area
// is only a guess gets no position at all: its photos are listed under the nearest light.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), TOWN = 20;
const km = (a, b) => { const r = Math.PI / 180, h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lng - a.lng) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };
const middle = pins => ({ lat: pins.reduce((n, p) => n + p.lat, 0) / pins.length, lng: pins.reduce((n, p) => n + p.lng, 0) / pins.length });

export function lightsFrom({ places }) {
  const out = [], loose = [];
  for (const [id, p] of Object.entries(places)) {
    const albums = Object.keys(p.albums), pins = p.area_only ? [] : p.spots.filter(s => Number.isFinite(s.lat) && Number.isFinite(s.lng));
    if (p.area_only && p.center_from === 'guess') { loose.push({ ...p, albums }); continue; }
    if (!Number.isFinite(p.lat) || !Number.isFinite(p.lng)) throw new Error(`[lights] ${id} has no position`);
    const at = pins.length ? middle(pins) : p, near = out.find(o => km(o, at) < TOWN);
    if (near) { near.pins.push(...(pins.length ? pins : [p])); near.albums.push(...albums); Object.assign(near, middle(near.pins)); }
    else out.push({ id, lat: at.lat, lng: at.lng, albums, pins: pins.length ? pins : [p] });
  }
  for (const p of loose) out.reduce((a, b) => km(b, p) < km(a, p) ? b : a).albums.push(...p.albums);
  return out.map(({ id, lat, lng, albums }) => ({ id, lat: +lat.toFixed(2), lng: +lng.toFixed(2), albums }));
}
export const readLights = (file = join(ROOT, 'content/locations.json')) => lightsFrom(JSON.parse(readFileSync(file, 'utf8')));

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const lights = readLights(process.argv[2]);
  writeFileSync(join(ROOT, 'site/loc/atlas/lights.json'), `${JSON.stringify(lights)}\n`);
  for (const l of lights) console.log(l.id.padEnd(14), l.lat, l.lng, l.albums.join(' '));
}
