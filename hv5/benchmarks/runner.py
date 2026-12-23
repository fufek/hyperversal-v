"""Command-line runner for bounded real-problem benchmark evolution."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Sequence
from hv5.autonomy.controller import PromotionPolicy, run_evolution_cycle
from hv5.benchmarks.adapters import KnapsackAdapter, MaxCutAdapter, ParallelTemperingAdapter
from hv5.evolution.engine import EvolutionConfig
from hv5.problems.ising import IsingModel
from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut

def _demo_adapter(name: str):
    if name == "maxcut":
        edges = tuple((i, (i + 1) % 10, 1.0 + (i % 3) * 0.25) for i in range(10))
        edges += ((0, 5, 1.5), (2, 7, 0.75), (3, 8, 1.25))
        return MaxCutAdapter(MaxCut(10, edges, name="demo_maxcut"))
    if name == "knapsack":
        return KnapsackAdapter(Knapsack(
            (2, 5, 3, 7, 4, 6, 1, 8, 3, 5, 2, 4),
            (6.0, 12.0, 8.0, 16.0, 11.0, 13.0, 2.0, 18.0, 9.0, 12.0, 5.0, 10.0),
            24, name="demo_knapsack"))
    if name == "parallel-tempering":
        fields = (0.0,) * 12
        couplings = tuple((i, (i + 1) % 12, -1.0 if i % 2 == 0 else 0.8) for i in range(12))
        couplings += ((0, 6, 0.35), (2, 8, -0.4), (3, 9, 0.25))
        return ParallelTemperingAdapter(IsingModel(fields, couplings, name="demo_frustrated_ising"))
    raise ValueError(f"unknown benchmark family: {name}")

def run_benchmark(problem: str, *, seed: int = 42, output_dir: str | Path = "research/autonomy/benchmarks",
                  population_size: int = 6, generations: int = 5, evaluation_budget: int = 40):
    adapter = _demo_adapter(problem)
    if population_size < 2:
        raise ValueError("population_size must be >= 2")
    config = EvolutionConfig(population_size=population_size, generations=generations,
        elite_count=max(1, population_size // 3), evaluation_budget=evaluation_budget,
        mutation_probability=0.35)
    result = run_evolution_cycle(
        lambda h: adapter.evaluate(h.parameters, seed),
        lambda h: adapter.evaluate(h.parameters, seed + 10_000),
        profile_name=f"{problem}-demo", family=adapter.family,
        baseline=adapter.baseline_parameters, bounds=adapter.bounds, seed=seed,
        evolution_config=config,
        promotion_policy=PromotionPolicy(minimum_improvement=1e-9, require_quality_gate=True),
        quality_gate=lambda h: adapter.quality_gate(h.parameters, seed + 20_000),
        output_dir=output_dir)
    report = {"kind": "real-problem-benchmark-evolution", "problem": problem,
        "dataset": "built-in deterministic demonstration instance", "result": result.to_dict(),
        "search_seed": seed, "confirmation_seed": seed + 10_000,
        "quality_gate_seed": seed + 20_000,
        "objective_direction": "maximize adapter score (negative energy for Ising)",
        "note": "Classical heuristic benchmark on a built-in instance; not quantum hardware evidence."}
    target = Path(output_dir) / "runs" / f"{problem}-{seed}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run bounded HYPERVERSAL benchmark evolution")
    parser.add_argument("--problem", choices=("maxcut", "knapsack", "parallel-tempering"), required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default="research/autonomy/benchmarks")
    parser.add_argument("--population-size", type=int, default=6)
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--evaluation-budget", type=int, default=40)
    args = parser.parse_args(argv)
    try:
        report = run_benchmark(args.problem, seed=args.seed, output_dir=args.output_dir,
            population_size=args.population_size, generations=args.generations,
            evaluation_budget=args.evaluation_budget)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hv5-benchmark-evolve: error: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
