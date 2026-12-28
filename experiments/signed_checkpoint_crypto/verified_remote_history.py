"""Fetch and verify a complete signed checkpoint chain from a commit-pinned GitHub ref.

The returned VerifiedRemoteHistory can be consumed by recovery; callers cannot
substitute a plain dict. This is a prototype boundary, not a sandbox against
hostile Python code running in the same interpreter.
"""
import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from types import MappingProxyType

from ed25519_jcs import verify, parse_envelope


@dataclass(frozen=True)
class VerifiedRemoteHistory:
    session_id: str
    key_id: str
    _records: object

    def record_hash(self, sequence):
        return self._records.get(sequence)

    @property
    def highest_sequence(self):
        return max(self._records, default=0)


class GitHubContentsSource:
    """Read immutable sequence files from owner/repo at an exact commit SHA."""
    def __init__(self, owner, repo, commit_sha, session_id, public_key, *,
                 expected_witness, opener=None, max_records=100000):
        if not all(isinstance(x, str) and x for x in (owner, repo, commit_sha, session_id)):
            raise ValueError("owner, repo, commit SHA and session are required")
        if len(commit_sha) not in (40, 64) or any(c not in "0123456789abcdef" for c in commit_sha):
            raise ValueError("commit_sha must be a full lowercase Git object id")
        if len(session_id) != 32 or any(c not in "0123456789abcdef" for c in session_id):
            raise ValueError("invalid session id")
        self.owner, self.repo, self.commit_sha = owner, repo, commit_sha
        self.session_id, self.public_key = session_id, public_key
        from ed25519_jcs import fingerprint
        if not isinstance(expected_witness, dict) or set(expected_witness) != {"session_id", "sequence", "record_hash", "key_id"}:
            raise ValueError("exact expected witness is required")
        if expected_witness["session_id"] != session_id or expected_witness["key_id"] != fingerprint(public_key):
            raise ValueError("expected witness identity does not match trusted session/key")
        if type(expected_witness["sequence"]) is not int or expected_witness["sequence"] < 1:
            raise ValueError("invalid expected witness sequence")
        self.expected_witness = dict(expected_witness)
        self.opener = opener or urllib.request.urlopen
        self.max_records = max_records

    def _fetch(self, sequence):
        path = f"checkpoints/{self.session_id}/{sequence:020d}.json"
        url = (f"https://api.github.com/repos/{self.owner}/{self.repo}/contents/"
               f"{path}?ref={self.commit_sha}")
        request = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "grimoria-checkpoint-verifier",
        })
        try:
            with self.opener(request, timeout=20) as response:
                body = response.read(2_000_000)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
        metadata = json.loads(body.decode("utf-8"))
        if metadata.get("type") != "file" or metadata.get("encoding") != "base64":
            raise ValueError("unexpected GitHub Contents response")
        raw = base64.b64decode(metadata["content"], validate=False)
        if len(raw) > 1_000_000:
            raise ValueError("checkpoint exceeds size limit")
        return raw

    def verify_complete_chain(self):
        records = {}
        previous_hash = None
        previous_count = -1
        for sequence in range(1, self.max_records + 1):
            raw = self._fetch(sequence)
            if raw is None:
                if sequence <= self.expected_witness["sequence"]:
                    raise ValueError("remote chain is truncated before trusted witness")
                break
            envelope = parse_envelope(raw)
            payload = envelope["payload"]
            if payload["session_id"] != self.session_id:
                raise ValueError("session substitution")
            if payload["sequence"] != sequence:
                raise ValueError("sequence mismatch")
            if payload["previous_record_hash"] != previous_hash:
                raise ValueError("checkpoint chain fork or gap")
            if payload["event_count"] <= previous_count:
                raise ValueError("event_count did not increase")
            if sequence > 1 and payload["key_id"] != key_id:
                raise ValueError("implicit key change")
            record_hash = verify(envelope, self.public_key)
            key_id = payload["key_id"]
            records[sequence] = record_hash
            previous_hash = record_hash
            previous_count = payload["event_count"]
        else:
            raise ValueError("checkpoint chain exceeds configured limit")
        if not records:
            raise ValueError("empty remote checkpoint chain")
        if len(records) != self.expected_witness["sequence"]:
            raise ValueError("remote chain length differs from trusted witness")
        if records[self.expected_witness["sequence"]] != self.expected_witness["record_hash"]:
            raise ValueError("remote chain does not reach trusted witness")
        return VerifiedRemoteHistory(self.session_id, key_id,
                                     MappingProxyType(records))
