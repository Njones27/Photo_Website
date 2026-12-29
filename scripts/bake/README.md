# Bake a place

Turns one story into the 3D place around its photos, in `site/loc/<album id>/`.

```
python3 -m venv ~/.venvs/bake && ~/.venvs/bake/bin/pip install numpy scipy pillow shapely rasterio duckdb
~/.venvs/bake/bin/python scripts/bake/bake.py <album id>          # one to five minutes, and 150 to 300 MB of downloads, deleted at the end
~/.venvs/bake/bin/python scripts/bake/check.py <album id> --out /tmp/check --views overview,0,1    # pictures of the result, needs Google Chrome
```

`--keep` leaves the downloads in `scripts/bake/cache/` for the next try. Stories in the same city with the same center share them.
`check.py --posters` also writes stand-in posters. A bake never replaces posters that are already there, and stops if a place is over 3 MB compressed.

## Adding a story

1. Put its spots in `content/locations.json`.
2. Bake it. The block is the place's center and radius from `locations.json`, the light follows the sun at the cover photo, and the season follows its date.
3. Only if needed, add the story to `stories.json`:
   - `center`, `size_m`: another block than the one in `locations.json`.
   - `spots.<id>.ties`: `[u, v, landmark]`, where a landmark's top sits in the lead photo, from its top-left corner (0 to 1). This fits heading and pitch. `lead` picks another photo.
   - `landmarks.<name>`: its place and the height of its top. `plain`: a monument, drawn without windows.
   - `spots.<id>.pitch`, `hfov`, `lat`, `lng`: set by hand. `sky`: photos of the sky only, so the view looks up.
   - `spots.<id>.clear`: trees higher in the picture than this far below its middle (part of its height) are left out in front of the camera.

A pin on top of a building is moved out in the direction the camera faced, at least `spots.<id>.step_m` metres when that is set. Everything not measured is listed in the spot's `estimated`.

## The map on the home page

`atlas.py` makes `site/loc/atlas/`: the relief map of the US in three sharpnesses and its heights. `atlas.py near` or another layer name bakes only that picture. After a bake, run `node site/shared/scene/dev/home.mjs still` for the version without 3D.

The lights need no bake. After adding a pin, run `node scripts/map_lights.mjs <locations.json>` with the full locations file, which stays on Nathan's Mac because this repository is public, and commit `site/loc/atlas/lights.json`. Places within 40 km share a light, and for a place marked `area_only` only its `label` is written down.

Checked against the 2023 Census Bureau state boundaries: half of the state lines are within 0.4 km and 90% within 1.3 km. A pixel of the map is 2.5 km wide.

## Format, version 1

Positions are metres east (`x`) and north (`y`) of the block's center, and heights are metres above sea level. Numbers are little endian. `place.json` describes the rest:

| File | What |
|---|---|
| `ground.webp` | The block from above, light and season painted in |
| `near.webp`, `far.webp` | The same, sharper around the spots (`near.x`, `near.y` is its north-west corner) and coarser out to 30 km |
| `water.png` | Metres inside the water's edge: `(v - 128) / 2.2`. Only when `water` is true, at height `base_m` |
| `place.bin` | Heights of the block, heights of the far land, then trees |
| `buildings.bin` | Buildings, when `buildings` is there |

- Heights are `v / 8 + 100`. Each row holds the difference from the point before, as int16: all low bytes, then all high bytes. Rows run north to south and span the full block.
- A tree is 8 bytes: int16 `x * 8`, int16 `y * 8` (from `trees`' origin), uint16 height of the ground `(z - trees.z0) * 32`, uint8 size `* 16`, uint8 color in the top 3 bits and light in the low 5.
- A building block is uint8 corner count, uint8 color, uint8 taper (255 straight walls, 0 a point), uint8 flags (bit 0: no windows, for monuments, domes, spires, columns and walls), int16 bottom and uint16 height in decimetres (bottom counts from `base_m`), then int16 `x * 4`, `y * 4` for each corner, counterclockwise.
- `light` is the baked sun: direction to it, its color, the sky's color. `season`, `sky` and `spots` are what they say. No capture times are written.

## Credits

`place.json` carries `credit`, a list the page must show on screen or one tap away:

- USGS elevation and imagery: public domain, credit asked for.
- Meta and World Resources Institute tree heights: CC BY 4.0, credit required.
- OpenStreetMap through Overture Maps: ODbL, credit with a link to openstreetmap.org/copyright required. `buildings.bin` and `water.png` are derived from it, so those files are offered under the ODbL too.
