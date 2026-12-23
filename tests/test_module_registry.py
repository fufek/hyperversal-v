import json

import pytest

from hv5.core.modules import (
    MODULES,
    ModuleRegistry,
    ModuleSpec,
    validate_unit_report,
    write_unit_report,
)


def test_registry_contains_all_documented_units():
    registry = ModuleRegistry()
    assert len(registry.list()) == 39
    assert registry.get("A14").name == "Research verifier"
    assert registry.get("A29").name == "Global data ingestion and provenance"
    assert registry.get("A30").name == "Dialectical research engine"
    assert registry.get("A31").name == "Philosophical adversarial review"
    assert registry.get("A32").status == "backlog"
    assert registry.get("A33").status == "backlog"
    assert registry.get("A34").name == "Global knowledge ledger"
    assert registry.get("A35").name == "Alternative-world model registry"
    assert registry.get("A37").status == "experimental"
    assert registry.get("A37").path == "hv5/research/research_loop.py"
    assert registry.get("A39").name == "Evidence and reality adjudicator"


def test_registry_rejects_unknown_dependency():
    invalid = ModuleSpec("A01", "Core", "hv5/core", "core", ("A99",), "implemented", ())
    with pytest.raises(ValueError, match="unknown unit"):
        ModuleRegistry((invalid,))


def test_registry_rejects_dependency_cycle():
    a = ModuleSpec("A01", "A", "a", "a", ("A02",), "implemented", ())
    b = ModuleSpec("A02", "B", "b", "b", ("A01",), "implemented", ())
    with pytest.raises(ValueError, match="cycle"):
        ModuleRegistry((a, b))


def test_registry_rejects_duplicate_ids():
    duplicate = MODULES[0]
    with pytest.raises(ValueError, match="duplicate"):
        ModuleRegistry((duplicate, duplicate))


def valid_report():
    return {
        "schema_version": "1.0",
        "unit_id": "A14",
        "unit_version": "0.1.0",
        "status": "success",
        "source_commit": "a" * 40,
        "inputs": {},
        "configuration": {},
        "started_at": "2026-12-23T00:00:00Z",
        "finished_at": "2026-12-23T00:01:00Z",
        "outputs": [],
        "checks": [{"name": "hashes", "status": "passed"}],
        "limitations": ["finite invariants only"],
        "next_step": "Add independent reference checks",
        "evidence_level": "experiment",
    }


def test_valid_unit_report_passes():
    assert validate_unit_report(valid_report()) == []


def test_unit_report_rejects_claimed_theorem_proof():
    report = valid_report()
    report["evidence_level"] = "theorem_proved"
    errors = validate_unit_report(report)
    assert any("separately reviewed formal proof" in error for error in errors)


def test_unit_report_checks_expected_unit():
    errors = validate_unit_report(valid_report(), expected_unit_id="A20")
    assert any("must be A20" in error for error in errors)


def test_unit_report_rejects_failed_check_in_success_report():
    report = valid_report()
    report["checks"] = [{"name": "hashes", "status": "failed"}]
    assert any("cannot contain failed checks" in error for error in validate_unit_report(report))


def test_unit_report_writer_validates_and_preserves_existing_file(tmp_path):
    destination = tmp_path / "unit" / "report.json"
    written = write_unit_report(valid_report(), destination)
    assert written == destination
    assert json.loads(destination.read_text(encoding="utf-8"))["unit_id"] == "A14"
    with pytest.raises(FileExistsError):
        write_unit_report(valid_report(), destination)


def test_unit_report_writer_rejects_invalid_report(tmp_path):
    report = valid_report()
    report["source_commit"] = "not-a-commit"
    with pytest.raises(ValueError, match="source_commit"):
        write_unit_report(report, tmp_path / "report.json")
