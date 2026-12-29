# The shared 3D scene

Shows any place in `site/loc/<album>/` behind a story's photos. It grew out of the Cave Run pilot (`site/3d-pilot/`) and draws that place the same way, pixel for pixel.

- `flight.js` is what a page uses. It turns scrolling into camera movement, opens the cover photo out of the view, hands one story over to the next, and falls back to the still version. The top of the file shows how to call it.
- `scene.js` owns the canvas: `load`, `show`, `draw`, `resize`, `lighten`, `dispose`. Surfaces are built once; each place's meshes and pictures are freed when the next one is shown.
- `place.js` reads a place folder (format version 1, described in `scripts/bake/README.md`). `geometry.js` turns it into meshes, `camera.js` into a path, `skies.js` holds day, golden, dusk and night, `shaders.js` the surfaces.
- `atlas.js` is the home page's way out of the cover photo: back to Cave Run Lake, then to the map with a light for each place. It draws the map from `site/loc/atlas/` around the scene's block with the same renderer, and works out how far to pull back so that every light and name fits the screen. `earth.js` turns degrees into a spot on that map and picks a side for each name; the still map uses it too.
- **`settings.js` holds every number a phone test may change**: tree and building counts, resolution, blur, how dark the scene goes behind a photo, and when quality drops.
- `three.r187.min.js` holds only the parts of three.js 0.187.0 used here.

What a page must do: show `credit` from `place.json` on screen or one tap away (the map data's licenses ask for it), and style the `live`, `has-scene`, `holding` and `still` classes as `site/3d-pilot/pilot.css` does.

## Tools in `dev/` (never part of the site)

They need Node 24, Python with numpy and Pillow, and Google Chrome (`CHROME=<path>` if it is not in the usual Mac location).

    python3 fixtures.py [pilot place folder]    # makes the test places in dev/fixtures/, which git ignores
    node serve.mjs                              # then open the printed address, ?place=city-day and so on
    node poster.mjs ../../../loc/cr24           # writes poster.webp and poster-tall.webp into a place
    node compare.mjs /tmp/out && python3 diff.py /tmp/out    # side by side with the pilot
    node switch.mjs                             # ten changes of place, checking that nothing is left behind
    node rest.mjs                               # a story among others: sleeps out of view, lifts from its last photo
    node shots.mjs /tmp/out dc,cr24 portrait    # pictures along a place's path

    PHOTOS=<main folder>/site node home.mjs /tmp/out portrait    # the home page along its scroll (desktop, portrait, landscape, short)
    node home.mjs still                         # writes the still maps and the camera of each; run it after every atlas.py

`PILOT_PHOTOS` and `LOC` point the tools at the pilot's photos and at real places kept elsewhere.
