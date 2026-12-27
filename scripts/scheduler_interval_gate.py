#!/usr/bin/env python3
"""Evaluate the scheduler's 72-hour gate from GitHub Actions artifact metadata.

The first run is allowed when no unexpired success marker exists. Thereafter,
only the newest unexpired marker named hyperversal-research-success-marker
controls the interval. This module uses only the Python standard library.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

MARKER_NAME = "hyperversal-research-success-marker"
INTERVAL = timedelta(hours=72)


def _parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp must include a timezone: {value!r}")
    return parsed.astimezone(timezone.utc)


def flatten_artifact_pages(payload: Any) -> list[dict[str, Any]]:
    """Accept one API response or gh api --paginate --slurp page responses."""
    if isinstance(payload, dict):
        pages = [payload]
    elif isinstance(payload, list):
        pages = payload
    else:
        raise ValueError("Artifact response must be an object or a list of page objects")

    artifacts: list[dict[str, Any]] = []
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("artifacts"), list):
            raise ValueError("Each artifact response page must contain an 'artifacts' list")
        artifacts.extend(page["artifacts"])
    return artifacts


def evaluate_gate(
    artifacts: list[dict[str, Any]], now: datetime
) -> tuple[bool, int | None, str | None]:
    """Return (due, elapsed_seconds, latest_success_timestamp)."""
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now = now.astimezone(timezone.utc)

    markers = [
        item for item in artifacts
        if item.get("name") == MARKER_NAME and item.get("expired") is False
    ]
    if not markers:
        return True, None, None

    latest = max(markers, key=lambda item: _parse_timestamp(item["created_at"]))
    timestamp = latest["created_at"]
    last_success = _parse_timestamp(timestamp)
    elapsed = int((now - last_success).total_seconds())
    return elapsed >= int(INTERVAL.total_seconds()), elapsed, timestamp


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()

    payload = json.loads(args.artifacts.read_text(encoding="utf-8"))
    artifacts = flatten_artifact_pages(payload)

    due, elapsed, last_success = evaluate_gate(artifacts, datetime.now(timezone.utc))
    if last_success is None:
        print("No unexpired success marker; allowing initial experiment.")
    else:
        print(f"Last successful run marker: {last_success}")
        print(f"Elapsed seconds: {elapsed}")
        if due:
            print("72-hour interval elapsed.")
        else:
            print(f"72-hour interval not yet elapsed; {259200 - elapsed} seconds remain.")

    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as output:
            output.write(f"due={'true' if due else 'false'}\\n")
    else:
        print(f"due={'true' if due else 'false'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
