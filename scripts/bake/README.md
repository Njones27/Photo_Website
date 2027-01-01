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

`atlas.py` makes `site/loc/atlas/`: what the topographic map of the US is drawn from, in three layers, each finer and smaller than the one before. They hold numbers, not a picture: heights, and how far every spot is from the nearest coast, border and river. The colors, the contour lines and how thick they are sit in `LOOK` and the shader in `site/shared/scene/atlas.js`, so a change of look needs no bake. `atlas.py near` or another layer name bakes only that layer. After a bake or a change of look, run `node site/shared/scene/dev/home.mjs still` for the version without 3D and `home.mjs film` for the clip of the opening. The layers are not part of the built site, which shows only those pictures.

The lights need no bake. After adding a pin, run `node scripts/map_lights.mjs <locations.json>` with the full locations file, which stays on Nathan's Mac because this repository is public, and commit `site/loc/atlas/lights.json`. It stops if a light is more than 1 km from its pins on this map, and the same command with `--check` tests the committed list. The build stops if an album with a 3D place has no light. Places within 40 km share a light, and for a place marked `area_only` only its `label` is written down.

Checked against the 2023 Census Bureau state boundaries: half of the state lines are within 0.4 km and 90% within 1.3 km. A pixel of the widest layer is 1.25 km wide.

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
| 6 | uint8 | flags: bit 0 no windows, bit 1 floodlit after dark, bit 2 a tower added by `gaps.py`, which picks its own facade so that the others keep theirs |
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

A place with a `rich` part in its `place.json` has clean streets and lawns, a photographed sky, and models made with Blender. Washington, D.C. (`dc`) is the first and the level every other place is measured against.

```
pip install bpy numpy scipy pillow shapely rasterio pyarrow mapbox_earcut scikit-image      # bpy is Blender 5.3 as a Python package
node scripts/places.mjs fetch <album id>                    # the format 2 place it starts from
cd scripts/bake/rich
PLACE=<album id> python3 where.py <lat> <lng>               # only when the middle of the place is not in stories.json: any point within 4 km of it
python3 make.py <album id>                                  # everything, one to four minutes. A second word starts later: paths, sky, models or pack
node look.mjs /tmp/look <album id> cover,low,spot1 1200 750 # what it looks like. For a phone: 390 844 phone
node posters.mjs <album id>                                 # new stand-in pictures. Again after every change to the look from above, because the page shows them until the 3D is there
python3 release.py <folder> <album id>                      # the .tar files, and their entries in content/places.json
```

Work files are in `$RICH_WORK/<album id>` (`/tmp/rich` when not set), map data in `$RICH_WORK/map`, shared by places with the same middle.

Each place has up to three files, and `make.py` works without them:

- `base/<id>.json`: the place as format 2 baked it. `data.py` copies it from `site/loc` the first time. Commit it.
- `places/<id>.json`: settings, all optional, listed below.
- `places/<id>.py`: draws models and says where they stand, as `places/dc.py` does. It starts with the same two lines as that one, uses `kit.py` and ends with `done(...)`. Without one, a place gets `street_life()`: lamps, benches and cars. What several places share can be a file beside them, such as `places/campus.py`, which they import with `from places.campus import *`.

| setting | |
|---|---|
| `center` | `[lat, lng]`. Never for a place marked `wide`, whose middle stays out of this public repository: `where.py` keeps it in the work folder |
| `ways` | `[x, y, width, height]` of the area with drawn streets, its north west corner first. The `near` square when left out |
| `sharp` | up to four `[x, y, width, height]`, where people walk past, drawn `zoom` times as sharp. A box around each spot when left out |
| `ground` | `[x0, y0, x1, y1, "at", "min" or "max", height]`, corrections where the survey is wrong |
| `walls` | `[x0, y0, x1, y1, kind]`, another kind of wall for the plain blocks there |
| `models` | a name for the folder of models. Places that use the same models give the same name and draw the same set, so that they are downloaded and kept once |
| `sky_from` | `[a pure sky on polyhaven.com, heading of the sun, how much evening color from 0 to 1, gain, vividness, degrees above the horizon where the source is clean, WebP quality]`, the last five optional. Dark skies need a quality of about 94, or squares show. When left out one that fits the hour. `false`: the drawn sky |
| `skies` | more photographed skies, for `spots[].mood` |
| `palette` | the seven colors of its trees, where the survey from the air saw winter or shade |
| `paths`, `paths_phone` | width of the picture of roads for a computer and a phone, 3072 and 1792 when left out |
| `laid` | boxes `[x1, y1, x2, y2]` whose roads and lots the place script lays as models, so that they stay whole on a phone |
| `own-ground-hd.webp`, `own-near-hd.webp` in the work folder | a place script may paint its own version of the aerial photo. `pack.py` takes it in place of the original, see `places/cape.py` |
| `sky_from` or `skies` from his own photos | `["places/<name>.json", heading of the sun, thin clouds 0 to 1, gain, vividness]` is a clear sky measured in the photos of a story (`clearsky.py`), and `["photo:<spot id>,<spot id>", 0, 0, gain, vividness]` is the sky of those photos themselves (`photosky.py`, with the photos in `$RICH_WORK/<album id>/photos`) |
| `sky`, `light` | values that replace those of the named sky, and the strength of `sun` and `sky` |
| `phone` | how many `trees` and `buildings` a phone gets |
| `grade` | `[how much of its color the picture from the air loses, red, green, blue]`, for places whose aerial photo was painted in another season |
| `forest` | the scanned forest of `woods.py`, see below |
| `widths`, `unpaved`, `gravel`, `roads`, `walks` | for `paths.py`: metres across by class of road, classes that are gravel, boxes where every way is gravel, and more lines `[[[x, y], ...], width]` |
| `round`, `without` | for `paths.py`: metres by which road junctions are rounded, and map ids of roads that the place script lays itself |
| `pixels` | sizes of `near-hd.webp` and `near.webp`, 2048 and 1024 when left out |
| `crowns` | `[[width, height] in a wood, [width, height] elsewhere]`, how much larger trees are than the survey says. Places seen from high above need about 1.4 wide in a wood |
| `leaves` | `[how vivid, how light]`, a change to the colors of the trees |
| `lightness` | how light walls and roofs are, 1 as measured. A town seen from high above turns nearly white without it, about .55 |
| `grade`, `grade_far` | `[red, green, blue, how vivid, contrast]`, a change to the pictures from the air, and to that of the land around the block. `ground.webp` needs a `quality` for it |
| `wild` | 0 to 1: how much woods and fields keep the aerial photo instead of drawn ground. For places seen from high above |
| `scrub` | 0 to 1: dark bushes and paler grass, drawn over an aerial photo that is too coarse for a low flight. For open land without buildings |
| `film` | 0 to 1, 1 when left out: how far the picture gets the edit of the photos, with firm blacks, clean whites and deep blues. It weakens by itself at night. Washington has 0 |
| `quality` | WebP quality of the pictures from the air, by file name. This is where most of the weight is |
| `shore` | `[x1, y1, x2, y2]`, where the ground is brought to the edge of the drawn water |
| `airfield`, `runways`, `rich`, `spots`, `place`, `credit` | see the table below. `rich` adds anything to the rich part, `spots` replaces the list of spots, `place` replaces other values of `place.json` |

`kit.py` has: `one` (a landmark with a big and a small file), `many` (the same thing at many places), `world` (something drawn in the metres of the place), `rail`, `loft`, `sheet`, `slab`, `bridge`, `drawn` (a big building with real windows from its outline), `street_life`, `along`, `spread`, `open_view`, `GONE` and `AREAS` (where plain blocks make room), `z(x, y)` (the ground), `load(kind)` (the map). `models.py` has cars, lamps, benches, flags, hedges, stones, fountains and halls, and `meshes.py` the materials.

Limits for one place are 3.5 MB on a phone and 8 MB on a computer. `pack.py` stops when they are passed.

Woods: `woods.py` gives the trees of a place the kinds and colors in the photos. A place script calls `woods.grow(clear=outlines, extra=trees by hand)`, then `woods.reach_out()` when far hills are in view (it takes trees no picture shows and plants the far hills with them) and `woods.save()`. Settings under `forest`: `palette` and `mix` (named colors in linear light, and how common each is, neighbours in the list grow side by side), `top`, `from` and `over` (another mix higher up), `bare`, `thin` and `pines` (shares from 0 to 1, each also with `_top`), `kind` (3 pine, 2 fir), `crown` (how wide), `apart` (how much single trees differ from their drift), `hills` (what `places/high.py` hands to `reach_out`, such as `gap`, the metres between far trees, and `dark`, how light a wood may be in the picture from the air). For a spot that looks out over hills beyond the square, `woods.beyond(...)` plants them as that spot sees them, and `hills.py` draws the last ridges past the land around the block. `trees3d.py` models single trees leaf by leaf for the few right beside a camera.
`rich.forest` in the settings makes the page draw them from `tex/forest.webp`, eight scanned kinds from the side, at an angle and from above (made by `site/shared/scene/dev/forest.py`). It holds `shore` (metres of broken rock along the water), `rock` (its color), `litter` (0 to 1, fallen leaves on the forest floor) and `far` (the average color of the woods, for hills beyond the last tree). `rich.country: true` draws roads without curbs, with a double yellow line and white edges, and unpaved walks. `rich.country: 2` is a place that is woods all over, such as the Smokies: outside the drawn square the ground is fallen leaves too, and no grass grows. `country: 3` is the same, and draws every crown of the woods too far away for single trees. Kind 3 in `kind.png` is then an old parking lot and kind 6 gray stone, as on the face of a dam.

While a new look is on trial, keep the old one as `site/loc/<album>/present/place.json`. On beta a switch on the story then goes between the two.

The `.tar` files go to the `places` release from Nathan's Mac with `gh release upload places <files> -R Njones27/Photo_Website`. Until then they can wait in `content/unreleased/` on the branch, where `places.mjs fetch` also looks. That folder leaves the branch before the merge.

The statues need MakeHuman's body shapes: `pip download anny --no-deps -d /tmp/anny; unzip -q /tmp/anny/anny-*.whl -d /tmp/anny/x; export HUMAN=/tmp/anny/x/anny/data/mpfb2`.

Heights come from `data.py`, whose `dem` follows the two triangles of a terrain cell exactly as the page draws them. The `ground` setting of Washington raises the World War II Memorial, where the laser survey saw the bottom of a drained pool.

`figure.py` makes the people of the statues: a posed body, dressed by Blender's cloth simulation. The first run takes several minutes a figure and keeps the result in the work folder as `patrol0.blend` and so on. Delete those files after a change to `figure.py`.

In a rich place `site/shared/scene/near.js` draws blades of grass and, on computers, whole trees around the photo spot the page is at. `mural.py` makes the etched crowd on the Korean War memorial wall from our own soldier models, never from real faces, and `site/shared/scene/dev/scans.py` packs it into `tex/scans.webp`. Walls and statues take their grain from `tex/scans.webp`, and trees are pictures of scanned trees, `tex/trees-real.webp` (made by `site/shared/scene/dev/scantrees.py`).

The sky is a photograph. `python3 site/shared/scene/dev/skies.py <a pure sky from polyhaven.com, .hdr, 4k> <heading of the sun> $RICH_WORK 1` writes `sky.webp` and `sky-hd.webp`, which `pack.py` puts with the place. Washington uses `kloppenheim_06_puresky` with the sun at 301.9 degrees. It prints the light of that sky, which is what `light.sky` in the settings should come to. With a photographed sky the shaders work in light instead of display colors, and the last pass turns that into a picture with the curve of a camera.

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
| `rich.flights[].paint` | a skin in full color made with `Paint` of `aircraft.py`, with `hull` (what `Paint.save` returns), `gloss` 0 to 1, `metal` 0 to 1 for bare metal, `gold` 1 for a gold canopy, `burn` how hot the pipes glow, `pipe` (`[x, y, z, radius]` of the right one) and `numbers` (one for the fin of each aircraft) |
| `rich.flights[].trails`, more of it | `pipes` (x of each engine), `low` (their height), `soot`, `fire`, `vapor` (strengths, 0 for none), `flame` (`[long, wide at the start, at the end, kind]`, kind 15 for a rocket), `glow`, `show` (`[x, y, z, width at the end]`, white smoke) and `over` (`[x, y, z, long, wide at the start, at the end, strength]`, the cloud a hard turn draws over the wings) |
| `rich.flights[].props`, `flares` | turning propellers, each `[x, y, z, radius, blades]`, and `{ at, n, gap }`: `n` flares from part `at` of the way on, `gap` metres apart |
| `rich.flights[].path` | points, each `[leg, ahead, right, up, bank]` in metres from where the camera is at that leg, or `[leg, x, y, height above sea level, bank, 1]` on the map. Leg 13.8 is most of the way from spot 13 to spot 14 |
| `rich.mural` | `[x, y, height of the top there, how much the top rises per metre east]`, the east end of the wall with etched faces |
| `rich.beds` | outlines of beds with low bushes, each a list of `[x, y]` |
| `rich.paints` | up to 14 colors of the place's own, `[red, green, blue, gloss]` in linear light, 0 to 1. A fifth number, when given, is the surface it takes instead: 1 brick, 3 concrete, 11 cut stone, 22 a walk of blocks, 42 broken stone. Models use them as materials 50 to 63, `PAINT(k)` in `meshes.py`. `ASTRO` (39) is artificial turf |
| `rich.domes` | how many photographed skies the place has: `sky.webp`, `sky2.webp` and so on. Made from `sky_from` and the list `skies` in the settings, which has the same form |
| `spots[].mood` | another hour at this spot: `{sky, light, dome}`, values that replace those of the place, and which photographed sky (0 is the first). The camera blends from one to the next on its way |
| `rich.sky.air`, `rich.sky.photo` | `[red, green, blue]`, by which the photographed sky and the pictures from the air are multiplied, also inside a `mood`. A photographed sky always arrives as bright as day, so a night needs both: about `air [.05, .06, .10]`, `photo [.10, .11, .18]`, `windows .6`, `land [.10, .11, .16]`, `leaf [.5, .55, .7]`, `light.sun [.02, .02, .03]`, `light.sky [.05, .06, .10]`. Blue hour: `air [.8, .75, .8]`, `photo [.45, .42, .5]`, `windows .38`, `light.sky [.20, .22, .34]` |
| `rich.glass` | 0 to 1, for a city of glass towers by day: neighboring panes hardly differ, they mirror more sky, and slim fins and pale floors divide them. 0 when left out |
| `rich.slabs` | 1: a tall thin building of more than 60 square metres is a tower with windows, not a pillar. Without it such walls stay blank |
| `rich.waves` | how steep the ripples of the water are, 1 when left out. Above 1 they also glitter in lanes |
| `rich.apron` | the color of an airfield's concrete and asphalt by day, gray when left out |
| `rich.sky.water` | a color the sky's reflection in the water is multiplied with, less so far away |
| `rich.sky.dusk` | 0 to 1, how far the street lamps and bulbs are on, also inside a `mood`. They follow `windows`, the share of lit windows, when it is left out |
| `light.sun`, `light.sky` | how strong the light of the sun and of the sky is, red, green and blue |
| `spots[].mirrorBelow`, `spots[].streaks`, `spots[].minLens` | from how high up the water still mirrors (`[full, none]` in metres above it), how far lights are drawn out over dark water, as a share of the picture (.22), and the tightest lens the scene may use there, in degrees |
| `rich.fireworks` | a show over one point: `at` `[x, y]`, `z` where the shells start, `water` the level of the lake below (both above sea level), `turn` the heading from the viewer, `long` how many seconds until it starts again, `start` the second it opens with, and `shells`, each `[second, metres right, up, radius, kind, inner color, outer color, metres further away]`. Kinds are `peony`, `willow`, `palm` and `fan`. `wide`, `shine` and `lit` set the path of light on the water and how much the ground lights up. It rests 24 seconds after the last scroll |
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
