from hv5.research.millennium.p_vs_np_study import run_study


def test_pvsnp_study_records_independent_solver_and_verified_certificates():
    report = run_study(2, 5)
    assert len(report["records"]) == 4
    for row in report["records"]:
        independent = row["independent_solver"]
        assert independent["ran"] is True
        assert independent["satisfiable"] is False
        assert independent["certificate_verified"] is True
        assert len(independent["certificate_sha256"]) == 64
        assert independent["certificate"]["kind"] in {"conflict", "branch"}


def test_pvsnp_study_marks_larger_instances_as_primary_only():
    report = run_study(7, 7)
    independent = report["records"][0]["independent_solver"]
    assert independent["ran"] is False
    assert independent["certificate_verified"] is None
