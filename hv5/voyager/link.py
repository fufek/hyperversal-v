"""Deterministic, ground-side communication-link emulator.

This module simulates packetization, bandwidth, propagation delay, outages,
and packet loss. It does not encode spacecraft commands or access any uplink.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Iterable


@dataclass(frozen=True)
class LinkConfig:
    bandwidth_bps: float = 160.0
    one_way_delay_s: float = 86_400.0
    max_payload_bytes: int = 256
    packet_loss_probability: float = 0.0
    outage_windows_s: tuple[tuple[float, float], ...] = ()
    seed: int = 0

    def __post_init__(self) -> None:
        if not math.isfinite(self.bandwidth_bps) or self.bandwidth_bps <= 0:
            raise ValueError("bandwidth_bps must be finite and positive")
        if not math.isfinite(self.one_way_delay_s) or self.one_way_delay_s < 0:
            raise ValueError("one_way_delay_s must be finite and non-negative")
        if self.max_payload_bytes <= 0:
            raise ValueError("max_payload_bytes must be positive")
        if not 0 <= self.packet_loss_probability <= 1:
            raise ValueError("packet_loss_probability must be between 0 and 1")
        previous_end = -math.inf
        for start, end in sorted(self.outage_windows_s):
            if start < 0 or end <= start or start < previous_end:
                raise ValueError("outage windows must be non-overlapping valid intervals")
            previous_end = end


@dataclass(frozen=True)
class PacketResult:
    sequence: int
    payload_bytes: int
    transmit_start_s: float
    transmit_end_s: float
    arrival_s: float
    delivered: bool


@dataclass(frozen=True)
class TransferResult:
    total_bytes: int
    packets: tuple[PacketResult, ...]
    completed_at_s: float
    delivered_bytes: int
    lost_packets: int

    @property
    def complete(self) -> bool:
        return self.delivered_bytes == self.total_bytes


class LinkEmulator:
    """Simulate a single FIFO link using virtual time (no sleeping)."""

    def __init__(self, config: LinkConfig):
        self.config = config
        self._rng = random.Random(config.seed)

    def _after_outages(self, start: float, duration: float) -> float:
        """Move a transmission past any outage it would overlap."""
        candidate = start
        changed = True
        while changed:
            changed = False
            end = candidate + duration
            for outage_start, outage_end in self.config.outage_windows_s:
                if candidate < outage_end and end > outage_start:
                    candidate = outage_end
                    changed = True
                    break
        return candidate

    def transfer(self, payload: bytes, start_time_s: float = 0.0) -> TransferResult:
        if start_time_s < 0 or not math.isfinite(start_time_s):
            raise ValueError("start_time_s must be finite and non-negative")
        total = len(payload)
        if total == 0:
            return TransferResult(0, (), start_time_s, 0, 0)

        packets: list[PacketResult] = []
        cursor = start_time_s
        delivered_bytes = 0
        lost = 0
        for sequence, offset in enumerate(range(0, total, self.config.max_payload_bytes)):
            chunk = payload[offset:offset + self.config.max_payload_bytes]
            duration = len(chunk) * 8 / self.config.bandwidth_bps
            tx_start = self._after_outages(cursor, duration)
            tx_end = tx_start + duration
            delivered = self._rng.random() >= self.config.packet_loss_probability
            arrival = tx_end + self.config.one_way_delay_s
            packets.append(PacketResult(sequence, len(chunk), tx_start, tx_end, arrival, delivered))
            if delivered:
                delivered_bytes += len(chunk)
            else:
                lost += 1
            cursor = tx_end

        completion = max((p.arrival_s for p in packets if p.delivered), default=cursor)
        return TransferResult(total, tuple(packets), completion, delivered_bytes, lost)


def packetize(payload: bytes, max_payload_bytes: int) -> Iterable[bytes]:
    if max_payload_bytes <= 0:
        raise ValueError("max_payload_bytes must be positive")
    for offset in range(0, len(payload), max_payload_bytes):
        yield payload[offset:offset + max_payload_bytes]
