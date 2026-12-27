"""Isolated Ed25519/JCS primitives. Requires cryptography and rfc8785."""
import base64
import hashlib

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

def signing_bytes(payload):
    if not isinstance(payload, dict) or set(payload) != FIELDS:
        raise ValueError("invalid payload fields")
    if payload["protocol"] != "GRIMORIA-SIGNED-CHECKPOINT-V1":
        raise ValueError("invalid protocol")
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
    raw = trusted_public_bytes
    if payload["key_id"] != fingerprint(raw):
        raise ValueError("untrusted key fingerprint")
    encoded = envelope["signature"]
    sig = base64.b64decode(encoded, validate=True)
    if len(sig) != 64 or base64.b64encode(sig).decode("ascii") != encoded:
        raise ValueError("invalid signature encoding")
    Ed25519PublicKey.from_public_bytes(raw).verify(sig, signing_bytes(payload))
    return hashlib.sha256(rfc8785.dumps(envelope)).hexdigest()
