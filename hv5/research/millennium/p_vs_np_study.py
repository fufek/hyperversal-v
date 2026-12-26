"""Reproducible small-scale DPLL experiments on pigeonhole CNFs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from hv5.research.independent_sat import solve_with_certificate, verify_unsat_certificate
from hv5.research.millennium.sat import pigeonhole_cnf, solve_dpll
import hashlib


def run_study(min_pigeons: int = 2, max_pigeons: int = 7) -> dict:
    if min_pigeons < 2 or max_pigeons < min_pigeons or max_pigeons > 12:
        raise ValueError("require 2 <= min_pigeons <= max_pigeons <= 12")
    records = []
    for n in range(min_pigeons, max_pigeons + 1):
        cnf = pigeonhole_cnf(n)
        result = solve_dpll(cnf)
        independent = solve_with_certificate(cnf) if n <= 6 else None
        certificate = independent.certificate if independent is not None and not independent.satisfiable else None
        certificate_verified = (
            verify_unsat_certificate(cnf, certificate)
            if certificate is not None else None
        )
        certificate_digest = (
            hashlib.sha256(json.dumps(certificate, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
            if certificate is not None else None
        )
        records.append({
            "pigeons": n,
            "holes": n - 1,
            "variables": result.variables,
            "clauses": result.clauses,
            "literals": sum(map(len, cnf)),
            **result.as_dict(),
            "expected_satisfiable": False,
            "expectation_matches": not result.satisfiable,
            "independent_solver": {
                "ran": independent is not None,
                "satisfiable": independent.satisfiable if independent is not None else None,
                "decisions": independent.decisions if independent is not None else None,
                "propagations": independent.propagations if independent is not None else None,
                "certificate_verified": certificate_verified,
                "certificate_sha256": certificate_digest,
                "certificate": certificate,
            },
        })
    return {
        "study": "P vs NP exploratory DPLL study on pigeonhole formulas",
        "schema_version": "1.0",
        "solver": "primary deterministic DPLL (unit propagation, pure literal elimination, max-occurrence branching) plus independent shortest-clause DPLL cross-check for n <= 6",
        "range": {"min_pigeons": min_pigeons, "max_pigeons": max_pigeons},
        "records": records,
        "interpretation": "All generated instances are expected UNSAT by the pigeonhole principle. Finite solver statistics do not prove an asymptotic complexity lower bound.",
        "limitations": [
            "Small instances only; this implementation is not a production SAT solver.",
            "Independent decision-tree certificates are emitted and checked only for n <= 6; n = 7 and above remain primary-solver-only in this version.",
            "The certificate format is repository-specific and the solver/checker are separate code paths in one module, not a standardized proof system.",
            "DPLL node counts depend on branching and implementation.",
            "This experiment cannot settle P vs NP.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the P vs NP exploratory SAT study")
    parser.add_argument("--min-pigeons", type=int, default=2)
    parser.add_argument("--max-pigeons", type=int, default=7)
    parser.add_argument("--output", default="research/results/p_vs_np_pigeonhole_dpll.json")
    args = parser.parse_args(argv)
    try:
        report = run_study(args.min_pigeons, args.max_pigeons)
        if not all(row["expectation_matches"] for row in report["records"]):
            raise RuntimeError("solver disagreed with pigeonhole principle expectations")
        if not all(
            row["independent_solver"]["certificate_verified"] is True
            for row in report["records"] if row["pigeons"] <= 6
        ):
            raise RuntimeError("independent SAT certificate verification failed")
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"hv5-pvsnp-study: error: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
