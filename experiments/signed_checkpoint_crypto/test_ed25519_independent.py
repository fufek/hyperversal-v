"""Cross-implementation checks: cryptography/OpenSSL backend vs libsodium via PyNaCl."""
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
try:
    from nacl.signing import SigningKey, VerifyKey
except ImportError:
    SigningKey = VerifyKey = None


@unittest.skipIf(SigningKey is None, "PyNaCl is installed in the dedicated crypto workflow")
class IndependentEd25519Tests(unittest.TestCase):
    def test_seed_public_key_and_signature_match_libsodium(self):
        seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        message = b"Grimoria independent Ed25519 interoperability"
        crypto_key = Ed25519PrivateKey.from_private_bytes(seed)
        crypto_public = crypto_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        sodium_key = SigningKey(seed)
        sodium_public = bytes(sodium_key.verify_key)
        self.assertEqual(crypto_public, sodium_public)
        crypto_signature = crypto_key.sign(message)
        sodium_signed = sodium_key.sign(message)
        self.assertEqual(crypto_signature, sodium_signed.signature)
        VerifyKey(sodium_public).verify(message, crypto_signature)
        crypto_key.public_key().verify(sodium_signed.signature, message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
