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

    _SCHEMA_VERSION = 2

    def __init__(self, path: str | Path, *, signature_verifier: Callable[[str, bytes, bytes], bool], acknowledgement_verifier: Callable[[str, bytes, bytes], bool] | None = None, max_pending: int = 10_000) -> None:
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
        self._verify_ack = acknowledgement_verifier
        self._max_pending = max_pending
        try:
            with closing(self._connect()) as connection:
                connection.execute("PRAGMA journal_mode=WAL")
                connection.execute("PRAGMA synchronous=FULL")
                version = connection.execute("PRAGMA user_version").fetchone()[0]
                if version not in (0, 1, self._SCHEMA_VERSION):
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
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS delivery_attempts (
                        message_id TEXT PRIMARY KEY REFERENCES messages(message_id),
                        attempt_count INTEGER NOT NULL DEFAULT 0,
                        next_attempt_at INTEGER NOT NULL DEFAULT 0,
                        last_attempt_at INTEGER
                    )
                """)
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS dead_letters (
                        message_id TEXT PRIMARY KEY REFERENCES messages(message_id),
                        exhausted_at INTEGER NOT NULL,
                        reason TEXT NOT NULL
                    )
                """)
                connection.execute(
                    "INSERT OR IGNORE INTO delivery_attempts(message_id) SELECT message_id FROM messages"
                )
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
                connection.execute(
                    "INSERT INTO delivery_attempts(message_id) VALUES (?)",
                    (envelope.message_id,),
                )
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


    def claim_due(self, *, now: int, limit: int = 100, base_delay: int = 5,
                  max_delay: int = 300, max_attempts: int = 8) -> tuple[MessageEnvelope, ...]:
        """Claim due messages and schedule bounded exponential retry.

        The claim is persisted before returning. A crash after claim delays the
        next attempt but does not lose the message. Exhausted messages are moved
        to a separate dead-letter table and are no longer automatically retried.
        """
        self._validate_now(now)
        for name, value, minimum in (
            ("limit", limit, 1), ("base_delay", base_delay, 1),
            ("max_delay", max_delay, 1), ("max_attempts", max_attempts, 1),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise DurableQueueError(f"{name} must be an integer >= {minimum}")
        if max_delay < base_delay:
            raise DurableQueueError("max_delay must be >= base_delay")
        claimed: list[MessageEnvelope] = []
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                rows = connection.execute("""
                    SELECT m.message_id, m.sender, m.recipient, m.created_at,
                           m.expires_at, m.payload, m.payload_sha256, m.signature,
                           a.attempt_count
                    FROM messages m
                    JOIN delivery_attempts a ON a.message_id=m.message_id
                    LEFT JOIN dead_letters d ON d.message_id=m.message_id
                    WHERE m.state='pending' AND d.message_id IS NULL
                      AND m.expires_at>? AND a.next_attempt_at<=?
                    ORDER BY m.created_at, m.message_id LIMIT ?
                """, (now, now, limit)).fetchall()
                for row in rows:
                    message_id, attempt_count = row[0], row[8]
                    if attempt_count >= max_attempts:
                        connection.execute(
                            "INSERT OR IGNORE INTO dead_letters(message_id, exhausted_at, reason) VALUES (?, ?, ?)",
                            (message_id, now, "maximum delivery attempts exhausted"),
                        )
                        continue
                    next_count = attempt_count + 1
                    delay = min(max_delay, base_delay * (2 ** min(next_count - 1, 30)))
                    connection.execute("""
                        UPDATE delivery_attempts
                        SET attempt_count=?, last_attempt_at=?, next_attempt_at=?
                        WHERE message_id=?
                    """, (next_count, now, now + delay, message_id))
                    envelope = self._from_row(row[:8])
                    if not self._verify_envelope(envelope):
                        connection.execute(
                            "UPDATE messages SET state='quarantined' WHERE message_id=?",
                            (message_id,),
                        )
                        continue
                    claimed.append(envelope)
                connection.execute("COMMIT")
            return tuple(claimed)
        except DurableQueueError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not claim due messages") from exc

    def retry_status(self, message_id: str) -> dict[str, int | bool] | None:
        """Return persisted retry counters without exposing payload content."""
        try:
            with closing(self._connect()) as connection:
                row = connection.execute("""
                    SELECT a.attempt_count, a.next_attempt_at, a.last_attempt_at,
                           CASE WHEN d.message_id IS NULL THEN 0 ELSE 1 END
                    FROM delivery_attempts a
                    LEFT JOIN dead_letters d ON d.message_id=a.message_id
                    WHERE a.message_id=?
                """, (message_id,)).fetchone()
                if row is None:
                    return None
                return {
                    "attempt_count": row[0],
                    "next_attempt_at": row[1],
                    "last_attempt_at": row[2] if row[2] is not None else 0,
                    "dead_letter": bool(row[3]),
                }
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not read retry status") from exc

    def dead_letter_ids(self) -> tuple[str, ...]:
        try:
            with closing(self._connect()) as connection:
                rows = connection.execute(
                    "SELECT message_id FROM dead_letters ORDER BY exhausted_at, message_id"
                ).fetchall()
                return tuple(row[0] for row in rows)
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("could not read dead-letter queue") from exc


    def acknowledge_receipt(self, receipt: object, *, now: int) -> bool:
        """Authenticate a recipient-bound receipt before marking a message delivered."""
        self._validate_now(now)
        if self._verify_ack is None:
            raise DurableQueueError("a host-owned acknowledgement verifier is required")
        try:
            from .delivery import DeliveryAcknowledgement, acknowledgement_signing_bytes
            if not isinstance(receipt, DeliveryAcknowledgement):
                raise DurableQueueError("receipt must be a DeliveryAcknowledgement")
            if receipt.acknowledged_at > now:
                raise DurableQueueError("acknowledgement timestamp is in the future")
            if (
                not isinstance(receipt.message_id, str) or not receipt.message_id.strip()
                or not isinstance(receipt.recipient, str) or not receipt.recipient.strip()
                or not isinstance(receipt.payload_sha256, str)
                or len(receipt.payload_sha256) != 64
                or any(char not in "0123456789abcdef" for char in receipt.payload_sha256)
                or isinstance(receipt.acknowledged_at, bool)
                or not isinstance(receipt.acknowledged_at, int)
                or not isinstance(receipt.signature, bytes) or not receipt.signature
            ):
                raise DurableQueueError("malformed acknowledgement receipt")
            try:
                verified = self._verify_ack(
                    receipt.recipient,
                    acknowledgement_signing_bytes(receipt),
                    receipt.signature,
                ) is True
            except Exception:
                verified = False
            if not verified:
                raise DurableQueueError("acknowledgement signature verification failed")
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT recipient, payload_sha256, created_at, expires_at, state "
                    "FROM messages WHERE message_id=?",
                    (receipt.message_id,),
                ).fetchone()
                if row is None:
                    raise DurableQueueError("acknowledgement references an unknown message")
                if receipt.recipient != row[0] or receipt.payload_sha256 != row[1]:
                    raise DurableQueueError("acknowledgement does not match queued recipient and payload")
                if receipt.acknowledged_at < row[2] or receipt.acknowledged_at >= row[3]:
                    raise DurableQueueError("acknowledgement timestamp is outside message validity")
                if row[4] == "delivered":
                    connection.execute("COMMIT")
                    return False
                if row[4] != "pending":
                    raise DurableQueueError(f"cannot acknowledge message in state {row[4]}")
                if connection.execute(
                    "SELECT 1 FROM dead_letters WHERE message_id=?", (receipt.message_id,)
                ).fetchone():
                    raise DurableQueueError("dead-lettered message requires owner review")
                connection.execute(
                    "UPDATE messages SET state='delivered' WHERE message_id=?",
                    (receipt.message_id,),
                )
                connection.execute("COMMIT")
                return True
        except DurableQueueError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DurableQueueError("authenticated acknowledgement failed") from exc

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
