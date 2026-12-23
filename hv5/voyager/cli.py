"""Command-line entry point for the ground-side Voyager simulator."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .archive import VoyagerArchive
from .link import LinkConfig, LinkEmulator


def main() -> int:
    parser = argparse.ArgumentParser(description="Ground-side Voyager link emulator (no spacecraft uplink)")
    sub = parser.add_subparsers(dest="command", required=True)

    simulate = sub.add_parser("simulate", help="simulate transfer of a local file")
    simulate.add_argument("file", type=Path)
    simulate.add_argument("--bandwidth-bps", type=float, default=160.0)
    simulate.add_argument("--one-way-delay-s", type=float, default=86400.0)
    simulate.add_argument("--packet-bytes", type=int, default=256)
    simulate.add_argument("--loss", type=float, default=0.0)
    simulate.add_argument("--seed", type=int, default=0)
    simulate.add_argument("--archive", type=Path)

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

    verification = VoyagerArchive(args.archive).verify()
    print(json.dumps(verification, indent=2, sort_keys=True))
    return 0 if verification["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
