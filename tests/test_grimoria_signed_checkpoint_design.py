"""Synthetic protocol tests for signed-checkpoint design requirements.

SyntheticSigner is deliberately NOT cryptography. These tests exercise protocol
state transitions and a local filesystem witness prototype only; they do not
claim Ed25519, RFC 8785/JCS, or power-loss guarantees.
"""

import hashlib
import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest import mock


DOMAIN = b"GRIMORIA-SIGNED-CHECKPOINT-V1\0"


def canonical(value):
    # Test fixture only. This is not an RFC 8785/JCS implementation.
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


class SyntheticSigner:
    def __init__(self, secret):
        self._secret = secret

    def sign(self, message):
        return hashlib.sha256(b"TEST-ONLY:" + self._secret + message).hexdigest()

    def verify(self, message, signature):
        return self.sign(message) == signature


def payload_bytes(payload):
    return DOMAIN + canonical(payload)


def seal(payload, key_id, signer):
    body = deepcopy(payload)
    body["key_id"] = key_id
    return {"payload": body, "signature_test_only": signer.sign(payload_bytes(body))}


def record_hash(envelope):
    return hashlib.sha256(canonical(envelope)).hexdigest()


def verify_envelope(envelope, trusted_keys):
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature_test_only"}:
        raise ValueError("invalid envelope fields")
    payload = envelope["payload"]
    required = {
        "protocol", "session_id", "sequence", "event_count", "head_hash",
        "previous_record_hash", "key_id", "created_at_claim",
    }
    if not isinstance(payload, dict) or set(payload) != required:
        raise ValueError("invalid payload fields")
    if payload["protocol"] != "grimoria.signed-checkpoint.v1":
        raise ValueError("unsupported protocol")
    if not isinstance(payload["sequence"], int) or isinstance(payload["sequence"], bool) or payload["sequence"] < 1:
        raise ValueError("invalid sequence")
    if not isinstance(payload["event_count"], int) or isinstance(payload["event_count"], bool) or payload["event_count"] < 0:
        raise ValueError("invalid event count")
    if len(payload["session_id"]) != 32 or any(c not in "0123456789abcdef" for c in payload["session_id"]):
        raise ValueError("invalid session id")
    if len(payload["head_hash"]) != 64 or any(c not in "0123456789abcdef" for c in payload["head_hash"]):
        raise ValueError("invalid head hash")
    if payload["sequence"] == 1 and payload["previous_record_hash"] is not None:
        raise ValueError("invalid first predecessor")
    if payload["sequence"] > 1 and (
        not isinstance(payload["previous_record_hash"], str)
        or len(payload["previous_record_hash"]) != 64
        or any(c not in "0123456789abcdef" for c in payload["previous_record_hash"])
    ):
        raise ValueError("invalid predecessor hash")
    key_id = payload["key_id"]
    verifier = trusted_keys.get(key_id)
    if verifier is None:
        raise ValueError("unknown key")
    if not verifier.verify(payload_bytes(payload), envelope["signature_test_only"]):
        raise ValueError("invalid signature")
    return record_hash(envelope)


def verify_history(records, trusted_keys, witness=None):
    previous_hash = None
    previous_sequence = 0
    accepted_hashes = {}

    for envelope in records:
        payload = envelope["payload"]
        current_hash = verify_envelope(envelope, trusted_keys)
        sequence = payload["sequence"]
        if sequence != previous_sequence + 1:
            raise ValueError("sequence gap or rollback")
        if payload["previous_record_hash"] != previous_hash:
            raise ValueError("predecessor mismatch")
        accepted_hashes[sequence] = current_hash
        previous_hash = current_hash
        previous_sequence = sequence

    if witness is not None:
        witness_sequence = witness["sequence"]
        witness_hash = witness["record_hash"]
        if previous_sequence < witness_sequence:
            raise ValueError("rollback: remote history is shorter than witness")
        if accepted_hashes.get(witness_sequence) != witness_hash:
            raise ValueError("fork or rewritten history before witness")
    return {"sequence": previous_sequence, "record_hash": previous_hash}


def make_record(sequence, previous_hash, signer, key_id="key-A"):
    payload = {
        "protocol": "grimoria.signed-checkpoint.v1",
        "session_id": "0123456789abcdef0123456789abcdef",
        "sequence": sequence,
        "event_count": sequence + 2,
        "head_hash": hashlib.sha256(f"head-{sequence}".encode()).hexdigest(),
        "previous_record_hash": previous_hash,
        "created_at_claim": "2026-12-27T00:00:00Z",
    }
    return seal(payload, key_id, signer)


def authorize_candidate(previous_head, recomputed_prefix, candidate_head,
                        source_chain_valid, operator_approved):
    """Model the mandatory pre-sign gate; not a production database verifier."""
    if not source_chain_valid:
        raise ValueError("source chain invalid")
    if previous_head is not None and recomputed_prefix != previous_head:
        raise ValueError("anchored prefix mismatch")
    if previous_head is not None and candidate_head["event_count"] <= previous_head["event_count"]:
        raise ValueError("candidate is not an extension")
    if not operator_approved:
        raise ValueError("operator approval required")
    return True


def write_witness_atomic(path, witness, before_replace=None):
    """Small test-only implementation of the documented same-directory protocol."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(witness, sort_keys=True, separators=(",", ":")))
            stream.flush()
            os.fsync(stream.fileno())
        if before_replace is not None:
            before_replace()
        os.replace(temporary, path)
        directory_fd = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored != witness:
            raise ValueError("witness read-back mismatch")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def compare_active_and_offline_witness(active, offline):
    if active["sequence"] < offline["sequence"]:
        raise ValueError("active witness rollback")
    if active["sequence"] == offline["sequence"] and active["record_hash"] != offline["record_hash"]:
        raise ValueError("witness fork")
    if active["key_id"] != offline["key_id"]:
        raise ValueError("witness key mismatch")
    return True


def accept_key_transition(current_key_id, next_key_id, old_key_signature_valid,
                          independently_confirmed):
    if not old_key_signature_valid:
        raise ValueError("invalid transition signature")
    if not independently_confirmed:
        raise ValueError("new key not independently confirmed")
    if current_key_id == next_key_id:
        raise ValueError("key did not change")
    return next_key_id


class SignedCheckpointProtocolTests(unittest.TestCase):
    def setUp(self):
        self.signer = SyntheticSigner(b"synthetic-private-material")
        self.trusted = {"key-A": self.signer}
        self.first = make_record(1, None, self.signer)
        self.first_hash = record_hash(self.first)
        self.second = make_record(2, self.first_hash, self.signer)
        self.second_hash = record_hash(self.second)
        self.witness = {"sequence": 2, "record_hash": self.second_hash, "key_id": "key-A"}

    def test_valid_signature_and_linked_history_are_accepted(self):
        result = verify_history([self.first, self.second], self.trusted)
        self.assertEqual(result["sequence"], 2)
        self.assertEqual(result["record_hash"], self.second_hash)

    def test_signed_payload_modification_is_rejected(self):
        changed = deepcopy(self.second)
        changed["payload"]["event_count"] += 1
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            verify_history([self.first, changed], self.trusted)

    def test_signature_modification_is_rejected(self):
        changed = deepcopy(self.second)
        changed["signature_test_only"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            verify_history([self.first, changed], self.trusted)

    def test_unknown_key_is_rejected(self):
        changed = deepcopy(self.second)
        changed["payload"]["key_id"] = "untrusted-key"
        with self.assertRaisesRegex(ValueError, "unknown key"):
            verify_history([self.first, changed], self.trusted)

    def test_sequence_gap_is_rejected(self):
        third = make_record(3, self.second_hash, self.signer)
        with self.assertRaisesRegex(ValueError, "sequence gap"):
            verify_history([self.first, third], self.trusted)

    def test_predecessor_mismatch_is_rejected(self):
        forked = make_record(2, "f" * 64, self.signer)
        with self.assertRaisesRegex(ValueError, "predecessor mismatch"):
            verify_history([self.first, forked], self.trusted)

    def test_same_sequence_fork_is_rejected_by_witness(self):
        alternate_payload = deepcopy(self.second["payload"])
        alternate_payload["head_hash"] = "f" * 64
        alternate = seal(alternate_payload, "key-A", self.signer)
        self.assertNotEqual(record_hash(alternate), self.second_hash)
        with self.assertRaisesRegex(ValueError, "fork or rewritten history"):
            verify_history([self.first, alternate], self.trusted, self.witness)

    def test_deleted_tail_is_detected_when_local_witness_exists(self):
        with self.assertRaisesRegex(ValueError, "rollback"):
            verify_history([self.first], self.trusted, self.witness)

    def test_deleted_tail_cannot_be_detected_from_remote_prefix_alone(self):
        result = verify_history([self.first], self.trusted, witness=None)
        self.assertEqual(result["sequence"], 1)

    def test_failed_verification_does_not_produce_a_new_witness(self):
        witness_before = deepcopy(self.witness)
        changed = deepcopy(self.second)
        changed["signature_test_only"] = "bad"
        with self.assertRaises(ValueError):
            verify_history([self.first, changed], self.trusted, self.witness)
        self.assertEqual(self.witness, witness_before)

    def test_database_change_to_anchored_prefix_is_rejected_before_signing(self):
        anchored = {"event_count": 3, "head_hash": "a" * 64}
        altered_prefix = {"event_count": 3, "head_hash": "b" * 64}
        candidate = {"event_count": 4, "head_hash": "c" * 64}
        with self.assertRaisesRegex(ValueError, "anchored prefix mismatch"):
            authorize_candidate(anchored, altered_prefix, candidate, True, True)

    def test_invalid_source_chain_is_rejected_before_signing(self):
        with self.assertRaisesRegex(ValueError, "source chain invalid"):
            authorize_candidate(None, None, {"event_count": 1}, False, True)

    def test_operator_approval_is_required(self):
        with self.assertRaisesRegex(ValueError, "operator approval"):
            authorize_candidate(
                {"event_count": 3, "head_hash": "a" * 64},
                {"event_count": 3, "head_hash": "a" * 64},
                {"event_count": 4, "head_hash": "b" * 64},
                True, False,
            )

    def test_atomic_witness_write_failure_preserves_previous_witness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = {"sequence": 1, "record_hash": "1" * 64, "key_id": "key-A"}
            new = {"sequence": 2, "record_hash": "2" * 64, "key_id": "key-A"}
            write_witness_atomic(path, old)

            def fail_before_replace():
                raise OSError("injected failure")

            with self.assertRaisesRegex(OSError, "injected failure"):
                write_witness_atomic(path, new, before_replace=fail_before_replace)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), old)

    def test_offline_witness_detects_active_witness_backup_rollback(self):
        active = {"sequence": 1, "record_hash": "1" * 64, "key_id": "key-A"}
        offline = {"sequence": 2, "record_hash": "2" * 64, "key_id": "key-A"}
        with self.assertRaisesRegex(ValueError, "rollback"):
            compare_active_and_offline_witness(active, offline)

    def test_same_sequence_witness_conflict_is_rejected(self):
        active = {"sequence": 2, "record_hash": "a" * 64, "key_id": "key-A"}
        offline = {"sequence": 2, "record_hash": "b" * 64, "key_id": "key-A"}
        with self.assertRaisesRegex(ValueError, "fork"):
            compare_active_and_offline_witness(active, offline)

    def test_key_rotation_requires_independent_confirmation(self):
        with self.assertRaisesRegex(ValueError, "not independently confirmed"):
            accept_key_transition("key-A", "key-B", True, False)
        self.assertEqual(
            accept_key_transition("key-A", "key-B", True, True), "key-B"
        )


if __name__ == "__main__":
    unittest.main()
