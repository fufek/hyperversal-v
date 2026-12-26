import hashlib
import pytest
from hv5.architecture.communication import MessageEnvelope
from hv5.architecture.delivery import DeliveryProtocolError, DurableMessageReceiver
from hv5.architecture.durable_queue import DurableMessageQueue, DurableQueueError

def make_message(message_id="m1", payload=b"hello", created=10, expires=100):
    return MessageEnvelope(message_id, "node-a", "node-b", created, expires, payload,
                           hashlib.sha256(payload).hexdigest(), b"sender-signature")

def message_verifier(sender, data, signature):
    return sender == "node-a" and signature == b"sender-signature"

def ack_signer(recipient, data):
    return b"ack:" + recipient.encode() + b":" + hashlib.sha256(data).digest()

def ack_verifier(recipient, data, signature):
    return signature == ack_signer(recipient, data)

def make_receiver(path):
    return DurableMessageReceiver(path, message_signature_verifier=message_verifier, acknowledgement_signer=ack_signer)

def test_receiver_persists_before_ack_and_duplicate_is_idempotent(tmp_path):
    path = tmp_path / "inbox.sqlite3"
    receiver = make_receiver(path)
    first = receiver.accept(make_message(), now=20)
    assert first.status == "accepted" and receiver.get_payload("m1") == b"hello"
    restarted = make_receiver(path)
    duplicate = restarted.accept(make_message(), now=21)
    assert duplicate.status == "duplicate" and restarted.message_count == 1

def test_same_message_id_with_different_payload_is_rejected(tmp_path):
    receiver = make_receiver(tmp_path / "inbox.sqlite3")
    receiver.accept(make_message(), now=20)
    with pytest.raises(DeliveryProtocolError, match="collision"):
        receiver.accept(make_message(payload=b"changed"), now=21)

def test_receiver_rejects_bad_signature_and_expired_message(tmp_path):
    receiver = DurableMessageReceiver(tmp_path / "bad.sqlite3", message_signature_verifier=lambda *_: False,
                                      acknowledgement_signer=ack_signer)
    with pytest.raises(DeliveryProtocolError, match="signature"):
        receiver.accept(make_message(), now=20)
    with pytest.raises(DeliveryProtocolError, match="valid"):
        make_receiver(tmp_path / "expired.sqlite3").accept(make_message(expires=20), now=20)

def test_authenticated_receipt_binds_message_and_ack_stops_retry(tmp_path):
    message = make_message()
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=message_verifier,
                                acknowledgement_verifier=ack_verifier)
    queue.enqueue(message, now=20)
    receipt = make_receiver(tmp_path / "inbox.sqlite3").accept(message, now=21).acknowledgement
    assert queue.acknowledge_receipt(receipt, now=21) is True
    assert queue.acknowledge_receipt(receipt, now=21) is False
    assert queue.state("m1") == "delivered"
    assert queue.claim_due(now=100) == ()

def test_forged_receipt_cannot_acknowledge(tmp_path):
    from dataclasses import replace
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=message_verifier,
                                acknowledgement_verifier=ack_verifier)
    message = make_message(); queue.enqueue(message, now=20)
    receipt = make_receiver(tmp_path / "inbox.sqlite3").accept(message, now=21).acknowledgement
    with pytest.raises(DurableQueueError, match="signature|does not match"):
        queue.acknowledge_receipt(replace(receipt, recipient="node-c"), now=21)
    assert queue.state("m1") == "pending"

def test_bounded_exponential_retry_and_dead_letter_survive_restart(tmp_path):
    path = tmp_path / "queue.sqlite3"
    queue = DurableMessageQueue(path, signature_verifier=message_verifier)
    queue.enqueue(make_message(), now=20)
    assert [m.message_id for m in queue.claim_due(now=20, base_delay=5, max_delay=20, max_attempts=2)] == ["m1"]
    assert queue.claim_due(now=29, base_delay=5, max_delay=20, max_attempts=2) == ()
    restarted = DurableMessageQueue(path, signature_verifier=message_verifier)
    assert [m.message_id for m in restarted.claim_due(now=30, base_delay=5, max_delay=20, max_attempts=2)] == ["m1"]
    assert restarted.claim_due(now=50, base_delay=5, max_delay=20, max_attempts=2) == ()
    assert restarted.dead_letter_ids() == ("m1",)
    assert restarted.retry_status("m1")["dead_letter"] is True

def test_retry_schedule_and_dead_letter_parameters_are_validated(tmp_path):
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=message_verifier)
    with pytest.raises(DurableQueueError, match="max_delay"):
        queue.claim_due(now=10, base_delay=10, max_delay=2)

def test_v1_queue_database_migrates_to_retry_schema(tmp_path):
    import sqlite3
    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("""CREATE TABLE messages (
            message_id TEXT PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL,
            created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL, payload BLOB NOT NULL,
            payload_sha256 TEXT NOT NULL, signature BLOB NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('pending','delivered','expired','quarantined'))
        )""")
        message = make_message()
        connection.execute(
            "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')",
            (message.message_id, message.sender, message.recipient, message.created_at,
             message.expires_at, message.payload, message.payload_sha256, message.signature),
        )
        connection.execute("PRAGMA user_version=1")
    queue = DurableMessageQueue(path, signature_verifier=message_verifier)
    assert queue.pending_count == 1
    assert [item.message_id for item in queue.claim_due(now=20)] == ["m1"]

def test_acknowledgement_verifier_exception_fails_closed(tmp_path):
    def broken(*_args):
        raise RuntimeError("verifier offline")
    queue = DurableMessageQueue(
        tmp_path / "queue.sqlite3", signature_verifier=message_verifier,
        acknowledgement_verifier=broken,
    )
    message = make_message()
    queue.enqueue(message, now=20)
    receipt = make_receiver(tmp_path / "inbox.sqlite3").accept(message, now=21).acknowledgement
    with pytest.raises(DurableQueueError, match="signature"):
        queue.acknowledge_receipt(receipt, now=21)
    assert queue.state("m1") == "pending"

def test_ack_signer_failure_keeps_durable_inbox_for_safe_redelivery(tmp_path):
    path = tmp_path / "inbox.sqlite3"
    def unavailable(*_args):
        raise RuntimeError("signing service unavailable")
    receiver = DurableMessageReceiver(
        path, message_signature_verifier=message_verifier,
        acknowledgement_signer=unavailable,
    )
    with pytest.raises(DeliveryProtocolError, match="signing failed"):
        receiver.accept(make_message(), now=20)
    assert receiver.message_count == 1
    recovered = make_receiver(path).accept(make_message(), now=21)
    assert recovered.status == "duplicate"
