"""Synthetic protocol tests for the signed-checkpoint design.

The fake signer below is intentionally NOT cryptography. It exercises envelope,
chain, rollback, and witness semantics without adding a crypto dependency.
"""

import hashlib
import json
import unittest
from copy import deepcopy


DOMAIN = b"GRIMORIA-SIGNED-CHECKPOINT-V1\0"


def canonical(value):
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
    signature = signer.sign(payload_bytes(body))
    envelope = {"payload": body, "signature_test_only": signature}
    return envelope


def record_hash(envelope):
    return hashlib.sha256(canonical(envelope)).hexdigest()


def verify_envelope(envelope, trusted_keys):
    if set(envelope) != {"payload", "signature_test_only"}:
        raise ValueError("invalid envelope fields")
    payload = envelope["payload"]
    key_id = payload.get("key_id")
    verifier = trusted_keys.get(key_id)
    if verifier is None:
        raise ValueError("unknown key")
    if payload.get("algorithm") != "TEST-ONLY-NOT-ED25519":
        raise ValueError("unexpected algorithm")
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
        if sequence in accepted_hashes and accepted_hashes[sequence] != current_hash:
            raise ValueError("same-sequence fork")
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
    return {
        "sequence": previous_sequence,
        "record_hash": previous_hash,
    }


def make_record(sequence, previous_hash, signer, key_id="key-A"):
    payload = {
        "schema_version": 1,
        "domain": "grimoria.annotation-history.checkpoint",
        "algorithm": "TEST-ONLY-NOT-ED25519",
        "session_id": "opaque-session-01",
        "sequence": sequence,
        "previous_record_hash": previous_hash,
        "chain_head": {
            "event_count": sequence + 2,
            "last_event_id": f"event-{sequence + 2:03d}",
            "head_hash": hashlib.sha256(f"head-{sequence}".encode()).hexdigest(),
        },
        "created_at_claim": "2026-12-27T00:00:00Z",
    }
    return seal(payload, key_id, signer)


class SignedCheckpointProtocolTests(unittest.TestCase):
    def setUp(self):
        self.signer = SyntheticSigner(b"synthetic-private-material")
        self.trusted = {"key-A": self.signer}
        self.first = make_record(1, None, self.signer)
        self.first_hash = record_hash(self.first)
        self.second = make_record(2, self.first_hash, self.signer)
        self.second_hash = record_hash(self.second)
        self.witness = {"sequence": 2, "record_hash": self.second_hash}

    def test_valid_signature_and_linked_history_are_accepted(self):
        result = verify_history([self.first, self.second], self.trusted)
        self.assertEqual(result["sequence"], 2)
        self.assertEqual(result["record_hash"], self.second_hash)

    def test_signed_payload_modification_is_rejected(self):
        changed = deepcopy(self.second)
        changed["payload"]["chain_head"]["event_count"] += 1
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
        # Keep sequence and predecessor unchanged, but alter a signed chain-head
        # field so this is a genuinely distinct, validly signed record.
        alternate_payload = deepcopy(self.second["payload"])
        alternate_payload["chain_head"]["head_hash"] = "f" * 64
        alternate = seal(alternate_payload, "key-A", self.signer)
        self.assertNotEqual(record_hash(alternate), self.second_hash)

        witness = {"sequence": 2, "record_hash": self.second_hash}
        with self.assertRaisesRegex(ValueError, "fork or rewritten history"):
            verify_history([self.first, alternate], self.trusted, witness)

    def test_deleted_tail_is_detected_when_local_witness_exists(self):
        with self.assertRaisesRegex(ValueError, "rollback"):
            verify_history([self.first], self.trusted, self.witness)

    def test_deleted_tail_cannot_be_detected_from_remote_prefix_alone(self):
        # This is an intentional negative control: the old signed prefix remains valid.
        result = verify_history([self.first], self.trusted, witness=None)
        self.assertEqual(result["sequence"], 1)

    def test_failed_verification_does_not_produce_a_new_witness(self):
        witness_before = deepcopy(self.witness)
        changed = deepcopy(self.second)
        changed["signature_test_only"] = "bad"
        with self.assertRaises(ValueError):
            verify_history([self.first, changed], self.trusted, self.witness)
        self.assertEqual(self.witness, witness_before)


if __name__ == "__main__":
    unittest.main()
