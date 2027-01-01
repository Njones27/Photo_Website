# Nathan Jones Photography

The new portfolio for [nathanjonesphoto.co](https://nathanjonesphoto.co): aviation, landscapes, portraits, cities and events from Kentucky and beyond, shown as a dark gallery you walk through, with a simple way to book a session.

![Home page: Cave Run Lake in peak fall color behind the name Nathan Jones](docs/screenshots/hero.jpg)

## What's on the site

### Collections

The home page opens on a full-screen photo, then lays out six collections. Each collection is its own page.

![Collection tiles: Aviation, Landscapes & Wildlife, Cities & Night, Portraits, Sports & Events, Press](docs/screenshots/collections.jpg)

### Stories

Every shoot is a story. It opens on a full-screen cover with its place and a line in Nathan's own words. The page takes on the colors of the photo you're looking at.

![Raptor Demo story opener with Nathan's quote](docs/screenshots/opener.jpg)

The photos hang on a lit wall with museum-style labels: title, place, camera, lens and settings. Vertical photos are never cropped. Tap any photo to see it full screen. Each collection ends with an archive of every photo from its shoots, filtered by shoot.

![A print on the wall with its label](docs/screenshots/wall.jpg)

### Book a session

Prices are per edited photo, not per hour. The rate card animates in when you reach it.

![Book a session with the rate card](docs/screenshots/booking.jpg)

The estimator shows your session as a hand of real prints from that kind of shoot. Pull the film strip, or tap **+ Add** or **− Remove**. Each new print drops onto the pile with a yellow glow and a small shake, and the total updates as you go. **Request this session** fills in the booking form.

![Estimator: a fan of prints above a film strip with + Add and − Remove](docs/screenshots/estimator.jpg)

### On a phone

Everything works at phone width: the menu stays on screen, Back returns you to where you were, and the estimator is easy to use with one thumb.

<p>
  <img src="docs/screenshots/phone-home.jpg" alt="Home page on a phone" width="300">
  &nbsp;
  <img src="docs/screenshots/phone-estimator.jpg" alt="Estimator on a phone" width="300">
</p>

## How it's built

| Path | What it is |
|---|---|
| `site/gallery.html` | The site: one page with the home, collection, story, archive and booking views |
| `site/shared/` | Shared styles, the full-screen photo viewer and the ambient color that follows each photo |
| `site/shared/scene/` | The 3D scroll sequence used by the stories that have a 3D place ([README](site/shared/scene/README.md)) |
| `site/loc/` | The 3D places themselves, one folder per album (made by `scripts/bake/`). The pages pick up every folder here by themselves. Their heavy files are in `site/w/`, not in git |
| `site/portfolio.js` | Photo data: albums, titles, camera settings, colors and stories (generated) |
| `site/est/` | Photo sheets for the booking estimator |
| `content/picks.json` | Which photos are story photos, covers and archive photos, per shoot |
| `content/titles.json` | Every photo's title |
| `scripts/build_site_set.py` | Builds `site/portfolio.js` and the image files from the Portfolio folder |
| `scripts/small_photos.py` | Makes the phone sized WebP copies of the photos and lists them in `site/portfolio.js`; run it after `build_site_set.py`, then `node scripts/places.mjs pack` |
| `scripts/check_weight.mjs` | Opens a site as a phone would and fails when a first visit downloads over 3 MB before scrolling, or over 7 MB with the 3D that is prepared quietly after that; every deploy runs it |
| `scripts/preview_server.py` | Serves `site/` locally |
| `scripts/build_dist.mjs` | Copies the files the live site needs into `dist/` |
| `backend/` | The booking API (one Lambda) |
| `infra/` | The AWS CDK app and deploy scripts |

The source photos live in `~/Pictures/Lightroom Saved Photos/Portfolio`, one folder per shoot. The generated images (`site/p`, `site/k`, `site/t`) aren't committed; rebuild them:

```bash
python3 scripts/build_site_set.py
python3 scripts/small_photos.py                  # phone sized copies, then: node scripts/places.mjs pack
```

Then preview the site at http://localhost:8765/gallery.html:

```bash
python3 scripts/preview_server.py 8765
```

Story covers are built at 3200px and other story photos at 2400px, so they stay sharp on high-resolution screens.

## Hosting

The site runs on AWS in two accounts, beta and prod, each behind its own CloudFront URL. Booking requests are emailed to the account's own address through Amazon SES, and you reply to the client straight from your inbox. The CDK app, the setup steps and how deploys flow are in [infra/README.md](infra/README.md). In short:

```bash
npm ci
npm run build                                    # site/ -> dist/, what CI uploads
npm run test:all
infra/script/publish_photos.sh infra/config/app-config-prod.json   # after rebuilding the photos
```

A pull request deploys to beta, and merging to main deploys beta and then prod after approval.

## What's next

- Each photo served at several sizes for phones and large screens
- Pointing nathanjonesphoto.co at the prod site
