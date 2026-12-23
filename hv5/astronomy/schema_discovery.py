"""Discover TAP_SCHEMA metadata without guessing science table names."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TAP_PROVIDERS = ("heasarc", "irsa", "eso")
TABLES_QUERY = (
    "SELECT TOP 1000 schema_name, table_name, table_type, description "
    "FROM TAP_SCHEMA.tables"
)
COLUMNS_QUERY = (
    "SELECT TOP 5000 table_name, column_name, datatype, arraysize, unit, ucd, utype, description "
    "FROM TAP_SCHEMA.columns"
)
SCIENCE_HINTS = ("observation", "obs", "source", "catalog", "spectrum", "image", "event", "target")


def _adapter(provider: str):
    if provider not in TAP_PROVIDERS:
        raise ValueError(f"unsupported TAP provider: {provider}")
    return importlib.import_module(f".{provider}", package=__package__)


def _rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    result = report.get("results")
    if not isinstance(result, list) or any(not isinstance(row, dict) for row in result):
        raise ValueError("TAP schema response did not contain a valid row list")
    return result


def discover_provider_schema(provider: str, *, max_records: int = 5000,
                             timeout: int = 60) -> dict[str, Any]:
    """Fetch standard TAP_SCHEMA table and column metadata for one archive."""
    if not 1 <= max_records <= 10000:
        raise ValueError("max_records must be between 1 and 10000")
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    adapter = _adapter(provider)
    tables_report = adapter.search(TABLES_QUERY, max_records=min(max_records, 1000), timeout=timeout)
    columns_report = adapter.search(COLUMNS_QUERY, max_records=max_records, timeout=timeout)
    tables = _rows(tables_report)
    columns = _rows(columns_report)

    by_table: dict[str, list[dict[str, Any]]] = {}
    for column in columns:
        table_name = str(column.get("table_name", ""))
        if table_name:
            by_table.setdefault(table_name.casefold(), []).append(column)

    catalog = []
    for table in tables:
        name = str(table.get("table_name", ""))
        searchable = " ".join(str(table.get(key, "")) for key in ("schema_name", "table_name", "description")).casefold()
        hints = [hint for hint in SCIENCE_HINTS if hint in searchable]
        catalog.append({
            "schema_name": table.get("schema_name"),
            "table_name": name,
            "table_type": table.get("table_type"),
            "description": table.get("description"),
            "science_search_hints": hints,
            "columns": by_table.get(name.casefold(), []),
        })

    result = {
        "schema_version": "1.0",
        "kind": "tap-archive-schema-discovery",
        "archive": provider,
        "endpoint": tables_report.get("provider"),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "queries": {"tables": TABLES_QUERY, "columns": COLUMNS_QUERY},
        "table_count": len(tables),
        "column_count": len(columns),
        "catalog": catalog,
        "limitations": [
            "TAP_SCHEMA metadata describes the service schema, not scientific validity or data quality.",
            "Science queries are not generated or executed by this discovery operation.",
            "Some services may restrict TAP_SCHEMA visibility or return provider-specific metadata.",
            "No observation products are downloaded or calibrated.",
        ],
    }
    canonical = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    result["manifest_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return result


def discover_schemas(providers: tuple[str, ...] = TAP_PROVIDERS, *,
                     max_records: int = 5000, timeout: int = 60) -> dict[str, Any]:
    selected = tuple(dict.fromkeys(providers))
    if not selected or set(selected) - set(TAP_PROVIDERS):
        raise ValueError("providers must be a non-empty subset of heasarc, irsa and eso")
    archives: dict[str, Any] = {}
    for provider in selected:
        try:
            archives[provider] = {"status": "success", **discover_provider_schema(
                provider, max_records=max_records, timeout=timeout)}
        except ModuleNotFoundError as exc:
            archives[provider] = {"status": "unavailable", "error": str(exc)}
        except Exception as exc:
            archives[provider] = {"status": "error", "error_type": type(exc).__name__, "error": str(exc)}
    summary = {
        "schema_version": "1.0",
        "kind": "hyperversal-tap-schema-discovery",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "archives": archives,
        "successful_archives": [name for name, value in archives.items() if value.get("status") == "success"],
        "limitations": [
            "Schema discovery is metadata inspection, not a science search.",
            "A table's presence does not imply that it contains the requested target or calibrated measurements.",
            "A human or reviewed query planner must inspect columns, units, UCDs and descriptions before science queries.",
        ],
    }
    canonical = json.dumps(summary, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    summary["manifest_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Discover TAP_SCHEMA tables and columns")
    parser.add_argument("--provider", action="append", choices=(*TAP_PROVIDERS, "all"))
    parser.add_argument("--max-records", type=int, default=5000)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    providers = tuple(TAP_PROVIDERS if not args.provider or "all" in args.provider else args.provider)
    report = discover_schemas(providers, max_records=args.max_records, timeout=args.timeout)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"Discovered schemas for {len(report['successful_archives'])}/{len(providers)} archives.")
    return 0 if report["successful_archives"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
