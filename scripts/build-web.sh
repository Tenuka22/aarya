#!/bin/sh
# Builds the design island and the static site into target/web.
set -eu
cd "$(dirname "$0")/.."
BLOOD="${BLOOD:-blood}"
mkdir -p target
"$BLOOD" build aarya.design.root -o target/design.wasm --emit cdylib --target wasm32-unknown-unknown --opt z
"$BLOOD" run aarya.web.build.main
