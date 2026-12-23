"""Run bounded research experiments and evaluate competing empirical hypotheses.

This layer orchestrates existing study implementations. It does not infer asymptotic
complexity results or upgrade finite observations into theorem claims.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

from hv5.research.dialectic import analyze_case
from hv5.research.maxcut_study import run_study as run_maxcut_study
from hv5.research.millennium.p_vs_np_study import run_study as run_pvsnp_study


def _canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _case(proposition: str, scope: str, thesis: str, antithesis: str,
          evidence_description: str, source: str, method: str, limitations: str,
          falsification_plan: list[str]) -> dict[str, Any]:
    return analyze_case({
        "proposition": proposition,
        "scope": scope,
        "arguments": [
            {"argument_id": "H1", "side": "thesis", "claim": thesis,
             "reasoning": "This is the predeclared empirical hypothesis to test.", "evidence_ids": ["E1"]},
            {"argument_id": "H2", "side": "antithesis", "claim": antithesis,
             "reasoning": "This is the competing empirical hypothesis to test.", "evidence_ids": ["E1"]},
        ],
        "evidence": [{
            "evidence_id": "E1", "description": evidence_description,
            "source": source, "method": method, "limitations": limitations,
        }],
        "contradictions_to_test": [thesis, antithesis],
        "falsification_plan": falsification_plan,
    })


def run_dialectical_experiments(
    *, track: str = "all", seed: int = 20261223,
    maxcut_vertices: int = 10, maxcut_instances: int = 4,
    annealing_iterations: int = 500, tabu_iterations: int = 150,
    min_pigeons: int = 2, max_pigeons: int = 7,
) -> dict[str, Any]:
    """Run selected finite studies and attach explicit competing hypotheses."""
    if track not in {"all", "maxcut", "pvsnp"}:
        raise ValueError("track must be all, maxcut, or pvsnp")
    experiments: dict[str, Any] = {}
    analyses: dict[str, Any] = {}

    if track in {"all", "maxcut"}:
        report = run_maxcut_study(
            vertex_count=maxcut_vertices, instances=maxcut_instances, seed=seed,
            annealing_iterations=annealing_iterations, tabu_iterations=tabu_iterations,
        )
        sa = report["summary"]["simulated_annealing"]["mean_relative_gap"]
        tabu = report["summary"]["tabu_search"]["mean_relative_gap"]
        if sa < tabu:
            observed = "simulated_annealing_lower_mean_gap"
        elif tabu < sa:
            observed = "tabu_search_lower_mean_gap"
        else:
            observed = "equal_mean_gap"
        case = _case(
            proposition="Which search method has the lower mean relative gap on this fixed Max-Cut sample?",
            scope=f"Seed {seed}; {maxcut_instances} weighted random graphs with {maxcut_vertices} vertices; declared iteration budgets.",
            thesis="Simulated annealing has a lower mean relative gap than tabu search on this sample.",
            antithesis="Tabu search has a lower mean relative gap than simulated annealing, or the two are tied, on this sample.",
            evidence_description="Exact-reference Max-Cut study report and per-instance records.",
            source="embedded_experiments.maxcut.report",
            method="Seeded weighted Erdos-Renyi instances; exact enumeration reference; paired algorithm scores.",
            limitations="Small random-graph sample; one seed family; algorithm iteration budgets differ; not representative of all Max-Cut workloads.",
            falsification_plan=[
                "Repeat over a preregistered set of independent seeds.",
                "Evaluate additional graph families and sizes where exact optima remain feasible.",
                "Compare equalized evaluation budgets and report per-instance distributions.",
            ],
        )
        experiments["maxcut"] = report
        analyses["maxcut"] = {
            "dialectical_case": case,
            "observed_empirical_outcome": observed,
            "metrics": {"simulated_annealing_mean_relative_gap": sa, "tabu_search_mean_relative_gap": tabu},
            "interpretation": "This outcome applies only to the declared finite sample; it does not establish universal algorithm superiority.",
        }

    if track in {"all", "pvsnp"}:
        report = run_pvsnp_study(min_pigeons=min_pigeons, max_pigeons=max_pigeons)
        matches = all(row["expectation_matches"] for row in report["records"])
        observed = "all_bounded_instances_match_expected_unsat" if matches else "at_least_one_bounded_instance_disagrees"
        case = _case(
            proposition="Does the DPLL implementation match the pigeonhole UNSAT expectation on every tested bounded instance?",
            scope=f"Pigeonhole formulas for {min_pigeons} through {max_pigeons} pigeons.",
            thesis="DPLL reports UNSAT for every tested pigeonhole instance, matching the known finite expectation.",
            antithesis="At least one tested pigeonhole instance disagrees with the expected UNSAT classification.",
            evidence_description="Bounded pigeonhole CNF DPLL study report, including solver outcomes and instance sizes.",
            source="embedded_experiments.pvsnp.report",
            method="Deterministic DPLL with unit propagation, pure literal elimination, and max-occurrence branching.",
            limitations="Finite instances only; no independently checked UNSAT proof certificates; solver node counts are implementation-dependent.",
            falsification_plan=[
                "Add an independent SAT solver and compare classifications.",
                "Emit proof certificates and validate them with an independent checker.",
                "Vary encodings and branching heuristics while retaining exact instance definitions.",
            ],
        )
        experiments["pvsnp"] = report
        analyses["pvsnp"] = {
            "dialectical_case": case,
            "observed_empirical_outcome": observed,
            "instances_tested": len(report["records"]),
            "all_expectations_matched": matches,
            "interpretation": "Agreement on finite SAT instances is not evidence of P != NP, P = NP, or an asymptotic lower bound.",
        }

    return {
        "schema_version": "1.0",
        "study": "HYPERVERSAL dialectical experiment orchestration",
        "track": track,
        "seed": seed,
        "experiments": experiments,
        "dialectical_analyses": analyses,
        "evidence_digest_sha256": _canonical_digest(experiments),
        "research_policy": [
            "Both competing empirical hypotheses are retained in every analysis.",
            "Observed outcomes are scoped to the executed finite instances and declared configuration.",
            "Negative, tied, and inconclusive outcomes must be preserved.",
            "No experiment in this workflow establishes an asymptotic complexity theorem or a universal algorithm ranking.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run HYPERVERSAL dialectical Max-Cut and P-vs-NP experiments.")
    parser.add_argument("--track", choices=("all", "maxcut", "pvsnp"), default="all")
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--maxcut-vertices", type=int, default=10)
    parser.add_argument("--maxcut-instances", type=int, default=4)
    parser.add_argument("--annealing-iterations", type=int, default=500)
    parser.add_argument("--tabu-iterations", type=int, default=150)
    parser.add_argument("--min-pigeons", type=int, default=2)
    parser.add_argument("--max-pigeons", type=int, default=7)
    parser.add_argument("--output", type=Path, default=Path("research/dialectics/experiment.json"))
    args = parser.parse_args(argv)
    try:
        report = run_dialectical_experiments(
            track=args.track, seed=args.seed, maxcut_vertices=args.maxcut_vertices,
            maxcut_instances=args.maxcut_instances,
            annealing_iterations=args.annealing_iterations, tabu_iterations=args.tabu_iterations,
            min_pigeons=args.min_pigeons, max_pigeons=args.max_pigeons,
        )
        rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hv5-dialectic-experiment: error: {exc}\n")
    print(json.dumps({
        "output": str(args.output),
        "track": report["track"],
        "evidence_digest_sha256": report["evidence_digest_sha256"],
        "observed_outcomes": {
            name: value["observed_empirical_outcome"]
            for name, value in report["dialectical_analyses"].items()
        },
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
