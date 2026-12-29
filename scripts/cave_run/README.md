# Cave Run 3D pilot: how the place files are made

`site/3d-pilot/place/` is baked from public U.S. Geological Survey terrain and aerial imagery. To rebuild it, work in an empty folder (downloads are about 150 MB) and run from there:

    mkdir dem img tiles
    python3 <repo>/scripts/cave_run/usgs.py        # 10 km block: heights and imagery
    python3 <repo>/scripts/cave_run/usgs_far.py    # wider ring of land for the horizon
    cp <repo>/scripts/cave_run/spots.json .
    python3 <repo>/scripts/cave_run/bake.py out    # writes the files that belong in place/

- `fit.py <photo>` finds where the drone was by matching the terrain's skyline to the skyline in the photo. Results are in `spots.json` (metres east and north of the block's center, metres above sea level, degrees).
- `poster.webp` and `poster-tall.webp` are screenshots of the page's opening view without its text.
- `three.r187.min.js` holds only the parts of three.js 0.187.0 that `scene.js` uses.
- The four photos in `site/3d-pilot/photos/` are generated and stay out of git, like the rest of the site's photos.
