import json
import pytest

from hv5.core.control import OwnerControl, StopActive
from hv5.research.integrated_cycle import run_integrated_cycle


def _request():
    return {
        "topic": "A bounded test of competing explanations",
        "domain": "interdisciplinary",
        "candidate_hypotheses": ["Hypothesis A predicts outcome one.", "Hypothesis B predicts outcome two."],
        "knowledge_records": [{
            "record_id": "K1", "title": "Example sourced observation",
            "claim": "A declared observation with limited scope.",
            "domain": "interdisciplinary", "epistemic_status": "observation",
            "source": {"kind": "dataset", "locator": "https://example.org/data", "accessed_at": "2026-12-23T00:00:00Z"},
            "limitations": ["Synthetic fixture; not a real-world measurement."]
        }]
    }


def test_integrated_cycle_combines_registry_knowledge_plan_and_critique(tmp_path):
    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    control.transition("RUNNING", token=token, reason="test")
    result = run_integrated_cycle(_request(), control=control, output_root=tmp_path / "runs")
    assert result["status"] == "completed"
    assert result["modules_catalogued"] >= 31
    assert result["knowledge_records"] == 1
    assert result["dialectical_review"] is True
    report = json.loads((tmp_path / "runs" / result["cycle_id"] / "report.json").read_text())
    assert report["publication_status"] == "not_published_owner_approval_required"
    assert report["philosophical_critique"]["overall_verdict"] == "undetermined_pending_evidence_and_human_review"
    assert (tmp_path / "runs" / result["cycle_id"] / "manifest.json").exists()


def test_integrated_cycle_refuses_when_stop_is_active(tmp_path):
    control = OwnerControl(tmp_path / "control")
    control.bootstrap()
    with pytest.raises(StopActive):
        run_integrated_cycle(_request(), control=control, output_root=tmp_path / "runs")
    assert not (tmp_path / "runs").exists()


def test_integrated_cycle_rejects_bad_world_scenarios(tmp_path):
    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    control.transition("RUNNING", token=token, reason="test")
    request = _request()
    request["world_scenarios"] = [{"bad": True}, {"bad": True}]
    with pytest.raises(ValueError, match="invalid scenarios"):
        run_integrated_cycle(request, control=control, output_root=tmp_path / "runs")

def test_integrated_cycle_audits_every_archived_run_without_claiming_unverified_data(tmp_path):
    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    control.transition("RUNNING", token=token, reason="test")
    archive_root = tmp_path / "daily"
    bad_run = archive_root / "legacy-run"
    bad_run.mkdir(parents=True)
    (bad_run / "manifest.json").write_text(json.dumps({"schema_version": "0.0"}))
    result = run_integrated_cycle(
        _request(), control=control, output_root=tmp_path / "runs",
        archive_root=archive_root,
    )
    report = json.loads((tmp_path / "runs" / result["cycle_id"] / "report.json").read_text())
    audit = report["historical_archive_audit"]
    assert audit["runs_discovered"] == 1
    assert audit["runs_verified"] == 0
    assert audit["runs_failed_or_unverified"] == 1
    assert audit["runs"][0]["verified"] is False
