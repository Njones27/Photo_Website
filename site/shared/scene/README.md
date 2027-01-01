# The shared 3D scene

Shows any place in `site/loc/<album>/` behind a story's photos. It grew out of the Cave Run pilot (`site/3d-pilot/`).

- `flight.js` is what a page uses. It turns scrolling into camera movement, opens the cover photo out of the view, hands one story over to the next, fetches the next place ahead, and falls back to the still version. A place can also be shown without a photo, as the archive does. The top of the file shows how to call it.
- `scene.js` owns the canvas: `load`, `show`, `draw`, `resize`, `lighten`, `dispose`. Surfaces are built once; each place's meshes and pictures are freed when the next one is shown.
- `prepare.js` does everything that needs no graphics card (download, unpack, build meshes, cut pictures into tiles). `worker.js` runs it away from the page and `work.js` hands it jobs; a browser without module workers runs the same code on the page.
- `place.js` reads a place folder (format 2, described in `scripts/bake/README.md`). `geometry.js` turns it into meshes, `camera.js` into a path, `skies.js` holds day, golden, dusk, night and overcast, `shaders.js` the surfaces.
- `near.js` makes the blades of grass and the whole trees around the photo spot the page is at, for places with a `rich` part.
- `jets.js` flies aircraft past between two photo spots, with their lights, fire and trails, for places that ask for them in `rich.flights`. They load last and move with the scroll, and drift on slowly for a few seconds when it stops.
- `tex/` holds the pictures places share: ground materials (CC0 scans from Poly Haven, packed by `dev/textures.py`), trees (grown by `dev/trees.html`, packed by `dev/trees.py`) and, for places with a `rich` part only, the grain of plaster, concrete, metal and brick (CC0 scans from Poly Haven, packed by `dev/scans.py`) and scanned trees (`trees-real.webp` as flat pictures, `tree.bin` as one whole tree, CC0 from Poly Haven, made by `dev/scantrees.py`). **The site must serve this folder next to the scripts.**
- Who gets no 3D: `whyStill()` in `flight.js` gives the reason (less motion, data saver, a weak device, no graphics acceleration, or the visitor's own choice). The page says so in a small note with a button, and the Cinematics switch in the top bar turns the 3D on or off without loading the page again; the choice is kept in the browser under `nj-3d`. Off downloads nothing from here but `flight.js` and `settings.js`.
- **Windows draws with Direct3D**, which refuses some shaders that work everywhere else, and one refused shader takes the whole canvas down. `dev/direct3d.mjs` draws every surface that way; GitHub runs it on a Windows computer for every pull request that changes this folder.
- `stats.js` is loaded only when the address has `?stats`: frame time, resolution, draw calls, triangles, what was given up, and the device; or, without 3D, why it is off.

How a frame is made: water close to the camera first gets the scene drawn upside down into a small target (`reflect` in `scene.js`). Clouds, the blurred sky used for reflections and light, and the shadows over the whole block are painted once when a place is shown, and the shadows around a photo spot once when the camera nears it. 

**Scrolling must never wait for the 3D.** `show()` does its work in small pieces, one to three a frame, and lets the graphics card finish each before the next: a picture tile, a strip of sky, the shadows of one kind of thing, the first use of one shader. Shaders are compiled side by side while the files download, on a stand-in shape with the same kind of corners as the real one: three.js compiles a shader again, with the page standing still, when that differs. On Windows this once froze a first visit for over four seconds. Then it draws the place a few times out of sight and gives things up until a picture takes less than `SLOW.first`, so nobody watches it find out. What only later photo spots need, their grass, trees and reflections, waits for `finish()`, which `flight.js` calls once the canvas is on screen: the first section has to move on the first scroll after a reload, so keep `show()` to what the opening view and the first spot need. Anything new that is heavy belongs in `prepare.js` or behind `await pause()`. Check with `dev/first.mjs`.

**A laptop must stay cool.** Nothing is drawn while nothing moves: the overview and the aircraft come to rest a while after the last scroll. `PACE` in `settings.js` holds the picture rate to 60 a second (30 while only the overview turns), also on a 120 Hz screen. On a computer a fast moving picture is drawn with less sharpness (`quick`), and a sharp one follows as soon as it slows down. Anything new that moves by itself must also stop by itself: `draw()` returns true only while something still moves.

When frames run slow later on, the scene gives up its glow, then the reflection, then the filled-in far trees, then sharpness; after that the page falls back to the still version.
- `opening.js` is the home page's way out of the cover photo: back to Cave Run Lake, then to the map with a light for each place. It runs no 3D. It plays a clip of 150 pictures that was drawn from the 3D beforehand and follows the scroll, with a sharp still picture where the scroll rests, so that nothing heavy can hold a scroll up. `film.js` is the page's side of that clip and says what is in its files, `player.js` decodes it and draws it with WebGL, straight from the video decoder. Open the page with `?meter` to see on a real phone what the scroll costs (`meter.js`). Two pictures are never blended, which would show two camera positions at once. A browser that cannot play it gets the still version. Draw the clip again with `home.mjs film` after any change to how Cave Run or the map looks from above.
- `atlas.js` draws that way out in live 3D, for `home.mjs` only. It draws the topographic map (flat tints by height, contour lines every 20 m close by and every 100 m from far away, coasts, rivers, borders and the military grid) from `site/loc/atlas/` around the scene's block with the same renderer, and works out how far to pull back so that every light and name fits the screen. `earth.js` turns degrees into a spot on that map and picks a side for each name; the page uses it too. The names of the grid zones (16S and so on) are text on the page, like the names of the lights, and show only where they have room.
- **`settings.js` holds every number a phone test may change**: tree and building counts, resolution, blur, how dark the scene goes behind a photo, and when quality drops.
- `three.r187.min.js` holds only the parts of three.js 0.187.0 used here.

What a page must do: show `credit` from `place.json` on screen or one tap away (the map data's licenses ask for it), and style the `live`, `has-scene`, `holding` and `still` classes as `site/3d-pilot/pilot.css` does.

## Tools in `dev/` (never part of the site)

They need Node 24, Python with numpy and Pillow, and Google Chrome (`CHROME=<path>` if it is not in the usual Mac location).

    python3 fixtures.py                         # makes the test places in dev/fixtures/, which git ignores
    node serve.mjs                              # then open the printed address, ?place=city-day and so on
    node poster.mjs ../../../loc/cr24           # writes poster.webp and poster-tall.webp into a place
    node switch.mjs                             # ten changes of place, checking that nothing is left behind
    PHOTOS=<main folder>/site PLACES=<folder with w/> node first.mjs home desktop 4    # every pause in the first scroll from a cold start, on a processor 4 times slower
    ANGLE=d3d11-warp node direct3d.mjs          # on Windows: does Direct3D take every shader
    node rest.mjs                               # a story among others: sleeps out of view and when nobody scrolls, lifts from its last photo
    node shots.mjs /tmp/out dc,cr24 portrait    # pictures along a place's path

    PHOTOS=<main folder>/site node home.mjs /tmp/out portrait    # the home page along its scroll (desktop, portrait, landscape, short)
    node home.mjs film                          # writes the clip of the way out; needs ffmpeg and OpenCV, and about a quarter of an hour
    node home.mjs still                         # writes the still maps and the camera of each; run it after every atlas.py

`PILOT_PHOTOS` and `LOC` point the tools at the pilot's photos and at real places kept elsewhere.
