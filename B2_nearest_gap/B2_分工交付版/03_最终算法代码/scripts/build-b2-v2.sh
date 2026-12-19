#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if (( $# < 1 || $# > 2 )); then
  echo "Usage: bash scripts/build-b2-v2.sh SOURCE_ROOT [LEFDEF_LIB_DIR]" >&2
  exit 2
fi
source_dir=$(realpath -- "$1")
lib_dir=$(realpath -- "${2:-$source_dir/lib/lefdef}")
build_dir="$project_dir/build"

sources=(
  src/common/arghandler.cpp
  src/common/paramhandler.cpp
  src/common/util.cpp
  src/common/GnuplotPlotter.cpp
  src/circuit/circuit.cpp
  src/parser/defrw.cpp
  src/parser/lefrw.cpp
  src/parser/parser.cpp
  src/placer/placer.cpp
  src/placer/placer_2.cpp
  src/placer/placer_insure.cpp
  src/placer/node.cpp
  src/placer/placerrow.cpp
  src/main.cpp
)
for lib in libdef.a liblef.a; do
  if [[ ! -s "$lib_dir/$lib" ]]; then
    echo "Missing parser library: $lib_dir/$lib" >&2
    exit 2
  fi
done
mkdir -p -- "$build_dir"
cd -- "$source_dir"
# Upstream performs a placement call inside assert(), so NDEBUG changes behavior.
# The upstream x86-64 parser archives contain non-PIE relocations.
g++ -DENABLE_B2_NEAREST_GAP -std=c++11 -O2 -fopenmp -fno-pie -no-pie -I. -Iincludes "${sources[@]}" \
  "$lib_dir/liblef.a" "$lib_dir/libdef.a" -pthread -o "$build_dir/cada041-b2-v2"
printf 'Built %s\n' "$build_dir/cada041-b2-v2"
