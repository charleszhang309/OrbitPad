#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -z "${DEVELOPER_DIR:-}" && "$(xcode-select -p)" == */CommandLineTools ]]; then
    for xcode in /Applications/Xcode.app /Applications/Xcode-beta.app; do
        if [[ -d "$xcode/Contents/Developer" ]]; then
            export DEVELOPER_DIR="$xcode/Contents/Developer"
            break
        fi
    done
fi
stage="$(mktemp -d "${TMPDIR:-/tmp}/OrbitPadContext.XXXXXXXX")"
trap 'rm -rf "$stage"' EXIT
app="$stage/ContextChecks.app/Contents"
mkdir -p "$app/MacOS"
cp Resources/Info.plist "$app/Info.plist"
plutil -replace CFBundleIdentifier -string io.github.charleszhang309.OrbitPad.Review "$app/Info.plist"
plugins="$(xcrun --sdk macosx --show-sdk-platform-path)/Developer/usr/lib/swift/host/plugins"
sources=()
for source in Sources/{Core,Desktop,Studio}/*.swift; do
    [[ "$source" == Sources/Desktop/Application.swift ]] || sources+=("$source")
done
xcrun swiftc -swift-version 5 -parse-as-library -plugin-path "$plugins" -target "$(uname -m)-apple-macosx14.0" \
    "${sources[@]}" Tests/{ProbeChecks,ContextChecks}.swift -o "$app/MacOS/OrbitPad"
"$app/MacOS/OrbitPad" --review-pages "$@"
