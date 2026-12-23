"""Reproducible Max-Cut comparison against exact optima on small graphs."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Sequence

from hv5.algorithms.simulated_annealing import simulated_annealing
from hv5.algorithms.tabu_search import tabu_search
from hv5.problems.maxcut import MaxCut


def make_instance(vertex_count: int, seed: int, edge_probability: float = 0.35) -> MaxCut:
    if vertex_count < 2:
        raise ValueError("vertex_count must be >= 2")
    if not 0 < edge_probability <= 1:
        raise ValueError("edge_probability must be in (0, 1]")
    rng = random.Random(seed)
    edges = []
    for left in range(vertex_count):
        for right in range(left + 1, vertex_count):
            if rng.random() <= edge_probability:
                edges.append((left, right, round(rng.uniform(0.25, 2.0), 3)))
    if not edges:
        edges.append((0, 1, 1.0))
    return MaxCut(vertex_count, tuple(edges), name=f"erdos_renyi_{vertex_count}_{seed}")


def run_study(
    *,
    vertex_count: int = 14,
    instances: int = 5,
    seed: int = 2026,
    annealing_iterations: int = 2_000,
    tabu_iterations: int = 400,
) -> dict:
    if vertex_count > 20:
        raise ValueError("exact-reference study is limited to 20 vertices")
    if instances < 1 or annealing_iterations < 1 or tabu_iterations < 1:
        raise ValueError("instances and iteration budgets must be positive")

    records = []
    for index in range(instances):
        instance_seed = seed + index
        problem = make_instance(vertex_count, instance_seed)
        _, optimum = problem.exact_solve(max_vertices=20)
        objective = lambda candidate, p=problem: p.evaluate(candidate).objective
        sa = simulated_annealing(
            objective, dimension=vertex_count,
            iterations=annealing_iterations, seed=instance_seed * 31 + 1,
        )
        tabu = tabu_search(
            objective, dimension=vertex_count,
            iterations=tabu_iterations, tenure=max(3, vertex_count // 2),
            seed=instance_seed * 31 + 2,
        )
        algorithms = {
            "simulated_annealing": sa.best_objective,
            "tabu_search": tabu.best_objective,
        }
        records.append({
            "instance": problem.name,
            "seed": instance_seed,
            "vertices": vertex_count,
            "edges": len(problem.edges),
            "exact_optimum": optimum.objective,
            "algorithms": {
                name: {
                    "best_objective": score,
                    "absolute_gap": max(0.0, optimum.objective - score),
                    "relative_gap": (
                        max(0.0, optimum.objective - score) / optimum.objective
                        if optimum.objective else 0.0
                    ),
                    "optimality_hit": score == optimum.objective,
                }
                for name, score in algorithms.items()
            },
            "evaluations": {
                "simulated_annealing": sa.evaluations,
                "tabu_search": tabu.evaluations,
            },
        })

    summaries = {}
    for name in ("simulated_annealing", "tabu_search"):
        values = [row["algorithms"][name]["relative_gap"] for row in records]
        summaries[name] = {
            "mean_relative_gap": sum(values) / len(values),
            "optimality_hits": sum(row["algorithms"][name]["optimality_hit"] for row in records),
            "instances": len(values),
        }
    return {
        "study": "HYPERVERSAL Max-Cut exact-reference comparison",
        "schema_version": "1.0",
        "method": "Weighted Erdos-Renyi graphs; exact enumeration reference; seeded SA and tabu search.",
        "configuration": {
            "vertex_count": vertex_count,
            "instances": instances,
            "seed": seed,
            "annealing_iterations": annealing_iterations,
            "tabu_iterations": tabu_iterations,
            "edge_probability": 0.35,
        },
        "summary": summaries,
        "records": records,
        "limitations": [
            "Small graphs only; exact enumeration is exponential.",
            "Random graph instances are a controlled benchmark, not a representative sample of all Max-Cut workloads.",
            "No claim of superiority over state-of-the-art solvers.",
            "Wall-clock runtime is intentionally not used as a quality metric in this deterministic report.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run exact-reference Max-Cut algorithm study")
    parser.add_argument("--vertices", type=int, default=14)
    parser.add_argument("--instances", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--annealing-iterations", type=int, default=2_000)
    parser.add_argument("--tabu-iterations", type=int, default=400)
    parser.add_argument("--output", default="research/results/maxcut_exact_reference.json")
    args = parser.parse_args(argv)
    try:
        report = run_study(
            vertex_count=args.vertices, instances=args.instances, seed=args.seed,
            annealing_iterations=args.annealing_iterations,
            tabu_iterations=args.tabu_iterations,
        )
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hv5-maxcut-study: error: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
