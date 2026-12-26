"""Deterministically rank bounded follow-up research from prior experiment evidence.

The engine proposes a next experiment; it does not execute experiments, change code,
or authorize integration. Scores are transparent policy heuristics, not probabilities.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

_POLICY_VERSION = "1.0"
_WEIGHTS = {
    "knowledge_value": 0.30,
    "evidence_gap": 0.25,
    "falsifiability": 0.20,
    "feasibility": 0.15,
    "resource_efficiency": 0.10,
}

_CANDIDATES = (
    {
        "id": "pvsnp_independent_solver_and_certificates",
        "title": "Independently verify bounded pigeonhole UNSAT results",
        "track": "pvsnp",
        "scores": {
            "knowledge_value": 1.00,
            "evidence_gap": 1.00,
            "falsifiability": 1.00,
            "feasibility": 0.70,
            "resource_efficiency": 0.75,
        },
        "question": "Do independently implemented solving and certificate checking confirm the current bounded DPLL UNSAT classifications?",
        "hypothesis": "An independent solver agrees with DPLL on every declared instance and an independent checker accepts each emitted UNSAT certificate.",
        "falsification_conditions": [
            "The independent solver returns SAT for any instance classified UNSAT by DPLL.",
            "The independent solver returns UNKNOWN or times out within the preregistered budget.",
            "A generated UNSAT certificate is rejected or cannot be checked independently.",
            "The two implementations disagree after confirming identical canonical CNF inputs.",
        ],
        "method": [
            "Freeze and hash the exact CNF instances and source revision.",
            "Add a separately implemented or independently maintained SAT solver adapter.",
            "Emit a standard proof certificate where supported and validate it with a separate checker.",
            "Record SAT/UNSAT/UNKNOWN, resource usage, solver versions, and certificate digests per instance.",
        ],
        "limitations": [
            "Finite pigeonhole instances only; no implication for P versus NP.",
            "Solver agreement is not a mathematical proof unless the certificate checker and proof format are independently trusted.",
            "Timeouts and unsupported proof formats must be reported as inconclusive, not as UNSAT.",
        ],
        "estimated_cost": "medium",
    },
    {
        "id": "maxcut_preregistered_multiseed",
        "title": "Run a preregistered multi-seed Max-Cut comparison with matched budgets",
        "track": "maxcut",
        "scores": {
            "knowledge_value": 0.90,
            "evidence_gap": 0.90,
            "falsifiability": 0.95,
            "feasibility": 0.85,
            "resource_efficiency": 0.80,
        },
        "question": "Does either heuristic retain a lower relative gap across a preregistered set of graph instances when evaluation budgets are matched?",
        "hypothesis": "The apparent advantage observed in the initial single-seed sample persists across the preregistered graph families and seeds under matched evaluation budgets.",
        "falsification_conditions": [
            "The direction of the paired aggregate effect reverses across the preregistered sample.",
            "The confidence interval for the paired effect includes zero under the declared analysis.",
            "The result changes materially when evaluation budgets are equalized.",
            "The apparent advantage is confined to one graph family or a small subset of seeds.",
        ],
        "method": [
            "Predeclare seeds, graph families, graph sizes, stopping budgets, and primary metric before running.",
            "Use identical instances for both algorithms and equalize objective-evaluation budgets.",
            "Retain per-instance scores and report paired differences, dispersion, and uncertainty intervals.",
            "Use exact enumeration only where the declared graph size makes it feasible.",
        ],
        "limitations": [
            "Conclusions remain limited to the sampled graph families and budgets.",
            "Heuristic performance does not establish universal algorithm superiority or asymptotic complexity.",
            "Exact references may be infeasible for larger graph sizes.",
        ],
        "estimated_cost": "medium",
    },
)


def _weighted_score(scores: dict[str, float]) -> tuple[float, dict[str, float]]:
    contributions = {name: round(_WEIGHTS[name] * scores[name], 4) for name in _WEIGHTS}
    return round(sum(contributions.values()), 4), contributions


def _canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _validate_report(report: dict[str, Any]) -> None:
    if not isinstance(report, dict):
        raise ValueError("experiment report must be a JSON object")
    experiments = report.get("experiments")
    analyses = report.get("dialectical_analyses")
    if not isinstance(experiments, dict) or not experiments:
        raise ValueError("experiment report must contain embedded experiments")
    if not isinstance(analyses, dict) or not analyses:
        raise ValueError("experiment report must contain dialectical_analyses")
    if set(analyses) != set(experiments):
        raise ValueError("dialectical analysis tracks must match embedded experiment tracks")
    if any(not isinstance(value, dict) for value in analyses.values()):
        raise ValueError("each dialectical analysis must be a JSON object")
    digest = report.get("evidence_digest_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ValueError("experiment report must contain a 64-character lowercase SHA-256 digest")
    if _canonical_digest(experiments) != digest:
        raise ValueError("experiment evidence digest does not match embedded experiments")


def plan_next_research(report: dict[str, Any]) -> dict[str, Any]:
    """Return a deterministic, auditable next-experiment proposal."""
    _validate_report(report)
    analyses = report["dialectical_analyses"]
    candidates: list[dict[str, Any]] = []

    for template in _CANDIDATES:
        if template["track"] not in analyses:
            continue
        score, contributions = _weighted_score(template["scores"])
        candidates.append({
            **template,
            "priority_score": score,
            "score_contributions": contributions,
            "score_weights": dict(_WEIGHTS),
            "selection_basis": (
                "The prior run contains this track and exposes a specific evidence gap; "
                "the score applies the published deterministic policy."
            ),
        })

    if not candidates:
        raise ValueError("no supported follow-up candidate matches the report tracks")

    candidates.sort(key=lambda item: (-item["priority_score"], item["id"]))
    selected = candidates[0]
    prior_outcomes = {
        name: value.get("observed_empirical_outcome", "not_recorded")
        for name, value in analyses.items()
    }
    return {
        "schema_version": "1.0",
        "policy_version": _POLICY_VERSION,
        "decision_type": "human_review_required_research_proposal",
        "source_experiment": {
            "study": report.get("study", "unspecified"),
            "track": report.get("track", "unspecified"),
            "seed": report.get("seed"),
            "evidence_digest_sha256": report["evidence_digest_sha256"],
            "observed_outcomes": prior_outcomes,
        },
        "selection_policy": {
            "description": "Weighted heuristic ranking; deterministic and transparent; not a probability or proof.",
            "weights": dict(_WEIGHTS),
            "tie_break": "lexicographic candidate id",
        },
        "selected_candidate": selected,
        "alternatives": candidates[1:],
        "required_before_execution": [
            "Owner or authorized reviewer approves the proposal and resource budget.",
            "Freeze the experiment specification, inputs, seeds, and analysis plan before execution.",
            "Use an isolated run with no repository write, merge, deployment, or external communication permissions.",
        ],
        "governance": {
            "executes_experiment": False,
            "modifies_source_code": False,
            "opens_pull_request": False,
            "may_merge_or_deploy": False,
            "owner_approval_required": True,
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Select and justify a bounded next HYPERVERSAL research experiment.")
    parser.add_argument("--input", type=Path, required=True, help="Prior dialectical experiment JSON")
    parser.add_argument("--output", type=Path, default=Path("research/plans/next-experiment.json"))
    args = parser.parse_args(argv)
    try:
        with args.input.open("r", encoding="utf-8") as handle:
            report = json.load(handle)
        plan = plan_next_research(report)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        rendered = json.dumps(plan, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"hv5-research-decide: error: {exc}\n")
    print(json.dumps({
        "output": str(args.output),
        "selected_candidate": plan["selected_candidate"]["id"],
        "priority_score": plan["selected_candidate"]["priority_score"],
        "owner_approval_required": True,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
