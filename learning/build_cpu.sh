#!/usr/bin/env bash
# Use the repository's Python bindings with the shared CPU library in ./build.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
launcher=$(command -v sccache || command -v ccache || true)
if [[ -z "$launcher" ]]; then
    echo 'Install sccache or ccache before building the CPU library.' >&2
    exit 1
fi
"$launcher" --version
"$launcher" --show-stats
trap '"$launcher" --show-stats' EXIT
export CCACHE_BASEDIR="$PWD"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DGENERATIVEQC_COMPILER_CACHE="$launcher" \
    -DCMAKE_CXX_COMPILER_LAUNCHER="$launcher" \
    -DGENERATIVEQC_BUILD_CLI=OFF -DGENERATIVEQC_ENABLE_CUDA=OFF \
    -DGENERATIVEQC_BUILD_TESTS=OFF -DGENERATIVEQC_ENABLE_HOST_KS_HESSIAN=OFF \
    -DPython3_EXECUTABLE="$(python -c 'import sys;print(sys.executable)')"
ninja -C build -t commands generativeqc > build/cpu-commands.txt
grep -F "$launcher" build/cpu-commands.txt | grep -F 'c_api_calculation.cpp' | grep ' -c ' > build/cpu-compile.txt
cut -c 1-280 build/cpu-compile.txt
cmake --build build --target generativeqc --parallel "${BUILD_JOBS:-3}"
