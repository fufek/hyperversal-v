"""Run the currently implemented Millennium research experiments together.

Tracks without a validated computational adapter are explicitly marked
not_implemented; this runner never fabricates a numerical result for them.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from hv5.analysis.dataset import analyze_records
from hv5.research.maxcut_study import run_study as run_maxcut_study
from hv5.research.millennium.p_vs_np_study import run_study as run_pvsnp_study
from hv5.research.millennium.registry import TRACKS


def run_all(*, seed: int = 2026, pvsnp_max_pigeons: int = 8,
            maxcut_vertices: int = 10, maxcut_instances: int = 3) -> dict:
    if pvsnp_max_pigeons < 2:
        raise ValueError("pvsnp_max_pigeons must be >= 2")
    if not 2 <= maxcut_vertices <= 20:
        raise ValueError("maxcut_vertices must be between 2 and 20")
    if maxcut_instances < 1:
        raise ValueError("maxcut_instances must be >= 1")

    pvsnp = run_pvsnp_study(2, pvsnp_max_pigeons)
    maxcut = run_maxcut_study(
        vertex_count=maxcut_vertices,
        instances=maxcut_instances,
        seed=seed,
        annealing_iterations=500,
        tabu_iterations=100,
    )
    implemented = {
        "p-vs-np": {
            "status": "executed_exploratory",
            "method": "DPLL on pigeonhole CNF",
            "records": pvsnp["records"],
            "limitations": pvsnp["limitations"],
        },
        "maxcut_reference": {
            "status": "executed_exploratory",
            "method": "Simulated Annealing and Tabu Search against exact enumeration",
            "summary": maxcut["summary"],
            "records": maxcut["records"],
            "limitations": maxcut["limitations"],
        },
    }

    tracks = []
    for track in TRACKS:
        if track.status == "solved":
            tracks.append({
                "track": track.key,
                "name": track.name,
                "status": "solved_reference_only",
                "note": "Recorded as solved historical reference; no new Millennium claim is made.",
            })
        elif track.key in implemented:
            item = implemented[track.key]
            tracks.append({
                "track": track.key,
                "name": track.name,
                "status": item["status"],
                "method": item["method"],
                "records": item["records"],
                "limitations": item["limitations"],
            })
        else:
            tracks.append({
                "track": track.key,
                "name": track.name,
                "status": "not_implemented",
                "note": "No validated domain-specific computational adapter is available yet. No result was fabricated.",
                "next_step": track.computational_focus,
                "proof_boundary": track.proof_boundary,
            })

    numeric_rows = []
    for row in pvsnp["records"]:
        numeric_rows.append({
            "track": "p-vs-np",
            "pigeons": row["pigeons"],
            "variables": row["variables"],
            "clauses": row["clauses"],
            "decisions": row["decisions"],
            "propagations": row["propagations"],
            "conflicts": row["conflicts"],
        })
    for row in maxcut["records"]:
        numeric_rows.append({
            "track": "maxcut-reference",
            "vertices": row["vertices"],
            "edges": row["edges"],
            "exact_optimum": row["exact_optimum"],
            "sa_gap": row["algorithms"]["simulated_annealing"]["relative_gap"],
            "tabu_gap": row["algorithms"]["tabu_search"]["relative_gap"],
            "sa_evaluations": row["evaluations"]["simulated_annealing"],
            "tabu_evaluations": row["evaluations"]["tabu_search"],
        })
    analysis = analyze_records(numeric_rows)
    return {
        "schema_version": "1.0",
        "kind": "millennium-compute-batch",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "execution_summary": {
            "open_tracks": 6,
            "executed_tracks": 2,
            "not_implemented_tracks": 4,
            "solved_reference_tracks": 1,
            "warning": "This batch executes exploratory computations only; it does not solve any Millennium Prize Problem.",
        },
        "tracks": tracks,
        "analysis": analysis,
        "method_reports": {
            "p_vs_np": pvsnp,
            "maxcut_exact_reference": maxcut,
        },
        "reproducibility": {
            "seed": seed,
            "source_of_truth": "Git commit and workflow artifact",
            "note": "Record the exact commit SHA, Python version, dependency lock, and artifact digest alongside every published run.",
        },
        "limitations": [
            "Only P vs NP exploratory SAT and a Max-Cut algorithm reference study execute in this batch.",
            "Riemann, Navier-Stokes, Hodge, BSD, and Yang-Mills need dedicated validated adapters before numerical results can be reported.",
            "A solved reference track is not counted among the six open problems.",
            "Descriptive data analysis is not a proof checker.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run all currently implemented HYPERVERSAL Millennium experiments")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--pvsnp-max-pigeons", type=int, default=8)
    parser.add_argument("--maxcut-vertices", type=int, default=10)
    parser.add_argument("--maxcut-instances", type=int, default=3)
    parser.add_argument("--output", default="research/results/millennium_compute_batch.json")
    args = parser.parse_args(argv)
    try:
        report = run_all(
            seed=args.seed,
            pvsnp_max_pigeons=args.pvsnp_max_pigeons,
            maxcut_vertices=args.maxcut_vertices,
            maxcut_instances=args.maxcut_instances,
        )
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
                          encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hv5-millennium-run: error: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
