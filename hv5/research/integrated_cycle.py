"""Integrated, owner-gated HYPERVERSAL research cycle.

Combines the existing module registry, provenance-aware knowledge records,
research planning, counterfactual comparisons, dialectical analysis, and optional
bounded experiments. It never silently performs web retrieval or publishes data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from hv5.core.control import OwnerControl, StopActive
from hv5.core.modules import ModuleRegistry, MODULES
from hv5.research.alternative_worlds import compare_worlds
from hv5.research.dialectic import analyze_case
from hv5.research.dialectical_experiments import run_dialectical_experiments
from hv5.research.knowledge import validate_knowledge_record
from hv5.research.philosophical_critique import critique_case
from hv5.research.research_loop import build_research_plan\nfrom hv5.research.verify import verify_run


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _case_from_request(request: dict[str, Any]) -> dict[str, Any] | None:
    supplied = request.get("dialectical_case")
    if supplied is not None:
        return supplied
    hypotheses = request.get("candidate_hypotheses", [])
    if len(hypotheses) < 2:
        return None
    records = request.get("knowledge_records", [])
    evidence = [{
        "evidence_id": record["record_id"],
        "description": record["claim"],
        "source": record["source"]["locator"],
        "method": record["source"]["kind"],
        "limitations": "; ".join(record["limitations"]) or "Limitations not supplied.",
    } for record in records]
    evidence_ids = [record["record_id"] for record in records]
    return {
        "proposition": request["topic"],
        "scope": "Research hypotheses supplied to the integrated cycle; evidence links are provisional and require human review.",
        "arguments": [
            {"argument_id": f"H{i:03d}", "side": "thesis" if i == 1 else "antithesis",
             "claim": hypothesis, "reasoning": "Candidate hypothesis supplied for adversarial comparison.",
             "evidence_ids": evidence_ids}
            for i, hypothesis in enumerate(hypotheses[:2], 1)
        ],
        "evidence": evidence,
        "contradictions_to_test": hypotheses[:2],
        "falsification_plan": ["Predeclare a measurable prediction for each hypothesis.",
                               "Seek independent primary evidence and contradictory observations."],
    }


def run_integrated_cycle(
    request: dict[str, Any], *, control: OwnerControl,
    output_root: str | Path = "research/integrated-runs",
    run_experiments: bool = False,
) -> dict[str, Any]:
    """Run a bounded analysis cycle; STOP is checked before each stage."""
    control.assert_running()
    if not isinstance(request, dict):
        raise ValueError("request must be a JSON object")
    plan = build_research_plan(request)
    control.assert_running()

    records = request.get("knowledge_records", [])
    for index, record in enumerate(records):
        errors = validate_knowledge_record(record)
        if errors:
            raise ValueError(f"knowledge_records[{index}] invalid: {'; '.join(errors)}")

    registry = ModuleRegistry(MODULES)
    module_inventory = [{
        "unit_id": item.unit_id, "name": item.name, "status": item.status,
        "path": item.path, "dependencies": list(item.dependencies),
    } for item in registry._modules.values()]

    case = _case_from_request(request)
    dialectic = analyze_case(case) if case is not None else None
    control.assert_running()
    critique = critique_case(case) if case is not None else None

    world_comparison = None
    worlds = request.get("world_scenarios")
    if worlds is not None:
        if not isinstance(worlds, list) or len(worlds) != 2:
            raise ValueError("world_scenarios must contain exactly [baseline, alternative]")
        world_comparison = compare_worlds(worlds[0], worlds[1])

    experiments = None
    if run_experiments:
        control.assert_running()
        config = request.get("experiment_config", {})
        if not isinstance(config, dict):
            raise ValueError("experiment_config must be an object")
        experiments = run_dialectical_experiments(**config)
        control.assert_running()

    source_commit = request.get("source_commit", "not_supplied")
    report = {
        "schema_version": "1.0",
        "cycle_id": plan["attempt_id"] + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "completed" if not run_experiments or experiments is not None else "incomplete",
        "source_commit": source_commit,
        "input_sha256": plan["input_sha256"],
        "research_plan": plan,
        "knowledge_audit": {
            "records_received": len(records),
            "records_validated": len(records),
            "record_ids": [record["record_id"] for record in records],
            "epistemic_statuses": sorted({record["epistemic_status"] for record in records}),
            "note": "Schema/provenance fields validated; scientific truth and source contents were not independently verified.",
        },
        "module_inventory": module_inventory,\n        "historical_archive_audit": {\n            "archive_root": str(archive_path),\n            "runs_discovered": len(archived_runs),\n            "runs_verified": sum(item["verified"] for item in archived_runs),\n            "runs_failed_or_unverified": sum(not item["verified"] for item in archived_runs),\n            "runs": archived_runs,\n            "scope": "Existing archived runs were checked with hv5.research.verify.verify_run; successful checks cover manifest hashes and selected finite invariants, not theorem proofs or independent reproduction.",\n        },
        "dialectical_analysis": dialectic,
        "philosophical_critique": critique,
        "counterfactual_comparison": world_comparison,
        "bounded_experiments": experiments,
        "publication_status": "not_published_owner_approval_required",
        "consultation": {
            "status": "not_required" if case is None else "human_review_required",
            "questions_for_owner": [] if case is None else [
                "Are these the correct competing hypotheses and scope?",
                "Which evidence sources should be independently checked first?",
                "May the proposed experiments run within the configured resource budget?",
            ],
        },
        "epistemic_boundary": [
            "Research plans and proposed searches are not executed searches.",
            "A module registry entry is not proof that every module is operational.",
            "Philosophical critique produces questions, not findings or a truth verdict.",
            "Finite experiments do not establish universal algorithm rankings or resolve P versus NP.",
            "No private content is published; external publication requires explicit owner approval.",
        ],
    }
    control.assert_running()
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    destination = root / report["cycle_id"]
    destination.mkdir(exist_ok=False)
    payload = json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    report_path = destination / "report.json"
    with report_path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
        handle.flush()
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    manifest = {
        "cycle_id": report["cycle_id"], "report": "report.json",
        "report_sha256": digest, "input_sha256": report["input_sha256"],
        "status": report["status"], "publication_status": report["publication_status"],
    }
    with (destination / "manifest.json").open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    return {"cycle_id": report["cycle_id"], "status": report["status"],
            "report_path": str(report_path), "manifest_path": str(destination / "manifest.json"),
            "report_sha256": digest, "modules_catalogued": len(module_inventory),
            "knowledge_records": len(records), "questions": len(plan["questions"]),
            "dialectical_review": dialectic is not None, "experiments_run": run_experiments}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run an owner-gated integrated HYPERVERSAL research cycle.")
    parser.add_argument("request", type=Path, help="JSON request with topic and domain")
    parser.add_argument("--control-root", type=Path, default=Path(".hyperversal/control"))
    parser.add_argument("--output-root", type=Path, default=Path("research/integrated-runs"))
    parser.add_argument("--run-experiments", action="store_true", help="explicitly run bounded Max-Cut and P-vs-NP finite experiments")
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.request.read_text(encoding="utf-8"))
        result = run_integrated_cycle(request, control=OwnerControl(args.control_root),
                                      output_root=args.output_root, run_experiments=args.run_experiments)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, StopActive) as exc:
        parser.exit(2, f"hv5-integrated-research: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
