"""Verify the complete checkpoint directory at one immutable Git commit."""
import base64
import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass
from types import MappingProxyType
from ed25519_jcs import verify, parse_envelope, fingerprint


_VERIFIER_SEAL = object()

@dataclass(frozen=True, init=False)
class VerifiedRemoteHistory:
    session_id: str
    key_id: str
    _records: object

    _seal: object

    def __init__(self, session_id, key_id, records, *, _seal=None):
        if _seal is not _VERIFIER_SEAL:
            raise TypeError("VerifiedRemoteHistory can only be issued by the verifier")
        object.__setattr__(self, "session_id", session_id)
        object.__setattr__(self, "key_id", key_id)
        object.__setattr__(self, "_records", records)
        object.__setattr__(self, "_seal", _seal)

    def is_authentic(self):
        return self._seal is _VERIFIER_SEAL

    def record_hash(self, sequence):
        return self._records.get(sequence)

    @property
    def highest_sequence(self):
        return max(self._records, default=0)


class GitHubContentsSource:
    """Fetch a recursive Git tree and its blobs, pinned to a full commit SHA."""
    def __init__(self, owner, repo, commit_sha, session_id, public_key, *,
                 expected_witness, opener=None, max_records=100000):
        if not all(isinstance(v, str) and v for v in (owner, repo, commit_sha, session_id)):
            raise ValueError("repository, commit and session are required")
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit_sha):
            raise ValueError("full lowercase commit SHA required")
        if not re.fullmatch(r"[0-9a-f]{32}", session_id):
            raise ValueError("invalid session id")
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            raise ValueError("trusted Ed25519 public key must be 32 bytes")
        required = {"session_id", "sequence", "record_hash", "key_id"}
        if not isinstance(expected_witness, dict) or set(expected_witness) != required:
            raise ValueError("exact independently trusted witness required")
        if (expected_witness["session_id"] != session_id or
                expected_witness["key_id"] != fingerprint(public_key) or
                type(expected_witness["sequence"]) is not int or
                expected_witness["sequence"] < 1 or
                not re.fullmatch(r"[0-9a-f]{64}", str(expected_witness["record_hash"]))):
            raise ValueError("trusted witness identity/shape mismatch")
        if type(max_records) is not int or max_records < expected_witness["sequence"]:
            raise ValueError("invalid record limit")
        self.owner, self.repo, self.commit_sha = owner, repo, commit_sha
        self.session_id, self.public_key = session_id, public_key
        self.expected_witness = dict(expected_witness)
        self.opener = opener or urllib.request.urlopen
        self.max_records = max_records

    def _get_json(self, url):
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "grimoria-checkpoint-verifier"})
        with self.opener(req, timeout=20) as response:
            raw = response.read(20_000_001)
        if len(raw) > 20_000_000:
            raise ValueError("GitHub API response exceeds size limit")
        return json.loads(raw.decode("utf-8"))

    def verify_complete_chain(self):
        base = f"https://api.github.com/repos/{self.owner}/{self.repo}/git"
        commit = self._get_json(f"{base}/commits/{self.commit_sha}")
        object_id_pattern = r"[0-9a-f]{64}" if len(self.commit_sha) == 64 else r"[0-9a-f]{40}"
        if commit.get("sha") != self.commit_sha:
            raise ValueError("GitHub returned a different commit than the pinned SHA")
        tree_sha = commit.get("tree", {}).get("sha")
        if not isinstance(tree_sha, str) or not re.fullmatch(object_id_pattern, tree_sha):
            raise ValueError("commit response lacks a valid tree SHA")
        tree = self._get_json(f"{base}/trees/{tree_sha}?recursive=1")
        if tree.get("truncated") is not False:
            raise ValueError("GitHub tree is truncated or lacks explicit completeness")
        prefix = f"checkpoints/{self.session_id}/"
        entries = {}
        for item in tree.get("tree", []):
            path = item.get("path", "")
            if path.startswith(prefix):
                suffix = path[len(prefix):]
                if not re.fullmatch(r"[0-9]{20}\.json", suffix):
                    raise ValueError("unexpected path in checkpoint namespace")
                seq = int(suffix[:-5])
                blob_sha = item.get("sha")
                if (seq < 1 or seq > self.max_records or item.get("type") != "blob" or
                        not isinstance(blob_sha, str) or not re.fullmatch(object_id_pattern, blob_sha)):
                    raise ValueError("invalid checkpoint tree entry")
                if seq in entries:
                    raise ValueError("duplicate checkpoint sequence")
                entries[seq] = blob_sha
        if not entries:
            raise ValueError("empty remote checkpoint chain")
        highest = max(entries)
        if set(entries) != set(range(1, highest + 1)):
            raise ValueError("remote checkpoint sequence gap")
        if highest < self.expected_witness["sequence"]:
            raise ValueError("remote history rolled back behind trusted witness")

        records = {}
        previous_hash, previous_count, key_id = None, -1, None
        for seq in range(1, highest + 1):
            expected_blob_sha = entries[seq]
            blob = self._get_json(f"{base}/blobs/{expected_blob_sha}")
            if (blob.get("sha") != expected_blob_sha or blob.get("encoding") != "base64" or
                    type(blob.get("size")) is not int):
                raise ValueError("unexpected Git blob identity/representation")
            try:
                encoded = re.sub(r"\s+", "", blob["content"])
                raw = base64.b64decode(encoded, validate=True)
            except Exception as exc:
                raise ValueError("invalid Git blob base64") from exc
            if len(raw) > 1_000_000 or len(raw) != blob["size"]:
                raise ValueError("checkpoint blob size mismatch/limit")
            hash_name = "sha256" if len(self.commit_sha) == 64 else "sha1"
            git_blob_header = b"blob " + str(len(raw)).encode("ascii") + b"\x00"
            computed_blob_sha = hashlib.new(hash_name, git_blob_header + raw).hexdigest()
            if computed_blob_sha != expected_blob_sha:
                raise ValueError("Git blob content does not match pinned tree object ID")
            envelope = parse_envelope(raw)
            payload = envelope["payload"]
            if payload["session_id"] != self.session_id or payload["sequence"] != seq:
                raise ValueError("checkpoint session or sequence mismatch")
            if payload["previous_record_hash"] != previous_hash:
                raise ValueError("checkpoint predecessor mismatch")
            if payload["event_count"] <= previous_count:
                raise ValueError("event_count must increase")
            if key_id is not None and payload["key_id"] != key_id:
                raise ValueError("implicit signing-key transition")
            record_hash = verify(envelope, self.public_key)
            key_id = payload["key_id"]
            records[seq] = record_hash
            previous_hash = record_hash
            previous_count = payload["event_count"]

        anchor_seq = self.expected_witness["sequence"]
        if records.get(anchor_seq) != self.expected_witness["record_hash"]:
            raise ValueError("remote chain does not contain trusted witness head")
        return VerifiedRemoteHistory(self.session_id, key_id,
                                     MappingProxyType(records), _seal=_VERIFIER_SEAL)
