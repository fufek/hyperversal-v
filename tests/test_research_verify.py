import hashlib
import json

from hv5.research.verify import verify_run


def _write_run(tmp_path):
    pvsnp = {
        "records": [{
            "expectation_matches": True, "satisfiable": False,
            "expected_satisfiable": False, "pigeons": 2, "holes": 1,
            "variables": 2, "clauses": 3, "decisions": 0,
            "propagations": 2, "conflicts": 1,
        }]
    }
    maxcut = {
        "records": [{
            "instance": "fixture-1", "vertices": 3, "edges": 2,
            "exact_optimum": 5.0,
            "algorithms": {
                "tabu_search": {
                    "best_objective": 5.0, "absolute_gap": 0.0,
                    "relative_gap": 0.0, "optimality_hit": True,
                }
            },
        }]
    }
    finite = {
        "bsd_finite_field": {"status": "exact_finite_field_count_only", "point_count_including_infinity": 8},
        "hodge_test_case": {"status": "exact_test_case_only", "intersection": 1},
        "navier_stokes_diagnostic": {
            "status": "finite_grid_diagnostic_only", "divergence_l2": 0.0,
            "divergence_linf": 0.0, "kinetic_energy_mean": 2.5,
        },
        "riemann": {"status": "not_implemented"},
        "yang_mills_u1": {
            "status": "finite_lattice_invariance_check_only",
            "wilson_action_before": 1.0, "wilson_action_after_gauge_transform": 1.0,
            "gauge_invariant_within_tolerance": True,
        },
    }
    datasets = {
        "p_vs_np.json": pvsnp,
        "maxcut.json": maxcut,
        "finite_domain_checks.json": finite,
    }
    hashes = {}
    for filename, data in datasets.items():
        payload = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
        (tmp_path / filename).write_bytes(payload)
        hashes[filename] = hashlib.sha256(payload).hexdigest()
    manifest = {
        "schema_version": "1.0", "run_id": "test-run-001",
        "source_commit": "a" * 64, "datasets_sha256": hashes,
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path


def test_verifies_hashes_and_finite_invariants(tmp_path):
    report = verify_run(_write_run(tmp_path))
    assert report["verified"] is True
    assert len(report["checks"]) == 3
    assert all(check["integrity"] == "passed" for check in report["checks"])


def test_detects_tampered_dataset(tmp_path):
    root = _write_run(tmp_path)
    with (root / "p_vs_np.json").open("a", encoding="utf-8") as handle:
        handle.write(" ")
    report = verify_run(root)
    assert report["verified"] is False
    assert any("SHA-256 mismatch" in error for error in report["errors"])


def test_detects_semantic_inconsistency_even_with_updated_hash(tmp_path):
    root = _write_run(tmp_path)
    path = root / "maxcut.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["records"][0]["algorithms"]["tabu_search"]["best_objective"] = 6.0
    payload = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    path.write_bytes(payload)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["datasets_sha256"]["maxcut.json"] = hashlib.sha256(payload).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = verify_run(root)
    assert report["verified"] is False
    assert any("exceeds exact optimum" in error for error in report["errors"])


def test_rejects_path_traversal_in_manifest(tmp_path):
    root = _write_run(tmp_path)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["datasets_sha256"]["../outside.json"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = verify_run(root)
    assert report["verified"] is False
    assert any("unsafe dataset path" in error for error in report["errors"])


def test_missing_manifest_fails_closed(tmp_path):
    report = verify_run(tmp_path)
    assert report["verified"] is False
    assert report["errors"] == ["manifest.json is missing or is not a regular file"]


def test_rejects_missing_required_track_even_if_remaining_hashes_match(tmp_path):
    root = _write_run(tmp_path)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    del manifest["datasets_sha256"]["finite_domain_checks.json"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = verify_run(root)
    assert report["verified"] is False
    assert any("required research dataset is not listed" in error for error in report["errors"])


def test_rejects_pigeonhole_expectation_mismatch_even_with_valid_hash(tmp_path):
    root = _write_run(tmp_path)
    path = root / "p_vs_np.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["records"][0]["expected_satisfiable"] = True
    data["records"][0]["satisfiable"] = True
    data["records"][0]["expectation_matches"] = True
    payload = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    path.write_bytes(payload)
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["datasets_sha256"]["p_vs_np.json"] = hashlib.sha256(payload).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = verify_run(root)
    assert report["verified"] is False
    assert any("pigeonhole principle" in error for error in report["errors"])
