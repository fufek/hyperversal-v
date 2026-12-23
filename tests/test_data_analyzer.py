import json

import pytest

from hv5.analysis.dataset import analyze_records, analyze_file


def test_numeric_summary_and_outlier_detection():
    report = analyze_records([
        {"score": 1, "steps": 10},
        {"score": 2, "steps": 20},
        {"score": 3, "steps": 30},
        {"score": 4, "steps": 40},
        {"score": 100, "steps": 50},
    ])
    assert report["row_count"] == 5
    assert report["numeric_summary"]["score"]["median"] == 3
    assert report["numeric_summary"]["score"]["outliers"] == [{"row": 4, "value": 100.0}]


def test_pairwise_correlation():
    report = analyze_records([{"x": 1, "y": 2}, {"x": 2, "y": 4}, {"x": 3, "y": 6}])
    pair = report["pairwise_correlations"][0]
    assert pair["pearson_r"] == pytest.approx(1.0)


def test_missing_values_and_constant_column():
    report = analyze_records([{"x": 1, "constant": 7}, {"x": None, "constant": 7}, {"x": 3, "constant": 7}])
    assert report["numeric_summary"]["x"]["missing_or_non_numeric"] == 1
    assert report["pairwise_correlations"][0]["pearson_r"] is None


def test_deterministic_hash():
    rows = [{"v": 1}, {"v": 2}]
    assert analyze_records(rows)["dataset_sha256"] == analyze_records(rows)["dataset_sha256"]


def test_reject_empty_and_invalid_iqr():
    with pytest.raises(ValueError):
        analyze_records([])
    with pytest.raises(ValueError):
        analyze_records([{"x": 1}], iqr_factor=0)


def test_json_file_roundtrip(tmp_path):
    source = tmp_path / "input.json"
    target = tmp_path / "report.json"
    source.write_text(json.dumps({"records": [{"x": 1}, {"x": 2}]}))
    report = analyze_file(source, target)
    saved = json.loads(target.read_text())
    assert saved["dataset_sha256"] == report["dataset_sha256"]
    assert saved["row_count"] == 2


def test_reject_bad_json_shape(tmp_path):
    source = tmp_path / "bad.json"
    source.write_text(json.dumps({"data": []}))
    with pytest.raises(ValueError):
        analyze_file(source)


def test_csv_numeric_columns_are_parsed(tmp_path):
    source = tmp_path / "measurements.csv"
    source.write_text("method,score\\na,1.5\\nb,2.5\\n", encoding="utf-8")
    report = analyze_file(source)
    assert report["numeric_summary"]["score"]["mean"] == pytest.approx(2.0)
