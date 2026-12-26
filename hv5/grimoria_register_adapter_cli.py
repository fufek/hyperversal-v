"""CLI dry-run exporter for the legacy Grimoria evidence register."""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .grimoria_register_adapter import adapt_register_csv
from .grimoria_relations import detect_relations, relations_to_json


def build_report(csv_text: str, *, imported_at: str) -> dict:
    sources, findings = adapt_register_csv(csv_text, imported_at=imported_at)
    relations = detect_relations(findings)
    return {
        "schema": "grimoria.register_adapter_report.v1",
        "mode": "dry_run",
        "source_count": len(sources),
        "finding_count": len(findings),
        "relation_count": len(relations),
        "relation_type_counts": {
            kind: sum(1 for relation in relations if relation.relation_type == kind)
            for kind in sorted({relation.relation_type for relation in relations})
        },
        "sources": [asdict(item) for item in sources],
        "findings": [asdict(item) for item in findings],
        "relations": json.loads(relations_to_json(relations)),
        "invariants": {
            "legacy_rows_mutated": False,
            "legacy_statuses_preserved_in_metadata": True,
            "new_findings_promoted_to_verified": False,
            "external_search_performed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--imported-at", default="unspecified-ci-import-time")
    args = parser.parse_args()
    report = build_report(args.input.read_text(encoding="utf-8"), imported_at=args.imported_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\\n",
        encoding="utf-8",
    )
    print(
        f"dry-run: {report['source_count']} sources, "
        f"{report['finding_count']} findings, {report['relation_count']} relations"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
