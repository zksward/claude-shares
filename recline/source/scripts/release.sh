#!/bin/sh
# Builds and copies the site and its source into a claude-shares checkout: scripts/release.sh ../claude-shares
set -e
out="$1/recline"
npx vite build
rm -rf "$out/assets" "$out/source"
mkdir -p "$out/source"
cp -r dist/. "$out/"
rm -f "$out"/assets/*.woff
tar --exclude=node_modules --exclude=dist --exclude=.git --exclude=public/sample.json --exclude=public/places --exclude=__pycache__ -cf - . | tar -xf - -C "$out/source"
