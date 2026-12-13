#!/usr/bin/env bash
set -euo pipefail

output=${1:?Supply an output directory}
version=$(node -p 'require("./headlamp/package.json").version')
archive="cronwitness-$version.tar.gz"
stage=$(mktemp -d)
cleanup() {
  rm -f -- "$stage/cronwitness/dist/main.js" "$stage/cronwitness/dist/LICENSE" \
    "$stage/cronwitness/package.json"
  rmdir -- "$stage/cronwitness/dist" "$stage/cronwitness" "$stage"
}
trap cleanup EXIT
mkdir -p "$stage/cronwitness/dist"
cp headlamp/package.json "$stage/cronwitness/"
cp headlamp/dist/main.js LICENSE "$stage/cronwitness/dist/"
headlamp/node_modules/.bin/headlamp-plugin package "$stage/cronwitness" "$output"

cd "$output"
tar -tzf "$archive" | LC_ALL=C sort | diff -u <(printf '%s\n' \
  cronwitness/ cronwitness/LICENSE cronwitness/main.js cronwitness/package.json) -
sha256sum "$archive" > "$archive.sha256"
sha256sum --check "$archive.sha256"
