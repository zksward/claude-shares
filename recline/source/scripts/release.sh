#!/bin/sh
# Builds and copies the site and its source into a claude-shares checkout: scripts/release.sh ../claude-shares
set -e
out="$1/recline"
npx vite build
# A place still marked as a draft must not go out.
for id in castle-library:library great-hall:hall dark-manor:manor witch-cottage:cottage ski-chalet:chalet; do
  grep -q "  ${id#*:}: { draft" src/places.js && rm -rf "dist/places/${id%:*}"
done
rm -rf "$out/assets" "$out/source" "$out/places"
mkdir -p "$out/source"
cp -r dist/. "$out/"
rm -f "$out"/assets/*.woff
tar --exclude=node_modules --exclude=dist --exclude=.git --exclude=public/sample.json --exclude=public/places --exclude=public/views --exclude=public/sounds --exclude=__pycache__ -cf - . | tar -xf - -C "$out/source"
