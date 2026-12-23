import json

from hv5.research.millennium.orchestrator import run_all


def test_orchestrator_executes_available_studies_and_marks_gaps():
    report = run_all(seed=11, pvsnp_max_pigeons=4, maxcut_vertices=6, maxcut_instances=1)
    assert report["execution_summary"]["executed_tracks"] == 2
    assert report["execution_summary"]["not_implemented_tracks"] == 4
    tracks = {row["track"]: row for row in report["tracks"]}
    assert tracks["p-vs-np"]["status"] == "executed_exploratory"
    assert tracks["riemann"]["status"] == "not_implemented"
    assert tracks["navier-stokes"]["status"] == "not_implemented"
    assert tracks["hodge"]["status"] == "not_implemented"
    assert tracks["birch-swinnerton-dyer"]["status"] == "not_implemented"
    assert tracks["yang-mills"]["status"] == "not_implemented"
    assert report["analysis"]["row_count"] == 4


def test_orchestrator_report_is_json_serializable():
    report = run_all(seed=7, pvsnp_max_pigeons=3, maxcut_vertices=5, maxcut_instances=1)
    assert json.loads(json.dumps(report))["kind"] == "millennium-compute-batch"
