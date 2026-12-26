import hashlib

import pytest

from hv5.architecture.communication import (
    CommunicationError, MeshNetworkSimulator, MessageEnvelope,
    PendingMessage, envelope_signing_bytes,
)


def _message(message_id="m1", sender="a", recipient="c", payload=b"hello", created=10, expires=100):
    envelope = MessageEnvelope(
        message_id, sender, recipient, created, expires, payload,
        hashlib.sha256(payload).hexdigest(), b"test-signature",
    )
    return envelope


def _network(verifier=lambda sender, data, signature: signature == b"test-signature"):
    network = MeshNetworkSimulator(signature_verifier=verifier)
    for node in ("a", "b", "c"):
        network.add_node(node)
    return network


def test_routes_over_shortest_available_path():
    network = _network()
    network.set_link("a", "b")
    network.set_link("b", "c")
    network.set_link("a", "c")
    assert network.route("a", "c") == ("a", "c")


def test_partition_queues_message_and_later_forwards_it():
    network = _network()
    result = network.submit(_message(), now=20)
    assert isinstance(result, PendingMessage)
    assert network.pending_count == 1
    network.set_link("a", "b")
    network.set_link("b", "c")
    delivered = network.flush(now=21)
    assert len(delivered) == 1
    assert delivered[0].route == ("a", "b", "c")
    assert delivered[0].payload == b"hello"
    assert network.pending_count == 0


def test_no_delivery_when_partition_remains():
    network = _network()
    network.submit(_message(), now=20)
    assert network.flush(now=21) == ()
    assert network.pending_count == 1


def test_duplicate_message_id_is_rejected():
    network = _network()
    network.set_link("a", "c")
    network.submit(_message(), now=20)
    with pytest.raises(CommunicationError, match="replay"):
        network.submit(_message(), now=20)


def test_invalid_signature_is_rejected():
    network = _network(verifier=lambda sender, data, signature: False)
    with pytest.raises(CommunicationError, match="signature"):
        network.submit(_message(), now=20)


def test_expired_and_future_messages_are_rejected():
    network = _network()
    with pytest.raises(CommunicationError):
        network.submit(_message(created=30), now=20)
    with pytest.raises(CommunicationError):
        network.submit(_message(expires=20), now=20)


def test_payload_digest_mismatch_is_rejected():
    with pytest.raises(CommunicationError, match="digest"):
        MessageEnvelope("m", "a", "c", 1, 5, b"data", "0" * 64, b"sig")


def test_expired_pending_messages_are_discarded():
    network = _network()
    network.submit(_message(expires=30), now=20)
    assert network.flush(now=30) == ()
    assert network.pending_count == 0


def test_link_requires_registered_distinct_nodes():
    network = _network()
    with pytest.raises(CommunicationError):
        network.set_link("a", "missing")
    with pytest.raises(CommunicationError):
        network.set_link("a", "a")


def test_signature_bytes_bind_routing_and_payload_digest():
    envelope = _message()
    signed = envelope_signing_bytes(envelope)
    assert b'"sender":"a"' in signed
    assert envelope.payload_sha256.encode() in signed
