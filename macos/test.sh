#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
xcrun swiftc -swift-version 5 -parse-as-library -module-name OrbitPadPhaseOne \
    Sources/Core/*.swift Tests/PhaseOne.swift -o build/OrbitPadPhaseOne
./build/OrbitPadPhaseOne | tee build/phase-one-tests.txt
