"""Offline packetization and propagation model for a hypothetical Voyager link.

This module DOES NOT transmit radio signals or connect to NASA/JPL/DSN.
All link parameters are explicit simulation inputs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Iterable


@dataclass(frozen=True)
class LinkProfile:
    spacecraft: str
    one_way_light_time_seconds: float
    bitrate_bps: float
    max_payload_bytes: int = 256

    def validate(self) -> None:
        if self.spacecraft not in {"Voyager 1", "Voyager 2"}:
            raise ValueError("spacecraft must be Voyager 1 or Voyager 2")
        if not math.isfinite(self.one_way_light_time_seconds) or self.one_way_light_time_seconds < 0:
            raise ValueError("one-way light time must be finite and non-negative")
        if not math.isfinite(self.bitrate_bps) or self.bitrate_bps <= 0:
            raise ValueError("bitrate must be finite and positive")
        if self.max_payload_bytes < 1:
            raise ValueError("max_payload_bytes must be positive")


@dataclass(frozen=True)
class Packet:
    sequence: int
    total_packets: int
    payload_hex: str
    payload_sha256: str


def packetize(payload: bytes, max_payload_bytes: int) -> list[Packet]:
    if max_payload_bytes < 1:
        raise ValueError("max_payload_bytes must be positive")
    chunks = [payload[i:i + max_payload_bytes] for i in range(0, len(payload), max_payload_bytes)]
    if not chunks:
        chunks = [b""]
    total = len(chunks)
    return [
        Packet(i, total, chunk.hex(), hashlib.sha256(chunk).hexdigest())
        for i, chunk in enumerate(chunks)
    ]


def reassemble(packets: Iterable[Packet]) -> bytes:
    ordered = sorted(packets, key=lambda p: p.sequence)
    if not ordered:
        return b""
    expected = ordered[0].total_packets
    if len(ordered) != expected or [p.sequence for p in ordered] != list(range(expected)):
        raise ValueError("packet set is incomplete or has duplicate sequence numbers")
    result = bytearray()
    for packet in ordered:
        chunk = bytes.fromhex(packet.payload_hex)
        if hashlib.sha256(chunk).hexdigest() != packet.payload_sha256:
            raise ValueError(f"packet {packet.sequence} checksum mismatch")
        if packet.total_packets != expected:
            raise ValueError("inconsistent packet count")
        result.extend(chunk)
    return bytes(result)


def simulate_transmission(payload: bytes, profile: LinkProfile) -> dict:
    """Return a deterministic *model* of serialization and propagation time."""
    profile.validate()
    packets = packetize(payload, profile.max_payload_bytes)
    wire_bytes = sum(len(bytes.fromhex(p.payload_hex)) for p in packets)
    serialization_seconds = (wire_bytes * 8) / profile.bitrate_bps
    propagation_seconds = profile.one_way_light_time_seconds
    return {
        "model": "ideal_store_and_forward_lower_bound",
        "spacecraft": profile.spacecraft,
        "payload_bytes": len(payload),
        "packet_count": len(packets),
        "bitrate_bps": profile.bitrate_bps,
        "one_way_light_time_seconds": propagation_seconds,
        "serialization_seconds": serialization_seconds,
        "earliest_last_bit_arrival_seconds": propagation_seconds + serialization_seconds,
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
        "packets": [asdict(packet) for packet in packets],
        "limitations": [
            "simulation only; no RF transmission or DSN connection",
            "does not model coding, modulation, framing overhead, antenna geometry, Doppler, noise or retransmission",
            "uses caller-supplied light time and bitrate; these are not live spacecraft telemetry",
        ],
    }


def report_json(payload: bytes, profile: LinkProfile) -> str:
    return json.dumps(simulate_transmission(payload, profile), indent=2, sort_keys=True)
