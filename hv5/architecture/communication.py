"""HVCOM-001: bounded, in-memory mesh communication simulator.

This module models routing and store-and-forward behavior. It opens no sockets,
performs no discovery, and does not create or activate real network nodes.
"""
from __future__ import annotations

import hashlib
import json
from collections import deque
from dataclasses import dataclass
from typing import Callable, Iterable


class CommunicationError(ValueError):
    """Raised when a message or simulated topology is invalid."""


@dataclass(frozen=True)
class MessageEnvelope:
    message_id: str
    sender: str
    recipient: str
    created_at: int
    expires_at: int
    payload: bytes
    payload_sha256: str
    signature: bytes

    def __post_init__(self) -> None:
        for name, value in (("message_id", self.message_id), ("sender", self.sender), ("recipient", self.recipient)):
            if not isinstance(value, str) or not value.strip():
                raise CommunicationError(f"{name} must be a non-empty string")
        if self.sender == self.recipient:
            raise CommunicationError("sender and recipient must differ")
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (self.created_at, self.expires_at)):
            raise CommunicationError("timestamps must be integer Unix seconds")
        if self.expires_at <= self.created_at:
            raise CommunicationError("expires_at must be later than created_at")
        if not isinstance(self.payload, bytes) or not isinstance(self.signature, bytes):
            raise CommunicationError("payload and signature must be bytes")
        if len(self.payload) > 1_048_576:
            raise CommunicationError("payload exceeds 1 MiB simulator limit")
        if hashlib.sha256(self.payload).hexdigest() != self.payload_sha256:
            raise CommunicationError("payload digest mismatch")


@dataclass(frozen=True)
class MessageDelivery:
    message_id: str
    sender: str
    recipient: str
    route: tuple[str, ...]
    payload: bytes


@dataclass(frozen=True)
class PendingMessage:
    message_id: str
    reason: str


def envelope_signing_bytes(envelope: MessageEnvelope) -> bytes:
    """Canonical bytes a host-owned signing/verifying service must authenticate."""
    header = {
        "message_id": envelope.message_id,
        "sender": envelope.sender,
        "recipient": envelope.recipient,
        "created_at": envelope.created_at,
        "expires_at": envelope.expires_at,
        "payload_sha256": envelope.payload_sha256,
    }
    return json.dumps(header, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class MeshNetworkSimulator:
    """Deterministic undirected mesh with bounded in-memory store-and-forward."""

    def __init__(
        self,
        *,
        signature_verifier: Callable[[str, bytes, bytes], bool],
        max_pending: int = 10_000,
    ) -> None:
        if not callable(signature_verifier):
            raise CommunicationError("a host-owned signature verifier is required")
        if isinstance(max_pending, bool) or not isinstance(max_pending, int) or max_pending < 1:
            raise CommunicationError("max_pending must be a positive integer")
        self._verify = signature_verifier
        self._max_pending = max_pending
        self._nodes: set[str] = set()
        self._links: dict[str, set[str]] = {}
        self._pending: list[MessageEnvelope] = []
        self._seen: set[str] = set()
        self._delivered: set[str] = set()

    @property
    def nodes(self) -> tuple[str, ...]:
        return tuple(sorted(self._nodes))

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    def add_node(self, node_id: str) -> None:
        if not isinstance(node_id, str) or not node_id.strip():
            raise CommunicationError("node_id must be a non-empty string")
        self._nodes.add(node_id)
        self._links.setdefault(node_id, set())

    def set_link(self, left: str, right: str, *, enabled: bool = True) -> None:
        if left == right or left not in self._nodes or right not in self._nodes:
            raise CommunicationError("link endpoints must be two registered, distinct nodes")
        if not isinstance(enabled, bool):
            raise CommunicationError("enabled must be boolean")
        if enabled:
            self._links[left].add(right)
            self._links[right].add(left)
        else:
            self._links[left].discard(right)
            self._links[right].discard(left)

    def route(self, sender: str, recipient: str) -> tuple[str, ...] | None:
        if sender not in self._nodes or recipient not in self._nodes:
            return None
        queue = deque([(sender, (sender,))])
        visited = {sender}
        while queue:
            node, path = queue.popleft()
            if node == recipient:
                return path
            for neighbor in sorted(self._links[node]):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + (neighbor,)))
        return None

    def submit(self, envelope: MessageEnvelope, *, now: int) -> MessageDelivery | PendingMessage:
        if isinstance(now, bool) or not isinstance(now, int):
            raise CommunicationError("now must be an integer Unix timestamp")
        if envelope.message_id in self._seen:
            raise CommunicationError("duplicate message ID (replay detected)")
        if envelope.sender not in self._nodes or envelope.recipient not in self._nodes:
            raise CommunicationError("sender and recipient must both be registered")
        if now < envelope.created_at or now >= envelope.expires_at:
            raise CommunicationError("message is not currently valid")
        if not self._verify(envelope.sender, envelope_signing_bytes(envelope), envelope.signature):
            raise CommunicationError("message signature verification failed")
        self._seen.add(envelope.message_id)
        path = self.route(envelope.sender, envelope.recipient)
        if path is not None:
            self._delivered.add(envelope.message_id)
            return MessageDelivery(
                envelope.message_id, envelope.sender, envelope.recipient, path, envelope.payload
            )
        if len(self._pending) >= self._max_pending:
            self._seen.remove(envelope.message_id)
            raise CommunicationError("pending message capacity reached")
        self._pending.append(envelope)
        return PendingMessage(envelope.message_id, "no route; stored for later forwarding")

    def flush(self, *, now: int) -> tuple[MessageDelivery, ...]:
        """Deliver newly routable messages and discard expired pending messages."""
        if isinstance(now, bool) or not isinstance(now, int):
            raise CommunicationError("now must be an integer Unix timestamp")
        remaining: list[MessageEnvelope] = []
        delivered: list[MessageDelivery] = []
        for envelope in self._pending:
            if now >= envelope.expires_at:
                continue
            path = self.route(envelope.sender, envelope.recipient)
            if path is None:
                remaining.append(envelope)
                continue
            self._delivered.add(envelope.message_id)
            delivered.append(MessageDelivery(
                envelope.message_id, envelope.sender, envelope.recipient, path, envelope.payload
            ))
        self._pending = remaining
        return tuple(delivered)
