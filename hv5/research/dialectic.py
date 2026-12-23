"""Deterministic dialectical analysis for competing, explicit claims.

This engine organizes supplied arguments and evidence. It does not invent evidence,
decide truth from rhetoric, or replace expert review.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


SIDES = {"thesis", "antithesis"}
EVIDENCE_STATUSES = {"supports", "contradicts", "contextualizes"}


@dataclass(frozen=True)
class Argument:
    argument_id: str
    side: str
    claim: str
    reasoning: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    description: str
    source: str
    method: str
    limitations: str


def analyze_case(data: Any) -> dict[str, Any]:
    """Validate a dialectical case and classify evidence coverage without scoring truth."""
    if not isinstance(data, dict):
        raise ValueError("case must be a JSON object")
    proposition = data.get("proposition")
    if not isinstance(proposition, str) or not proposition.strip():
        raise ValueError("proposition must be a non-empty string")
    scope = data.get("scope")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError("scope must be a non-empty string")
    raw_args = data.get("arguments")
    raw_evidence = data.get("evidence")
    if not isinstance(raw_args, list) or not isinstance(raw_evidence, list):
        raise ValueError("arguments and evidence must be arrays")

    evidence_by_id: dict[str, dict[str, Any]] = {}
    for item in raw_evidence:
        if not isinstance(item, dict):
            raise ValueError("each evidence item must be an object")
        eid = item.get("evidence_id")
        if not isinstance(eid, str) or not eid.strip() or eid in evidence_by_id:
            raise ValueError("evidence_id values must be unique non-empty strings")
        for field in ("description", "source", "method", "limitations"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"evidence {eid}: {field} must be a non-empty string")
        evidence_by_id[eid] = item

    arguments: list[dict[str, Any]] = []
    seen_arguments: set[str] = set()
    for item in raw_args:
        if not isinstance(item, dict):
            raise ValueError("each argument must be an object")
        aid = item.get("argument_id")
        if not isinstance(aid, str) or not aid.strip() or aid in seen_arguments:
            raise ValueError("argument_id values must be unique non-empty strings")
        seen_arguments.add(aid)
        if item.get("side") not in SIDES:
            raise ValueError(f"argument {aid}: side must be thesis or antithesis")
        for field in ("claim", "reasoning"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"argument {aid}: {field} must be a non-empty string")
        ids = item.get("evidence_ids")
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
            raise ValueError(f"argument {aid}: evidence_ids must be an array of strings")
        missing = sorted(set(ids) - evidence_by_id.keys())
        if missing:
            raise ValueError(f"argument {aid}: unknown evidence ids: {', '.join(missing)}")
        arguments.append(item)

    sides = {item["side"] for item in arguments}
    if sides != SIDES:
        raise ValueError("case must contain at least one thesis and one antithesis argument")

    coverage = []
    for side in ("thesis", "antithesis"):
        side_args = [item for item in arguments if item["side"] == side]
        refs = sorted({eid for item in side_args for eid in item["evidence_ids"]})
        coverage.append({
            "side": side,
            "argument_count": len(side_args),
            "evidence_ids": refs,
            "evidence_count": len(refs),
            "arguments_without_evidence": [item["argument_id"] for item in side_args if not item["evidence_ids"]],
        })

    # Evidence links are explicitly declared by the submitter; no automatic truth inference.
    links = []
    for item in arguments:
        links.append({
            "argument_id": item["argument_id"],
            "side": item["side"],
            "claim": item["claim"],
            "reasoning": item["reasoning"],
            "evidence": [
                {"evidence_id": eid, "description": evidence_by_id[eid]["description"],
                 "source": evidence_by_id[eid]["source"], "method": evidence_by_id[eid]["method"],
                 "limitations": evidence_by_id[eid]["limitations"]}
                for eid in item["evidence_ids"]
            ],
            "review_status": "requires_human_review",
        })

    gaps = []
    for item in arguments:
        if not item["evidence_ids"]:
            gaps.append({"type": "unsupported_argument", "argument_id": item["argument_id"],
                         "action": "provide traceable evidence or mark the argument as a hypothesis"})
    if any(not e["limitations"].strip() for e in evidence_by_id.values()):
        gaps.append({"type": "missing_limitations", "action": "document evidence limitations"})

    # A synthesis is deliberately a research agenda, not a compromise or truth verdict.
    return {
        "schema_version": "1.0",
        "method": "HYPERVERSAL dialectical analysis",
        "proposition": proposition,
        "scope": scope,
        "thesis_antithesis": coverage,
        "argument_evidence_map": links,
        "contradictions_to_test": data.get("contradictions_to_test", []),
        "falsification_plan": data.get("falsification_plan", []),
        "synthesis": {
            "status": "underdetermined",
            "statement": "No truth verdict is inferred from argument count or rhetoric. Resolve only after checking evidence and running discriminating tests.",
            "next_steps": [
                "check each source and method independently",
                "test the strongest discriminating predictions of both sides",
                "record negative and inconclusive outcomes",
                "request independent replication where feasible",
                "update the conclusion only when the stated acceptance criteria are met",
            ],
        },
        "gaps": gaps,
        "limitations": [
            "The engine validates structure and traceability, not the truth or quality of cited evidence.",
            "Evidence links are supplied by the author and require independent review.",
            "A dialectical synthesis is not necessarily a compromise; one side may be refuted, both may be incomplete, or the result may remain unresolved.",
            "This output is not a formal proof or an automated expert judgment.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a structured HYPERVERSAL dialectical analysis.")
    parser.add_argument("case", type=Path, help="JSON case with proposition, scope, arguments and evidence")
    parser.add_argument("--output", type=Path, help="write the analysis to this path")
    args = parser.parse_args(argv)
    try:
        result = analyze_case(json.loads(args.case.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered + "\\n")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
