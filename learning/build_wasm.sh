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
# Inspect expanded commands, since Ninja can store launcher paths in variables.
ninja -C build-web -t commands generativeqc_web > build-web/web-commands.txt
if ! grep -F "$launcher" build-web/web-commands.txt | grep -F 'bridge.cpp' | grep ' -c ' > build-web/bridge-compile.txt; then
    echo "Missing compiler launcher for the browser bridge." >&2
    grep -F 'bridge.cpp' build-web/web-commands.txt | cut -c 1-260 >&2
    exit 1
fi
cut -c 1-280 build-web/bridge-compile.txt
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
find build-web/_deps/web_eigen-src -maxdepth 2 -type f \
    \( -name 'COPYING*' -o -name 'LICENSE*' -o -name 'MPL-2.0.txt' \) \
    -exec cp {} "$tmp/web/eigen/" \;
test -n "$(ls -A "$tmp/web/eigen")"
rm -f "$tmp/web/_headers"
if [[ -f build/workbench/engine-manifest.json ]]; then
    rm -rf build/workbench
fi
test ! -e build/workbench
mv "$tmp/web" build/workbench
rmdir "$tmp"
