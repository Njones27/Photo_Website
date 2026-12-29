// The lights on the home page's map, made from the pins in locations.json. Run it after adding a pin, and commit the list it writes.
//
//   node scripts/map_lights.mjs <locations.json>     writes site/loc/atlas/lights.json
//
// The full locations file stays on Nathan's Mac: this repository is public, and the file names private places. Only the list goes in git.
//
// One light for each place, in the middle of its pins, or at the place's own center until it has one. Places within 40 km share a light, because
// two lights closer than that could not be tapped apart on a phone. Positions are rounded to about a kilometre.
// A place marked area_only (an animal's home, a private shoot, a school) never moves a light that has pins. Only its label is ever written down,
// never its name. When the label is just a state, its light goes in the middle of that state, because its real center would give it away.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), TOWN = 40, STATES = { Indiana: { lat: 39.9, lng: -86.28 }, Kentucky: { lat: 37.53, lng: -85.3 } };
const km = (a, b) => { const r = Math.PI / 180, h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lng - a.lng) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };
const middle = pins => ({ lat: pins.reduce((n, p) => n + p.lat, 0) / pins.length, lng: pins.reduce((n, p) => n + p.lng, 0) / pins.length });

export function lightsFrom({ places }) {
  const out = [], all = Object.entries(places).map(([id, p]) => {
    if (!Number.isFinite(p.lat) || !Number.isFinite(p.lng)) throw new Error(`[lights] ${id} has no position`);
    if (p.area_only && !(p.label?.includes(',') || STATES[p.label])) throw new Error(`[lights] ${id} needs a label: a town and state, or one of ${Object.keys(STATES)}`);
    const pins = p.area_only ? [] : p.spots.filter(s => Number.isFinite(s.lat) && Number.isFinite(s.lng));
    const state = p.area_only && STATES[p.label]; // then the id is the state too, because the place's own id says where it is
    return { id: state ? p.label.toLowerCase() : id, albums: Object.keys(p.albums), wide: p.area_only, label: p.label, pins: pins.length ? pins : [state || p] };
  }).sort((a, b) => a.wide - b.wide); // wide areas last, so that they join the exact places
  for (const p of all) {
    const at = middle(p.pins), near = out.filter(o => km(o, at) < TOWN).sort((a, b) => km(a, at) - km(b, at))[0], light = near ?? { id: p.id, ...at, wide: p.wide, pins: [], albums: [], near: {} };
    if (!near) out.push(light);
    light.albums.push(...p.albums); if (p.wide) for (const k of p.albums) light.near[k] = p.label;
    if (p.wide === light.wide) { light.pins.push(...p.pins); Object.assign(light, middle(light.pins)); }
  }
  return out.map(({ id, lat, lng, albums, near }) => ({ id, lat: +lat.toFixed(2), lng: +lng.toFixed(2), albums, ...(Object.keys(near).length && { near }) }));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (!process.argv[2]) throw new Error('Say which locations file to read: the full one, not the older copy in content/.');
  const lights = lightsFrom(JSON.parse(readFileSync(process.argv[2], 'utf8')));
  writeFileSync(join(ROOT, 'site/loc/atlas/lights.json'), `${JSON.stringify(lights)}\n`);
  for (const l of lights) console.log(l.id.padEnd(14), l.lat, l.lng, l.albums.join(' '));
}
