# Bake a place

Turns one story into the 3D place around its photos: `site/loc/<album id>/` in git, and the heavy files in `site/w/<album id>/`, which are not in git. After a bake, `node scripts/places.mjs pack` puts them in this repo's `places` release and lists them in `content/places.json`; the deploy workflow downloads them, checks them and uploads them to the media bucket.

```
python3 -m venv ~/.venvs/bake && ~/.venvs/bake/bin/pip install numpy scipy pillow shapely rasterio duckdb
~/.venvs/bake/bin/python scripts/bake/bake.py <album id>          # two to five minutes, and 200 to 400 MB of downloads, deleted at the end
~/.venvs/bake/bin/python scripts/bake/check.py <album id> --out /tmp/check --views overview,0,1    # pictures of the result, needs Google Chrome
```

`--keep` leaves the downloads in `scripts/bake/cache/` for the next try. Stories in the same city with the same center share them.
`check.py --posters` also writes stand-in posters. A bake never replaces posters that are already there, and keeps the last good place if the new one is over the limits below.

## Adding a story

1. Put its spots in `content/locations.json`.
2. Bake it. The block is the place's center and radius from `locations.json`, the light follows the sun at the cover photo, and the season follows its date.
3. Only if needed, add the story to `stories.json`:
   - `center`, `size_m`: another block than the one in `locations.json`.
   - `spots.<id>.ties`: `[u, v, landmark]`, where a landmark's top sits in the lead photo, from its top-left corner (0 to 1). This fits heading and pitch. `lead` picks another photo.
   - `city`: false for open country, where forests close over the land and dark green counts as trees. `season`, `conifer` (tree form for the dark ones) and `forms` (`{form: share}`) change the trees.
   - `spots.<id>.pitch`, `hfov`, `lat`, `lng`: set by hand. `sky`: photos of the sky only, so the view looks up.
   - `spots.<id>.clear`: trees higher in the picture than this far below its middle (part of its height) are left out in front of the camera.

A pin on top of a building is moved out in the direction the camera faced, at least `spots.<id>.step_m` metres when that is set. Everything not measured is listed in the spot's `estimated`.

## Landmarks

`landmarks.json` holds where each landmark stands, the height of its top (used by `ties`), the way its front faces, and `clear_m`, how far around it plain blocks are left out. `erase` lists outlines, in metres from it, of its lean and shadow in the aerial photo. `landmarks.py` builds the ones that have a function there, from public dimensions; run it alone to write just those files.

## The map on the home page

`atlas.py` makes `site/loc/atlas/`: the relief map of the US in three sharpnesses and its heights. `atlas.py near` or another layer name bakes only that picture. After a bake, run `node site/shared/scene/dev/home.mjs still` for the version without 3D.

The lights need no bake. After adding a pin, run `node scripts/map_lights.mjs <locations.json>` with the full locations file, which stays on Nathan's Mac because this repository is public, and commit `site/loc/atlas/lights.json`. It stops if a light is more than 1 km from its pins on this map, and the same command with `--check` tests the committed list. The build stops if an album with a 3D place has no light. Places within 40 km share a light, and for a place marked `area_only` only its `label` is written down.

Checked against the 2023 Census Bureau state boundaries: half of the state lines are within 0.4 km and 90% within 1.3 km. A pixel of the map is 2.5 km wide.

## Format 2

A place is one album. Positions are metres east (`x`) and north (`y`) of the block's center. Heights (`z`) are metres above sea level. Angles are degrees; `yaw` is clockwise from north. Numbers in `.bin` files are little endian. Pictures have north at the top.

In git, `site/loc/<album>/`: `place.json`, `poster.webp`, `poster-tall.webp`.
In the media bucket, `site/w/<album>/<hash>/`: everything else. `<hash>` is the first 8 hex digits of the SHA-256 of those files joined in name order, so a changed place gets a new address.
Landmarks shared by places: `site/w/landmarks/<hash>/<id>.bin`, with the hash of that one file.

| File | Read by | What it is |
|---|---|---|
| `ground.webp` | phone | the block, 2048 px, light baked in |
| `ground-hd.webp` | computer, instead | the same, 4096 px |
| `near.webp` | phone | the `near` square, 2048 px, light baked in |
| `near-hd.webp` | computer, instead | the same, 4096 px |
| `kind.png` | both | ground material over the `near` square, 1024 px, 8-bit gray |
| `far.webp` | both | the land around the block, 1024 px |
| `water.png` | both, only if `water` | metres inside the water's edge = `(v - 128) / 2.2`, 1024 px, surface at `base_m` |
| `place.bin` | both | block heights, far heights, trees |
| `buildings.bin` | both, only if `buildings` | building blocks |

`kind.png` values: 0 unknown, 1 grass, 2 forest floor, 3 sand, 4 bare soil, 5 rock, 6 pavement, 7 wet shore. Any other value counts as 0.

`place.bin`, in order:
1. grid x lines, then grid y lines (float32), an odd number of each
2. block heights, `grid[0] * grid[1]` values, packed
3. far lines (float32), then far heights, `far.n * far.n` values, packed (left out when `far` is null)
4. trees, `trees.count` records of 10 bytes, most important first, so a phone can stop early

Packed heights are unchanged from format 1: steps of 0.125 m as `(z - 100) * 8`, rows south to north to match the grid y lines, each value stored as the difference from the one before it in the row, the first of each row as the difference from the first of the row before. Differences are zigzag coded to uint16; all low bytes come first, then all high bytes.

Tree, 10 bytes:
| Byte | Type | Value |
|---|---|---|
| 0 | int16 | `(x - trees.origin[0]) * 4` |
| 2 | int16 | `(y - trees.origin[1]) * 4` |
| 4 | uint16 | `(z - trees.z0) * 32`, z is the ground at the trunk, in every kind of place |
| 6 | uint8 | height in metres `* 4` |
| 7 | uint8 | crown width in metres `* 8` |
| 8 | uint8 | form in the top 3 bits, variation 0 to 31 in the low 5 |
| 9 | uint8 | palette color in the top 3 bits, baked sunlight 0 to 31 in the low 5 |

Tree forms: 0 round broadleaf, 1 tall broadleaf, 2 spruce or fir, 3 pine, 4 palm, 5 bare, 6 shrub. 7 is unused.

`buildings.bin`: `buildings.count` blocks, most visible first. Each is 16 bytes, then its corners:
| Byte | Type | Value |
|---|---|---|
| 0 | uint8 | number of corners, 3 to 255 |
| 1 | uint8 | wall color, index in `buildings.palette` |
| 2 | uint8 | roof color, index in `buildings.palette` |
| 3 | uint8 | wall kind: 0 plain, 1 brick, 2 stone, 3 concrete, 4 glass, 5 metal, 6 painted wood |
| 4 | uint8 | roof shape: 0 flat, 1 flat with a raised edge, 2 gabled, 3 hipped, 4 pyramid, 5 dome, 6 cone |
| 5 | uint8 | ridge direction: degrees from north `* 256 / 180`, used by gabled and hipped |
| 6 | uint8 | flags: bit 0 no windows, bit 1 floodlit after dark |
| 7 | uint8 | storey height in decimetres, 0 means 36 |
| 8 | int16 | bottom, decimetres from `base_m` |
| 10 | uint16 | full height with roof, decimetres |
| 12 | uint16 | height of the roof alone, decimetres, 0 for shape 0 |
| 14 | uint8 | size of the top outline: 255 straight walls, 0 a point. Below 255 only with roof shape 0 |
| 15 | uint8 | 0 |

Corners are int16 `x * 4`, int16 `y * 4`, counterclockwise seen from above, the first not repeated, no holes. A gabled or hipped roof needs exactly 4 corners; anything else is written as shape 1.

Landmark file `<id>.bin`:
1. uint32 vertex count, at most 65535; uint32 index count, a multiple of 3 and at most 36000; float32 `size` in metres
2. vertices, 10 bytes each: int16 x, y, z (`metres / size * 32767`, x east, y north, z up, from the center of its base, with its front facing north), int8 normal x, y, z (`* 127`), uint8 material
3. indices, uint16, counterclockwise from outside

The models of rich places are written smaller by `rich/squeeze.py`, which cuts their download to about a third. Bit 31 of the vertex count is set, the index count carries the bits of precision (bits 24 to 28) and whether baked light follows (bit 31), and every column holds steps from the value before, with low and high bytes apart. `readModel` in `site/shared/scene/place.js` reads both forms.

Landmark materials: 0 white marble, 1 light stone, 2 concrete, 3 glass, 4 bright metal, 5 dark metal, 6 white paint, 7 dark paint, 8 brick, 9 green copper, 10 lamp.

`place.json`:
| Key | Value |
|---|---|
| `version` | 2 |
| `story` | album id |
| `files` | folder of the files above, such as `/w/f22/1a2b3c4d/` |
| `size_m`, `base_m` | width of the block; height of the main water, or the lowest land when there is none |
| `grid` | `[x lines, y lines]` |
| `far` | `{n, size_m}` or null |
| `near` | `{x, y, size_m}`, x and y its north-west corner |
| `water` | true or false |
| `pools` | list of `{z, ring: [[x, y], ...]}`, smaller water at its own height, may be empty |
| `wide` | true when no exact spot may be shown: no markers and no trail between spots |
| `sun` | `[east, north, up]`, toward the sun, length 1 |
| `light` | `{dir, sun, sky}`, the light baked into the ground, colors linear |
| `sky` | `day`, `golden`, `dusk`, `night` or `overcast` |
| `season` | `spring`, `summer`, `fall` or `winter` |
| `trees` | `{count, origin: [x, y], z0, palette}` or null, palette up to 8 linear colors |
| `buildings` | `{count, bytes, palette}` or null, palette up to 255 linear colors. An optional `origin: [x, y]` in metres, default `[0, 0]`, is added to every corner, like `trees.origin`: corners reach 8.19 km from it |
| `models` | list of `{file, x, y, z, yaw}`, may be empty; blocks they replace are left out of `buildings.bin` |
| `trail` | `{kind: "smoke" or "exhaust", points: [[x, y, z], ...]}` or null |
| `spots` | list, the cover's spot first |
| `credit` | list of `{text, url, license}` |

Spot: `{id, photos, x, y, z, yaw, pitch, hfov}`, and when they apply:
- `arrive`: `"stand"` (default) or `"over"`. `"over"` is a view the bake picked at least 250 m above the ground. Every spot in a `wide` place is `"over"`, and its position says nothing about where the photo was taken.
- `mirror`: height of the water this view should mirror, when it is not `base_m`.
- `sky`: true for a photo of only sky.
- `estimated`: names of values that were guessed. Left out in a `wide` place.

Limits, compressed, without posters: 3.5 MB for the files a phone reads, 8 MB for the files a computer reads. The bake stops above either.

## Rich places

A place with a `rich` part in its `place.json` has clean streets and lawns, a light of its own and models made with Blender. Washington, D.C. (`dc`) is the first. The scripts start from the place as it was baked before, which is `scripts/bake/rich/base/dc.json`. Its files are `dc/98e9fd5d` and `landmarks/` in the `places` release.

While a new look is on trial, keep the old one as `site/loc/<album>/present/place.json`. On beta a switch on the story then goes between the two. To settle on the new look, move that file to `scripts/bake/rich/base/`, and make new posters.

```
pip install bpy numpy scipy pillow shapely rasterio pyarrow mapbox_earcut      # bpy is Blender 5.3 as a Python package
cd scripts/bake/rich && export RICH_WORK=/tmp/rich
python3 overture.py                    # map data, about 100 MB
python3 paths.py; python3 kind.py      # streets and paths; the kinds of ground
pip download anny --no-deps -d /tmp/anny; unzip -q /tmp/anny/anny-*.whl -d /tmp/anny/x; export HUMAN=/tmp/anny/x/anny/data/mpfb2      # MakeHuman's body shapes, for the statues
python3 washington.py                  # draws the models, bakes soft shadows into them and says where they stand
python3 pack.py                        # writes site/w/dc/<hash>/, site/w/dc-models/<hash>/ and place.json, and prints the download sizes
```

`washington.json` holds the light and how much a phone gets. Limits for one place are 3.5 MB on a phone and 8 MB on a computer.

A bake in the cloud cannot add files to the `places` release. Its two `.tar` files wait in `content/unreleased/`, where `places.mjs fetch` takes them from. Before the pull request is merged, run `gh release upload places content/unreleased/*.tar -R Njones27/Photo_Website` on Nathan's Mac and delete that folder in the branch, so that they stay out of the history of `main` (pull requests are squashed).

Heights come from `data.py`, whose `dem` follows the two triangles of a terrain cell exactly as the page draws them. It also raises the ground around the World War II Memorial, where the laser survey saw the bottom of a drained pool.

`figure.py` makes the people of the statues: a posed body, dressed by Blender's cloth simulation. The first run takes several minutes a figure and keeps the result in `RICH_WORK` as `patrol0.blend` and so on. Delete those files after a change to `figure.py`.

In a rich place `site/shared/scene/near.js` draws blades of grass and, on computers, whole trees around the photo spot the page is at. `mural.py` makes the etched crowd on the Korean War memorial wall from our own soldier models, never from real faces, and `site/shared/scene/dev/scans.py` packs it into `tex/scans.webp`. Walls and statues take their grain from `tex/scans.webp`, and trees are pictures of scanned trees, `tex/trees-real.webp` (made by `site/shared/scene/dev/scantrees.py`).

The sky is a photograph. `python3 site/shared/scene/dev/skies.py <a pure sky from polyhaven.com, .hdr, 4k> <heading of the sun> $RICH_WORK 1` writes `sky.webp` and `sky-hd.webp`, which `pack.py` puts with the place. Washington uses `kloppenheim_06_puresky` with the sun at 301.9 degrees. It prints the light of that sky, which is what `light.sky` in `washington.json` should come to. With a photographed sky the shaders work in light instead of display colors, and the last pass turns that into a picture with the curve of a camera.

What `rich` adds to format 2:

| | |
|---|---|
| `rich.sky` | values that replace those of the named sky in `skies.js` |
| `rich.lite` | how many trees and buildings are in `place-lite.bin` and `buildings-lite.bin`, which a phone loads instead |
| `paths.webp`, `paths-hd.webp` | over the `rich.ways` box: left half roads, right half walks and aprons, gray = 128 + 20 for every metre inside the edge |
| `rich.ways` | `[x, y, width, height]`, the box around its middle that those pictures cover; the `near` square when left out |
| `rich.sharp` | the places people walk past, drawn once more under those pictures and `zoom` times as large: `at` lists `[x, y, width, height]` of each on the map and the `[x, y]` where it lies in the picture, and `total` is the height of the whole sheet. Phones also draw every line of the terrain there |
| `rich.airfield` | `[x1, y1, x2, y2]`, where the ground between runways is mown grass |
| `rich.runways` | up to three, each `[x1, y1, x2, y2]` from one end to the other, which get their white markings and tire marks |
| `rich.dome` | true when the place has `sky.webp` and `sky-hd.webp` |
| `spots[].wall` | `[x1, y1, x2, y2]`, a polished upright wall by the spot that mirrors the scene, or a list of them. The nearest one is the mirror |
| `spots[].via` | places the camera passes on its way here from the spot before, each `[x, y, metres above the ground, heading, pitch, degrees across the lens]`. A smooth line runs through them |
| `spots[].early` | how much of the way to this spot is left when the camera arrives, 0 to 1, so that the page can show something pass by |
| `rich.flights` | aircraft that pass as the page scrolls: `file` and `lite` (models with the nose to the north), `skin` (a picture from `fighter.py`), `path`, `group` (one offset for each aircraft: right, ahead, up), `nose` (degrees it is raised), `lights` (each `[right, ahead, up, size, kind, strength]`, kinds in `plumes` of `shaders.js`) and `trails` (`tip` of the right wing, `engine`: where the fire comes out) |
| `rich.flights[].path` | points, each `[leg, ahead, right, up, bank]` in metres from where the camera is at that leg, or `[leg, x, y, height above sea level, bank, 1]` on the map. Leg 13.8 is most of the way from spot 13 to spot 14 |
| `rich.mural` | `[x, y, height of the top there, how much the top rises per metre east]`, the east end of the wall with etched faces |
| `rich.beds` | outlines of beds with low bushes, each a list of `[x, y]` |
| `light.sun`, `light.sky` | how strong the light of the sun and of the sky is, red, green and blue |
| `spots[].expose` | how much brighter the picture gets while the page stands at that spot, for places under trees |
| `models[].lite` | the file a phone loads instead of `file` |
| `models[].hd` | true: only on a computer |
| `models[].at` | many spots, each `[x, y, yaw, size, height above the ground]`; with `level` true the height is above sea level |
| after a model's triangles | optional, one byte a corner: how open it is to the sky, 255 fully |

Shapes come from public dimensions, the photos in the story and OpenStreetMap. Google Street View may be looked at, but never captured, traced or used for a model or a texture.

## Credits

`place.json` carries `credit`, a list the page must show on screen or one tap away:

- USGS elevation, and NAIP aerial photos: public domain, credit asked for. Where NAIP does not answer, the older USGS picture is used.
- Meta and World Resources Institute tree heights: CC BY 4.0, credit required.
- OpenStreetMap through Overture Maps: ODbL, credit with a link to openstreetmap.org/copyright required. `buildings.bin`, `water.png` and `kind.png` are derived from it, so those files are offered under the ODbL too.

The scanned stone, brick, concrete, metal and trees and the photographed sky (Poly Haven) and the body under the statues (MakeHuman) are CC0 and ask for no credit.
