"""Deterministic, explicitly idealized noisy-channel simulation.

This is not a Voyager flight-software, RF, modulation, coding, or DSN model.
It models independent packet corruption events from a caller-supplied BER.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import random
from typing import Iterable

from .interstellar_comms import LinkProfile, Packet, packetize, reassemble


@dataclass(frozen=True)
class ChannelProfile:
    bit_error_rate: float
    frame_overhead_bytes: int = 0
    max_retries: int = 0
    random_seed: int = 0

    def validate(self) -> None:
        if not math.isfinite(self.bit_error_rate) or not 0 <= self.bit_error_rate <= 1:
            raise ValueError("bit_error_rate must be between 0 and 1")
        if self.frame_overhead_bytes < 0:
            raise ValueError("frame_overhead_bytes must be non-negative")
        if self.max_retries < 0:
            raise ValueError("max_retries must be non-negative")


def _frame_error_probability(bit_count: int, ber: float) -> float:
    if bit_count < 0:
        raise ValueError("bit_count must be non-negative")
    if ber == 0:
        return 0.0
    if ber == 1:
        return 1.0 if bit_count else 0.0
    return -math.expm1(bit_count * math.log1p(-ber))


def simulate_noisy_channel(
    payload: bytes,
    link: LinkProfile,
    channel: ChannelProfile,
) -> dict:
    """Simulate stop-and-wait packet delivery with ideal acknowledgements.

    Each frame's corruption event is sampled independently from the exact
    probability implied by the supplied bit-error rate. Acknowledgements are
    assumed instantaneous apart from the return propagation delay and are
    never lost. This simplifying assumption is stated in the result.
    """
    link.validate()
    channel.validate()
    packets = packetize(payload, link.max_payload_bytes)
    rng = random.Random(channel.random_seed)
    delivered: list[Packet] = []
    attempts_total = 0
    retransmissions = 0
    elapsed = 0.0
    packet_results = []

    for packet in packets:
        data = bytes.fromhex(packet.payload_hex)
        frame_bits = (len(data) + channel.frame_overhead_bytes) * 8
        serialization = frame_bits / link.bitrate_bps
        error_probability = _frame_error_probability(frame_bits, channel.bit_error_rate)
        packet_delivered = False
        attempts = 0

        while attempts <= channel.max_retries:
            attempts += 1
            attempts_total += 1
            elapsed += serialization + 2 * link.one_way_light_time_seconds
            corrupted = rng.random() < error_probability
            if not corrupted:
                delivered.append(packet)
                packet_delivered = True
                break
            if attempts <= channel.max_retries:
                retransmissions += 1

        packet_results.append({
            "sequence": packet.sequence,
            "attempts": attempts,
            "delivered": packet_delivered,
            "frame_bits": frame_bits,
            "frame_error_probability": error_probability,
        })
        if not packet_delivered:
            break

    complete = len(delivered) == len(packets)
    reconstructed = reassemble(delivered) if complete else None
    return {
        "model": "stop_and_wait_independent_frame_errors",
        "spacecraft": link.spacecraft,
        "payload_bytes": len(payload),
        "packet_count": len(packets),
        "delivered_packets": len(delivered),
        "complete": complete,
        "payload_reassembled": reconstructed == payload if complete else False,
        "bit_error_rate_assumption": channel.bit_error_rate,
        "frame_overhead_bytes_assumption": channel.frame_overhead_bytes,
        "max_retries": channel.max_retries,
        "random_seed": channel.random_seed,
        "attempts_total": attempts_total,
        "retransmissions": retransmissions,
        "elapsed_seconds": elapsed,
        "packet_results": packet_results,
        "assumptions": [
            "independent frame corruption events derived from caller-supplied BER",
            "ideal acknowledgements: no ACK bits, processing delay, or ACK loss",
            "stop-and-wait protocol; no sliding window or contact-window scheduling",
            "caller-supplied bitrate and light time are scenario assumptions, not live telemetry",
            "simulation only; no RF transmission, DSN connection, or spacecraft command",
        ],
    }
