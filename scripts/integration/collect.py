"""Collect per-case acceptance results and median wall time."""
import csv
import hashlib
import json
import re
from pathlib import Path
from statistics import median
import sys
import hpwl

import importlib.util
spec = importlib.util.spec_from_file_location("check_placement", Path(__file__).with_name("check-placement.py"))
checker = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = checker
spec.loader.exec_module(checker)

native, stage, output = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
output.mkdir(parents=True, exist_ok=True)
records = []
expected_runs = 1 if stage == "smoke" else 3
for case_dir in sorted((native / stage).iterdir()):
    case = case_dir.name
    inputs = native / "benchmarks" / case
    base_hpwl, evaluate_hpwl = hpwl.model(inputs, checker)
    for version_dir in sorted(case_dir.iterdir()):
        results = []
        cache_hits = []
        dynamic_commits = []
        fallback_runs = 0
        for run in sorted(version_dir.iterdir()):
            log = (run / "run.log").read_text(errors="replace")
            wall = (run / "wall.txt").read_text().strip().splitlines()[-1]
            rc = int((run / "exit-code.txt").read_text().strip())
            def_file = run / "legalized.def"
            digest = hashlib.sha256(def_file.read_bytes()).hexdigest() if def_file.exists() else ""
            wrong_pg = re.search(r"number of wrong PG alignment = (\d+)", log)
            hits = re.search(r"\[B1 CACHE\] Hits = (\d+)", log)
            commits = re.search(r"\[B2\] feasible trials=\d+ verified commits=(\d+)", log)
            if hits:
                cache_hits.append(int(hits[1]))
            if commits:
                dynamic_commits.append(int(commits[1]))
            fallback_runs += int(bool(re.search(r"Start Legalizing (?:Dumb|Very Dumb)", log)))
            internal_pass = rc == 0 and "SUCCESS !!" in log and wrong_pg is not None and int(wrong_pg[1]) == 0
            results.append((def_file, digest, float(wall), internal_pass, rc))
        if len(results) != expected_runs:
            raise ValueError(f"{case}/{version_dir.name}: expected {expected_runs} runs, found {len(results)}")
        digest = results[0][1]
        stable = bool(digest) and all(item[1] == digest for item in results)
        metrics = {}
        error = ""
        placed_hpwl = None
        hpwl_error = ""
        if digest:
            try:
                metrics = checker.check(inputs, results[0][0])
            except (ValueError, AttributeError, KeyError, TypeError) as exc:
                error = str(exc)
            try:
                cells, _ = checker.components(results[0][0].read_text())
                placed_hpwl = evaluate_hpwl(cells)
            except (ValueError, KeyError) as exc:
                hpwl_error = str(exc)
        else:
            error = "Missing output DEF"
        info = metrics.get("displacement_row_heights", {})
        counts = metrics.get("counts", {})
        passed = stable and metrics.get("passes_scope", False) and all(r[3] for r in results)
        records.append({
            "case": case, "version": version_dir.name,
            "passed": passed, "runs": len(results),
            "median_wall_seconds": median(r[2] for r in results),
            "wall_samples": " ".join(str(r[2]) for r in results),
            "exit_codes": " ".join(str(r[4]) for r in results),
            "internal_pass": all(r[3] for r in results),
            "stable_def": stable, "def_sha256": digest,
            "b1_cache_hits": cache_hits[0] if cache_hits else None,
            "b2_verified_commits": dynamic_commits[0] if dynamic_commits else None,
            "fallback_runs": fallback_runs,
            "mean_move_h": info.get("average"), "max_move_h": info.get("max"),
            "above_limit": info.get("above_limit"),
            "initial_hpwl_um": base_hpwl,
            "placed_hpwl_um": placed_hpwl,
            "hpwl_change_pct": 100 * (placed_hpwl / base_hpwl - 1) if placed_hpwl is not None and base_hpwl else None,
            "hpwl_error": hpwl_error,
            **{f"mean_{h}h": info.get("average_by_height", {}).get(str(h)) for h in range(1, 5)},
            **{field: counts.get(field) for field in ("out_of_die", "off_row_or_site", "overlap_pairs", "fence_errors")},
            "checker_error": error,
        })
        (output / f"{case}-{version_dir.name}.json").write_text(json.dumps(metrics, indent=2) + "\n")
with (output / "results.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=records[0].keys())
    writer.writeheader()
    writer.writerows(records)
for row in records:
    print(row["case"], row["version"], row["passed"], row["median_wall_seconds"], row["mean_move_h"],
          " ".join(str(row[k]) for k in ("out_of_die", "off_row_or_site", "overlap_pairs", "fence_errors")),
          row["checker_error"])
if len(records) != (8 if stage == "smoke" else 32):
    raise ValueError("Incomplete experiment matrix")
