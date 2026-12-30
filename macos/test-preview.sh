#!/bin/bash
# Optional arguments are an already downloaded catalog index and its Office pack.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
xcrun swiftc -swift-version 5 -parse-as-library -O Sources/Core/*.swift Tests/Preview403.swift -o build/Preview403
build/Preview403 "$@" | tee build/preview-403.txt
