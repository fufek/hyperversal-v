"""Deterministic descriptive analysis for CSV and JSON experiment data.

This module reports descriptive statistics and exploratory anomalies. It does
not infer causality, establish statistical significance, or certify proofs.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import statistics
from typing import Any, Iterable, Mapping, Sequence


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float, str)):
        if isinstance(value, str) and not value.strip():
            return None
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None
    return None


def _quantile(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _pearson(left: Sequence[float], right: Sequence[float]) -> float | None:
    if len(left) != len(right) or len(left) < 2:
        return None
    mean_x, mean_y = statistics.fmean(left), statistics.fmean(right)
    dx = [x - mean_x for x in left]
    dy = [y - mean_y for y in right]
    denom = math.sqrt(sum(x*x for x in dx) * sum(y*y for y in dy))
    if denom == 0:
        return None
    return sum(x*y for x, y in zip(dx, dy)) / denom


def analyze_records(records: Iterable[Mapping[str, Any]], *, iqr_factor: float = 1.5) -> dict:
    if not math.isfinite(iqr_factor) or iqr_factor <= 0:
        raise ValueError("iqr_factor must be finite and > 0")
    raw_rows = list(records)
    if not raw_rows:
        raise ValueError("dataset must contain at least one record")
    if any(not isinstance(row, Mapping) for row in raw_rows):
        raise ValueError("each record must be a mapping/object")
    rows = [dict(row) for row in raw_rows]
    columns = sorted({str(key) for row in rows for key in row})
    numeric: dict[str, list[float | None]] = {}
    summaries: dict[str, dict] = {}
    anomalies: list[dict] = []
    for column in columns:
        values = [_finite_number(row.get(column)) for row in rows]
        present = [v for v in values if v is not None]
        if len(present) == 0:
            continue
        numeric[column] = values
        q1, median, q3 = (_quantile(present, q) for q in (0.25, 0.5, 0.75))
        iqr = q3 - q1
        lower, upper = q1 - iqr_factor * iqr, q3 + iqr_factor * iqr
        outlier_rows = []
        if iqr > 0:
            for index, value in enumerate(values):
                if value is not None and (value < lower or value > upper):
                    item = {"row": index, "value": value}
                    outlier_rows.append(item)
                    anomalies.append({"column": column, **item, "rule": "1.5_iqr" if iqr_factor == 1.5 else "iqr"})
        summaries[column] = {
            "count": len(present),
            "missing_or_non_numeric": len(rows) - len(present),
            "min": min(present),
            "max": max(present),
            "mean": statistics.fmean(present),
            "median": median,
            "sample_stddev": statistics.stdev(present) if len(present) > 1 else None,
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "outliers": outlier_rows,
        }
    correlations = []
    numeric_names = sorted(numeric)
    for i, left_name in enumerate(numeric_names):
        for right_name in numeric_names[i + 1:]:
            pairs = [(a, b) for a, b in zip(numeric[left_name], numeric[right_name])
                     if a is not None and b is not None]
            coefficient = _pearson([p[0] for p in pairs], [p[1] for p in pairs])
            correlations.append({
                "left": left_name, "right": right_name,
                "paired_count": len(pairs), "pearson_r": coefficient,
            })
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    import hashlib
    return {
        "schema_version": "1.0",
        "kind": "exploratory-dataset-analysis",
        "row_count": len(rows),
        "columns": columns,
        "dataset_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "numeric_summary": summaries,
        "pairwise_correlations": correlations,
        "anomalies": anomalies,
        "limitations": [
            "IQR flags are exploratory outlier indicators, not proof of data error.",
            "Pearson correlation measures linear association, not causation.",
            "Missing and non-numeric values are excluded pairwise from numeric calculations.",
            "No statistical significance or multiple-testing correction is computed.",
            "This analysis cannot establish or refute a mathematical theorem.",
        ],
    }


def _load_records(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            records = data
        elif isinstance(data, dict) and isinstance(data.get("records"), list):
            records = data["records"]
        else:
            raise ValueError("JSON must be a list of objects or an object containing a records list")
        if not all(isinstance(row, dict) for row in records):
            raise ValueError("all records must be JSON objects")
        return records
    raise ValueError("input must be .csv or .json")


def analyze_file(input_path: str | Path, output_path: str | Path | None = None,
                 *, iqr_factor: float = 1.5) -> dict:
    source = Path(input_path)
    report = analyze_records(_load_records(source), iqr_factor=iqr_factor)
    report["source_file"] = source.name
    if output_path is not None:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
                          encoding="utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze HYPERVERSAL CSV/JSON experiment datasets")
    parser.add_argument("input", help="CSV file or JSON list/object with a records array")
    parser.add_argument("--output", default="research/analysis/data_analysis.json")
    parser.add_argument("--iqr-factor", type=float, default=1.5)
    args = parser.parse_args(argv)
    try:
        report = analyze_file(args.input, args.output, iqr_factor=args.iqr_factor)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"hv5-analyze: error: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
