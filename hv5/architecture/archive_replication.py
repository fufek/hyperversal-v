"""HV-MEM-003: bounded, quarantined archive replicas."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .portable_memory import PortableArchiveError, verify_portable_archive


class ReplicaError(ValueError):
    """Invalid replication request or corrupt replica."""


@dataclass(frozen=True)
class ReplicaPolicy:
    source_id: str
    authorized_targets: frozenset[str]
    max_replicas: int
    max_archive_bytes: int

    def __post_init__(self):
        if not isinstance(self.source_id, str) or not self.source_id.strip():
            raise ReplicaError("source ID required")
        if not isinstance(self.authorized_targets, frozenset) or any(
            not isinstance(t, str) or not t.strip() or t == self.source_id
            for t in self.authorized_targets
        ):
            raise ReplicaError("invalid authorized targets")
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 1
               for v in (self.max_replicas, self.max_archive_bytes)):
            raise ReplicaError("limits must be positive integers")


@dataclass(frozen=True)
class QuarantinedReplica:
    source_id: str
    target_id: str
    archive_digest: str
    object_digests: tuple[str, ...]
    payload: bytes
    state: str = "QUARANTINED"


def prepare_replicas(archive: bytes, policy: ReplicaPolicy,
                     target_ids: tuple[str, ...]) -> tuple[QuarantinedReplica, ...]:
    """Prepare data-only copies for explicitly authorized destinations.

    No filesystem, network, execution or activation side effects.
    """
    if not isinstance(policy, ReplicaPolicy) or not isinstance(target_ids, tuple):
        raise ReplicaError("policy and immutable target list required")
    if len(set(target_ids)) != len(target_ids):
        raise ReplicaError("duplicate destination")
    if len(target_ids) > policy.max_replicas:
        raise ReplicaError("replica limit exceeded")
    if any(t not in policy.authorized_targets for t in target_ids):
        raise ReplicaError("unauthorized destination")
    if not isinstance(archive, bytes) or len(archive) > policy.max_archive_bytes:
        raise ReplicaError("invalid archive or byte limit exceeded")
    try:
        report = verify_portable_archive(
            archive, max_total_bytes=policy.max_archive_bytes
        )
    except (PortableArchiveError, ValueError) as exc:
        raise ReplicaError("source archive verification failed") from exc
    return tuple(
        QuarantinedReplica(policy.source_id, target, report.archive_digest,
                           tuple(sorted(report.object_digests)), archive)
        for target in target_ids
    )


def verify_replica(replica: QuarantinedReplica) -> bool:
    """Check payload and metadata; not proof of source authenticity."""
    if not isinstance(replica, QuarantinedReplica) or replica.state != "QUARANTINED":
        return False
    if not isinstance(replica.payload, bytes):
        return False
    try:
        report = verify_portable_archive(replica.payload)
    except (PortableArchiveError, ValueError):
        return False
    return (
        report.archive_digest == replica.archive_digest
        and tuple(sorted(report.object_digests)) == replica.object_digests
    )
