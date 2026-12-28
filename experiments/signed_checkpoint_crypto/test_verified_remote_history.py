import base64
import hashlib
import json
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ed25519_jcs import fingerprint, sign, public_bytes, verify
from verified_remote_history import GitHubContentsSource


class Response:
    def __init__(self, value):
        self.data = json.dumps(value).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, limit=-1): return self.data[:limit]


class FakeGitHub:
    def __init__(self, tree, blobs, commit_sha, truncated=False):
        self.tree, self.blobs, self.commit_sha, self.truncated = tree, blobs, commit_sha, truncated
        self.calls = []
    def __call__(self, request, timeout=20):
        url = request.full_url
        self.calls.append(url)
        if "/git/commits/" in url:
            return Response({"sha":self.commit_sha, "tree":{"sha":"a"*64}})
        if "/git/trees/" in url:
            return Response({"truncated": self.truncated, "tree": self.tree})
        sha = url.rsplit("/", 1)[-1]
        if sha not in self.blobs:
            raise AssertionError("unexpected blob request")
        raw = self.blobs[sha]
        return Response({"sha":sha, "encoding":"base64", "size":len(raw),
                         "content":base64.b64encode(raw).decode()})


class RemoteHistoryTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.pub = public_bytes(self.key.public_key())
        self.session = "a" * 32
        self.witness = None
        self.envelopes = []
        self.blobs = {}
        self.tree = []
        prev = None
        for seq in range(1, 4):
            payload = {"protocol":"GRIMORIA-SIGNED-CHECKPOINT-V1",
                       "session_id":self.session, "sequence":seq,
                       "event_count":seq*10, "head_hash":f"{seq:064x}",
                       "previous_record_hash":prev, "key_id":fingerprint(self.pub),
                       "created_at_claim":"2026-12-28T00:00:00Z"}
            env = sign(payload, self.key)
            raw = json.dumps(env, separators=(",", ":"), ensure_ascii=False).encode()
            digest = hashlib.sha256(b"blob " + str(len(raw)).encode() + b"\\0" + raw).hexdigest()
            self.envelopes.append((env, raw))
            self.blobs[digest] = raw
            self.tree.append({"path":f"checkpoints/{self.session}/{seq:020d}.json",
                              "type":"blob", "sha":digest})
            prev = verify(env, self.pub)
        self.witness = {"session_id":self.session, "sequence":2,
                        "record_hash":verify(self.envelopes[1][0], self.pub),
                        "key_id":fingerprint(self.pub)}

    def source(self, *, tree=None, blobs=None, witness=None, truncated=False, pub=None):
        fake = FakeGitHub(self.tree if tree is None else tree,
                          self.blobs if blobs is None else blobs, "f"*64, truncated)
        source = GitHubContentsSource("owner", "repo", "f"*64, self.session,
            self.pub if pub is None else pub, expected_witness=self.witness if witness is None else witness,
            opener=fake)
        return source, fake

    def test_real_ed25519_signatures_verify_complete_tree(self):
        source, fake = self.source()
        result = source.verify_complete_chain()
        self.assertEqual(result.highest_sequence, 3)
        self.assertEqual(result.record_hash(2), self.witness["record_hash"])
        self.assertEqual(len(fake.calls), 5)

    def test_commit_response_must_match_pinned_sha(self):
        source, fake = self.source()
        fake.commit_sha = "e" * 64
        with self.assertRaisesRegex(ValueError, "different commit"):
            source.verify_complete_chain()

    def test_blob_bytes_must_match_tree_object_id(self):
        source, fake = self.source()
        first_sha = self.tree[0]["sha"]
        tampered = bytearray(fake.blobs[first_sha])
        tampered[-1] ^= 1
        fake.blobs[first_sha] = bytes(tampered)
        with self.assertRaisesRegex(ValueError, "does not match pinned tree object ID"):
            source.verify_complete_chain()

    def test_sequence_gap_rejected_before_blob_verification(self):
        tree = [self.tree[0], self.tree[2]]
        source, _ = self.source(tree=tree)
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_session_substitution_rejected(self):
        env, _ = self.envelopes[1]
        altered = dict(env)
        altered["payload"] = dict(env["payload"], session_id="b"*32)
        raw = json.dumps(altered).encode()
        digest = hashlib.sha256(b"blob " + str(len(raw)).encode() + b"\\0" + raw).hexdigest()
        tree = [dict(x) for x in self.tree]
        tree[1]["sha"] = digest
        blobs = dict(self.blobs); blobs[digest] = raw
        source, _ = self.source(tree=tree, blobs=blobs)
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_key_substitution_rejected(self):
        other = Ed25519PrivateKey.generate()
        env = sign(dict(self.envelopes[1][0]["payload"], key_id=fingerprint(public_bytes(other.public_key()))), other)
        raw = json.dumps(env).encode()
        digest = hashlib.sha256(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        tree = [dict(x) for x in self.tree]; tree[1]["sha"] = digest
        blobs = dict(self.blobs); blobs[digest] = raw
        source, _ = self.source(tree=tree, blobs=blobs)
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_signature_tampering_rejected(self):
        env = dict(self.envelopes[2][0])
        env["signature"] = base64.b64encode(b"x"*64).decode()
        raw = json.dumps(env).encode()
        digest = hashlib.sha256(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        tree = [dict(x) for x in self.tree]; tree[2]["sha"] = digest
        blobs = dict(self.blobs); blobs[digest] = raw
        source, _ = self.source(tree=tree, blobs=blobs)
        with self.assertRaises(Exception): source.verify_complete_chain()

    def test_truncated_remote_history_behind_witness_rejected(self):
        source, _ = self.source(tree=self.tree[:1])
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_missing_first_record_rejected(self):
        source, _ = self.source(tree=[])
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_truncated_github_tree_rejected(self):
        source, _ = self.source(truncated=True)
        with self.assertRaises(ValueError): source.verify_complete_chain()

    def test_wrong_trusted_public_key_rejected_at_trust_configuration(self):
        wrong_key = public_bytes(Ed25519PrivateKey.generate().public_key())
        with self.assertRaisesRegex(ValueError, "trusted witness identity/shape mismatch"):
            self.source(pub=wrong_key)


if __name__ == "__main__":
    unittest.main()
