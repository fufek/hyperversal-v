"""HV-MEM-002: tamper-evident archive history and replica comparison.

Reports observable integrity anomalies. It does not infer malicious intent or truth.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Iterable

from .portable_memory import PortableArchiveReport


class MemoryIntegrityError(ValueError):
    """Raised for malformed or internally inconsistent archive checkpoints."""


@dataclass(frozen=True)
class ArchiveCheckpoint:
    sequence: int
    archive_digest: str
    object_digests: tuple[str, ...]
    previous_checkpoint_digest: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 0:
            raise MemoryIntegrityError("sequence must be a non-negative integer")
        if not _is_digest(self.archive_digest):
            raise MemoryIntegrityError("archive_digest must be a lowercase SHA-256 digest")
        if self.previous_checkpoint_digest is not None and not _is_digest(self.previous_checkpoint_digest):
            raise MemoryIntegrityError("previous checkpoint digest is malformed")
        if tuple(sorted(set(self.object_digests))) != self.object_digests:
            raise MemoryIntegrityError("object digests must be unique and sorted")
        if any(not _is_digest(item) for item in self.object_digests):
            raise MemoryIntegrityError("object digest is malformed")


@dataclass(frozen=True)
class IntegrityFinding:
    code: str
    severity: str
    details: str


@dataclass(frozen=True)
class ArchiveTransitionReport:
    status: str
    previous_checkpoint_digest: str | None
    current_checkpoint_digest: str
    added_objects: tuple[str, ...]
    removed_objects: tuple[str, ...]
    findings: tuple[IntegrityFinding, ...]


@dataclass(frozen=True)
class ReplicaComparison:
    status: str
    replica_ids: tuple[str, ...]
    inventories: tuple[tuple[str, tuple[str, ...]], ...]
    divergent_object_sets: tuple[str, ...]


def _is_digest(value: object) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def checkpoint_from_archive(
    report: PortableArchiveReport,
    *,
    sequence: int,
    previous_checkpoint_digest: str | None = None,
) -> ArchiveCheckpoint:
    """Create a checkpoint from a verified archive report."""
    return ArchiveCheckpoint(
        sequence=sequence,
        archive_digest=report.archive_digest,
        object_digests=tuple(sorted(report.object_digests)),
        previous_checkpoint_digest=previous_checkpoint_digest,
    )


def checkpoint_digest(checkpoint: ArchiveCheckpoint) -> str:
    """Return canonical SHA-256 fingerprint of checkpoint metadata."""
    payload = {
        "sequence": checkpoint.sequence,
        "archive_digest": checkpoint.archive_digest,
        "object_digests": list(checkpoint.object_digests),
        "previous_checkpoint_digest": checkpoint.previous_checkpoint_digest,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def inspect_archive_transition(
    previous: ArchiveCheckpoint | None,
    current: ArchiveCheckpoint,
    *,
    trusted_previous_digest: str | None = None,
    expected_sequence: int | None = None,
) -> ArchiveTransitionReport:
    """Compare checkpoints against each other and optional host-held anchors.

    The trusted digest and expected sequence must come from outside the archive
    being inspected (for example, a separately retained offline checkpoint).
    """
    if trusted_previous_digest is not None and not _is_digest(trusted_previous_digest):
        raise MemoryIntegrityError("trusted_previous_digest is malformed")
    if expected_sequence is not None and (
        isinstance(expected_sequence, bool) or not isinstance(expected_sequence, int)
        or expected_sequence < 0
    ):
        raise MemoryIntegrityError("expected_sequence must be a non-negative integer")

    findings: list[IntegrityFinding] = []
    previous_digest = checkpoint_digest(previous) if previous else None
    if previous is None:
        if trusted_previous_digest is not None:
            findings.append(IntegrityFinding(
                "ANCHOR_MISSING", "critical",
                "A trusted prior checkpoint was supplied but no prior checkpoint is available.",
            ))
        if expected_sequence not in (None, current.sequence):
            findings.append(IntegrityFinding(
                "SEQUENCE_MISMATCH", "high",
                "Current checkpoint sequence does not match the host-supplied expected sequence.",
            ))
        added = current.object_digests
        removed: tuple[str, ...] = ()
    else:
        if current.sequence <= previous.sequence:
            findings.append(IntegrityFinding(
                "ROLLBACK_OR_REPLAY", "critical",
                "Current checkpoint sequence is not greater than the previous checkpoint sequence.",
            ))
        elif current.sequence != previous.sequence + 1:
            findings.append(IntegrityFinding(
                "SEQUENCE_GAP", "high",
                "One or more checkpoint sequence numbers are missing.",
            ))
        if current.previous_checkpoint_digest != previous_digest:
            findings.append(IntegrityFinding(
                "CHAIN_BREAK", "critical",
                "Current checkpoint does not reference the digest of the supplied previous checkpoint.",
            ))
        if trusted_previous_digest is not None and previous_digest != trusted_previous_digest:
            findings.append(IntegrityFinding(
                "TRUSTED_ANCHOR_MISMATCH", "critical",
                "Supplied previous checkpoint does not match the independently retained trusted anchor.",
            ))
        if expected_sequence is not None and current.sequence != expected_sequence:
            findings.append(IntegrityFinding(
                "SEQUENCE_MISMATCH", "high",
                "Current checkpoint sequence does not match the host-supplied expected sequence.",
            ))
        old_set, new_set = set(previous.object_digests), set(current.object_digests)
        added = tuple(sorted(new_set - old_set))
        removed = tuple(sorted(old_set - new_set))
        if removed:
            findings.append(IntegrityFinding(
                "OBJECTS_REMOVED", "high",
                f"{len(removed)} object digest(s) present in the previous checkpoint are absent now.",
            ))
        if added:
            findings.append(IntegrityFinding(
                "OBJECTS_ADDED", "info",
                f"{len(added)} new object digest(s) are present in the current checkpoint.",
            ))

    status = "ANOMALY" if any(item.severity in {"high", "critical"} for item in findings) else (
        "CHANGED" if findings else "UNCHANGED"
    )
    return ArchiveTransitionReport(
        status=status,
        previous_checkpoint_digest=previous_digest,
        current_checkpoint_digest=checkpoint_digest(current),
        added_objects=added,
        removed_objects=removed,
        findings=tuple(findings),
    )


def compare_replica_inventories(
    replicas: Iterable[tuple[str, Iterable[str]]],
) -> ReplicaComparison:
    """Compare exact object inventories; never uses majority vote to resolve conflict."""
    normalized: list[tuple[str, tuple[str, ...]]] = []
    seen_ids: set[str] = set()
    for replica_id, digests in replicas:
        if not isinstance(replica_id, str) or not replica_id.strip() or replica_id in seen_ids:
            raise MemoryIntegrityError("replica IDs must be unique non-empty strings")
        seen_ids.add(replica_id)
        values = tuple(sorted(set(digests)))
        if any(not _is_digest(item) for item in values):
            raise MemoryIntegrityError("replica contains a malformed object digest")
        normalized.append((replica_id, values))
    normalized.sort(key=lambda item: item[0])
    distinct = {inventory for _, inventory in normalized}
    divergent = tuple(
        replica_id for replica_id, inventory in normalized
        if len(distinct) > 1 and inventory != normalized[0][1]
    )
    status = "INSUFFICIENT" if len(normalized) < 2 else (
        "CONVERGED" if len(distinct) == 1 else "DIVERGENT"
    )
    return ReplicaComparison(
        status=status,
        replica_ids=tuple(item[0] for item in normalized),
        inventories=tuple(normalized),
        divergent_object_sets=divergent,
    )
