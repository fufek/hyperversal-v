"""A traceable, bounded research-planning loop.

This first implementation autonomously derives research questions and search plans
from a topic and sourced knowledge records. It does not claim to execute external
searches, validate scientific truth, or discover facts. Every plan is explicitly
marked as planned, and is written to a unique file without overwriting history.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hv5.research.knowledge import validate_knowledge_record

DOMAINS = {"physics", "biology", "mathematics", "computer_science", "chemistry", "earth_science", "interdisciplinary", "other"}


def _slug(value: str) -> str:
    return "".join(char.lower() if char.isalnum() else "-" for char in value).strip("-")[:48] or "research"


def build_research_plan(request: Any) -> dict[str, Any]:
    if not isinstance(request, dict):
        raise ValueError("research request must be a JSON object")
    topic = request.get("topic")
    domain = request.get("domain")
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("topic must be a non-empty string")
    if domain not in DOMAINS:
        raise ValueError("domain is not supported")
    records = request.get("knowledge_records", [])
    if not isinstance(records, list):
        raise ValueError("knowledge_records must be an array")
    for index, record in enumerate(records):
        errors = validate_knowledge_record(record)
        if errors:
            raise ValueError(f"knowledge_records[{index}] is invalid: {'; '.join(errors)}")
    hypotheses = request.get("candidate_hypotheses", [])
    if not isinstance(hypotheses, list) or any(not isinstance(item, str) or not item.strip() for item in hypotheses):
        raise ValueError("candidate_hypotheses must be an array of non-empty strings")
    if len(set(hypotheses)) != len(hypotheses):
        raise ValueError("candidate_hypotheses must not contain duplicates")

    limitations = []
    for record in records:
        for limitation in record["limitations"]:
            if limitation not in limitations:
                limitations.append(limitation)
    unknowns = [
        f"What observations or measurements would independently test: {topic.strip()}?",
        f"Which competing explanations could account for the available evidence about {topic.strip()}?",
        f"What result would count against the leading explanation of {topic.strip()}?",
    ]
    if not records:
        unknowns.insert(0, f"What reliable primary sources and datasets exist for {topic.strip()}?")
    if limitations:
        unknowns.append(f"How can the following evidence limitations be reduced: {'; '.join(limitations[:3])}?")
    if len(hypotheses) > 1:
        unknowns.append("What observation would distinguish the competing candidate hypotheses?")
    search_queries = [
        f"{topic.strip()} {domain} review",
        f"{topic.strip()} {domain} primary data dataset",
        f"{topic.strip()} {domain} replication contradictory evidence",
    ]
    events = [
        {"event": "research_request_received", "detail": "Topic and domain validated."},
        {"event": "questions_generated", "count": len(unknowns), "method": "deterministic evidence-gap templates"},
        {"event": "search_plan_created", "count": len(search_queries), "detail": "Queries proposed; no external search executed."},
        {"event": "hypotheses_recorded", "count": len(hypotheses), "detail": "Candidate statements remain unverified."},
    ]
    canonical = json.dumps(
        {"topic": topic.strip(), "domain": domain, "knowledge_records": records, "candidate_hypotheses": hypotheses},
        sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    attempt_id = f"{_slug(topic)}-{digest[:12]}"
    return {
        "schema_version": "1.0",
        "attempt_id": attempt_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "planned_not_executed",
        "topic": topic.strip(),
        "domain": domain,
        "input_sha256": digest,
        "knowledge_record_ids": [record["record_id"] for record in records],
        "questions": [{"question_id": f"Q{i:03d}", "text": question, "status": "open"} for i, question in enumerate(unknowns, 1)],
        "search_plan": [{"query_id": f"S{i:03d}", "query": query, "status": "proposed_not_executed"} for i, query in enumerate(search_queries, 1)],
        "candidate_hypotheses": [
            {"hypothesis_id": f"H{i:03d}", "statement": statement, "status": "unverified",
             "required_test": "Specify a measurable prediction and a predeclared rejection criterion."}
            for i, statement in enumerate(hypotheses, 1)
        ],
        "evidence_gaps": limitations or ["No sourced knowledge records were supplied; retrieve primary evidence before assessing hypotheses."],
        "event_log": events,
        "next_action": "Execute approved source searches, archive exact source responses, then design discriminating tests.",
        "epistemic_boundary": (
            "This plan generates questions and proposed searches. It does not execute web searches, "
            "establish facts, endorse hypotheses, or claim a discovery."
        ),
    }


def write_research_plan(plan: dict[str, Any], destination: str | Path) -> Path:
    if not isinstance(plan, dict) or plan.get("status") != "planned_not_executed":
        raise ValueError("only a planned_not_executed research plan can be archived")
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(plan, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate and archive a traceable HYPERVERSAL research plan.")
    parser.add_argument("request", type=Path, help="JSON with topic, domain, and optional sourced knowledge_records/hypotheses")
    parser.add_argument("--output", type=Path, required=True, help="new archive path; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.request.read_text(encoding="utf-8"))
        plan = build_research_plan(request)
        path = write_research_plan(plan, args.output)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"archived": True, "path": str(path), "attempt_id": plan["attempt_id"], "status": plan["status"], "questions": len(plan["questions"]), "search_queries": len(plan["search_plan"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
