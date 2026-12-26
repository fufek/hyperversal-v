"""HV-MEM-001 portable, content-verifiable memory archive format.

The format is a deterministic ZIP container with a canonical JSON manifest and
SHA-256-addressed byte objects. Integrity is not authenticity or truth.
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from dataclasses import dataclass
from typing import Mapping

_FORMAT = "HYPERVERSAL-MEMORY-ARCHIVE"
_VERSION = 1
_GENESIS_TIME = (1980, 1, 1, 0, 0, 0)
_MAX_OBJECTS = 10_000
_MAX_TOTAL_BYTES = 512 * 1024 * 1024
_MAX_MANIFEST_BYTES = 4 * 1024 * 1024


class PortableArchiveError(ValueError):
    """Raised when a portable memory archive is malformed or unverifiable."""


@dataclass(frozen=True)
class PortableArchiveReport:
    format: str
    version: int
    object_count: int
    total_bytes: int
    object_digests: tuple[str, ...]
    archive_digest: str


def _canonical(value: object) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise PortableArchiveError("value is not canonical JSON") from exc


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_digest(value: object) -> bool:
    return (
        isinstance(value, str) and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def build_portable_archive(objects: Mapping[str, bytes]) -> bytes:
    """Build a deterministic archive from SHA-256 digest -> immutable bytes."""
    if not isinstance(objects, Mapping):
        raise TypeError("objects must be a mapping of digest to bytes")
    if len(objects) > _MAX_OBJECTS:
        raise PortableArchiveError("object count exceeds archive limit")
    entries: list[tuple[str, bytes]] = []
    total = 0
    for supplied_digest, content in objects.items():
        if not _check_digest(supplied_digest):
            raise PortableArchiveError("object key must be a lowercase SHA-256 digest")
        if not isinstance(content, bytes):
            raise TypeError("archive object content must be bytes")
        if _digest(content) != supplied_digest:
            raise PortableArchiveError("object bytes do not match supplied digest")
        total += len(content)
        if total > _MAX_TOTAL_BYTES:
            raise PortableArchiveError("total object bytes exceed archive limit")
        entries.append((supplied_digest, content))
    entries.sort(key=lambda item: item[0])
    manifest = {
        "format": _FORMAT,
        "version": _VERSION,
        "objects": [
            {"digest": digest, "size": len(content)}
            for digest, content in entries
        ],
    }
    manifest_bytes = _canonical(manifest)
    if len(manifest_bytes) > _MAX_MANIFEST_BYTES:
        raise PortableArchiveError("manifest exceeds archive limit")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        info = zipfile.ZipInfo("manifest.json", _GENESIS_TIME)
        info.create_system = 3
        info.external_attr = 0o100600 << 16
        archive.writestr(info, manifest_bytes)
        for digest, content in entries:
            info = zipfile.ZipInfo(f"objects/{digest}", _GENESIS_TIME)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, content)
    return output.getvalue()


def verify_portable_archive(
    archive_bytes: bytes,
    *,
    max_objects: int = _MAX_OBJECTS,
    max_total_bytes: int = _MAX_TOTAL_BYTES,
) -> PortableArchiveReport:
    """Verify container structure, canonical manifest and every object digest."""
    if not isinstance(archive_bytes, bytes):
        raise TypeError("archive_bytes must be bytes")
    if isinstance(max_objects, bool) or not isinstance(max_objects, int) or max_objects < 0:
        raise ValueError("max_objects must be a non-negative integer")
    if isinstance(max_total_bytes, bool) or not isinstance(max_total_bytes, int) or max_total_bytes < 0:
        raise ValueError("max_total_bytes must be a non-negative integer")
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as archive:
            infos = archive.infolist()
            names = [item.filename for item in infos]
            if len(names) != len(set(names)):
                raise PortableArchiveError("archive contains duplicate entry names")
            if not names or names[0] != "manifest.json":
                raise PortableArchiveError("manifest.json must be the first archive entry")
            if any(name != "manifest.json" and (
                not name.startswith("objects/") or len(name) != len("objects/") + 64
                or not _check_digest(name[len("objects/"):])
            ) for name in names):
                raise PortableArchiveError("archive contains an unexpected or unsafe path")
            manifest_info = infos[0]
            if manifest_info.file_size > _MAX_MANIFEST_BYTES:
                raise PortableArchiveError("manifest exceeds archive limit")
            manifest_bytes = archive.read(manifest_info)
            try:
                manifest = json.loads(manifest_bytes)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PortableArchiveError("manifest is not valid UTF-8 JSON") from exc
            if not isinstance(manifest, dict) or set(manifest) != {"format", "version", "objects"}:
                raise PortableArchiveError("manifest fields do not match the format")
            if manifest.get("format") != _FORMAT or manifest.get("version") != _VERSION:
                raise PortableArchiveError("unsupported archive format or version")
            if _canonical(manifest) != manifest_bytes:
                raise PortableArchiveError("manifest JSON is not canonical")
            records = manifest.get("objects")
            if not isinstance(records, list) or len(records) > max_objects:
                raise PortableArchiveError("manifest object list is invalid or too large")
            expected: list[str] = []
            total = 0
            previous = ""
            for record in records:
                if not isinstance(record, dict) or set(record) != {"digest", "size"}:
                    raise PortableArchiveError("manifest object record is malformed")
                digest, size = record["digest"], record["size"]
                if not _check_digest(digest) or digest <= previous:
                    raise PortableArchiveError("manifest digests must be unique and sorted")
                if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                    raise PortableArchiveError("manifest object size is invalid")
                previous = digest
                expected.append(f"objects/{digest}")
                total += size
                if total > max_total_bytes:
                    raise PortableArchiveError("total object bytes exceed verification limit")
            if names[1:] != expected:
                raise PortableArchiveError("archive entries do not match manifest")
            for record, name in zip(records, expected):
                info = archive.getinfo(name)
                if info.file_size != record["size"]:
                    raise PortableArchiveError("object size does not match manifest")
                content = archive.read(info)
                if _digest(content) != record["digest"]:
                    raise PortableArchiveError("object digest verification failed")
            return PortableArchiveReport(
                format=_FORMAT,
                version=_VERSION,
                object_count=len(records),
                total_bytes=total,
                object_digests=tuple(record["digest"] for record in records),
                archive_digest=_digest(archive_bytes),
            )
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        raise PortableArchiveError("archive container could not be read") from exc


def load_portable_archive(archive_bytes: bytes) -> dict[str, bytes]:
    """Return verified objects; no filesystem writes or trust decisions occur."""
    report = verify_portable_archive(archive_bytes)
    result: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as archive:
        for digest in report.object_digests:
            result[digest] = archive.read(f"objects/{digest}")
    return result
