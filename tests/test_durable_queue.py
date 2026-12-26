import hashlib
import sqlite3

import pytest

from hv5.architecture.communication import MessageEnvelope
from hv5.architecture.durable_queue import DurableMessageQueue, DurableQueueError


def make_message(message_id="m1", payload=b"durable payload", created=10, expires=100):
    return MessageEnvelope(
        message_id, "node-a", "node-b", created, expires, payload,
        hashlib.sha256(payload).hexdigest(), b"host-signature",
    )


def verifier(sender, data, signature):
    return sender == "node-a" and signature == b"host-signature"


def test_pending_message_survives_queue_reconstruction(tmp_path):
    path = tmp_path / "queue.sqlite3"
    DurableMessageQueue(path, signature_verifier=verifier).enqueue(make_message(), now=20)
    restarted = DurableMessageQueue(path, signature_verifier=verifier)
    report = restarted.recover(now=21)
    assert [item.message_id for item in report.recovered] == ["m1"]
    assert report.expired_message_ids == ()
    assert report.quarantined_message_ids == ()


def test_acknowledgement_is_durable_and_idempotent(tmp_path):
    path = tmp_path / "queue.sqlite3"
    queue = DurableMessageQueue(path, signature_verifier=verifier)
    queue.enqueue(make_message(), now=20)
    assert queue.acknowledge("m1") is True
    assert queue.acknowledge("m1") is False
    restarted = DurableMessageQueue(path, signature_verifier=verifier)
    assert restarted.recover(now=21).recovered == ()
    assert restarted.state("m1") == "delivered"


def test_expired_pending_messages_are_marked_and_not_recovered(tmp_path):
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=verifier)
    queue.enqueue(make_message(expires=30), now=20)
    report = queue.recover(now=30)
    assert report.recovered == ()
    assert report.expired_message_ids == ("m1",)
    assert queue.state("m1") == "expired"


def test_duplicate_id_is_rejected_after_restart_even_if_delivered(tmp_path):
    path = tmp_path / "queue.sqlite3"
    queue = DurableMessageQueue(path, signature_verifier=verifier)
    queue.enqueue(make_message(), now=20)
    queue.acknowledge("m1")
    restarted = DurableMessageQueue(path, signature_verifier=verifier)
    with pytest.raises(DurableQueueError, match="replay"):
        restarted.enqueue(make_message(), now=21)


def test_invalid_signature_is_rejected_at_enqueue(tmp_path):
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=lambda *_: False)
    with pytest.raises(DurableQueueError, match="signature"):
        queue.enqueue(make_message(), now=20)
    assert queue.pending_count == 0


def test_signature_revocation_quarantines_pending_message_on_recovery(tmp_path):
    path = tmp_path / "queue.sqlite3"
    DurableMessageQueue(path, signature_verifier=verifier).enqueue(make_message(), now=20)
    restarted = DurableMessageQueue(path, signature_verifier=lambda *_: False)
    report = restarted.recover(now=21)
    assert report.recovered == ()
    assert report.quarantined_message_ids == ("m1",)
    assert restarted.state("m1") == "quarantined"


def test_payload_tampering_is_quarantined_on_recovery(tmp_path):
    path = tmp_path / "queue.sqlite3"
    DurableMessageQueue(path, signature_verifier=verifier).enqueue(make_message(), now=20)
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE messages SET payload=? WHERE message_id='m1'", (b"tampered",))
    report = DurableMessageQueue(path, signature_verifier=verifier).recover(now=21)
    assert report.recovered == ()
    assert report.quarantined_message_ids == ("m1",)


def test_pending_capacity_is_enforced_across_restart(tmp_path):
    path = tmp_path / "queue.sqlite3"
    DurableMessageQueue(path, signature_verifier=verifier, max_pending=1).enqueue(make_message("m1"), now=20)
    restarted = DurableMessageQueue(path, signature_verifier=verifier, max_pending=1)
    with pytest.raises(DurableQueueError, match="capacity"):
        restarted.enqueue(make_message("m2"), now=21)


def test_failed_capacity_insert_does_not_consume_message_id(tmp_path):
    path = tmp_path / "queue.sqlite3"
    queue = DurableMessageQueue(path, signature_verifier=verifier, max_pending=1)
    queue.enqueue(make_message("m1"), now=20)
    with pytest.raises(DurableQueueError, match="capacity"):
        queue.enqueue(make_message("m2"), now=21)
    queue.acknowledge("m1")
    queue.enqueue(make_message("m2"), now=22)
    assert queue.state("m2") == "pending"


def test_database_symlink_is_rejected(tmp_path):
    target = tmp_path / "target.sqlite3"
    DurableMessageQueue(target, signature_verifier=verifier)
    link = tmp_path / "queue-link.sqlite3"
    link.symlink_to(target)
    with pytest.raises(DurableQueueError, match="symlink"):
        DurableMessageQueue(link, signature_verifier=verifier)


def test_invalid_now_and_queue_configuration_are_rejected(tmp_path):
    with pytest.raises(DurableQueueError, match="positive"):
        DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=verifier, max_pending=True)
    queue = DurableMessageQueue(tmp_path / "queue.sqlite3", signature_verifier=verifier)
    with pytest.raises(DurableQueueError, match="integer"):
        queue.recover(now=True)
