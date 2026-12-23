import json
import subprocess
import sys


def test_module_cli_simulate_and_verify(tmp_path):
    payload = tmp_path / "payload.txt"
    payload.write_text("test payload", encoding="utf-8")
    archive = tmp_path / "archive.jsonl"

    run = subprocess.run(
        [sys.executable, "-m", "hv5.voyager.cli", "simulate", str(payload),
         "--bandwidth-bps", "160", "--one-way-delay-s", "86400",
         "--archive", str(archive)],
        check=False, capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stderr
    report = json.loads(run.stdout)
    assert report["scope"] == "ground_side_simulation_only"
    assert report["complete"] is True
    assert report["total_bytes"] == len("test payload")

    verify = subprocess.run(
        [sys.executable, "-m", "hv5.voyager.cli", "verify", str(archive)],
        check=False, capture_output=True, text=True,
    )
    assert verify.returncode == 0, verify.stderr
    assert json.loads(verify.stdout)["valid"] is True
