#!/bin/sh
# Vercel build: installs Blood and the wasm toolchain, then builds target/web.
set -eu
cd "$(dirname "$0")/.."
if ! command -v clang >/dev/null 2>&1 || ! command -v wasm-ld >/dev/null 2>&1; then
  if command -v dnf >/dev/null 2>&1; then dnf install -y clang lld;
  elif command -v yum >/dev/null 2>&1; then yum install -y clang lld;
  elif command -v apt-get >/dev/null 2>&1; then apt-get update && apt-get install -y clang lld; fi
fi
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.25
export PATH="$HOME/.blood/bin:$PATH"
blood pkg fetch
sh scripts/build-web.sh
