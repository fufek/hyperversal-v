from hv5.autonomy_demo import run_demo


def test_demo_writes_auditable_history_and_report(tmp_path):
    report = run_demo(tmp_path, seed=42)
    assert report["kind"] == "bounded-autonomy-demo"
    assert report["result"]["promoted"] is True
    assert (tmp_path / "run_report.json").is_file()
    assert list((tmp_path / "history").glob("*.json"))
    assert (tmp_path / "profiles" / "quadratic-demo.json").is_file()
