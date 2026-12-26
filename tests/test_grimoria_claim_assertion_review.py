"""Integrity checks for the manually curated claim-level assertion review."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_claim_review_covers_every_legacy_record_without_unsafe_joins() -> None:
    with (ROOT / "data/grimoria/transmission_register.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        register_ids = {row["record_id"] for row in csv.DictReader(handle)}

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

    keyed_by_assertion: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        assert record["normalized_proposition"].strip()
        assert record["decision"] in {"keyed", "abstain"}
        if record["decision"] == "keyed":
            key = record["assertion_key"]
            assert key and record["polarity"] in {"positive", "negative", "neutral"}
            keyed_by_assertion[key].append(record)
        else:
            assert record["assertion_key"] is None
            assert record["polarity"] == "unknown"
            assert record["rationale"].strip()

    # Reusing a key is permitted only through an explicit, reviewed group.
    declared_groups = review.get("shared_assertion_groups", [])
    declared_by_key = {group["assertion_key"]: group for group in declared_groups}
    assert len(declared_by_key) == len(declared_groups)

    repeated_keys = {key for key, items in keyed_by_assertion.items() if len(items) > 1}
    assert repeated_keys == set(declared_by_key)

    for key, group in declared_by_key.items():
        members = keyed_by_assertion[key]
        member_ids = sorted(item["record_id"] for item in members)
        assert sorted(group["record_ids"]) == member_ids
        assert group["rationale"].strip()
        assert group["scope_key"].strip()
        propositions = {item["normalized_proposition"] for item in members}
        assert len(propositions) == 1
        assert group["normalized_proposition"] == next(iter(propositions))
