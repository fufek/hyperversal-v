"""Run one bounded, reproducible HYPERVERSAL autonomy demonstration cycle.

This built-in quadratic objective validates the automation pipeline. It is not
a claim that the system has evolved its own source code or optimized a real
scientific workload. Real evaluator adapters must be reviewed separately.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from hv5.autonomy.controller import PromotionPolicy, run_evolution_cycle
from hv5.evolution.engine import EvolutionConfig, Hypothesis


def _score(candidate: Hypothesis) -> float:
    x, y = candidate.parameters
    return -float((x - 7) ** 2 + (y - 3) ** 2)


def run_demo(output_dir: str | Path, seed: int = 0) -> dict:
    result = run_evolution_cycle(
        _score,
        _score,
        profile_name="quadratic-demo",
        family="quadratic_demo",
        baseline=(0, 0),
        bounds=((0, 10), (0, 10)),
        seed=seed,
        evolution_config=EvolutionConfig(
            population_size=10,
            generations=8,
            elite_count=2,
            evaluation_budget=80,
            mutation_probability=0.35,
        ),
        promotion_policy=PromotionPolicy(minimum_improvement=0.0, require_quality_gate=True),
        quality_gate=lambda candidate: (
            len(candidate.parameters) == 2
            and all(0 <= value <= 10 for value in candidate.parameters)
            and _score(candidate) > _score(Hypothesis("quadratic_demo", (0, 0)))
        ),
        output_dir=output_dir,
    )
    report = {
        "schema_version": "1.0",
        "kind": "bounded-autonomy-demo",
        "warning": "Synthetic quadratic demonstration only; not source-code self-modification or a real scientific benchmark.",
        "seed": seed,
        "result": result.to_dict(),
    }
    target = Path(output_dir) / "run_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    report = run_demo(args.output_dir, args.seed)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"]["promoted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
