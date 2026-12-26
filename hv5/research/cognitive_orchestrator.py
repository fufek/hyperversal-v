"""Bounded, deterministic cognitive-cycle orchestrator.

This coordinates supplied observations and hypotheses. It does not generate
semantic hypotheses, call an LLM, execute experiments, or grant authority.
All scores are caller-supplied policy inputs and are not probabilities.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

_SCHEMA_VERSION = "1.0"
_WEIGHTS = {
    "knowledge_value": 0.35,
    "falsifiability": 0.30,
    "feasibility": 0.20,
    "resource_efficiency": 0.15,
}
_REQUIRED_HYPOTHESIS_FIELDS = (
    "id", "question", "claim", "proposed_test",
    "falsification_conditions", "evidence_refs", "limitations", "scores",
)


def canonical_digest(value: Any) -> str:
    """SHA-256 of canonical JSON; rejects NaN and non-JSON values."""
    payload = json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _is_digest(value: Any) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_input(payload: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not isinstance(payload, dict) or payload.get("schema_version") != _SCHEMA_VERSION:
        raise ValueError("input must be an object with schema_version 1.0")
    if not _nonempty_string(payload.get("cycle_id")):
        raise ValueError("cycle_id must be a non-empty string")
    observation = payload.get("observation")
    if not isinstance(observation, dict):
        raise ValueError("observation must be an object")
    if not _nonempty_string(observation.get("id")) or not _nonempty_string(observation.get("summary")):
        raise ValueError("observation requires non-empty id and summary")
    evidence = observation.get("evidence")
    if not isinstance(evidence, list):
        raise ValueError("observation.evidence must be a list")
    evidence_ids: set[str] = set()
    for item in evidence:
        if not isinstance(item, dict) or not _nonempty_string(item.get("id")):
            raise ValueError("each evidence item requires a non-empty id")
        if item["id"] in evidence_ids:
            raise ValueError("duplicate evidence id")
        if not _is_digest(item.get("sha256")):
            raise ValueError("each evidence item requires a lowercase SHA-256 digest")
        evidence_ids.add(item["id"])

    hypotheses = payload.get("hypotheses")
    if not isinstance(hypotheses, list) or not hypotheses:
        raise ValueError("at least one hypothesis is required")
    ids: set[str] = set()
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict):
            raise ValueError("each hypothesis must be an object")
        for field in _REQUIRED_HYPOTHESIS_FIELDS:
            if field not in hypothesis:
                raise ValueError(f"hypothesis is missing required field: {field}")
        if not _nonempty_string(hypothesis["id"]) or hypothesis["id"] in ids:
            raise ValueError("hypothesis ids must be non-empty and unique")
        ids.add(hypothesis["id"])
        for field in ("question", "claim", "proposed_test"):
            if not _nonempty_string(hypothesis[field]):
                raise ValueError(f"hypothesis {hypothesis['id']} requires non-empty {field}")
        for field in ("falsification_conditions", "evidence_refs", "limitations"):
            value = hypothesis[field]
            if not isinstance(value, list) or any(not _nonempty_string(item) for item in value):
                raise ValueError(f"hypothesis {hypothesis['id']} field {field} must be a list of non-empty strings")
        scores = hypothesis["scores"]
        if not isinstance(scores, dict) or set(scores) != set(_WEIGHTS):
            raise ValueError(f"hypothesis {hypothesis['id']} scores must contain exactly {sorted(_WEIGHTS)}")
        for key, value in scores.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ValueError(f"hypothesis {hypothesis['id']} score {key} must be between 0 and 1")
    return observation, hypotheses


def _evaluate_hypothesis(hypothesis: dict[str, Any], evidence_ids: set[str]) -> dict[str, Any]:
    issues: list[str] = []
    refs = hypothesis["evidence_refs"]
    if not refs:
        issues.append("no_evidence_references")
    unknown = sorted(set(refs) - evidence_ids)
    if unknown:
        issues.append("unknown_evidence_references:" + ",".join(unknown))
    if not hypothesis["falsification_conditions"]:
        issues.append("no_falsification_conditions")
    if not hypothesis["limitations"]:
        issues.append("limitations_not_declared")
    score_parts = {
        key: round(_WEIGHTS[key] * hypothesis["scores"][key], 6)
        for key in _WEIGHTS
    }
    score = round(sum(score_parts.values()), 6)
    return {
        "hypothesis_id": hypothesis["id"],
        "status": "ELIGIBLE_FOR_REVIEW" if not issues else "INCONCLUSIVE",
        "issues": issues,
        "score": score,
        "score_contributions": score_parts,
        "score_weights": dict(_WEIGHTS),
        "question": hypothesis["question"],
        "claim": hypothesis["claim"],
        "proposed_test": hypothesis["proposed_test"],
        "falsification_conditions": list(hypothesis["falsification_conditions"]),
        "evidence_refs": list(refs),
        "limitations": list(hypothesis["limitations"]),
    }


def run_cognitive_cycle(payload: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one supplied observation/hypothesis batch and propose next work."""
    observation, hypotheses = _validate_input(payload)
    evidence_ids = {item["id"] for item in observation["evidence"]}
    evaluations = [_evaluate_hypothesis(item, evidence_ids) for item in hypotheses]
    eligible = [item for item in evaluations if item["status"] == "ELIGIBLE_FOR_REVIEW"]
    eligible.sort(key=lambda item: (-item["score"], item["hypothesis_id"]))
    selected = eligible[0] if eligible else None

    observation_digest = canonical_digest(observation)
    hypotheses_digest = canonical_digest(hypotheses)
    result: dict[str, Any] = {
        "schema_version": _SCHEMA_VERSION,
        "cycle_id": payload["cycle_id"],
        "cycle_type": "bounded_cognitive_review",
        "observation": {
            "id": observation["id"],
            "summary": observation["summary"],
            "digest_sha256": observation_digest,
            "evidence_count": len(observation["evidence"]),
        },
        "hypotheses_digest_sha256": hypotheses_digest,
        "evaluations": evaluations,
        "selected_hypothesis": selected,
        "reflection": {
            "eligible_count": len(eligible),
            "inconclusive_count": len(evaluations) - len(eligible),
            "next_questions": (
                [
                    "What independent evidence could challenge the selected claim?",
                    "Can the proposed test distinguish this claim from plausible alternatives?",
                    "Are the declared resource limits and evaluation criteria preregistered?",
                ] if selected else [
                    "Which missing evidence references can be independently verified?",
                    "How can at least one hypothesis be made falsifiable?",
                    "What limitations or alternative explanations remain unrecorded?",
                ]
            ),
        },
        "governance": {
            "generates_hypotheses": False,
            "calls_language_model": False,
            "executes_experiments": False,
            "writes_source_code": False,
            "changes_permissions": False,
            "activates_nodes": False,
            "merges_or_deploys": False,
            "owner_approval_required_before_external_action": True,
        },
        "interpretation": (
            "Eligibility means only that required review fields and evidence references "
            "are structurally present. Scores are caller-supplied heuristics, not probabilities, "
            "scientific validation, or permission to execute."
        ),
    }
    result["cycle_digest_sha256"] = canonical_digest(result)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one bounded HYPERVERSAL cognitive review cycle.")
    parser.add_argument("--input", type=Path, required=True, help="JSON observation and hypothesis batch")
    parser.add_argument("--output", type=Path, required=True, help="New JSON report path; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        with args.input.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        report = run_cognitive_cycle(payload)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\\n"
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"hv5-cognitive-cycle: error: {exc}\\n")
    print(json.dumps({
        "cycle_id": report["cycle_id"],
        "cycle_digest_sha256": report["cycle_digest_sha256"],
        "selected_hypothesis": (
            report["selected_hypothesis"]["hypothesis_id"]
            if report["selected_hypothesis"] else None
        ),
        "executes_experiments": False,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
