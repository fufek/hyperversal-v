"""HV-MEM-004: pure, bounded incremental synchronization."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Mapping

from .portable_memory import PortableArchiveError, load_portable_archive, verify_portable_archive


class SyncError(ValueError):
    """Invalid or inconsistent synchronization input."""


@dataclass(frozen=True)
class SyncDelta:
    source_digest: str
    receiver_inventory: tuple[str, ...]
    missing: tuple[tuple[str, bytes], ...]


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _inventory(items) -> tuple[str, ...]:
    try:
        values = tuple(items)
        if any(not isinstance(d, str) or len(d) != 64 or
               any(c not in "0123456789abcdef" for c in d) for d in values):
            raise SyncError("invalid inventory digest")
        return tuple(sorted(set(values)))
    except TypeError as exc:
        raise SyncError("invalid inventory") from exc


def plan_sync(archive: bytes, receiver_digests, *, max_objects: int,
              max_bytes: int) -> SyncDelta:
    """Verify source, then return only missing immutable objects.

    Receiver inventory is an untrusted claim, not proof of durable possession.
    """
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 0
           for v in (max_objects, max_bytes)):
        raise SyncError("invalid limits")
    try:
        report = verify_portable_archive(archive)
        objects = load_portable_archive(archive)
    except (PortableArchiveError, ValueError) as exc:
        raise SyncError("invalid source archive") from exc
    inventory = _inventory(receiver_digests)
    known = set(inventory)
    missing = tuple(sorted((d, data) for d, data in objects.items() if d not in known))
    if len(missing) > max_objects or sum(len(data) for _, data in missing) > max_bytes:
        raise SyncError("delta exceeds limits")
    return SyncDelta(report.archive_digest, inventory, missing)


def apply_delta(existing: Mapping[str, bytes], delta: SyncDelta) -> dict[str, bytes]:
    """Return a new inventory; reject tampering and stale receiver state.

    Does not mutate existing data or establish source authenticity.
    """
    if not isinstance(existing, Mapping) or not isinstance(delta, SyncDelta):
        raise SyncError("invalid input")
    _inventory([delta.source_digest])
    if not isinstance(delta.missing, tuple):
        raise SyncError("invalid delta")
    current = dict(existing)
    for digest, data in current.items():
        if not isinstance(data, bytes) or _inventory([digest])[0] != _digest(data):
            raise SyncError("corrupt existing object")
    if _inventory(current) != delta.receiver_inventory:
        raise SyncError("receiver inventory changed; replan")
    for entry in delta.missing:
        if not isinstance(entry, tuple) or len(entry) != 2:
            raise SyncError("invalid delta entry")
        digest, data = entry
        if not isinstance(data, bytes) or _inventory([digest])[0] != _digest(data):
            raise SyncError("corrupt delta object")
        if digest in current:
            raise SyncError("duplicate delta object")
        current[digest] = data
    return current
