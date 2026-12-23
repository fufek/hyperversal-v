import json

import pytest

from hv5.autonomy.runtime import AutonomousResearchRuntime


def test_runtime_executes_only_registered_tasks_and_audits(tmp_path):
    runtime = AutonomousResearchRuntime(
        audit_path=tmp_path / "audit.jsonl",
        owner_authorized=lambda: True,
        stop_requested=lambda: False,
        max_tasks_per_run=2,
    )
    runtime.register("sum", lambda payload: {"value": sum(payload["values"])})
    runtime.propose("task-1", "sum", {"values": [2, 3]})
    report = runtime.run()
    assert report["status"] == "completed"
    assert report["events"][0]["result"]["value"] == 5
    event = json.loads((tmp_path / "audit.jsonl").read_text().splitlines()[0])
    assert len(event["event_sha256"]) == 64


def test_stop_blocks_admission(tmp_path):
    runtime = AutonomousResearchRuntime(
        audit_path=tmp_path / "audit.jsonl",
        owner_authorized=lambda: True,
        stop_requested=lambda: True,
    )
    runtime.register("noop", lambda payload: {})
    runtime.propose("task-1", "noop", {})
    report = runtime.run()
    assert report["tasks_admitted"] == 0
    assert report["tasks_remaining"] == 1
    assert report["stop_reason"] == "owner_stop"


def test_missing_owner_authorization_blocks_work(tmp_path):
    runtime = AutonomousResearchRuntime(
        audit_path=tmp_path / "audit.jsonl",
        owner_authorized=lambda: False,
        stop_requested=lambda: False,
    )
    runtime.register("noop", lambda payload: {})
    runtime.propose("task-1", "noop", {})
    assert runtime.run()["stop_reason"] == "owner_authorization_missing"


def test_unregistered_or_duplicate_task_types_are_rejected(tmp_path):
    runtime = AutonomousResearchRuntime(
        audit_path=tmp_path / "audit.jsonl",
        owner_authorized=lambda: True,
        stop_requested=lambda: False,
    )
    with pytest.raises(ValueError):
        runtime.propose("x", "generated-code", {})
    runtime.register("noop", lambda payload: {})
    with pytest.raises(ValueError):
        runtime.register("noop", lambda payload: {})


def test_task_and_cost_budgets_are_enforced(tmp_path):
    runtime = AutonomousResearchRuntime(
        audit_path=tmp_path / "audit.jsonl",
        owner_authorized=lambda: True,
        stop_requested=lambda: False,
        max_tasks_per_run=1,
        max_cost_units_per_run=2,
    )
    runtime.register("work", lambda payload: {"ok": True})
    runtime.propose("a", "work", {}, cost_units=1)
    runtime.propose("b", "work", {}, cost_units=1)
    report = runtime.run()
    assert report["tasks_admitted"] == 1
    assert report["tasks_remaining"] == 1
    assert report["stop_reason"] == "task_budget_exhausted"
