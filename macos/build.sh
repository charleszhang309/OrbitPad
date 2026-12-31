#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ $# -gt 1 || ( $# == 1 && "$1" != "--install" ) ]]; then
    echo "Usage: ./build.sh [--install]" >&2
    exit 2
fi
mkdir -p build
# New SDKs ship SwiftUI compiler plug-ins with the platform in full Xcode.
# Pick the local developer directory for this process only.
if [[ -z "${DEVELOPER_DIR:-}" && "$(xcode-select -p)" == */CommandLineTools ]]; then
    for xcode in /Applications/Xcode.app /Applications/Xcode-beta.app; do
        if [[ -d "$xcode/Contents/Developer" ]]; then
            export DEVELOPER_DIR="$xcode/Contents/Developer"
            break
        fi
    done
fi
echo "Using $(xcrun --find swiftc)"
out="$PWD/build/OrbitPad.app"
# Stage outside a potentially synced Documents folder. File providers can add
# FinderInfo to .app directories while codesign is sealing their resources.
stage="$(mktemp -d "${TMPDIR:-/tmp}/OrbitPadBuild.XXXXXXXX")"
trap 'rm -rf "$stage"' EXIT
app="$stage/OrbitPad.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "$stage/OrbitPad.iconset"
sdk="$(xcrun --sdk macosx --show-sdk-path)"
plugins="$(xcrun --sdk macosx --show-sdk-platform-path)/Developer/usr/lib/swift/host/plugins"
arch="$(uname -m)"
xcrun swiftc -swift-version 5 -parse-as-library -whole-module-optimization -O \
    -plugin-path "$plugins" \
    -sdk "$sdk" -target "$arch-apple-macosx14.0" -module-name OrbitPad \
    Sources/Core/*.swift Sources/Desktop/*.swift Sources/Studio/*.swift \
    -o "$app/Contents/MacOS/OrbitPad"
cp -X Resources/Info.plist "$app/Contents/Info.plist"
cp -X README.md ../LICENSE Resources/Changes.json "$app/Contents/Resources/"
plutil -convert xml1 -o /dev/null Resources/Changes.json
plutil -lint "$app/Contents/Info.plist"
xcrun swift Tools/Icon.swift "$stage/OrbitPad.iconset"
iconutil -c icns "$stage/OrbitPad.iconset" -o "$app/Contents/Resources/OrbitPad.icns"
for metadata in com.apple.FinderInfo com.apple.ResourceFork; do
    xattr -rd "$metadata" "$app" 2>/dev/null || true
done
# Local development only. Never substitute a different project identity.
identity=-
if [[ "${ORBITPAD_LOCAL_SIGNING:-0}" == 1 ]]; then
    identity="$(security find-identity -p codesigning | awk -F '"' '$2 == "OrbitPad Local Signing" {print $1}' | awk '{print $2}' | sort -u)"
    if [[ ! "$identity" =~ ^[0-9A-Fa-f]{40}$ ]]; then
        echo "Expected exactly one OrbitPad Local Signing identity in Keychain." >&2
        exit 1
    fi
fi
codesign --force --sign "$identity" --timestamp=none "$app"
codesign --verify --strict "$app"
if [[ -e "$out" ]]; then
    if [[ -L "$out" || ! -f "$out/Contents/MacOS/OrbitPad" ]]; then
        echo "Refusing to replace unexpected build path $out" >&2
        exit 1
    fi
    mv "$out" "$stage/previous.app"
fi
ditto --norsrc "$app" "$out"
echo "Built $out ($arch)"
if [[ $# == 1 ]]; then
    dest="$HOME/Applications/OrbitPad.app"
    mkdir -p "$HOME/Applications"
    if [[ -e "$dest" || -L "$dest" ]]; then
        echo "Preserved $dest. Built a separate copy in build/." >&2
    else
        ditto --norsrc "$app" "$dest"
        echo "Installed $dest"
    fi
fi
