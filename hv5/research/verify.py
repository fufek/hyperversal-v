"""Integrity and semantic verification for archived HYPERVERSAL research runs.

A passing report validates artifact integrity and selected finite-instance
invariants. It is not a formal proof checker or an independent reproduction.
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
_REQUIRED_DATASETS = {
    "p_vs_np.json",
    "maxcut.json",
    "finite_domain_checks.json",
}
_ALLOWED_FINITE_STATUSES = {
    "exact_finite_field_count_only",
    "exact_test_case_only",
    "finite_grid_diagnostic_only",
    "finite_lattice_invariance_check_only",
    "not_implemented",
}
_SCOPE = (
    "Verifies manifest SHA-256 integrity, JSON validity, required research tracks, "
    "and selected finite-result invariants. It does not verify theorem proofs, "
    "asymptotic claims, or independently reproduce computations."
)


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def _load_json(path: Path) -> Any:
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"cannot read valid JSON from {path.name}: {exc}") from exc


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _check_pvsnp(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        return ["p_vs_np.json must contain a records array"]
    records = data["records"]
    if not records:
        return ["p_vs_np.json records must not be empty"]
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            errors.append(f"p_vs_np record {index} must be an object")
            continue
        for field in ("satisfiable", "expected_satisfiable", "expectation_matches"):
            if not isinstance(row.get(field), bool):
                errors.append(f"p_vs_np record {index} has invalid {field}")
        if row.get("expectation_matches") is not True:
            errors.append(f"p_vs_np record {index} does not match expected classification")
        if isinstance(row.get("satisfiable"), bool) and isinstance(row.get("expected_satisfiable"), bool):
            if row["satisfiable"] != row["expected_satisfiable"]:
                errors.append(f"p_vs_np record {index} classification differs from expectation")
        for field in ("pigeons", "holes"):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                errors.append(f"p_vs_np record {index} has invalid {field}")
        for field in ("variables", "clauses", "decisions", "propagations", "conflicts"):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                errors.append(f"p_vs_np record {index} has invalid {field}")
        pigeons, holes = row.get("pigeons"), row.get("holes")
        expected = row.get("expected_satisfiable")
        if (isinstance(pigeons, int) and not isinstance(pigeons, bool) and pigeons > 0
                and isinstance(holes, int) and not isinstance(holes, bool) and holes > 0
                and isinstance(expected, bool)):
            if expected != (pigeons <= holes):
                errors.append(f"p_vs_np record {index} expectation conflicts with pigeonhole principle")
    return errors


def _check_maxcut(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        return ["maxcut.json must contain a records array"]
    records = data["records"]
    if not records:
        return ["maxcut.json records must not be empty"]
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            errors.append(f"maxcut record {index} must be an object")
            continue
        if not isinstance(row.get("instance"), str) or not row["instance"].strip():
            errors.append(f"maxcut record {index} has no instance identifier")
        for field in ("vertices", "edges"):
            value = row.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < (1 if field == "vertices" else 0):
                errors.append(f"maxcut record {index} has invalid {field}")
        optimum = row.get("exact_optimum")
        algorithms = row.get("algorithms")
        if not _is_number(optimum) or optimum < 0:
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
            for field, value in (("best_objective", objective), ("absolute_gap", absolute_gap),
                                 ("relative_gap", relative_gap)):
                if not _is_number(value) or value < 0:
                    errors.append(f"maxcut record {index} algorithm {name} has invalid {field}")
            hit = result.get("optimality_hit")
            if not isinstance(hit, bool):
                errors.append(f"maxcut record {index} algorithm {name} has invalid optimality_hit")
            if _is_number(objective) and objective >= 0:
                if objective > optimum + 1e-9:
                    errors.append(f"maxcut record {index} algorithm {name} exceeds exact optimum")
                expected_gap = abs(optimum - objective)
                if _is_number(absolute_gap) and not math.isclose(
                    absolute_gap, expected_gap, rel_tol=1e-9, abs_tol=1e-9
                ):
                    errors.append(f"maxcut record {index} algorithm {name} absolute gap is inconsistent")
                expected_relative = expected_gap / abs(optimum) if optimum else expected_gap
                if _is_number(relative_gap) and not math.isclose(
                    relative_gap, expected_relative, rel_tol=1e-9, abs_tol=1e-9
                ):
                    errors.append(f"maxcut record {index} algorithm {name} relative gap is inconsistent")
                if isinstance(hit, bool) and hit != math.isclose(
                    objective, optimum, rel_tol=1e-9, abs_tol=1e-9
                ):
                    errors.append(f"maxcut record {index} algorithm {name} optimality_hit is inconsistent")
    return errors


def _check_finite_domain(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["finite_domain_checks.json must contain an object"]
    required = {"bsd_finite_field", "hodge_test_case", "navier_stokes_diagnostic",
                "riemann", "yang_mills_u1"}
    missing = required - set(data)
    for track in sorted(missing):
        errors.append(f"finite-domain track is missing: {track}")
    for track, result in data.items():
        if not isinstance(result, dict):
            errors.append(f"finite-domain entry {track} must be an object")
            continue
        if result.get("status") not in _ALLOWED_FINITE_STATUSES:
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
            if not _is_number(value) or value < 0:
                errors.append(f"Navier-Stokes diagnostic {key} must be finite and non-negative")
    ym = data.get("yang_mills_u1")
    if isinstance(ym, dict):
        before = ym.get("wilson_action_before")
        after = ym.get("wilson_action_after_gauge_transform", ym.get("wilson_action_after"))
        flag = ym.get("gauge_invariant_within_tolerance")
        if not _is_number(before) or not _is_number(after):
            errors.append("Yang-Mills fixture Wilson actions must be finite")
        if not isinstance(flag, bool):
            errors.append("Yang-Mills fixture gauge-invariance flag must be boolean")
        elif flag is True and _is_number(before) and _is_number(after):
            if not math.isclose(before, after, rel_tol=1e-8, abs_tol=1e-8):
                errors.append("Yang-Mills gauge-invariance flag conflicts with recorded actions")
    return errors


def _failed_report(errors: list[str]) -> dict:
    return {
        "schema_version": "1.0",
        "kind": "research-run-verification",
        "verified": False,
        "checks": [],
        "errors": errors,
        "scope": _SCOPE,
    }


def verify_run(run_dir: str | Path) -> dict:
    """Verify a run directory using manifest hashes and known finite invariants."""
    root = Path(run_dir)
    if not root.is_dir():
        return _failed_report(["research run directory does not exist or is not a directory"])
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        return _failed_report(["manifest.json is missing or is not a regular file"])
    try:
        manifest = _load_json(manifest_path)
    except ValueError as exc:
        return _failed_report([str(exc)])

    errors: list[str] = []
    checks: list[dict] = []
    if not isinstance(manifest, dict):
        return _failed_report(["manifest.json must contain an object"])
    if manifest.get("schema_version") != "1.0":
        errors.append("manifest schema_version must be '1.0'")
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        errors.append("manifest run_id is required")
    source_commit = manifest.get("source_commit")
    if not isinstance(source_commit, str) or not _SHA256.fullmatch(source_commit):
        errors.append("manifest source_commit must be a 64-character lowercase SHA-256 commit")
    datasets = manifest.get("datasets_sha256")
    if not isinstance(datasets, dict) or not datasets:
        errors.append("manifest datasets_sha256 must be a non-empty object")
        datasets = {}
    missing_required = _REQUIRED_DATASETS - set(datasets)
    for filename in sorted(missing_required):
        errors.append(f"required research dataset is not listed: {filename}")

    validators = {
        "p_vs_np.json": _check_pvsnp,
        "maxcut.json": _check_maxcut,
        "finite_domain_checks.json": _check_finite_domain,
    }
    for filename, expected in sorted(datasets.items()):
        if not isinstance(filename, str) or Path(filename).name != filename or filename in (".", ".."):
            errors.append(f"unsafe dataset path in manifest: {filename!r}")
            continue
        if not isinstance(expected, str) or not _SHA256.fullmatch(expected):
            errors.append(f"invalid SHA-256 digest for {filename}")
            continue
        path = root / filename
        if path.is_symlink() or not path.is_file():
            errors.append(f"dataset file is missing or not a regular file: {filename}")
            checks.append({"file": filename, "integrity": "missing"})
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        integrity_ok = actual == expected
        check = {"file": filename, "integrity": "passed" if integrity_ok else "failed",
                 "expected_sha256": expected, "actual_sha256": actual}
        checks.append(check)
        if not integrity_ok:
            errors.append(f"SHA-256 mismatch for {filename}")
            continue
        try:
            data = _load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            check["semantic"] = "failed"
            continue
        validator = validators.get(filename)
        if validator is not None:
            semantic_errors = validator(data)
            check["semantic"] = "passed" if not semantic_errors else "failed"
            errors.extend(semantic_errors)
        else:
            check["semantic"] = "json_valid"

    return {
        "schema_version": "1.0",
        "kind": "research-run-verification",
        "run_id": run_id,
        "source_commit": source_commit,
        "verified": not errors,
        "checks": checks,
        "errors": errors,
        "scope": _SCOPE,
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
