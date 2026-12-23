"""Integrity and semantic verification for archived research runs.

This verifies stored artifacts against their manifest and checks selected
finite-result invariants. It does not certify mathematical proofs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any, Sequence


_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_FINITE_STATUSES = {
    "exact_finite_field_count_only",
    "exact_test_case_only",
    "finite_grid_diagnostic_only",
    "finite_lattice_invariance_check_only",
    "not_implemented",
}


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path.name}: {exc}") from exc


def _check_pvsnp(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        return ["p_vs_np.json must contain a records array"]
    if not data["records"]:
        errors.append("p_vs_np.json records must not be empty")
    for index, row in enumerate(data["records"]):
        if not isinstance(row, dict):
            errors.append(f"p_vs_np record {index} must be an object")
            continue
        if row.get("expectation_matches") is not True:
            errors.append(f"p_vs_np record {index} does not match expected classification")
        if row.get("satisfiable") is not row.get("expected_satisfiable"):
            errors.append(f"p_vs_np record {index} classification differs from expectation")
        for field in ("pigeons", "holes", "variables", "clauses", "decisions", "propagations", "conflicts"):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                errors.append(f"p_vs_np record {index} has invalid {field}")
    return errors


def _check_maxcut(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        return ["maxcut.json must contain a records array"]
    if not data["records"]:
        errors.append("maxcut.json records must not be empty")
    for index, row in enumerate(data["records"]):
        if not isinstance(row, dict):
            errors.append(f"maxcut record {index} must be an object")
            continue
        optimum = row.get("exact_optimum")
        algorithms = row.get("algorithms")
        if isinstance(optimum, bool) or not isinstance(optimum, (int, float)) or not math.isfinite(optimum):
            errors.append(f"maxcut record {index} has invalid exact_optimum")
            continue
        if not isinstance(algorithms, dict) or not algorithms:
            errors.append(f"maxcut record {index} has no algorithms")
            continue
        for name, result in algorithms.items():
            if not isinstance(result, dict):
                errors.append(f"maxcut record {index} algorithm {name} must be an object")
                continue
            objective = result.get("best_objective")
            absolute_gap = result.get("absolute_gap")
            relative_gap = result.get("relative_gap")
            for field, value in (("best_objective", objective), ("absolute_gap", absolute_gap), ("relative_gap", relative_gap)):
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    errors.append(f"maxcut record {index} algorithm {name} has invalid {field}")
            if isinstance(objective, (int, float)) and math.isfinite(objective):
                if objective > optimum + 1e-9:
                    errors.append(f"maxcut record {index} algorithm {name} exceeds exact optimum")
                expected_gap = abs(optimum - objective)
                if isinstance(absolute_gap, (int, float)) and math.isfinite(absolute_gap):
                    if not math.isclose(absolute_gap, expected_gap, rel_tol=1e-9, abs_tol=1e-9):
                        errors.append(f"maxcut record {index} algorithm {name} absolute gap is inconsistent")
                expected_relative = expected_gap / abs(optimum) if optimum else expected_gap
                if isinstance(relative_gap, (int, float)) and math.isfinite(relative_gap):
                    if not math.isclose(relative_gap, expected_relative, rel_tol=1e-9, abs_tol=1e-9):
                        errors.append(f"maxcut record {index} algorithm {name} relative gap is inconsistent")
    return errors


def _check_finite_domain(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["finite_domain_checks.json must contain an object"]
    for track, result in data.items():
        if not isinstance(result, dict):
            errors.append(f"finite-domain entry {track} must be an object")
            continue
        status = result.get("status")
        if status not in _ALLOWED_FINITE_STATUSES:
            errors.append(f"finite-domain entry {track} has unrecognized status")
    bsd = data.get("bsd_finite_field")
    if isinstance(bsd, dict):
        count = bsd.get("point_count_including_infinity")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            errors.append("BSD finite-field point count must be a positive integer")
    hodge = data.get("hodge_test_case")
    if isinstance(hodge, dict):
        if hodge.get("intersection") != 1:
            errors.append("Hodge fixture intersection does not match the recorded test case")
    ns = data.get("navier_stokes_diagnostic")
    if isinstance(ns, dict):
        for key in ("divergence_l2", "divergence_linf", "kinetic_energy_mean"):
            value = ns.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                errors.append(f"Navier-Stokes diagnostic {key} must be finite numeric data")
    ym = data.get("yang_mills_u1")
    if isinstance(ym, dict):
        before = ym.get("wilson_action_before")\n        after = ym.get("wilson_action_after_gauge_transform", ym.get("wilson_action_after"))
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (before, after)):
            errors.append("Yang-Mills fixture Wilson actions must be finite")
        elif ym.get("gauge_invariant_within_tolerance") is True and not math.isclose(before, after, rel_tol=1e-8, abs_tol=1e-8):
            errors.append("Yang-Mills gauge-invariance flag conflicts with recorded actions")
    return errors


def verify_run(run_dir: str | Path) -> dict:
    """Verify a run directory using manifest hashes and known finite invariants."""
    root = Path(run_dir)
    errors: list[str] = []
    checks: list[dict] = []
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        return {
            "schema_version": "1.0", "kind": "research-run-verification",
            "verified": False, "checks": [],
            "errors": ["manifest.json is missing"],
            "scope": "Artifact integrity and finite-result consistency only; not a mathematical proof.",
        }
    try:
        manifest = _load_json(manifest_path)
    except ValueError as exc:
        return {
            "schema_version": "1.0", "kind": "research-run-verification",
            "verified": False, "checks": [], "errors": [str(exc)],
            "scope": "Artifact integrity and finite-result consistency only; not a mathematical proof.",
        }
    if not isinstance(manifest, dict):
        errors.append("manifest.json must contain an object")
        manifest = {}
    if not isinstance(manifest.get("run_id"), str) or not manifest["run_id"].strip():
        errors.append("manifest run_id is required")
    if not isinstance(manifest.get("source_commit"), str) or not manifest["source_commit"].strip():
        errors.append("manifest source_commit is required")
    datasets = manifest.get("datasets_sha256")
    if not isinstance(datasets, dict) or not datasets:
        errors.append("manifest datasets_sha256 must be a non-empty object")
        datasets = {}

    for filename, expected in sorted(datasets.items()):
        # Manifest entries are deliberately restricted to simple filenames.
        if not isinstance(filename, str) or Path(filename).name != filename or filename in (".", ".."):
            errors.append(f"unsafe dataset path in manifest: {filename!r}")
            continue
        if not isinstance(expected, str) or not _SHA256.fullmatch(expected):
            errors.append(f"invalid SHA-256 digest for {filename}")
            continue
        path = root / filename
        if not path.is_file():
            errors.append(f"dataset file is missing: {filename}")
            checks.append({"file": filename, "integrity": "missing"})
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        integrity_ok = actual == expected
        checks.append({"file": filename, "integrity": "passed" if integrity_ok else "failed",
                       "expected_sha256": expected, "actual_sha256": actual})
        if not integrity_ok:
            errors.append(f"SHA-256 mismatch for {filename}")
            continue
        try:
            data = _load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        validators = {
            "p_vs_np.json": _check_pvsnp,
            "maxcut.json": _check_maxcut,
            "finite_domain_checks.json": _check_finite_domain,
        }
        validator = validators.get(filename)
        if validator is not None:
            semantic_errors = validator(data)
            checks[-1]["semantic"] = "passed" if not semantic_errors else "failed"
            errors.extend(semantic_errors)
        else:
            checks[-1]["semantic"] = "json_valid"

    return {
        "schema_version": "1.0",
        "kind": "research-run-verification",
        "run_id": manifest.get("run_id"),
        "source_commit": manifest.get("source_commit"),
        "verified": not errors,
        "checks": checks,
        "errors": errors,
        "scope": (
            "Verifies manifest SHA-256 integrity, JSON validity, and selected finite-result invariants. "
            "It does not verify theorem proofs, asymptotic claims, or independently reproduce computations."
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a HYPERVERSAL archived research run")
    parser.add_argument("run_dir", help="Directory containing manifest.json and its listed datasets")
    parser.add_argument("--output", help="Optional path for the verification JSON report")
    args = parser.parse_args(argv)
    try:
        report = verify_run(args.run_dir)
        rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            target = Path(args.output)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hv5-verify: error: {exc}\n")
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
