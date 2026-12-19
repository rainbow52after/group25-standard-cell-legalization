#!/usr/bin/env bash
set -euo pipefail
if (( $# != 2 )); then
  echo "Usage: bash scripts/integration/run-matrix.sh BUILD_DIRECTORY {smoke|full}" >&2
  exit 2
fi
native=$(realpath -- "$1")
stage=$2
case "$stage" in
  smoke) cases=(fft_a_md2 pci_bridge32_a_md1); reps=1 ;;
  full) cases=(des_perf_b_md1 des_perf_b_md2 edit_dist_1_md1 edit_dist_a_md2 fft_2_md2 fft_a_md2 fft_a_md3 pci_bridge32_a_md1); reps=3 ;;
  *) echo 'Select smoke or full.' >&2; exit 2 ;;
esac
versions=(B0 B1 B2 B3)
for version in "${versions[@]}"; do test -x "$native/bin/$version"; done
mkdir "$native/$stage"
export OMP_NUM_THREADS=1
for case_id in "${cases[@]}"; do
  inputs="$native/benchmarks/$case_id"
  for (( rep=0; rep<reps; ++rep )); do
    for (( i=0; i<4; ++i )); do
      version=${versions[$(( (i+rep)%4 ))]}
      result="$native/$stage/$case_id/$version/$((rep+1))"
      mkdir -p "$result"
      cd "$result"
      sha256sum "$inputs/"{tech.lef,cells_modified.lef,placed.def,placement.constraints} > inputs.sha256
      rc=0
      /usr/bin/time -f '%e' -o wall.txt timeout 180 "$native/bin/$version" \
        -tech_lef "$inputs/tech.lef" \
        -cell_lef "$inputs/cells_modified.lef" \
        -input_def "$inputs/placed.def" \
        -placement_constraints "$inputs/placement.constraints" \
        -output_def "$result/legalized.def" > run.log 2>&1 || rc=$?
      printf '%s\n' "$rc" > exit-code.txt
      printf '%s %s #%s: exit=%s wall=%s\n' "$case_id" "$version" "$((rep+1))" "$rc" "$(cat wall.txt)"
    done
  done
done
