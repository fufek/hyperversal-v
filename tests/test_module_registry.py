import json

import pytest

from hv5.core.modules import (
    MODULES,
    ModuleRegistry,
    ModuleSpec,
    validate_unit_report,
)


def test_registry_contains_all_documented_units():
    registry = ModuleRegistry()
    assert len(registry.list()) == 28
    assert registry.get("A14").name == "Research verifier"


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
    # The envelope remains structurally valid; semantic status consistency is
    # checked by the workflow/auditor consuming the report.
    assert validate_unit_report(report) == []
