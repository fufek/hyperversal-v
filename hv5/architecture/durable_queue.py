"""HVCOM-003: durable local queue with restart recovery."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .communication import CommunicationError, MessageEnvelope, envelope_signing_bytes


class DurableQueueError(RuntimeError):
    """Raised when durable queue operations cannot be completed safely."""


@dataclass(frozen=True)
class QueueRecoveryReport:
    recovered: tuple[MessageEnvelope, ...]
    expired_message_ids: tuple[str, ...]
    quarantined_message_ids: tuple[str, ...]


class DurableMessageQueue:
    """SQLite-backed local queue; unacknowledged messages survive restart.

    Delivery is at-least-once. A crash between remote delivery and durable
    acknowledgement can cause redelivery; receivers must deduplicate message IDs.
    """

    _SCHEMA_VERSION = 1

    def __init__(self, path: str | Path, *, signature_verifier: Callable[[str, bytes, bytes], bool], max_pending: int = 10_000) -> None:
        if not callable(signature_verifier):
            raise DurableQueueError("a host-owned signature verifier is required")
        if isinstance(max_pending, bool) or not isinstance(max_pending, int) or max_pending < 1:
            raise DurableQueueError("max_pending must be a positive integer")
        self._path = Path(path)
        if not self._path.name or not self._path.parent.exists() or not self._path.parent.is_dir():
            raise DurableQueueError("database parent directory must already exist")
        if self._path.exists() and self._path.is_symlink():
            raise DurableQueueError("database path must not be a symlink")
        self._verify = signature_verifier
        self._max_pending = max_pending
        try:
            with closing(self._connect()) as connection:
                connection.execute("PRAGMA journal_mode=WAL")
                connection.execute("PRAGMA synchronous=FULL")
                version = connection.execute("PRAGMA user_version").fetchone()[0]
                if version not in (0, self._SCHEMA_VERSION):
                    raise DurableQueueError("unsupported durable queue schema version")
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        message_id TEXT PRIMARY KEY,
                        sender TEXT NOT NULL,
                        recipient TEXT NOT NULL,
                        created_at INTEGER NOT NULL,
                        expires_at INTEGER NOT NULL,
                        payload BLOB NOT NULL,
                        payload_sha256 TEXT NOT NULL,
                        signature BLOB NOT NULL,
                        state TEXT NOT NULL CHECK(state IN
                            ('pending', 'delivered', 'expired', 'quarantined'))
                    )
                """)
                connection.execute("CREATE INDEX IF NOT EXISTS idx_messages_state_created ON messages(state, created_at, message_id)")
                connection.execute(f"PRAGMA user_version={self._SCHEMA_VERSION}")
            if not self._path.is_symlink():
                self._path.chmod(0o600)
        except DurableQueueError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not initialize durable queue") from exc

    def _connect(self) -> sqlite3.Connection:
        if self._path.exists() and self._path.is_symlink():
            raise DurableQueueError("database path must not be a symlink")
        connection = sqlite3.connect(self._path, timeout=10.0, isolation_level=None)
        connection.execute("PRAGMA busy_timeout=10000")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    @staticmethod
    def _validate_now(now: int) -> None:
        if isinstance(now, bool) or not isinstance(now, int):
            raise DurableQueueError("now must be an integer Unix timestamp")

    def _verify_envelope(self, envelope: MessageEnvelope) -> bool:
        try:
            return self._verify(envelope.sender, envelope_signing_bytes(envelope), envelope.signature) is True
        except Exception:
            return False

    @staticmethod
    def _from_row(row: tuple) -> MessageEnvelope:
        return MessageEnvelope(
            message_id=row[0], sender=row[1], recipient=row[2],
            created_at=row[3], expires_at=row[4], payload=bytes(row[5]),
            payload_sha256=row[6], signature=bytes(row[7]),
        )

    @property
    def pending_count(self) -> int:
        try:
            with closing(self._connect()) as connection:
                return connection.execute("SELECT COUNT(*) FROM messages WHERE state='pending'").fetchone()[0]
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not read pending queue count") from exc

    def enqueue(self, envelope: MessageEnvelope, *, now: int) -> None:
        self._validate_now(now)
        if not isinstance(envelope, MessageEnvelope):
            raise DurableQueueError("envelope must be a MessageEnvelope")
        if now < envelope.created_at or now >= envelope.expires_at:
            raise DurableQueueError("message is not currently valid")
        if not self._verify_envelope(envelope):
            raise DurableQueueError("message signature verification failed")
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                if connection.execute("SELECT 1 FROM messages WHERE message_id=?", (envelope.message_id,)).fetchone():
                    raise DurableQueueError("duplicate message ID (replay detected)")
                count = connection.execute("SELECT COUNT(*) FROM messages WHERE state='pending'").fetchone()[0]
                if count >= self._max_pending:
                    raise DurableQueueError("pending message capacity reached")
                connection.execute("""
                    INSERT INTO messages (
                        message_id, sender, recipient, created_at, expires_at,
                        payload, payload_sha256, signature, state
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                """, (
                    envelope.message_id, envelope.sender, envelope.recipient,
                    envelope.created_at, envelope.expires_at, envelope.payload,
                    envelope.payload_sha256, envelope.signature,
                ))
                connection.execute("COMMIT")
        except DurableQueueError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("durable enqueue failed") from exc

    def recover(self, *, now: int) -> QueueRecoveryReport:
        self._validate_now(now)
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                expired_rows = connection.execute(
                    "SELECT message_id FROM messages WHERE state='pending' AND expires_at<=?", (now,)
                ).fetchall()
                connection.execute(
                    "UPDATE messages SET state='expired' WHERE state='pending' AND expires_at<=?", (now,)
                )
                rows = connection.execute("""
                    SELECT message_id, sender, recipient, created_at, expires_at,
                           payload, payload_sha256, signature
                    FROM messages WHERE state='pending'
                    ORDER BY created_at, message_id
                """).fetchall()
                recovered, quarantined = [], []
                for row in rows:
                    message_id = row[0]
                    try:
                        envelope = self._from_row(row)
                        valid = self._verify_envelope(envelope)
                    except (CommunicationError, TypeError, ValueError):
                        envelope, valid = None, False
                    if not valid:
                        connection.execute("UPDATE messages SET state='quarantined' WHERE message_id=?", (message_id,))
                        quarantined.append(message_id)
                    else:
                        recovered.append(envelope)
                connection.execute("COMMIT")
                return QueueRecoveryReport(
                    tuple(recovered), tuple(row[0] for row in expired_rows), tuple(quarantined)
                )
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("durable queue recovery failed") from exc

    def acknowledge(self, message_id: str) -> bool:
        if not isinstance(message_id, str) or not message_id.strip():
            raise DurableQueueError("message_id must be non-empty")
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute("SELECT state FROM messages WHERE message_id=?", (message_id,)).fetchone()
                if row is None:
                    raise DurableQueueError("unknown message ID")
                if row[0] == "delivered":
                    connection.execute("COMMIT")
                    return False
                if row[0] != "pending":
                    raise DurableQueueError(f"cannot acknowledge message in state {row[0]}")
                connection.execute("UPDATE messages SET state='delivered' WHERE message_id=?", (message_id,))
                connection.execute("COMMIT")
                return True
        except DurableQueueError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("message acknowledgement failed") from exc

    def state(self, message_id: str) -> str | None:
        try:
            with closing(self._connect()) as connection:
                row = connection.execute("SELECT state FROM messages WHERE message_id=?", (message_id,)).fetchone()
                return None if row is None else row[0]
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not read message state") from exc
