from __future__ import annotations

import hashlib
import io
import json
import zipfile

import pytest

from hv5.architecture.portable_memory import (
    PortableArchiveError,
    build_portable_archive,
    load_portable_archive,
    verify_portable_archive,
)


def _objects():
    first = b"first historical record"
    second = b"independent evidence bytes"
    return {
        hashlib.sha256(first).hexdigest(): first,
        hashlib.sha256(second).hexdigest(): second,
    }


def test_archive_is_deterministic_and_round_trips_verified_objects():
    objects = _objects()
    first = build_portable_archive(objects)
    second = build_portable_archive(dict(reversed(list(objects.items()))))
    assert first == second
    report = verify_portable_archive(first)
    assert report.object_count == 2
    assert report.total_bytes == sum(map(len, objects.values()))
    assert load_portable_archive(first) == objects


def test_empty_archive_is_valid():
    archive = build_portable_archive({})
    report = verify_portable_archive(archive)
    assert report.object_count == 0
    assert load_portable_archive(archive) == {}


def test_builder_rejects_digest_mismatch_and_non_bytes():
    with pytest.raises(PortableArchiveError):
        build_portable_archive({"0" * 64: b"not that digest"})
    with pytest.raises(TypeError):
        build_portable_archive({"0" * 64: "not bytes"})


def test_verifier_detects_object_tampering():
    archive = build_portable_archive(_objects())
    source = zipfile.ZipFile(io.BytesIO(archive))
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as changed:
        for info in source.infolist():
            content = source.read(info)
            if info.filename.startswith("objects/"):
                content = b"tampered"
            changed.writestr(info, content)
    with pytest.raises(PortableArchiveError):
        verify_portable_archive(output.getvalue())


def test_verifier_rejects_duplicate_and_unsafe_paths():
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("manifest.json", b"{}")
        archive.writestr("../escape", b"bad")
    with pytest.raises(PortableArchiveError):
        verify_portable_archive(output.getvalue())


def test_verifier_rejects_noncanonical_manifest():
    output = io.BytesIO()
    manifest = json.dumps({
        "format": "HYPERVERSAL-MEMORY-ARCHIVE",
        "version": 1,
        "objects": [],
    }, indent=2).encode()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("manifest.json", manifest)
    with pytest.raises(PortableArchiveError):
        verify_portable_archive(output.getvalue())


def test_verifier_enforces_object_and_byte_limits():
    archive = build_portable_archive(_objects())
    with pytest.raises(PortableArchiveError):
        verify_portable_archive(archive, max_objects=1)
    with pytest.raises(PortableArchiveError):
        verify_portable_archive(archive, max_total_bytes=1)
