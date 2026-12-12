#!/usr/bin/env bash
# Assemble a single-threaded browser workbench. Run from a Git checkout with
# Emscripten 4.0.21 activated. No credentials or deployment commands are used.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
: "${PYTHON:=python3}"
python_bin=$("$PYTHON" -c 'import sys; print(sys.executable)')
launcher=$(command -v sccache || command -v ccache || true)
if [[ -z "$launcher" ]]; then
    echo 'Install sccache or ccache before building the native workbench.' >&2
    exit 1
fi
"$launcher" --version
"$launcher" --show-stats
trap '"$launcher" --show-stats' EXIT
export CCACHE_BASEDIR="$PWD"
emcc --version
emcmake cmake -S . -B build-web -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_COMPILER_LAUNCHER="$launcher" -DCMAKE_CXX_COMPILER_LAUNCHER="$launcher" \
    -DPython3_EXECUTABLE="$python_bin" \
    -DGENERATIVEQC_BUILD_WEB=ON -DGENERATIVEQC_WEB_THREADS=OFF \
    -DGENERATIVEQC_BUILD_CLI=OFF -DGENERATIVEQC_BUILD_TESTS=OFF \
    -DGENERATIVEQC_ENABLE_CUDA=OFF -DGENERATIVEQC_ENABLE_HOST_KS_RESPONSE=OFF \
    -DGENERATIVEQC_ENABLE_HOST_HESSIAN_AOT_LEAVES=OFF -DGENERATIVEQC_CPU_LINALG_PROVIDER=scalar
grep -Fq "$launcher" build-web/CMakeFiles/rules.ninja
cmake --build build-web --target generativeqc_web generativeqc_web_size
node examples/web/eri-scratch-smoke.mjs
node examples/web/wasm-smoke.mjs build-web/examples/web/site
node examples/web/vibration-smoke.mjs build-web/examples/web/site
mkdir -p build
tmp=$(mktemp -d build/browser.XXXXXXXX)
"$python_bin" examples/web/package-pages.py build-web/examples/web/site "$tmp/web"
cp LICENSE THIRD_PARTY_NOTICES.md "$tmp/web/"
cp -R LICENSES "$tmp/web/"
mkdir "$tmp/web/eigen"
cp build-web/_deps/web_eigen-src/COPYING* "$tmp/web/eigen/"
rm -f "$tmp/web/_headers"
if [[ -f build/workbench/engine-manifest.json ]]; then
    rm -rf build/workbench
fi
test ! -e build/workbench
mv "$tmp/web" build/workbench
rmdir "$tmp"
