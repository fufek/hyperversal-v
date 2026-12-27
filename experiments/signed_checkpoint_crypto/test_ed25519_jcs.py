"""Run in an isolated environment with cryptography and rfc8785."""
import importlib.util
import pathlib
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

p = pathlib.Path(__file__).with_name("ed25519_jcs.py")
spec = importlib.util.spec_from_file_location("checkpoint_crypto", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class CryptoTests(unittest.TestCase):
    def test_rfc8032_vector_one(self):
        seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        key = Ed25519PrivateKey.from_private_bytes(seed)
        self.assertEqual(m.public_bytes(key.public_key()).hex(),
                         "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        self.assertEqual(key.sign(b"").hex(),
                         "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                         "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")

    def test_jcs_example(self):
        value = {"numbers": [333333333.33333329, 1e30, 4.5, 2e-3, 1e-27]}
        self.assertEqual(m.rfc8785.dumps(value),
                         b'{"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27]}')

    def test_strict_envelope_parser(self):
        for raw in (b'{"payload":{},"payload":{},"signature":""}',
                    b'{"payload":{},"signature":NaN}'):
            with self.assertRaises(ValueError):
                m.parse_envelope(raw)

    def test_invalid_payload_boundaries(self):
        key = Ed25519PrivateKey.generate()
        raw = m.public_bytes(key.public_key())
        base = dict(protocol="GRIMORIA-SIGNED-CHECKPOINT-V1", session_id="a"*32,
                    sequence=1, event_count=1, head_hash="b"*64,
                    previous_record_hash=None, key_id=m.fingerprint(raw),
                    created_at_claim="2026-01-01T00:00:00Z")
        for field, value in (("sequence", True), ("event_count", 0),
                             ("session_id", "A"*32), ("head_hash", "g"*64),
                             ("previous_record_hash", "c"*64),
                             ("created_at_claim", "2026-02-30T00:00:00Z")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                m.sign(dict(base, **{field: value}), key)

    def test_roundtrip_and_tamper(self):
        key = Ed25519PrivateKey.generate()
        raw = m.public_bytes(key.public_key())
        payload = dict(protocol="GRIMORIA-SIGNED-CHECKPOINT-V1", session_id="a"*32,
                       sequence=1, event_count=1, head_hash="b"*64,
                       previous_record_hash=None, key_id=m.fingerprint(raw),
                       created_at_claim="2026-01-01T00:00:00Z")
        env = m.sign(payload, key)
        self.assertEqual(len(m.verify(env, raw)), 64)
        env["payload"]["event_count"] = 2
        with self.assertRaises(Exception):
            m.verify(env, raw)

if __name__ == "__main__":
    unittest.main()
