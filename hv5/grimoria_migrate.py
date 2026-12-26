"""Controlled, idempotent migration of Grimoria's transmission ledger.

Default mode is dry-run. Use --apply to append source/evidence records to a
ResearchMemory store. Original image binaries are never fabricated or replaced
with placeholders; legacy checksums remain evidence metadata until bytes are
independently imported and re-hashed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from hv5.grimoria_memory import ResearchMemory

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "data" / "grimoria" / "transmission_seed.json"
REGISTER_PATH = ROOT / "data" / "grimoria" / "transmission_register.csv"

SOURCE_SPECS = (
    {
        "source_id": "SRC-BL-HARLEY-2407",
        "title": "British Library catalogue and IIIF source for Harley MS 2407",
        "source_type": "institutional_catalogue_and_digital_surrogate",
        "repository": "British Library",
        "locator": "https://searcharchives.bl.uk/catalog/040-002048238",
        "rights": "Catalogue metadata and image rights are distinct; confirm image reuse terms.",
        "metadata": {
            "shelfmark": "Harley MS 2407",
            "image_uri": "https://bl.digirati.io/images/ark:/81055/vdc_100057740058.0x000028/full/1800,/0/default.jpg",
            "folio": "16v",
            "canvas": "c/40",
            "image_sha256_from_existing_register": "5e3bd8d1000cc2c1dce264e3ad0edd22429427f37db6fc9e88d1fd4fbdd45c79",
            "image_byte_length_from_existing_register": 977183,
            "verification_status_from_existing_register": "visually_inspected",
        },
    },
    {
        "source_id": "SRC-ASHMOLE-TCB-1652",
        "title": "Internet Archive digitised witness: Ashmole, Theatrum chemicum britannicum (1652)",
        "source_type": "digitised_printed_book",
        "repository": "Internet Archive",
        "locator": "https://archive.org/details/theatrumchemicum00ashm",
        "rights": "Confirm scan and reuse terms with the hosting repository and rights holder.",
        "metadata": {
            "work": "Elias Ashmole, Theatrum chemicum britannicum",
            "edition_year": 1652,
            "printed_page": 350,
            "pdf_page_one_based": 374,
            "pdf_page_index_zero_based": 373,
            "pdf_sha256_from_existing_register": "adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6",
            "rendered_png_sha256_from_existing_register": "24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87",
            "verification_status_from_existing_register": "visually_inspected_and_compared_with_harley",
        },
    },
    {
        "source_id": "SRC-BL-SLOANE-1171",
        "title": "British Library catalogue and image enquiry for Sloane MS 1171",
        "source_type": "institutional_catalogue_and_access_enquiry",
        "repository": "British Library",
        "locator": "https://searcharchives.bl.uk/?q=Sloane%20MS%201171",
        "rights": "No image received; image rights and any imaging fee remain unknown.",
        "metadata": {
            "shelfmark": "Sloane MS 1171",
            "target_folio": "120r",
            "target_side": "recto",
            "image_status": "not_located_not_received_not_inspected",
            "enquiry_status": "sent_awaiting_reply",
            "enquiry_sent_at": "2026-12-26T19:59:50Z",
            "enquiry_recipient": "customer@bl.uk",
            "enquiry_subject": "Sloane MS 1171, f.120r — image availability and imaging enquiry",
            "gmail_message_id": "1a2b3f0280015f8e",
            "paid_order_authorized": False,
            "do_not_substitute": "Sloane MS 1171 f.120v is not f.120r.",
        },
    },
)

MANUSCRIPT_TO_SOURCES = {
    "Harley MS 2407": ["SRC-BL-HARLEY-2407"],
    "Elias Ashmole Theatrum chemicum britannicum": ["SRC-ASHMOLE-TCB-1652"],
    "Sloane MS 1171": ["SRC-BL-SLOANE-1171"],
    "Harley MS 2407 / Elias Ashmole Theatrum chemicum britannicum": [
        "SRC-BL-HARLEY-2407", "SRC-ASHMOLE-TCB-1652"
    ],
    "Harley MS 2407 / Egerton MS 845": ["SRC-BL-HARLEY-2407"],
}


def _load_inputs() -> tuple[dict[str, Any], list[dict[str, str]], str, str]:
    seed_bytes = SEED_PATH.read_bytes()
    csv_bytes = REGISTER_PATH.read_bytes()
    seed = json.loads(seed_bytes)
    with REGISTER_PATH.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    required = {"record_id", "record_type", "manuscript", "folio_or_page",
                "statement", "status", "evidence_basis", "source_url",
                "confidence_note", "limitations"}
    if not rows or set(rows[0]) != required:
        raise ValueError("transmission CSV headers do not match the expected schema")
    ids = [row["record_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("transmission CSV contains duplicate record_id values")
    return seed, rows, hashlib.sha256(seed_bytes).hexdigest(), hashlib.sha256(csv_bytes).hexdigest()


def build_migration_plan() -> dict[str, Any]:
    seed, rows, seed_sha, csv_sha = _load_inputs()
    events = []
    for row in rows:
        source_ids = MANUSCRIPT_TO_SOURCES.get(row["manuscript"], [])
        events.append({
            "event_id": "legacy-" + row["record_id"].lower().replace("_", "-"),
            "event_type": "legacy_transmission_record",
            "entity_type": "transmission_record",
            "entity_id": row["record_id"],
            "source_ids": source_ids,
            "payload": {
                "legacy_record": row,
                "migration": {
                    "source_file": "data/grimoria/transmission_register.csv",
                    "source_file_sha256": csv_sha,
                    "seed_file": "data/grimoria/transmission_seed.json",
                    "seed_file_sha256": seed_sha,
                    "interpretation": "Imported verbatim as a legacy research assertion; status is not independently upgraded.",
                },
            },
        })
    events.append({
        "event_id": "legacy-transmission-seed-v1",
        "event_type": "legacy_seed_context",
        "entity_type": "transmission_seed",
        "entity_id": "transmission_seed_v1",
        "source_ids": [
            "SRC-BL-HARLEY-2407", "SRC-ASHMOLE-TCB-1652", "SRC-BL-SLOANE-1171"
        ],
        "payload": {
            "seed_context": {
                "schema": seed.get("schema"),
                "status": seed.get("status"),
                "limitations": seed.get("limitations", []),
                "priority_pair": seed.get("priority_pair", {}),
                "additional_witnesses": seed.get("additional_witnesses", []),
            },
            "migration": {
                "source_file": "data/grimoria/transmission_seed.json",
                "source_file_sha256": seed_sha,
                "interpretation": "Imported as legacy research context without independently upgrading claims.",
            },
        },
    })
    return {
        "schema": "grimoria.transmission_migration_plan.v1",
        "mode": "dry_run",
        "source_files": {
            "seed": {"path": "data/grimoria/transmission_seed.json", "sha256": seed_sha},
            "register": {"path": "data/grimoria/transmission_register.csv", "sha256": csv_sha},
        },
        "sources": list(SOURCE_SPECS),
        "events": events,
        "seed_context": {
            "schema": seed.get("schema"),
            "status": seed.get("status"),
            "limitations": seed.get("limitations", []),
            "priority_pair": seed.get("priority_pair", {}),
            "additional_witnesses": seed.get("additional_witnesses", []),
        },
        "binary_policy": {
            "binary_assets_imported": 0,
            "reason": "This migration imports metadata and provenance only. It does not have the original bytes in its input set.",
            "legacy_checksums_preserved_in": "source metadata and verbatim CSV evidence payloads",
            "no_placeholder_bytes": True,
        },
        "counts": {"sources": len(SOURCE_SPECS), "events": len(events)},
    }


def apply_migration(memory: ResearchMemory, plan: dict[str, Any]) -> dict[str, int]:
    """Preflight every collision before writing anything, then append missing rows."""
    source_rows: list[dict[str, Any]] = []
    event_rows: list[tuple[dict[str, Any], dict[str, Any]]] = []

    # Preflight: conflicts stop the migration before the first write.
    for source in plan["sources"]:
        expected_metadata = json.dumps(source["metadata"], ensure_ascii=False,
                                       sort_keys=True, separators=(",", ":"))
        expected = (source["title"], source["source_type"], source["repository"],
                    source["locator"], "2026-12-26", source["rights"], expected_metadata)
        with memory._connect() as db:
            existing = db.execute(
                "SELECT title, source_type, repository, locator, accessed_at, rights, metadata_json "
                "FROM sources WHERE source_id = ?", (source["source_id"],)
            ).fetchone()
        if existing and tuple(existing) != expected:
            raise ValueError(f"existing source {source['source_id']} conflicts with migration input")
        source_rows.append(source)

    for event in plan["events"]:
        payload = dict(event["payload"])
        payload["source_ids"] = event["source_ids"]
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with memory._connect() as db:
            existing = db.execute(
                "SELECT event_type, entity_type, entity_id, payload_json "
                "FROM research_events WHERE event_id = ?", (event["event_id"],)
            ).fetchone()
        expected = (event["event_type"], event["entity_type"], event["entity_id"], encoded)
        if existing and tuple(existing) != expected:
            raise ValueError(f"existing event {event['event_id']} conflicts with migration input")
        event_rows.append((event, payload))

    inserted_sources = 0
    inserted_events = 0
    for source in source_rows:
        with memory._connect() as db:
            exists = db.execute("SELECT 1 FROM sources WHERE source_id = ?",
                                (source["source_id"],)).fetchone()
        if exists:
            continue
        memory.add_source(
            source_id=source["source_id"], title=source["title"],
            source_type=source["source_type"], repository=source["repository"],
            locator=source["locator"], accessed_at="2026-12-26",
            rights=source["rights"], metadata=source["metadata"],
        )
        inserted_sources += 1

    for event, payload in event_rows:
        with memory._connect() as db:
            exists = db.execute("SELECT 1 FROM research_events WHERE event_id = ?",
                                (event["event_id"],)).fetchone()
        if exists:
            continue
        memory.append_event(
            event_id=event["event_id"], event_type=event["event_type"],
            entity_type=event["entity_type"], entity_id=event["entity_id"],
            payload=payload, created_at="2026-12-26T00:00:00+00:00",
        )
        inserted_events += 1
    return {"sources_inserted": inserted_sources, "events_inserted": inserted_events}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=Path("research-memory"))
    parser.add_argument("--apply", action="store_true", help="write to the research-memory store; default is dry-run")
    parser.add_argument("--plan-out", type=Path, help="write migration plan JSON")
    args = parser.parse_args(argv)
    plan = build_migration_plan()
    if args.plan_out:
        args.plan_out.parent.mkdir(parents=True, exist_ok=True)
        args.plan_out.write_text(json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    if not args.apply:
        print(json.dumps({**plan["counts"], "mode": "dry_run", "binary_assets_imported": 0}, indent=2))
        return 0
    memory = ResearchMemory(args.store)
    result = apply_migration(memory, plan)
    print(json.dumps({"mode": "applied", **result, "integrity_failures": memory.verify_assets()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
