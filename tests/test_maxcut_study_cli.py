import json
from hv5.research.maxcut_study import main


def test_study_cli_writes_json_report(tmp_path, capsys):
    target = tmp_path / "study.json"
    code = main(["--vertices", "8", "--instances", "2", "--seed", "5",
        "--annealing-iterations", "50", "--tabu-iterations", "30",
        "--output", str(target)])
    assert code == 0
    report = json.loads(target.read_text())
    assert report["study"] == "HYPERVERSAL Max-Cut exact-reference comparison"
    assert len(report["records"]) == 2
    assert "summary" in report
    assert capsys.readouterr().out
