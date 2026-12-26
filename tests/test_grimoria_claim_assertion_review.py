"""Integrity checks for the manually curated claim-level assertion review."""
from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_claim_review_covers_every_legacy_record_without_unsafe_joins() -> None:
    with (ROOT / "data/grimoria/transmission_register.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        register_ids = {
            row["record_id"] for row in csv.DictReader(handle)
        }

    review = json.loads(
        (ROOT / "data/grimoria/claim_assertion_review.json").read_text(
            encoding="utf-8"
        )
    )
    assert review["schema"] == "grimoria.claim_assertion_review.v1"
    records = review["records"]
    reviewed_ids = [record["record_id"] for record in records]

    assert len(reviewed_ids) == len(set(reviewed_ids))
    assert set(reviewed_ids) == register_ids

    keyed = []
    for record in records:
        assert record["normalized_proposition"].strip()
        assert record["decision"] in {"keyed", "abstain"}
        if record["decision"] == "keyed":
            assert record["assertion_key"]
            assert record["polarity"] in {"positive", "negative", "neutral"}
            keyed.append(record["assertion_key"])
        else:
            assert record["assertion_key"] is None
            assert record["polarity"] == "unknown"
            assert record["rationale"].strip()

    # No two legacy rows are silently declared to express the same proposition.
    assert len(keyed) == len(set(keyed))
