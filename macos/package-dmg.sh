#!/bin/bash
# Package the existing app without changing its code signature or local settings.
set -euo pipefail
cd "$(dirname "$0")"
app="$PWD/build/OrbitPad.app"
if [[ ! -x "$app/Contents/MacOS/OrbitPad" || -L "$app" ]]; then
    echo "Build OrbitPad with ./macos/build.sh first." >&2
    exit 1
fi
version="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$app/Contents/Info.plist")"
arch="$(lipo -archs "$app/Contents/MacOS/OrbitPad")"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && ( "$arch" == arm64 || "$arch" == x86_64 ) ]]
name="OrbitPad-$version-macos-$arch.dmg"
[[ ! -e "build/$name" && ! -e "build/$name.sha256" ]] || { echo "Move the prior disk image and checksum first."; exit 1; }
stage="$(mktemp -d "${TMPDIR:-/tmp}/OrbitPadImage.XXXXXXXX")"
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/files"
ditto --norsrc "$app" "$stage/files/OrbitPad.app"
ln -s /Applications "$stage/files/Applications"
cp -X Resources/Install.txt "$stage/files/安装说明 - Read Me.txt"
if diskutil image create from --help >/dev/null 2>&1; then
    diskutil image create from --format UDZO --volumeName "OrbitPad $version" "$stage/files" "$stage/$name"
else
    hdiutil create -fs HFS+ -format UDZO -nospotlight -volname "OrbitPad $version" \
        -srcfolder "$stage/files" "$stage/$name"
fi
(cd "$stage" && shasum -a 256 "$name" > "$name.sha256")
mv "$stage/$name" "$stage/$name.sha256" build/
echo "Created build/$name"
