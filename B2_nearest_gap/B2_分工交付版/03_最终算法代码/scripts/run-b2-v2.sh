#!/usr/bin/env bash
set -euo pipefail

project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if (( $# < 1 || $# > 2 )); then
  echo "Usage: bash scripts/run-b2-v2.sh CASE_DIRECTORY [RUN_DIRECTORY]" >&2
  exit 2
fi
case_dir=$(realpath -- "$1")
run_dir=${2:-"$project_dir/runs/b2-v2/$(basename "$case_dir")"}
mkdir -p -- "$run_dir"
run_dir=$(realpath -- "$run_dir")
for input in tech.lef cells_modified.lef placed.def placement.constraints; do
  test -s "$case_dir/$input" || { echo "Missing input: $case_dir/$input" >&2; exit 2; }
done
if [[ -e "$run_dir/legalized.def" ]]; then
  echo "Output already exists. Use a fresh run directory: $run_dir" >&2
  exit 2
fi
test -x "$project_dir/build/cada041-b2-v2"
(
  cd -- "$case_dir"
  sha256sum tech.lef cells_modified.lef placed.def placement.constraints
) > "$run_dir/inputs.sha256"
cd -- "$run_dir"
export OMP_NUM_THREADS=1
TIMEFORMAT='wall_seconds=%3R'
{ time "$project_dir/build/cada041-b2-v2" \
  -tech_lef "$case_dir/tech.lef" \
  -cell_lef "$case_dir/cells_modified.lef" \
  -input_def "$case_dir/placed.def" \
  -placement_constraints "$case_dir/placement.constraints" \
  -output_def "$run_dir/legalized.def"; } 2>&1 | tee "$run_dir/run.log"
test -s "$run_dir/legalized.def"
printf 'Output DEF: %s\n' "$run_dir/legalized.def"
