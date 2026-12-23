from hv5.benchmarks.runner import main

def test_benchmark_cli_runs_and_writes_report(tmp_path, capsys):
    code = main(["--problem", "maxcut", "--seed", "5", "--output-dir", str(tmp_path),
        "--population-size", "4", "--generations", "2", "--evaluation-budget", "12"])
    assert code == 0
    assert '"real-problem-benchmark-evolution"' in capsys.readouterr().out
    assert (tmp_path / "runs" / "maxcut-5.json").exists()
