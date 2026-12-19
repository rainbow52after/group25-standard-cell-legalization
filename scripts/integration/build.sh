#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
if (( $# != 1 )); then
  echo "Usage: bash scripts/integration/build.sh UPSTREAM_CHECKOUT_OR_ARCHIVE" >&2
  exit 2
fi
upstream=$(realpath -- "$1")
commit=cef58c8c4438767d584ce6ba6e5c094ff684223a
native=$(mktemp -d "$HOME/group25-b3.XXXXXX")
if [[ -f "$upstream" ]]; then
  expected=00578ad812c50fcb6d70d85b0897a1860534addf2529c98bb0433a4e88a0d8b2
  actual=$(sha256sum < "$upstream")
  if [[ ${actual%% *} != "$expected" ]]; then
    echo 'Upstream archive hash mismatch. Use the pinned archive or a clean Git checkout.' >&2
    exit 2
  fi
  prefix="Cad_Contest_C-$commit"
  tar -xzf "$upstream" -C "$native" --strip-components=1 "$prefix/"{src,includes,lib,benchmarks}
else
  if [[ $(git -C "$upstream" rev-parse HEAD) != "$commit" ]] ||
     [[ -n $(git -C "$upstream" status --porcelain -- src includes lib benchmarks) ]]; then
    echo "Use a clean, full upstream checkout at $commit" >&2
    exit 2
  fi
  # Export tracked bytes rather than Windows working-tree line endings.
  git -C "$upstream" archive HEAD src includes lib benchmarks | tar -x -C "$native"
fi
cd "$native"
sha256sum --check --strict "$root/experiments/inputs.sha256"
git apply --check "$root/patches/B1-B2.patch"
git apply "$root/patches/B1-B2.patch"
sources=(
  src/common/{arghandler,paramhandler,util,GnuplotPlotter}.cpp
  src/circuit/circuit.cpp
  src/parser/{defrw,lefrw,parser}.cpp
  src/placer/{placer,placer_2,placer_insure,node,placerrow}.cpp
  src/main.cpp
)
mkdir bin build-logs
for name in test_b1_intervals test_b1_cache test_b2_fast; do
  g++ -std=c++11 -O2 "tests/$name.cpp" -o "bin/$name"
  "bin/$name"
done
build() {
  local version=$1
  shift
  if ! g++ -std=c++11 -O2 -fopenmp -fno-pie -no-pie -I. -Iincludes "$@" "${sources[@]}" \
    lib/lefdef/liblef.a lib/lefdef/libdef.a -pthread -o "bin/$version" >"build-logs/$version.log" 2>&1; then
    cat "build-logs/$version.log" >&2
    return 1
  fi
}
build B0 &
b0=$!
build B1 -DENABLE_B1_INTERVALS -DENABLE_B1_CACHE &
b1=$!
wait "$b0"
wait "$b1"
build B2 -DENABLE_B2_NEAREST_GAP &
b2=$!
build B3 -DENABLE_B1_INTERVALS -DENABLE_B1_CACHE -DENABLE_B2_NEAREST_GAP &
b3=$!
wait "$b2"
wait "$b3"
{
  g++ --version | head -n1
  uname -sr
  lscpu | grep -m1 '^Model name:'
  printf 'Build: -std=c++11 -O2 -fopenmp -fno-pie -no-pie, OMP_NUM_THREADS=1\n'
} > environment.txt
printf 'Run directory: %s\n' "$native"
