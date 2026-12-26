from __future__ import annotations

import json

import pytest

from hv5.architecture.audit import AuditIntegrityError, HashChainAuditLog
from hv5.architecture.evidence import EvidenceIntegrityError, ImmutableEvidenceStore


def test_evidence_store_is_content_addressed_and_idempotent(tmp_path):
    store = ImmutableEvidenceStore(tmp_path / "evidence")
    digest = store.put(b"immutable research evidence")
    assert store.put(b"immutable research evidence") == digest
    assert store.get(digest) == b"immutable research evidence"
    assert store.contains(digest)


def test_evidence_store_rejects_bad_digest_and_non_bytes(tmp_path):
    store = ImmutableEvidenceStore(tmp_path / "evidence")
    with pytest.raises(ValueError, match="lowercase SHA-256"):
        store.get("../escape")
    with pytest.raises(TypeError):
        store.put("not bytes")


def test_evidence_store_detects_tampering(tmp_path):
    store = ImmutableEvidenceStore(tmp_path / "evidence")
    digest = store.put(b"original")
    path = tmp_path / "evidence" / digest[:2] / digest[2:]
    path.chmod(0o600)
    path.write_bytes(b"tampered")
    with pytest.raises(EvidenceIntegrityError, match="digest verification"):
        store.get(digest)


def test_audit_log_appends_and_verifies_hash_chain(tmp_path):
    log = HashChainAuditLog(tmp_path / "audit" / "events.jsonl")
    first = log.append(timestamp=100, actor="agent-a", action="research.run", resource="lab/a", outcome="ALLOW", policy_version="p1", request_id="r1")
    second = log.append(timestamp=101, actor="agent-a", action="research.read", resource="lab/a", outcome="ALLOW", policy_version="p1", request_id="r2")
    assert first["sequence"] == 1
    assert second["sequence"] == 2
    assert second["previous_hash"] == first["event_hash"]
    assert log.verify() == 2


def test_audit_log_detects_event_tampering(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = HashChainAuditLog(path)
    log.append(timestamp=100, actor="owner", action="policy.read", resource="local", outcome="ALLOW", policy_version="p1", request_id="r1")
    event = json.loads(path.read_text(encoding="utf-8"))
    event["outcome"] = "DENY"
    path.write_text(json.dumps(event) + "\n", encoding="utf-8")
    with pytest.raises(AuditIntegrityError, match="event hash mismatch"):
        log.verify()


def test_audit_log_rejects_broken_chain_and_invalid_fields(tmp_path):
    log = HashChainAuditLog(tmp_path / "audit.jsonl")
    with pytest.raises(ValueError):
        log.append(timestamp=0, actor="owner", action="x", resource="y", outcome="ALLOW", policy_version="p1", request_id="r1")
    log.append(timestamp=100, actor="owner", action="x", resource="y", outcome="ALLOW", policy_version="p1", request_id="r1")
    data = log.path.read_text(encoding="utf-8").replace('"sequence":1', '"sequence":2')
    log.path.write_text(data, encoding="utf-8")
    with pytest.raises(AuditIntegrityError):
        log.verify()
