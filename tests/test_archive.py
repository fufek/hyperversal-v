import json

import pytest

from hv5.architecture.archive import (
    ArchiveError,
    ArchiveIntegrityError,
    CivilizationalArchive,
)
from hv5.architecture.audit import HashChainAuditLog
from hv5.architecture.evidence import ImmutableEvidenceStore


def make_archive(tmp_path):
    return CivilizationalArchive(
        store=ImmutableEvidenceStore(tmp_path / "objects"),
        audit=HashChainAuditLog(tmp_path / "audit.jsonl"),
        actor="archive-host",
    )


def add(archive, content=b"original source bytes", **overrides):
    metadata = {
        "title": "Historical source",
        "creators": ("Credited author",),
        "source_reference": "catalogue:collection/item-17",
        "captured_at": 1_800_000_000,
        "media_type": "text/plain",
        "language": "en",
        "rights_statement": "Public domain; source status recorded, not independently verified",
        "provenance": ("digitized from a catalogued physical copy",),
        "request_id": "archive-request-1",
    }
    metadata.update(overrides)
    return archive.archive(content, **metadata)


def test_archive_preserves_exact_bytes_and_retrieves_by_content_address(tmp_path):
    archive = make_archive(tmp_path)
    receipt = add(archive, b"line one\r\nline two\x00")
    item = archive.retrieve(receipt.record_digest)
    assert item.content == b"line one\r\nline two\x00"
    assert item.content_digest == receipt.content_digest
    assert item.metadata["title"] == "Historical source"


def test_identical_content_can_have_distinct_provenance_manifests(tmp_path):
    archive = make_archive(tmp_path)
    first = add(archive, source_reference="catalogue:A")
    second = add(archive, source_reference="catalogue:B")
    assert first.content_digest == second.content_digest
    assert first.record_digest != second.record_digest


def test_correction_creates_new_linked_record_and_preserves_original(tmp_path):
    archive = make_archive(tmp_path)
    original = add(archive, b"original transcription")
    corrected = add(
        archive, b"corrected transcription",
        title="Corrected transcription",
        supersedes=original.record_digest,
    )
    assert archive.retrieve(original.record_digest).content == b"original transcription"
    assert archive.retrieve(corrected.record_digest).content == b"corrected transcription"
    assert archive.retrieve(corrected.record_digest).metadata["supersedes"] == original.record_digest


def test_rejects_superseding_unknown_record(tmp_path):
    archive = make_archive(tmp_path)
    with pytest.raises(ArchiveError, match="does not exist"):
        add(archive, supersedes="a" * 64)


def test_audit_failure_withholds_receipt(tmp_path):
    class BrokenAudit:
        def append(self, **kwargs):
            raise OSError("audit unavailable")

    archive = CivilizationalArchive(
        store=ImmutableEvidenceStore(tmp_path / "objects"),
        audit=BrokenAudit(),
        actor="archive-host",
    )
    with pytest.raises(ArchiveError, match="receipt withheld"):
        add(archive)


def test_manifest_and_payload_have_distinct_verified_digests(tmp_path):
    archive = make_archive(tmp_path)
    receipt = add(archive)
    item = archive.retrieve(receipt.record_digest)
    assert receipt.record_digest != receipt.content_digest
    assert item.metadata["content_digest"] == receipt.content_digest


@pytest.mark.parametrize("overrides", [
    {"title": ""},
    {"creators": ()},
    {"source_reference": ""},
    {"media_type": ""},
    {"language": ""},
    {"rights_statement": ""},
    {"captured_at": True},
    {"provenance": ("valid", 7)},
])
def test_rejects_incomplete_or_malformed_provenance(tmp_path, overrides):
    with pytest.raises(ArchiveError):
        add(make_archive(tmp_path), **overrides)


def test_rejects_non_bytes_content(tmp_path):
    with pytest.raises(ArchiveError, match="exact source bytes"):
        add(make_archive(tmp_path), "not bytes")


def test_audit_records_archive_creation(tmp_path):
    archive = make_archive(tmp_path)
    receipt = add(archive)
    audit = HashChainAuditLog(tmp_path / "audit.jsonl")
    assert audit.verify() == 1
    event = json.loads((tmp_path / "audit.jsonl").read_text().strip())
    assert event["action"] == "memory.archive.create"
    assert event["resource"] == receipt.record_digest
