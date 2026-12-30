#!/bin/sh
# Vercel build: installs Blood and the wasm toolchain, then builds target/web.
set -eu
cd "$(dirname "$0")/.."
# Blood needs Clang 16+; the build image only ships 15, so unpack LLVM 18.
LLVM=clang+llvm-18.1.8-x86_64-linux-gnu-ubuntu-18.04
mkdir -p "$HOME/llvm"
curl -fsSL "https://github.com/llvm/llvm-project/releases/download/llvmorg-18.1.8/$LLVM.tar.xz" \
  | tar -xJ -C "$HOME/llvm" --strip-components=1
export PATH="$HOME/llvm/bin:$PATH"
export BLOOD_CC="$HOME/llvm/bin/clang"
clang --version
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.25
export PATH="$HOME/.blood/bin:$PATH"
blood pkg fetch
sh scripts/build-web.sh
