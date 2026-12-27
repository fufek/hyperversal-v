"""Isolated Ed25519/JCS primitives. Requires cryptography and rfc8785."""
import base64
import hashlib
import json
import re
from datetime import datetime

import rfc8785
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

DOMAIN = b"GRIMORIA-SIGNED-CHECKPOINT-V1\x00"
FIELDS = {"protocol", "session_id", "sequence", "event_count", "head_hash",
          "previous_record_hash", "key_id", "created_at_claim"}

def public_bytes(key):
    return key.public_bytes(Encoding.Raw, PublicFormat.Raw)

def fingerprint(raw):
    if len(raw) != 32:
        raise ValueError("Ed25519 public key must be 32 bytes")
    return hashlib.sha256(raw).hexdigest()

HEX64 = re.compile(r"[0-9a-f]{64}", re.ASCII)
SESSION = re.compile(r"[0-9a-f]{32}", re.ASCII)
TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\\.[0-9]{1,9})?Z", re.ASCII)

def validate_payload(payload):
    if not isinstance(payload, dict) or set(payload) != FIELDS:
        raise ValueError("invalid payload fields")
    if payload["protocol"] != "GRIMORIA-SIGNED-CHECKPOINT-V1":
        raise ValueError("invalid protocol")
    if not isinstance(payload["session_id"], str) or not SESSION.fullmatch(payload["session_id"]):
        raise ValueError("invalid session")
    for field in ("sequence", "event_count"):
        value = payload[field]
        if type(value) is not int or not 1 <= value <= 9007199254740991:
            raise ValueError("invalid " + field)
    for field in ("head_hash", "key_id"):
        if not isinstance(payload[field], str) or not HEX64.fullmatch(payload[field]):
            raise ValueError("invalid " + field)
    previous = payload["previous_record_hash"]
    if payload["sequence"] == 1:
        if previous is not None:
            raise ValueError("first record must have no predecessor")
    elif not isinstance(previous, str) or not HEX64.fullmatch(previous):
        raise ValueError("invalid predecessor")
    stamp = payload["created_at_claim"]
    if not isinstance(stamp, str) or not TIMESTAMP.fullmatch(stamp):
        raise ValueError("invalid timestamp")
    datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S")

def signing_bytes(payload):
    validate_payload(payload)
    return DOMAIN + rfc8785.dumps(payload)

def sign(payload, private_key):
    raw = public_bytes(private_key.public_key())
    if payload["key_id"] != fingerprint(raw):
        raise ValueError("key fingerprint mismatch")
    sig = private_key.sign(signing_bytes(payload))
    return {"payload": payload, "signature": base64.b64encode(sig).decode("ascii")}

def verify(envelope, trusted_public_bytes):
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
        raise ValueError("invalid envelope fields")
    payload = envelope["payload"]
    validate_payload(payload)
    raw = trusted_public_bytes
    if payload["key_id"] != fingerprint(raw):
        raise ValueError("untrusted key fingerprint")
    encoded = envelope["signature"]
    sig = base64.b64decode(encoded, validate=True)
    if len(sig) != 64 or base64.b64encode(sig).decode("ascii") != encoded:
        raise ValueError("invalid signature encoding")
    Ed25519PublicKey.from_public_bytes(raw).verify(sig, signing_bytes(payload))
    return hashlib.sha256(rfc8785.dumps(envelope)).hexdigest()

def parse_envelope(raw):
    """Strictly decode untrusted UTF-8 JSON before verification."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON member")
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError("invalid JSON constant")
    if not isinstance(raw, bytes):
        raise TypeError("expected UTF-8 bytes")
    envelope = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                          parse_constant=reject_constant)
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
        raise ValueError("invalid envelope fields")
    validate_payload(envelope["payload"])
    return envelope
