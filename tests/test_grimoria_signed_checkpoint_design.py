"""Synthetic signed-checkpoint protocol and witness failure tests.

The signer and canonical JSON helper are test doubles, not Ed25519 or RFC 8785.
The filesystem tests inject process-level failures; they are not power-loss proofs.
"""

import base64
import hashlib
import json
import os
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime
from pathlib import Path


DOMAIN = b"GRIMORIA-SIGNED-CHECKPOINT-V1\0"
KEY_A = hashlib.sha256(b"synthetic public key A").hexdigest()
KEY_B = hashlib.sha256(b"synthetic public key B").hexdigest()


def canonical(value):
    # Deterministic test serialization only; explicitly not RFC 8785/JCS.
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def strict_json_loads(raw):
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=no_duplicates)


class SyntheticSigner:
    def __init__(self, secret):
        self._secret = secret

    def sign(self, message):
        # Test-only keyed digest; it is not a digital signature algorithm.
        return hashlib.sha256(b"TEST-ONLY:" + self._secret + message).digest()

    def verify(self, message, signature):
        return self.sign(message) == signature


def payload_bytes(payload):
    return DOMAIN + canonical(payload)


def seal(payload, key_id, signer):
    body = deepcopy(payload)
    body["key_id"] = key_id
    # Keep the production envelope member name. The value is test-only base64
    # of a synthetic digest, not a 64-byte Ed25519 signature.
    signature = base64.b64encode(signer.sign(payload_bytes(body))).decode("ascii")
    return {"payload": body, "signature": signature}


def record_hash(envelope):
    return hashlib.sha256(canonical(envelope)).hexdigest()


def _is_lower_hex(value, length):
    return (
        isinstance(value, str) and len(value) == length
        and all(character in "0123456789abcdef" for character in value)
    )


def verify_envelope(envelope, trusted_keys):
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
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
    if not _is_lower_hex(payload["session_id"], 32):
        raise ValueError("invalid session id")
    if not isinstance(payload["sequence"], int) or isinstance(payload["sequence"], bool) or payload["sequence"] < 1:
        raise ValueError("invalid sequence")
    if not isinstance(payload["event_count"], int) or isinstance(payload["event_count"], bool) or payload["event_count"] < 0:
        raise ValueError("invalid event count")
    if not _is_lower_hex(payload["head_hash"], 64):
        raise ValueError("invalid head hash")
    if not _is_lower_hex(payload["key_id"], 64):
        raise ValueError("invalid key id")
    predecessor = payload["previous_record_hash"]
    if payload["sequence"] == 1:
        if predecessor is not None:
            raise ValueError("invalid first predecessor")
    elif not _is_lower_hex(predecessor, 64):
        raise ValueError("invalid predecessor hash")

    timestamp = payload["created_at_claim"]
    if not isinstance(timestamp, str):
        raise ValueError("invalid timestamp")
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0 or not timestamp.endswith("Z"):
        raise ValueError("timestamp must be UTC RFC3339")

    signature = envelope["signature"]
    if not isinstance(signature, str):
        raise ValueError("invalid signature encoding")
    try:
        signature_bytes = base64.b64decode(signature, validate=True)
    except Exception as exc:
        raise ValueError("invalid signature encoding") from exc
    if base64.b64encode(signature_bytes).decode("ascii") != signature:
        raise ValueError("non-canonical signature encoding")

    verifier = trusted_keys.get(payload["key_id"])
    if verifier is None:
        raise ValueError("unknown or unpinned key")
    if not verifier.verify(payload_bytes(payload), signature_bytes):
        raise ValueError("invalid signature")
    return record_hash(envelope)


def verify_history(records, trusted_keys, witness=None, expected_session_id=None):
    previous_hash = None
    previous_sequence = 0
    accepted_hashes = {}
    chain_session = expected_session_id
    pinned_key_id = None

    for envelope in records:
        current_hash = verify_envelope(envelope, trusted_keys)
        payload = envelope["payload"]
        session_id = payload["session_id"]
        if chain_session is None:
            chain_session = session_id
        if session_id != chain_session:
            raise ValueError("mixed session ids")
        if payload["sequence"] != previous_sequence + 1:
            raise ValueError("sequence gap or rollback")
        if payload["previous_record_hash"] != previous_hash:
            raise ValueError("predecessor mismatch")
        if pinned_key_id is None:
            pinned_key_id = payload["key_id"]
        elif payload["key_id"] != pinned_key_id:
            raise ValueError("key changed without a new trust epoch")
        accepted_hashes[payload["sequence"]] = current_hash
        previous_hash = current_hash
        previous_sequence = payload["sequence"]

    if witness is not None:
        if chain_session != witness["session_id"]:
            raise ValueError("witness session mismatch")
        if pinned_key_id != witness["key_id"]:
            raise ValueError("witness key mismatch")
        sequence = witness["sequence"]
        if previous_sequence < sequence:
            raise ValueError("rollback: remote history is shorter than witness")
        if accepted_hashes.get(sequence) != witness["record_hash"]:
            raise ValueError("fork or rewritten history before witness")
    return {
        "session_id": chain_session, "sequence": previous_sequence,
        "record_hash": previous_hash, "key_id": pinned_key_id,
    }


def make_record(sequence, previous_hash, signer, key_id=KEY_A, session_id="0123456789abcdef0123456789abcdef"):
    payload = {
        "protocol": "grimoria.signed-checkpoint.v1",
        "session_id": session_id,
        "sequence": sequence,
        "event_count": sequence + 2,
        "head_hash": hashlib.sha256(f"head-{sequence}".encode()).hexdigest(),
        "previous_record_hash": previous_hash,
        "created_at_claim": "2026-12-27T00:00:00Z",
    }
    return seal(payload, key_id, signer)


def authorize_candidate(previous_head, recomputed_prefix, candidate_head,
                        source_chain_valid, operator_approved):
    if not source_chain_valid:
        raise ValueError("source chain invalid")
    if previous_head is not None and recomputed_prefix != previous_head:
        raise ValueError("anchored prefix mismatch")
    if previous_head is not None and candidate_head["event_count"] <= previous_head["event_count"]:
        raise ValueError("candidate is not an extension")
    if not operator_approved:
        raise ValueError("operator approval required")
    return True


def write_witness_atomic(path, witness, fail_at=None):
    """Testable model of write/fsync/replace/fsync-dir/read-back ordering."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(witness, sort_keys=True, separators=(",", ":")))
            stream.flush()
            os.fsync(stream.fileno())
        if fail_at == "before_replace":
            raise OSError("injected before replace")
        os.replace(temporary, path)
        if fail_at == "after_replace":
            raise OSError("injected after replace before directory fsync")
        directory_fd = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        if fail_at == "after_directory_fsync":
            raise OSError("injected after directory fsync")
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored != witness:
            raise ValueError("witness read-back mismatch")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def compare_active_and_offline_witness(active, offline):
    # Offline copy is a periodic lower-bound checkpoint, not a mirror.
    # Active may legitimately be newer; it may never be older or forked at
    # the same sequence. Both must identify the same session and key epoch.
    for field in ("session_id", "key_id"):
        if active[field] != offline[field]:
            raise ValueError(f"witness {field} mismatch")
    if active["sequence"] < offline["sequence"]:
        raise ValueError("active witness rollback")
    if active["sequence"] == offline["sequence"] and active["record_hash"] != offline["record_hash"]:
        raise ValueError("witness fork")
    return True


def accept_key_transition(current_key_id, next_key_id, old_key_signature_valid,
                          independently_confirmed):
    if not old_key_signature_valid:
        raise ValueError("invalid transition signature")
    if not independently_confirmed:
        raise ValueError("new key not independently confirmed")
    if current_key_id == next_key_id:
        raise ValueError("key did not change")
    # Protocol v1 does not permit an in-chain key change. This result is a
    # separately approved new trust epoch, not an ordinary checkpoint.
    return next_key_id


class SignedCheckpointProtocolTests(unittest.TestCase):
    def setUp(self):
        self.signer = SyntheticSigner(b"synthetic-private-material-A")
        self.signer_b = SyntheticSigner(b"synthetic-private-material-B")
        self.trusted = {KEY_A: self.signer, KEY_B: self.signer_b}
        self.first = make_record(1, None, self.signer)
        self.first_hash = record_hash(self.first)
        self.second = make_record(2, self.first_hash, self.signer)
        self.second_hash = record_hash(self.second)
        self.witness = {
            "session_id": self.first["payload"]["session_id"],
            "sequence": 2, "record_hash": self.second_hash, "key_id": KEY_A,
        }

    def test_valid_signature_and_linked_history_are_accepted(self):
        result = verify_history([self.first, self.second], self.trusted)
        self.assertEqual(result["sequence"], 2)
        self.assertEqual(result["record_hash"], self.second_hash)

    def test_envelope_uses_normative_signature_member(self):
        self.assertEqual(set(self.second), {"payload", "signature"})
        self.assertIsInstance(self.second["signature"], str)

    def test_signed_payload_modification_is_rejected(self):
        changed = deepcopy(self.second)
        changed["payload"]["event_count"] += 1
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            verify_history([self.first, changed], self.trusted)

    def test_signature_modification_is_rejected(self):
        changed = deepcopy(self.second)
        changed["signature"] = base64.b64encode(b"x" * 32).decode("ascii")
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            verify_history([self.first, changed], self.trusted)

    def test_unknown_or_unpinned_key_is_rejected(self):
        changed = deepcopy(self.second)
        changed["payload"]["key_id"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "unknown or unpinned key"):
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
        alternate = seal(alternate_payload, KEY_A, self.signer)
        with self.assertRaisesRegex(ValueError, "fork or rewritten history"):
            verify_history([self.first, alternate], self.trusted, self.witness)

    def test_mixed_session_records_are_rejected(self):
        other_session = make_record(
            2, self.first_hash, self.signer,
            session_id="fedcba9876543210fedcba9876543210",
        )
        with self.assertRaisesRegex(ValueError, "mixed session"):
            verify_history([self.first, other_session], self.trusted)

    def test_witness_from_another_session_is_rejected(self):
        wrong = dict(self.witness, session_id="fedcba9876543210fedcba9876543210")
        with self.assertRaisesRegex(ValueError, "witness session"):
            verify_history([self.first, self.second], self.trusted, wrong)

    def test_key_change_inside_chain_is_rejected(self):
        changed_key_record = make_record(2, self.first_hash, self.signer_b, key_id=KEY_B)
        with self.assertRaisesRegex(ValueError, "key changed"):
            verify_history([self.first, changed_key_record], self.trusted)

    def test_deleted_tail_is_detected_when_local_witness_exists(self):
        with self.assertRaisesRegex(ValueError, "rollback"):
            verify_history([self.first], self.trusted, self.witness)

    def test_deleted_tail_cannot_be_detected_from_remote_prefix_alone(self):
        result = verify_history([self.first], self.trusted, witness=None)
        self.assertEqual(result["sequence"], 1)

    def test_failed_verification_does_not_advance_witness(self):
        before = deepcopy(self.witness)
        changed = deepcopy(self.second)
        changed["signature"] = "not-base64!"
        with self.assertRaises(ValueError):
            verify_history([self.first, changed], self.trusted, self.witness)
        self.assertEqual(self.witness, before)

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

    def test_invalid_timestamp_is_rejected(self):
        changed = deepcopy(self.first)
        changed["payload"]["created_at_claim"] = "yesterday"
        with self.assertRaisesRegex(ValueError, "invalid timestamp"):
            verify_history([changed], self.trusted)

    def test_non_utc_timestamp_is_rejected(self):
        changed = deepcopy(self.first)
        changed["payload"]["created_at_claim"] = "2026-12-27T01:00:00+01:00"
        with self.assertRaisesRegex(ValueError, "must be UTC"):
            verify_history([changed], self.trusted)

    def test_boolean_sequence_is_rejected(self):
        changed = deepcopy(self.first)
        changed["payload"]["sequence"] = True
        with self.assertRaisesRegex(ValueError, "invalid sequence"):
            verify_history([changed], self.trusted)

    def test_unknown_envelope_member_is_rejected(self):
        changed = deepcopy(self.first)
        changed["unexpected"] = "extra"
        with self.assertRaisesRegex(ValueError, "invalid envelope"):
            verify_history([changed], self.trusted)

    def test_duplicate_json_members_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            strict_json_loads('{"payload": {}, "payload": {}, "signature": "x"}')

    def test_atomic_witness_write_failure_before_replace_preserves_old_witness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old)
            with self.assertRaisesRegex(OSError, "before replace"):
                write_witness_atomic(path, new, fail_at="before_replace")
            self.assertEqual(json.loads(path.read_text()), old)

    def test_failure_after_replace_requires_recovery_and_new_file_is_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old)
            with self.assertRaisesRegex(OSError, "after replace"):
                write_witness_atomic(path, new, fail_at="after_replace")
            # The rename already happened. Caller must treat durability as
            # uncertain and reconcile with the offline witness after restart.
            self.assertEqual(json.loads(path.read_text()), new)

    def test_failure_after_directory_fsync_does_not_undo_committed_witness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old)
            with self.assertRaisesRegex(OSError, "after directory fsync"):
                write_witness_atomic(path, new, fail_at="after_directory_fsync")
            self.assertEqual(json.loads(path.read_text()), new)

    def test_offline_witness_is_a_lower_bound_and_active_may_be_newer(self):
        offline = dict(self.witness, sequence=1, record_hash="1" * 64)
        active = dict(self.witness)
        self.assertTrue(compare_active_and_offline_witness(active, offline))

    def test_offline_witness_detects_active_backup_rollback(self):
        active = dict(self.witness, sequence=1, record_hash="1" * 64)
        offline = dict(self.witness)
        with self.assertRaisesRegex(ValueError, "rollback"):
            compare_active_and_offline_witness(active, offline)

    def test_same_sequence_witness_conflict_is_rejected(self):
        active = dict(self.witness, record_hash="a" * 64)
        offline = dict(self.witness, record_hash="b" * 64)
        with self.assertRaisesRegex(ValueError, "fork"):
            compare_active_and_offline_witness(active, offline)

    def test_key_rotation_requires_independent_confirmation(self):
        with self.assertRaisesRegex(ValueError, "not independently confirmed"):
            accept_key_transition(KEY_A, KEY_B, True, False)
        self.assertEqual(accept_key_transition(KEY_A, KEY_B, True, True), KEY_B)


if __name__ == "__main__":
    unittest.main()
