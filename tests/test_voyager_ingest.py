import json
import subprocess
import sys

import pytest

from hv5.voyager.ingest import ingest_csv, numeric_summary


def test_csv_ingest_records_provenance_and_checksum(tmp_path):
    source = tmp_path / "measurements.csv"
    source.write_text("time,value,note\n0,1.5,ok\n1,2.5,ok\n2,,missing\n", encoding="utf-8")
    dataset = ingest_csv(
        source,
        source_url="https://example.org/public-dataset.csv",
        retrieved_at="2026-12-23T12:00:00Z",
        license_note="Public dataset; attribution retained",
        dataset_id="fixture-001",
    )
    assert dataset["row_count"] == 3
    assert len(dataset["sha256"]) == 64
    summary = numeric_summary(dataset)
    assert summary["value"]["count"] == 2
    assert summary["value"]["missing"] == 1
    assert summary["value"]["mean"] == 2.0
    assert "note" not in summary


def test_ingest_requires_provenance(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_text("x\n1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ingest_csv(source, source_url="file:///tmp/x", retrieved_at="now",
                   license_note="unknown", dataset_id="x")


def test_ingest_cli_archives_summary(tmp_path):
    source = tmp_path / "data.csv"
    source.write_text("sample,value\na,3\nb,5\n", encoding="utf-8")
    archive = tmp_path / "archive.jsonl"
    run = subprocess.run(
        [sys.executable, "-m", "hv5.voyager.cli", "ingest-csv", str(source),
         "--source-url", "https://example.org/data.csv",
         "--retrieved-at", "2026-12-23T12:00:00Z",
         "--license-note", "CC BY 4.0", "--dataset-id", "test-dataset",
         "--archive", str(archive)],
        check=False, capture_output=True, text=True,
    )
    assert run.returncode == 0, run.stderr
    report = json.loads(run.stdout)
    assert report["row_count"] == 2
    assert report["numeric_summary"]["value"]["mean"] == 4.0
    assert archive.exists()
