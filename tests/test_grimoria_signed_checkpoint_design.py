"""Synthetic signed-checkpoint protocol and witness failure tests.

The signer and canonical JSON helper are test doubles, not Ed25519 or RFC 8785.
The filesystem tests inject process-level failures; they are not power-loss proofs.
"""

import base64
import hashlib
import json
import os
import re
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime
from pathlib import Path


DOMAIN = b"GRIMORIA-SIGNED-CHECKPOINT-V1\0"
TRANSITION_DOMAIN = b"GRIMORIA-KEY-EPOCH-TRANSITION-V1\0"
KEY_A = hashlib.sha256(b"synthetic public key A").hexdigest()
KEY_B = hashlib.sha256(b"synthetic public key B").hexdigest()


def canonical(value):
    # Deterministic test serialization only; explicitly not RFC 8785/JCS.
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def strict_json_loads_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def strict_json_loads(raw):
    def reject_constant(value):
        raise ValueError(f"invalid JSON numeric constant: {value}")
    return json.loads(
        raw, object_pairs_hook=strict_json_loads_pairs,
        parse_constant=reject_constant,
    )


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


RFC3339_UTC = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z$")


def validate_rfc3339_utc(value):
    # Narrow profile: UTC Z only; leap seconds are rejected by datetime.
    if not isinstance(value, str) or not RFC3339_UTC.fullmatch(value):
        raise ValueError("invalid RFC3339 UTC timestamp")
    try:
        datetime.strptime(value[:-1].split(".", 1)[0], "%Y-%m-%dT%H:%M:%S")
    except ValueError as exc:
        raise ValueError("invalid RFC3339 UTC timestamp") from exc
    return True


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

    validate_rfc3339_utc(payload["created_at_claim"])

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


WITNESS_FIELDS = {"session_id", "sequence", "record_hash", "key_id"}


def validate_witness(witness):
    if not isinstance(witness, dict) or set(witness) != WITNESS_FIELDS:
        raise ValueError("invalid witness fields")
    if not _is_lower_hex(witness["session_id"], 32):
        raise ValueError("invalid witness session id")
    if not isinstance(witness["sequence"], int) or isinstance(witness["sequence"], bool) or witness["sequence"] < 1:
        raise ValueError("invalid witness sequence")
    if not _is_lower_hex(witness["record_hash"], 64):
        raise ValueError("invalid witness record hash")
    if not _is_lower_hex(witness["key_id"], 64):
        raise ValueError("invalid witness key id")
    return True


def verify_history(records, trusted_keys, witness=None, expected_session_id=None):
    previous_hash = None
    previous_sequence = 0
    accepted_hashes = {}
    chain_session = expected_session_id
    pinned_key_id = None
    previous_event_count = None
    if expected_session_id is not None and not _is_lower_hex(expected_session_id, 32):
        raise ValueError("invalid expected session id")
    if witness is not None:
        validate_witness(witness)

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
        if previous_event_count is not None and payload["event_count"] <= previous_event_count:
            raise ValueError("event_count must increase monotonically")
        if pinned_key_id is None:
            pinned_key_id = payload["key_id"]
        elif payload["key_id"] != pinned_key_id:
            raise ValueError("key changed without a new trust epoch")
        accepted_hashes[payload["sequence"]] = current_hash
        previous_hash = current_hash
        previous_sequence = payload["sequence"]
        previous_event_count = payload["event_count"]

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


def write_witness_atomic(path, witness, current_witness=None, allow_initial=False, fail_at=None):
    """Testable model; candidate must extend the currently trusted witness."""
    validate_witness(witness)
    path = Path(path)
    if current_witness is None:
        if not allow_initial:
            raise ValueError("initial witness requires explicit trust ceremony")
        if path.exists():
            raise ValueError("existing witness requires an expected current witness")
    else:
        validate_witness(current_witness)
        if not path.exists():
            raise ValueError("active witness missing")
        active = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict_json_loads_pairs)
        validate_witness(active)
        if active != current_witness:
            raise ValueError("active witness differs from trusted current witness")
        if witness["session_id"] != current_witness["session_id"] or witness["key_id"] != current_witness["key_id"]:
            raise ValueError("witness identity cannot change within an epoch")
        if witness["sequence"] != current_witness["sequence"] + 1:
            raise ValueError("candidate witness must advance exactly one sequence")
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
        stored = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=strict_json_loads_pairs)
        validate_witness(stored)
        if stored != witness:
            raise ValueError("witness read-back mismatch")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def compare_active_and_offline_witness(active, offline):
    # Offline copy is a periodic lower-bound checkpoint, not a mirror.
    # Active may legitimately be newer; it may never be older or forked at
    # the same sequence. Both must identify the same session and key epoch.
    validate_witness(active)
    validate_witness(offline)
    for field in ("session_id", "key_id"):
        if active[field] != offline[field]:
            raise ValueError(f"witness {field} mismatch")
    if active["sequence"] < offline["sequence"]:
        raise ValueError("active witness rollback")
    if active["sequence"] == offline["sequence"] and active["record_hash"] != offline["record_hash"]:
        raise ValueError("witness fork")
    return True


def recover_witness_after_uncertain_write(path, previous_active, candidate,
                                          offline, remote_records, trusted_keys):
    """Restart-recovery decision model; performs no witness write itself."""
    validate_witness(previous_active)
    validate_witness(candidate)
    validate_witness(offline)
    active = json.loads(Path(path).read_text(encoding="utf-8"),
                        object_pairs_hook=strict_json_loads_pairs)
    validate_witness(active)
    compare_active_and_offline_witness(active, offline)
    verified_head = verify_history(remote_records, trusted_keys, offline)
    candidate_sequence = candidate["sequence"]
    if candidate_sequence != previous_active["sequence"] + 1:
        raise ValueError("candidate must extend the previous active witness by one sequence")
    if candidate["session_id"] != offline["session_id"] or candidate["key_id"] != offline["key_id"]:
        raise ValueError("candidate witness identity differs from trusted epoch")
    if candidate_sequence > len(remote_records):
        raise ValueError("candidate is absent from verified remote chain")
    candidate_record = remote_records[candidate_sequence - 1]
    candidate_hash = record_hash(candidate_record)
    if (candidate_hash != candidate["record_hash"]
            or candidate_record["payload"]["session_id"] != candidate["session_id"]
            or candidate_record["payload"]["key_id"] != candidate["key_id"]):
        raise ValueError("candidate differs from verified remote chain")
    active_sequence = active["sequence"]
    if active_sequence > len(remote_records):
        raise ValueError("active witness is ahead of verified remote chain")
    active_record = remote_records[active_sequence - 1]
    if (record_hash(active_record) != active["record_hash"]
            or active_record["payload"]["session_id"] != active["session_id"]
            or active_record["payload"]["key_id"] != active["key_id"]):
        raise ValueError("active witness differs from verified remote chain")
    if active == candidate:
        if verified_head["sequence"] < candidate_sequence:
            raise ValueError("verified remote chain is shorter than candidate")
        return "candidate_present_durability_previously_uncertain"
    if active == previous_active:
        if active["session_id"] != candidate["session_id"] or active["key_id"] != candidate["key_id"]:
            raise ValueError("active witness identity mismatch during recovery")
        return "reconciled_old_state_retry_candidate"
    raise ValueError("active witness matches neither prior nor candidate state; fail closed")


def activate_key_transition_once(transition, active_epoch_state, old_verifier,
                                 expected_next_key_id, approval_key_id,
                                 approval_verifier):
    """Model one-time activation against the locally current epoch state."""
    required = {"session_id", "key_id", "final_sequence", "final_record_hash"}
    if not isinstance(active_epoch_state, dict) or set(active_epoch_state) != required:
        raise ValueError("active trust state is not an untransitioned epoch")
    previous_witness = {
        "session_id": active_epoch_state["session_id"],
        "sequence": active_epoch_state["final_sequence"],
        "record_hash": active_epoch_state["final_record_hash"],
        "key_id": active_epoch_state["key_id"],
    }
    following = verify_key_transition(
        transition, previous_witness, active_epoch_state["key_id"], old_verifier,
        expected_next_key_id, approval_key_id, approval_verifier,
    )
    return {
        "session_id": following["session_id"],
        "key_id": following["key_id"],
        "activation_sequence": 1,
        "accepted_transition_hash": hashlib.sha256(canonical(transition)).hexdigest(),
    }


def verify_key_transition(transition, expected_previous_witness,
                          old_key_id, old_verifier, expected_next_key_id,
                          approval_key_id, approval_verifier):
    fields = {"payload", "old_key_signature", "approval_key_id",
              "independent_approval_signature"}
    if not isinstance(transition, dict) or set(transition) != fields:
        raise ValueError("invalid transition envelope")
    payload = transition["payload"]
    if not isinstance(payload, dict) or set(payload) != {
        "protocol", "previous_epoch", "next_epoch", "created_at_claim"
    }:
        raise ValueError("invalid transition payload")
    if payload["protocol"] != "grimoria.key-epoch-transition.v1":
        raise ValueError("unsupported transition protocol")
    validate_rfc3339_utc(payload["created_at_claim"])
    previous, following = payload["previous_epoch"], payload["next_epoch"]
    if not isinstance(previous, dict) or set(previous) != {
        "session_id", "key_id", "final_sequence", "final_record_hash"
    }:
        raise ValueError("invalid previous epoch")
    if not isinstance(following, dict) or set(following) != {
        "session_id", "key_id", "activation_sequence"
    }:
        raise ValueError("invalid next epoch")
    validate_witness(expected_previous_witness)
    declared_previous = {
        "session_id": previous["session_id"], "sequence": previous["final_sequence"],
        "record_hash": previous["final_record_hash"], "key_id": previous["key_id"],
    }
    validate_witness(declared_previous)
    if declared_previous != expected_previous_witness:
        raise ValueError("previous epoch does not match independently trusted final witness")
    if not _is_lower_hex(following["session_id"], 32) or not _is_lower_hex(following["key_id"], 64):
        raise ValueError("invalid next epoch identity")
    if following["session_id"] == previous["session_id"]:
        raise ValueError("new epoch requires a new session id")
    if not isinstance(following["activation_sequence"], int) or isinstance(following["activation_sequence"], bool) or following["activation_sequence"] != 1:
        raise ValueError("invalid activation sequence")
    if previous["key_id"] != old_key_id or previous["key_id"] == following["key_id"]:
        raise ValueError("transition key linkage mismatch")
    if not _is_lower_hex(expected_next_key_id, 64) or following["key_id"] != expected_next_key_id:
        raise ValueError("new key fingerprint does not match independently pinned key")
    if not _is_lower_hex(approval_key_id, 64) or transition["approval_key_id"] != approval_key_id:
        raise ValueError("independent approval key mismatch")
    if approval_key_id in {old_key_id, following["key_id"]}:
        raise ValueError("approval authority must be distinct from both epoch keys")
    message = TRANSITION_DOMAIN + canonical(payload)
    try:
        old_sig = base64.b64decode(transition["old_key_signature"], validate=True)
        approval_sig = base64.b64decode(transition["independent_approval_signature"], validate=True)
        if base64.b64encode(old_sig).decode("ascii") != transition["old_key_signature"]:
            raise ValueError("non-canonical old signature")
        if base64.b64encode(approval_sig).decode("ascii") != transition["independent_approval_signature"]:
            raise ValueError("non-canonical approval signature")
    except Exception as exc:
        raise ValueError("invalid transition signature encoding") from exc
    if not old_verifier.verify(message, old_sig):
        raise ValueError("invalid old-key transition signature")
    if not approval_verifier.verify(message, approval_sig):
        raise ValueError("independent approval verification failed")
    return following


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

    def test_rfc3339_timestamp_boundaries_are_strict(self):
        invalid = ("yesterday", "2026-02-30T00:00:00Z",
                   "2026-12-27 00:00:00Z", "2026-12-27T00:00Z",
                   "2026-12-27T00:00:60Z", "2026-12-27T00:00:00z",
                   "2026-12-27T01:00:00+01:00")
        for value in invalid:
            with self.subTest(value=value):
                changed = deepcopy(self.first["payload"])
                changed["created_at_claim"] = value
                record = seal(changed, KEY_A, self.signer)
                with self.assertRaisesRegex(ValueError, "RFC3339 UTC"):
                    verify_history([record], self.trusted)

    def test_rfc3339_fractional_seconds_are_accepted(self):
        changed = deepcopy(self.first["payload"])
        changed["created_at_claim"] = "2026-12-27T00:00:00.123456789Z"
        record = seal(changed, KEY_A, self.signer)
        self.assertEqual(verify_history([record], self.trusted)["sequence"], 1)

    def test_event_count_must_increase_monotonically(self):
        for count in (self.first["payload"]["event_count"], 0):
            with self.subTest(count=count):
                changed = deepcopy(self.second["payload"])
                changed["event_count"] = count
                record = seal(changed, KEY_A, self.signer)
                with self.assertRaisesRegex(ValueError, "event_count must increase"):
                    verify_history([self.first, record], self.trusted)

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

    def test_non_json_numeric_constants_are_rejected(self):
        for raw in ('{"n": NaN}', '{"n": Infinity}', '{"n": -Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, "invalid JSON numeric constant"):
                    strict_json_loads(raw)

    def test_non_ascii_timestamp_digits_are_rejected(self):
        changed = deepcopy(self.first["payload"])
        changed["created_at_claim"] = "２０２６-12-27T00:00:00Z"
        record = seal(changed, KEY_A, self.signer)
        with self.assertRaisesRegex(ValueError, "RFC3339 UTC"):
            verify_history([record], self.trusted)

    def test_witness_schema_and_types_are_strict(self):
        cases = [
            (dict(self.witness, extra=True), "invalid witness fields"),
            (dict(self.witness, sequence=True), "invalid witness sequence"),
            (dict(self.witness, sequence=0), "invalid witness sequence"),
            (dict(self.witness, record_hash="bad"), "invalid witness record hash"),
            (dict(self.witness, key_id="A" * 64), "invalid witness key id"),
            (dict(self.witness, session_id="bad"), "invalid witness session id"),
        ]
        for malformed, error in cases:
            with self.subTest(error=error):
                with self.assertRaisesRegex(ValueError, error):
                    verify_history([self.first, self.second], self.trusted, malformed)

    def test_witness_write_requires_exactly_one_step_and_same_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            skipped = dict(self.witness, sequence=3, record_hash="c" * 64)
            with self.assertRaisesRegex(ValueError, "exactly one sequence"):
                write_witness_atomic(path, skipped, current_witness=old)
            changed_epoch = dict(self.witness, key_id=KEY_B)
            with self.assertRaisesRegex(ValueError, "identity cannot change"):
                write_witness_atomic(path, changed_epoch, current_witness=old)

    def test_witness_write_rejects_stale_expected_predecessor(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            stale = dict(old, record_hash="a" * 64)
            with self.assertRaisesRegex(ValueError, "differs from trusted current"):
                write_witness_atomic(path, self.witness, current_witness=stale)

    def test_witness_write_rejects_malformed_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            malformed = dict(self.witness, sequence=True)
            with self.assertRaisesRegex(ValueError, "invalid witness sequence"):
                write_witness_atomic(path, malformed)
            self.assertFalse(path.exists())

    def test_atomic_witness_write_failure_before_replace_preserves_old_witness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old, allow_initial=True)
            with self.assertRaisesRegex(OSError, "before replace"):
                write_witness_atomic(path, new, current_witness=old, fail_at="before_replace")
            self.assertEqual(json.loads(path.read_text()), old)

    def test_failure_after_replace_requires_recovery_and_new_file_is_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old, allow_initial=True)
            with self.assertRaisesRegex(OSError, "after replace"):
                write_witness_atomic(path, new, current_witness=old, fail_at="after_replace")
            # The rename already happened. Caller must treat durability as
            # uncertain and reconcile with the offline witness after restart.
            self.assertEqual(json.loads(path.read_text()), new)

    def test_failure_after_directory_fsync_does_not_undo_committed_witness(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash="1" * 64)
            new = dict(self.witness)
            write_witness_atomic(path, old, allow_initial=True)
            with self.assertRaisesRegex(OSError, "after directory fsync"):
                write_witness_atomic(path, new, current_witness=old, fail_at="after_directory_fsync")
            self.assertEqual(json.loads(path.read_text()), new)

    def test_restart_recovery_accepts_visible_candidate_only_after_remote_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            with self.assertRaisesRegex(OSError, "after replace"):
                write_witness_atomic(path, self.witness, current_witness=old,
                                     fail_at="after_replace")
            result = recover_witness_after_uncertain_write(
                path, old, self.witness, old, [self.first, self.second], self.trusted
            )
            self.assertEqual(result, "candidate_present_durability_previously_uncertain")

    def test_restart_recovery_identifies_old_witness_for_manual_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            result = recover_witness_after_uncertain_write(
                path, old, self.witness, old, [self.first, self.second], self.trusted
            )
            self.assertEqual(result, "reconciled_old_state_retry_candidate")

    def test_restart_recovery_rejects_candidate_that_skips_active_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            skipped = dict(self.witness, sequence=3, record_hash="c" * 64)
            with self.assertRaisesRegex(ValueError, "extend the previous active witness"):
                recover_witness_after_uncertain_write(
                    path, old, skipped, old, [self.first, self.second], self.trusted
                )

    def test_restart_recovery_rejects_remote_chain_not_matching_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "witness.json"
            old = dict(self.witness, sequence=1, record_hash=self.first_hash)
            write_witness_atomic(path, old, allow_initial=True)
            wrong_candidate = dict(self.witness, record_hash="f" * 64)
            with self.assertRaisesRegex(ValueError, "candidate differs"):
                recover_witness_after_uncertain_write(
                    path, old, wrong_candidate, old, [self.first, self.second], self.trusted
                )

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

    def _make_transition_fixture(self):
        payload = {
            "protocol": "grimoria.key-epoch-transition.v1",
            "previous_epoch": {"session_id": self.witness["session_id"], "key_id": KEY_A,
                               "final_sequence": 2, "final_record_hash": self.second_hash},
            "next_epoch": {"session_id": "fedcba9876543210fedcba9876543210",
                           "key_id": KEY_B, "activation_sequence": 1},
            "created_at_claim": "2026-12-27T00:00:00Z",
        }
        message = TRANSITION_DOMAIN + canonical(payload)
        approval = SyntheticSigner(b"independent approval authority")
        approval_id = hashlib.sha256(b"approval public key").hexdigest()
        transition = {
            "payload": payload,
            "old_key_signature": base64.b64encode(self.signer.sign(message)).decode("ascii"),
            "approval_key_id": approval_id,
            "independent_approval_signature": base64.b64encode(approval.sign(message)).decode("ascii"),
        }
        return payload, transition, approval, approval_id

    def test_key_epoch_transition_requires_two_distinct_authorizations(self):
        _, transition, approval, approval_id = self._make_transition_fixture()
        self.assertEqual(verify_key_transition(
            transition, self.witness, KEY_A, self.signer, KEY_B,
            approval_id, approval
        )["key_id"], KEY_B)
        transition["independent_approval_signature"] = base64.b64encode(b"wrong").decode("ascii")
        with self.assertRaisesRegex(ValueError, "independent approval"):
            verify_key_transition(transition, self.witness, KEY_A, self.signer,
                                  KEY_B, approval_id, approval)

    def test_transition_activation_is_one_time_and_rejects_replay(self):
        _, transition, approval, approval_id = self._make_transition_fixture()
        active = {
            "session_id": self.witness["session_id"], "key_id": KEY_A,
            "final_sequence": self.witness["sequence"],
            "final_record_hash": self.witness["record_hash"],
        }
        next_state = activate_key_transition_once(
            transition, active, self.signer, KEY_B, approval_id, approval
        )
        self.assertEqual(next_state["session_id"], transition["payload"]["next_epoch"]["session_id"])
        self.assertEqual(next_state["key_id"], KEY_B)
        with self.assertRaisesRegex(ValueError, "untransitioned epoch"):
            activate_key_transition_once(
                transition, next_state, self.signer, KEY_B, approval_id, approval
            )

    def test_transition_rejects_untrusted_previous_head(self):
        _, transition, approval, approval_id = self._make_transition_fixture()
        wrong_previous = dict(self.witness, record_hash="e" * 64)
        with self.assertRaisesRegex(ValueError, "independently trusted final witness"):
            verify_key_transition(transition, wrong_previous, KEY_A, self.signer,
                                  KEY_B, approval_id, approval)

    def test_transition_rejects_same_approval_and_old_key(self):
        _, transition, approval, _ = self._make_transition_fixture()
        transition["approval_key_id"] = KEY_A
        with self.assertRaisesRegex(ValueError, "distinct"):
            verify_key_transition(transition, self.witness, KEY_A, self.signer,
                                  KEY_B, KEY_A, self.signer)

    def test_transition_rejects_approval_key_equal_to_new_epoch_key(self):
        _, transition, approval, _ = self._make_transition_fixture()
        transition["approval_key_id"] = KEY_B
        with self.assertRaisesRegex(ValueError, "distinct"):
            verify_key_transition(transition, self.witness, KEY_A, self.signer,
                                  KEY_B, KEY_B, approval)

    def test_transition_rejects_wrong_new_key_fingerprint(self):
        _, transition, approval, approval_id = self._make_transition_fixture()
        with self.assertRaisesRegex(ValueError, "new key fingerprint"):
            verify_key_transition(transition, self.witness, KEY_A, self.signer,
                                  KEY_A, approval_id, approval)

    def test_transition_rejects_boolean_activation_sequence(self):
        payload, transition, approval, approval_id = self._make_transition_fixture()
        transition["payload"]["next_epoch"]["activation_sequence"] = True
        message = TRANSITION_DOMAIN + canonical(payload)
        transition["old_key_signature"] = base64.b64encode(self.signer.sign(message)).decode("ascii")
        transition["independent_approval_signature"] = base64.b64encode(approval.sign(message)).decode("ascii")
        with self.assertRaisesRegex(ValueError, "activation sequence"):
            verify_key_transition(transition, self.witness, KEY_A, self.signer,
                                  KEY_B, approval_id, approval)



if __name__ == "__main__":
    unittest.main()
