#!/bin/bash
# Make a local, ad hoc UI test copy with separate storage and no global input.
set -euo pipefail
cd "$(dirname "$0")/.."
app=build/OrbitPad.app
build="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleVersion' "$app/Contents/Info.plist")"
out="$PWD/build/OrbitPad Review $build.app"
if [[ -e "$out" ]]; then
    echo "Review copy already exists. Keep it or move it before rebuilding." >&2
    exit 1
fi
stage="$(mktemp -d "/private/tmp/OrbitPadReview.XXXXXXXX")"
trap 'rm -rf "$stage"' EXIT
dest="$stage/OrbitPad Review.app"
ditto --norsrc "$app" "$dest"
for key in CFBundleName CFBundleDisplayName; do
    plutil -replace "$key" -string "OrbitPad Review $build" "$dest/Contents/Info.plist"
done
plutil -replace CFBundleIdentifier -string io.github.charleszhang309.OrbitPad.Review "$dest/Contents/Info.plist"
codesign --force --sign - --timestamp=none "$dest"
codesign --verify --strict "$dest"
ditto --norsrc "$dest" "$out"
printf '%s\n' "$out"
