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


    def test_fractional_utc_timestamp(self):
        key = Ed25519PrivateKey.generate()
        raw = m.public_bytes(key.public_key())
        base = dict(protocol="GRIMORIA-SIGNED-CHECKPOINT-V1", session_id="a"*32,
                    sequence=1, event_count=1, head_hash="b"*64,
                    previous_record_hash=None, key_id=m.fingerprint(raw),
                    created_at_claim="2026-01-01T00:00:00.123456789Z")
        env = m.sign(base, key)
        self.assertEqual(len(m.verify(env, raw)), 64)
        with self.assertRaises(ValueError):
            m.sign(dict(base, created_at_claim=r"2026-01-01T00:00:00\123Z"), key)

    def test_rfc8032_vector_two_and_invalid_signature(self):
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        seed = bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
        public = bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
        sig = bytes.fromhex("92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
                            "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")
        key = Ed25519PrivateKey.from_private_bytes(seed)
        self.assertEqual(m.public_bytes(key.public_key()), public)
        self.assertEqual(key.sign(b"\\x72"), sig)
        verifier = Ed25519PublicKey.from_public_bytes(public)
        verifier.verify(sig, b"\\x72")
        with self.assertRaises(InvalidSignature):
            verifier.verify(sig, b"\\x73")

    def test_jcs_unicode_property_order(self):
        value = {"\\u20ac":"Euro", "\\r":"CR", "\\ufb33":"Hebrew",
                 "1":"One", "\\U0001f600":"Emoji", "\\u0080":"Control",
                 "\\u00f6":"Latin"}
        expected = '{"\\r":"CR","1":"One","\\u0080":"Control","ö":"Latin","€":"Euro","😀":"Emoji","דּ":"Hebrew"}'
        self.assertEqual(m.rfc8785.dumps(value), expected.encode("utf-8"))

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
