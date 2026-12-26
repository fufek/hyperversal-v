from __future__ import annotations

import hashlib

import pytest

from hv5.architecture.portable_memory import build_portable_archive, verify_portable_archive
from hv5.architecture.memory_integrity import (
    ArchiveCheckpoint,
    MemoryIntegrityError,
    checkpoint_digest,
    checkpoint_from_archive,
    compare_replica_inventories,
    inspect_archive_transition,
)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checkpoint(objects: dict[str, bytes], sequence: int, previous: str | None = None):
    report = verify_portable_archive(build_portable_archive(objects))
    return checkpoint_from_archive(
        report, sequence=sequence, previous_checkpoint_digest=previous
    )


def test_valid_chained_transition_reports_added_objects_without_anomaly():
    a, b = b"record A", b"record B"
    first_objects = {_digest(a): a}
    first = _checkpoint(first_objects, 4)
    second_objects = {**first_objects, _digest(b): b}
    second = _checkpoint(second_objects, 5, checkpoint_digest(first))
    report = inspect_archive_transition(first, second)
    assert report.status == "CHANGED"
    assert report.added_objects == (_digest(b),)
    assert report.removed_objects == ()
    assert [finding.code for finding in report.findings] == ["OBJECTS_ADDED"]


def test_removal_is_reported_and_not_silently_accepted():
    a, b = b"record A", b"record B"
    first = _checkpoint({_digest(a): a, _digest(b): b}, 1)
    second = _checkpoint({_digest(a): a}, 2, checkpoint_digest(first))
    report = inspect_archive_transition(first, second)
    assert report.status == "ANOMALY"
    assert report.removed_objects == (_digest(b),)
    assert "OBJECTS_REMOVED" in {finding.code for finding in report.findings}


def test_chain_break_and_sequence_rollback_are_critical():
    a = b"same record"
    first = _checkpoint({_digest(a): a}, 8)
    replay = _checkpoint({_digest(a): a}, 7, "0" * 64)
    report = inspect_archive_transition(first, replay)
    codes = {finding.code for finding in report.findings}
    assert report.status == "ANOMALY"
    assert {"ROLLBACK_OR_REPLAY", "CHAIN_BREAK"} <= codes


def test_independent_anchor_detects_rewritten_history():
    a = b"record"
    first = _checkpoint({_digest(a): a}, 1)
    other = _checkpoint({_digest(a): a}, 1)
    current = _checkpoint({_digest(a): a}, 2, checkpoint_digest(other))
    report = inspect_archive_transition(
        first, current, trusted_previous_digest="f" * 64
    )
    assert "TRUSTED_ANCHOR_MISMATCH" in {finding.code for finding in report.findings}


def test_missing_prior_checkpoint_is_detected_when_anchor_exists():
    a = b"record"
    current = _checkpoint({_digest(a): a}, 2)
    report = inspect_archive_transition(
        None, current, trusted_previous_digest="a" * 64, expected_sequence=2
    )
    assert report.status == "ANOMALY"
    assert report.findings[0].code == "ANCHOR_MISSING"


def test_replica_divergence_is_preserved_without_majority_resolution():
    a, b = _digest(b"A"), _digest(b"B")
    result = compare_replica_inventories([
        ("node-c", [a, b]),
        ("node-a", [a]),
        ("node-b", [a]),
    ])
    assert result.status == "DIVERGENT"
    assert result.replica_ids == ("node-a", "node-b", "node-c")
    assert result.inventories[0][1] == (a,)
    assert result.inventories[2][1] == tuple(sorted((a, b)))


def test_replica_comparison_requires_two_replicas_for_convergence_claim():
    result = compare_replica_inventories([("only", [_digest(b"x")])])
    assert result.status == "INSUFFICIENT"


def test_replica_comparison_rejects_duplicate_ids_and_bad_digests():
    with pytest.raises(MemoryIntegrityError):
        compare_replica_inventories([("node", []), ("node", [])])
    with pytest.raises(MemoryIntegrityError):
        compare_replica_inventories([("node", ["not-a-digest"])])


def test_checkpoint_rejects_unsorted_duplicate_or_malformed_digests():
    with pytest.raises(MemoryIntegrityError):
        ArchiveCheckpoint(1, "0" * 64, ("b" * 64, "a" * 64))
    with pytest.raises(MemoryIntegrityError):
        ArchiveCheckpoint(1, "0" * 64, ("a" * 64, "a" * 64))
