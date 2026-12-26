"""HVCOM-004: authenticated receipts and durable receiver deduplication."""
from __future__ import annotations
import json, sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from .communication import MessageEnvelope, envelope_signing_bytes

class DeliveryProtocolError(RuntimeError):
    """Raised when receipt or receiver protocol validation fails."""

@dataclass(frozen=True)
class DeliveryAcknowledgement:
    message_id: str
    recipient: str
    payload_sha256: str
    acknowledged_at: int
    signature: bytes

@dataclass(frozen=True)
class ReceiveResult:
    status: str
    acknowledgement: DeliveryAcknowledgement

def acknowledgement_signing_bytes(receipt: DeliveryAcknowledgement) -> bytes:
    data = {"message_id": receipt.message_id, "recipient": receipt.recipient,
            "payload_sha256": receipt.payload_sha256, "acknowledged_at": receipt.acknowledged_at}
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

class DurableMessageReceiver:
    """Persist-before-ack inbox with durable message-ID deduplication.

    Application side effects are intentionally not executed here. Consumers
    must process stored inbox records idempotently.
    """
    def __init__(self, path: str | Path, *,
                 message_signature_verifier: Callable[[str, bytes, bytes], bool],
                 acknowledgement_signer: Callable[[str, bytes], bytes]) -> None:
        if not callable(message_signature_verifier) or not callable(acknowledgement_signer):
            raise DeliveryProtocolError("host-owned message verifier and acknowledgement signer are required")
        self._path = Path(path)
        if not self._path.name or not self._path.parent.exists() or not self._path.parent.is_dir():
            raise DeliveryProtocolError("inbox parent directory must already exist")
        if self._path.exists() and self._path.is_symlink():
            raise DeliveryProtocolError("inbox path must not be a symlink")
        self._verify, self._sign = message_signature_verifier, acknowledgement_signer
        try:
            with closing(self._connect()) as connection:
                connection.execute("PRAGMA journal_mode=WAL")
                connection.execute("PRAGMA synchronous=FULL")
                connection.execute("""CREATE TABLE IF NOT EXISTS inbox (
                    message_id TEXT PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL,
                    created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL, payload BLOB NOT NULL,
                    payload_sha256 TEXT NOT NULL, received_at INTEGER NOT NULL)""")
            self._path.chmod(0o600)
        except (OSError, sqlite3.Error) as exc:
            raise DeliveryProtocolError("could not initialize durable inbox") from exc

    def _connect(self) -> sqlite3.Connection:
        if self._path.exists() and self._path.is_symlink():
            raise DeliveryProtocolError("inbox path must not be a symlink")
        connection = sqlite3.connect(self._path, timeout=10.0, isolation_level=None)
        connection.execute("PRAGMA busy_timeout=10000")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    def accept(self, envelope: MessageEnvelope, *, now: int) -> ReceiveResult:
        if isinstance(now, bool) or not isinstance(now, int):
            raise DeliveryProtocolError("now must be an integer Unix timestamp")
        if not isinstance(envelope, MessageEnvelope):
            raise DeliveryProtocolError("envelope must be a MessageEnvelope")
        if now < envelope.created_at or now >= envelope.expires_at:
            raise DeliveryProtocolError("message is not currently valid")
        try:
            valid = self._verify(envelope.sender, envelope_signing_bytes(envelope), envelope.signature) is True
        except Exception:
            valid = False
        if not valid:
            raise DeliveryProtocolError("message signature verification failed")
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute("SELECT sender, recipient, payload_sha256, payload FROM inbox WHERE message_id=?",
                                         (envelope.message_id,)).fetchone()
                if row is None:
                    connection.execute("""INSERT INTO inbox VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (envelope.message_id, envelope.sender, envelope.recipient, envelope.created_at,
                         envelope.expires_at, envelope.payload, envelope.payload_sha256, now))
                    status = "accepted"
                else:
                    if row != (envelope.sender, envelope.recipient, envelope.payload_sha256, envelope.payload):
                        raise DeliveryProtocolError("message ID collision with different sender, recipient, or payload")
                    status = "duplicate"
                connection.execute("COMMIT")
        except DeliveryProtocolError:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DeliveryProtocolError("durable inbox write failed") from exc
        unsigned = DeliveryAcknowledgement(envelope.message_id, envelope.recipient,
                                           envelope.payload_sha256, now, b"")
        try:
            signature = self._sign(envelope.recipient, acknowledgement_signing_bytes(unsigned))
        except Exception as exc:
            raise DeliveryProtocolError("host acknowledgement signing failed after inbox persistence") from exc
        if not isinstance(signature, bytes) or not signature:
            raise DeliveryProtocolError("host acknowledgement signer returned invalid signature")
        receipt = DeliveryAcknowledgement(unsigned.message_id, unsigned.recipient,
                                          unsigned.payload_sha256, unsigned.acknowledged_at, signature)
        return ReceiveResult(status, receipt)

    def get_payload(self, message_id: str) -> bytes | None:
        try:
            with closing(self._connect()) as connection:
                row = connection.execute("SELECT payload FROM inbox WHERE message_id=?", (message_id,)).fetchone()
                return None if row is None else bytes(row[0])
        except (OSError, sqlite3.Error) as exc:
            raise DeliveryProtocolError("could not read durable inbox") from exc

    @property
    def message_count(self) -> int:
        try:
            with closing(self._connect()) as connection:
                return connection.execute("SELECT COUNT(*) FROM inbox").fetchone()[0]
        except (OSError, sqlite3.Error) as exc:
            raise DeliveryProtocolError("could not count inbox messages") from exc
