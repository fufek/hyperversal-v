"""Local CSV ingestion with explicit provenance; no network access or telemetry assumptions."""
from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def ingest_csv(path: str | Path, *, source_url: str, retrieved_at: str,
               license_note: str, dataset_id: str) -> dict[str, Any]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    if not source_url.startswith(("https://", "http://")):
        raise ValueError("source_url must be an http(s) URL")
    if not retrieved_at.strip() or not license_note.strip() or not dataset_id.strip():
        raise ValueError("retrieved_at, license_note and dataset_id are required")
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if not reader.fieldnames or any(not name for name in reader.fieldnames):
        raise ValueError("CSV must have a non-empty header")
    rows = list(reader)
    if any(None in row for row in rows):
        raise ValueError("CSV contains rows with more fields than the header")
    if any(any(value is None for value in row.values()) for row in rows):
        raise ValueError("CSV contains rows with fewer fields than the header")
    return {
        "kind": "dataset_ingest",
        "scope": "ground_side_local_file",
        "dataset_id": dataset_id,
        "source_url": source_url,
        "source_host": urlparse(source_url).netloc,
        "retrieved_at": retrieved_at,
        "license_note": license_note,
        "file_name": source.name,
        "sha256": digest,
        "byte_count": len(raw),
        "row_count": len(rows),
        "columns": list(reader.fieldnames),
        "rows": rows,
    }


def numeric_summary(dataset: dict[str, Any]) -> dict[str, Any]:
    """Summarize columns whose every non-empty cell is a finite number."""
    rows = dataset.get("rows")
    columns = dataset.get("columns")
    if not isinstance(rows, list) or not isinstance(columns, list):
        raise ValueError("dataset must contain rows and columns")
    summary: dict[str, Any] = {}
    for column in columns:
        values: list[float] = []
        valid = True
        for row in rows:
            raw = row.get(column, "")
            if raw is None or str(raw).strip() == "":
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                valid = False
                break
            if not math.isfinite(value):
                valid = False
                break
            values.append(value)
        if valid and values:
            summary[column] = {
                "count": len(values),
                "missing": len(rows) - len(values),
                "min": min(values),
                "max": max(values),
                "mean": sum(values) / len(values),
            }
    return summary
