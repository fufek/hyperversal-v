import pytest

from hv5.voyager.interstellar_comms import (
    LinkProfile, packetize, reassemble, simulate_transmission,
)


def test_packet_round_trip_and_integrity():
    payload = b"hello Voyager" * 100
    packets = packetize(payload, 17)
    assert reassemble(packets) == payload


def test_empty_payload_has_one_empty_packet():
    packets = packetize(b"", 8)
    assert len(packets) == 1
    assert reassemble(packets) == b""


def test_corrupt_packet_is_rejected():
    packet = packetize(b"payload", 32)[0]
    corrupt = type(packet)(packet.sequence, packet.total_packets, "00", packet.payload_sha256)
    with pytest.raises(ValueError, match="checksum"):
        reassemble([corrupt])


def test_missing_packet_is_rejected():
    packets = packetize(b"x" * 40, 10)
    with pytest.raises(ValueError, match="incomplete"):
        reassemble(packets[:-1])


def test_transmission_model_calculates_serialization_and_propagation():
    profile = LinkProfile("Voyager 1", 1000.0, 8.0, 4)
    result = simulate_transmission(b"12345678", profile)
    assert result["packet_count"] == 2
    assert result["serialization_seconds"] == 8.0
    assert result["earliest_last_bit_arrival_seconds"] == 1008.0
    assert "no RF transmission" in result["limitations"][0]


@pytest.mark.parametrize("profile", [
    LinkProfile("Voyager 3", 1, 1),
    LinkProfile("Voyager 1", -1, 1),
    LinkProfile("Voyager 2", 1, 0),
])
def test_invalid_link_profiles_are_rejected(profile):
    with pytest.raises(ValueError):
        simulate_transmission(b"x", profile)
