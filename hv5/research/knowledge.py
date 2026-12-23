"""Provenance-aware records for the HYPERVERSAL research knowledge ledger.

Records preserve claims and their epistemic status. Ingestion is not endorsement:
this module validates structure and provenance fields, not scientific truth.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

STATUSES = frozenset({"observation", "measurement", "published_result", "model", "hypothesis", "review", "negative_result"})
DOMAINS = frozenset({"physics", "biology", "mathematics", "computer_science", "chemistry", "earth_science", "interdisciplinary", "other"})


def validate_knowledge_record(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["record must be a JSON object"]
    for field in ("record_id", "title", "claim", "domain", "epistemic_status"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if data.get("domain") not in DOMAINS:
        errors.append("domain is not supported")
    if data.get("epistemic_status") not in STATUSES:
        errors.append("epistemic_status is not supported")
    source = data.get("source")
    if not isinstance(source, dict):
        errors.append("source must be an object")
    else:
        for field in ("kind", "locator", "accessed_at"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                errors.append(f"source.{field} must be a non-empty string")
    limitations = data.get("limitations")
    if not isinstance(limitations, list) or any(not isinstance(x, str) or not x.strip() for x in limitations):
        errors.append("limitations must be an array of non-empty strings")
    confidence = data.get("confidence")
    if confidence is not None and (isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1):
        errors.append("confidence must be a finite number between 0 and 1")
    if data.get("epistemic_status") in {"hypothesis", "model"} and not limitations:
        errors.append("hypotheses and models must declare limitations")
    return errors


def write_knowledge_record(data: dict[str, Any], destination: str | Path) -> Path:
    """Write one validated record to a new file; never overwrite prior evidence."""
    errors = validate_knowledge_record(data)
    if errors:
        raise ValueError("; ".join(errors))
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a provenance-aware HYPERVERSAL knowledge record.")
    parser.add_argument("record", type=Path)
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.record.read_text(encoding="utf-8"))
        errors = validate_knowledge_record(record)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        errors = [str(exc)]
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
