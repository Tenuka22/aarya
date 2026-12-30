#!/bin/sh
# Builds the islands and the static site into target/web.
set -eu
cd "$(dirname "$0")/.."
BLOOD="${BLOOD:-blood}"
mkdir -p target
for island in design studio scenes places; do
  "$BLOOD" build "aarya.$island.root" -o "target/$island.wasm" --emit cdylib --target wasm32-unknown-unknown --opt z
done
"$BLOOD" run aarya.web.build.main
