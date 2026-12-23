"""Command-line entry point for the ground-side Voyager research tools."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .archive import VoyagerArchive
from .ingest import ingest_csv, numeric_summary
from .cdf_ingest import ingest_cdf
from .link import LinkConfig, LinkEmulator


def main() -> int:
    parser = argparse.ArgumentParser(description="Ground-side Voyager tools (no spacecraft uplink)")
    sub = parser.add_subparsers(dest="command", required=True)

    simulate = sub.add_parser("simulate", help="simulate transfer of a local file")
    simulate.add_argument("file", type=Path)
    simulate.add_argument("--bandwidth-bps", type=float, default=160.0)
    simulate.add_argument("--one-way-delay-s", type=float, default=86400.0)
    simulate.add_argument("--packet-bytes", type=int, default=256)
    simulate.add_argument("--loss", type=float, default=0.0)
    simulate.add_argument("--seed", type=int, default=0)
    simulate.add_argument("--archive", type=Path)

    ingest = sub.add_parser("ingest-csv", help="ingest a local CSV with explicit source provenance")
    ingest.add_argument("file", type=Path)
    ingest.add_argument("--source-url", required=True)
    ingest.add_argument("--retrieved-at", required=True, help="ISO-8601 retrieval timestamp")
    ingest.add_argument("--license-note", required=True)
    ingest.add_argument("--dataset-id", required=True)
    ingest.add_argument("--archive", type=Path, required=True)

    cdf = sub.add_parser("ingest-cdf", help="ingest a local NASA CDF file with provenance and metadata")
    cdf.add_argument("file", type=Path)
    cdf.add_argument("--source-url", required=True)
    cdf.add_argument("--retrieved-at", required=True, help="ISO-8601 retrieval timestamp")
    cdf.add_argument("--license-note", required=True)
    cdf.add_argument("--dataset-id", required=True)
    cdf.add_argument("--archive", type=Path, required=True)
    cdf.add_argument("--max-records", type=int, help="explicit per-variable record limit; omit to ingest all records")
    cdf.add_argument("--variable", action="append", dest="variables", help="CDF variable to ingest; repeat to select multiple")

    verify = sub.add_parser("verify", help="verify a Voyager JSONL archive")
    verify.add_argument("archive", type=Path)

    args = parser.parse_args()
    if args.command == "simulate":
        payload = args.file.read_bytes()
        config = LinkConfig(
            bandwidth_bps=args.bandwidth_bps,
            one_way_delay_s=args.one_way_delay_s,
            max_payload_bytes=args.packet_bytes,
            packet_loss_probability=args.loss,
            seed=args.seed,
        )
        result = LinkEmulator(config).transfer(payload)
        report = {
            "scope": "ground_side_simulation_only",
            "source_file": str(args.file),
            "total_bytes": result.total_bytes,
            "delivered_bytes": result.delivered_bytes,
            "packet_count": len(result.packets),
            "lost_packets": result.lost_packets,
            "complete": result.complete,
            "simulated_completion_time_s": result.completed_at_s,
            "configuration": {
                "bandwidth_bps": config.bandwidth_bps,
                "one_way_delay_s": config.one_way_delay_s,
                "max_payload_bytes": config.max_payload_bytes,
                "packet_loss_probability": config.packet_loss_probability,
                "seed": config.seed,
            },
        }
        if args.archive:
            report["archive_record_hash"] = VoyagerArchive(args.archive).append(report)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if result.complete else 2

    if args.command == "ingest-csv":
        dataset = ingest_csv(
            args.file, source_url=args.source_url, retrieved_at=args.retrieved_at,
            license_note=args.license_note, dataset_id=args.dataset_id,
        )
        report = {
            "scope": dataset["scope"],
            "dataset_id": dataset["dataset_id"],
            "source_url": dataset["source_url"],
            "retrieved_at": dataset["retrieved_at"],
            "license_note": dataset["license_note"],
            "file_name": dataset["file_name"],
            "sha256": dataset["sha256"],
            "byte_count": dataset["byte_count"],
            "row_count": dataset["row_count"],
            "columns": dataset["columns"],
            "rows": dataset["rows"],
            "numeric_summary": numeric_summary(dataset),
        }
        report["archive_record_hash"] = VoyagerArchive(args.archive).append(report)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0

    if args.command == "ingest-cdf":
        report = ingest_cdf(
            args.file, source_url=args.source_url, retrieved_at=args.retrieved_at,
            license_note=args.license_note, dataset_id=args.dataset_id,
            max_records=args.max_records, variables=args.variables,
        )
        report["archive_record_hash"] = VoyagerArchive(args.archive).append(report)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0

    verification = VoyagerArchive(args.archive).verify()
    print(json.dumps(verification, indent=2, sort_keys=True))
    return 0 if verification["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
