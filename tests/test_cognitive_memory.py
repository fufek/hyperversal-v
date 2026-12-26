import json
import pytest
from hv5.research.cognitive_memory import GENESIS_HASH, MemoryIntegrityError, append_memory_event, recall_memory, verify_memory

def test_empty_ledger(tmp_path):
    state = verify_memory(tmp_path / "memory.jsonl")
    assert state["valid"] and state["event_count"] == 0 and state["head_hash"] == GENESIS_HASH

def test_append_recall_and_provenance(tmp_path):
    path = tmp_path / "memory.jsonl"
    first = append_memory_event(path, "observation", {"entity_id":"obs-1","summary":"bounded result","evidence_refs":[{"id":"paper-1","sha256":"a"*64}]})
    append_memory_event(path, "reflection", {"entity_id":"obs-1","summary":"needs replication"}, expected_head_hash=first["event_hash"])
    result = recall_memory(path, entity_id="obs-1")
    assert [x["event_type"] for x in result["matches"]] == ["observation","reflection"]
    assert result["matches"][0]["payload"]["evidence_refs"][0]["sha256"] == "a"*64

def test_tampering_detected(tmp_path):
    path = tmp_path / "memory.jsonl"
    append_memory_event(path, "hypothesis", {"entity_id":"h1","claim":"test"})
    record = json.loads(path.read_text()); record["payload"]["claim"] = "altered"
    path.write_text(json.dumps(record) + "\n")
    with pytest.raises(MemoryIntegrityError, match="digest mismatch"): verify_memory(path)

def test_truncated_tail_rejected(tmp_path):
    path = tmp_path / "memory.jsonl"; append_memory_event(path, "observation", {"entity_id":"o1"})
    path.write_bytes(path.read_bytes().rstrip(b"\n"))
    with pytest.raises(MemoryIntegrityError, match="incomplete"): verify_memory(path)

def test_stale_writer_rejected(tmp_path):
    path = tmp_path / "memory.jsonl"; append_memory_event(path, "observation", {"entity_id":"o1"})
    with pytest.raises(MemoryIntegrityError, match="stale memory head"):
        append_memory_event(path, "reflection", {"entity_id":"o1"}, expected_head_hash=GENESIS_HASH)

def test_invalid_type_and_digest_rejected(tmp_path):
    path = tmp_path / "memory.jsonl"
    with pytest.raises(MemoryIntegrityError, match="unsupported"): append_memory_event(path, "permission_change", {})
    with pytest.raises(MemoryIntegrityError, match="SHA-256"): append_memory_event(path, "observation", {"evidence_refs":[{"sha256":"bad"}]})

def test_symlink_rejected(tmp_path):
    actual = tmp_path / "actual.jsonl"; actual.write_text("")
    link = tmp_path / "linked.jsonl"; link.symlink_to(actual)
    with pytest.raises(MemoryIntegrityError, match="symlink"): verify_memory(link)

def test_unknown_filter_rejected(tmp_path):
    path = tmp_path / "memory.jsonl"; append_memory_event(path, "observation", {"entity_id":"o1"})
    with pytest.raises(MemoryIntegrityError, match="unsupported"): recall_memory(path, event_types=["secret"])
