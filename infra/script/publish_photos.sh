#!/usr/bin/env bash
# Uploads the generated photo files to one stage's media bucket, from the Mac that has the Lightroom exports.
# They are not in git (see .gitignore), so CI never uploads them: run this after `python3 scripts/build_site_set.py`
# whenever the photo set changes, and once for each stage after its first deploy.
#
#   infra/script/publish_photos.sh config/app-config-beta.json
#   infra/script/publish_photos.sh config/app-config-prod.json
#   infra/script/publish_photos.sh config/app-config-beta.json places     # only the 3D places
#
# Syncs site/p, site/k and site/t to the media bucket (named in the <Project>-<Stage>-MediaBucketName SSM parameter
# that the Web stack writes), removes files that are no longer in the set, then clears CloudFront's copies of them.
# Also adds site/w, the heavy files of the 3D places. Their folders are named after their content, so they are cached for
# a year and nothing is deleted: a page that is still open may need the old ones.
# Needs the stage's AWS profile (Project.Profile) signed in; the GitHub deploy role cannot write to the bucket.
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ "${2:-places}" != places ]; then
  echo "Usage: $0 <stage-config.json> [places]" >&2
  exit 64
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPT_DIR/lib.sh"

APP_CONFIG="$(abspath "$1")"
SITE_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)/site"
PREFIX="$(config_get "$APP_CONFIG" Project.Name)-$(config_get "$APP_CONFIG" Project.Stage)"
REGION="$(config_get "$APP_CONFIG" Project.Region)"
use_profile "$APP_CONFIG"
require_account "$APP_CONFIG"

PHOTOS="p k t"
if [ "${2:-}" = places ]; then PHOTOS=""; fi
for dir in $PHOTOS; do
  if [ ! -d "$SITE_DIR/$dir" ] || [ -z "$(ls -A "$SITE_DIR/$dir")" ]; then
    echo "$SITE_DIR/$dir is missing or empty. Build the photo set first: python3 scripts/build_site_set.py" >&2
    exit 1
  fi
done

# Every place in git needs its heavy files here.
for place in "$SITE_DIR"/loc/*/place.json; do
  [ -e "$place" ] || continue
  while read -r file; do
    if [ ! -e "$SITE_DIR$file" ]; then
      echo "$SITE_DIR$file is missing, but ${place#"$SITE_DIR"/} needs it. Bake that place again: see scripts/bake/README.md" >&2
      exit 1
    fi
  done < <(python3 -c 'import json, sys; p = json.load(open(sys.argv[1])); print(*([p["files"] + "place.bin"] if "files" in p else []), *[m["file"] for m in p.get("models", [])], sep="\n")' "$place" | sed '/^$/d')
done

BUCKET="$(aws ssm get-parameter --name "$PREFIX-MediaBucketName" --region "$REGION" --query Parameter.Value --output text)"
DISTRIBUTION="$(aws ssm get-parameter --name "$PREFIX-DistributionId" --region "$REGION" --query Parameter.Value --output text)"

if [ -d "$SITE_DIR/w" ]; then
  echo "==--------SyncPlaces ($PREFIX -> s3://$BUCKET)---------=="
  YEAR="public, max-age=31536000, immutable"
  aws s3 sync "$SITE_DIR/w" "s3://$BUCKET/w" --size-only --exclude "*" --include "*.webp" --include "*.png" \
    --cache-control "$YEAR" --region "$REGION"
  # CloudFront does not compress application/octet-stream, so the .bin files go up compressed.
  ZIPPED="$(mktemp -d)"
  trap 'rm -rf "$ZIPPED"' EXIT
  (cd "$SITE_DIR/w" && find . -name '*.bin' | while read -r file; do
    mkdir -p "$ZIPPED/$(dirname "$file")"
    gzip -9 -n -c "$file" > "$ZIPPED/$file"
  done)
  aws s3 sync "$ZIPPED" "s3://$BUCKET/w" --size-only --content-type application/octet-stream --content-encoding gzip \
    --cache-control "$YEAR" --region "$REGION"
  echo
fi

if [ -z "$PHOTOS" ]; then
  echo "Done. The files of the 3D places are up; a deploy with their place.json shows them."
  exit 0
fi

echo "==--------SyncPhotos ($PREFIX -> s3://$BUCKET)---------=="
for dir in $PHOTOS; do
  # A week in browsers and at the edge; the invalidation below covers a re-edited photo that keeps its name.
  aws s3 sync "$SITE_DIR/$dir" "s3://$BUCKET/$dir" --delete --exclude ".DS_Store" \
    --cache-control "public, max-age=604800" --region "$REGION"
done
echo

echo "==--------InvalidateCloudFront---------=="
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION" --paths "/p/*" "/k/*" "/t/*" \
  --query Invalidation.Id --output text
DOMAIN="$(aws ssm get-parameter --name "$PREFIX-DistributionDomain" --region "$REGION" --query Parameter.Value --output text)"
echo "Done. Photos are live at https://$DOMAIN within a few minutes."
