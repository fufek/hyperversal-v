"""Local immutable content-addressed evidence store (prototype).

The store detects accidental or unauthorized content changes relative to the
requested SHA-256 digest. It does not authenticate authors or prove truth.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path


class EvidenceIntegrityError(ValueError):
    """Raised when stored bytes do not match their content address."""


class ImmutableEvidenceStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.root = self.root.resolve()
        if not self.root.is_dir():
            raise ValueError("evidence root must be a directory")

    @staticmethod
    def digest(content: bytes) -> str:
        if not isinstance(content, bytes):
            raise TypeError("evidence content must be bytes")
        return hashlib.sha256(content).hexdigest()

    def _path_for(self, digest: str) -> Path:
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("digest must be a lowercase SHA-256 hex string")
        parent = self.root / digest[:2]
        parent.mkdir(mode=0o700, exist_ok=True)
        resolved_parent = parent.resolve()
        if not resolved_parent.is_relative_to(self.root):
            raise EvidenceIntegrityError("evidence path escapes configured root")
        return resolved_parent / digest[2:]

    def put(self, content: bytes) -> str:
        digest = self.digest(content)
        path = self._path_for(digest)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags, 0o600)
        except FileExistsError:
            existing = self.get(digest)
            if existing != content:
                raise EvidenceIntegrityError("existing object conflicts with its content address")
            return digest
        try:
            view = memoryview(content)
            while view:
                written = os.write(descriptor, view)
                if written <= 0:
                    raise OSError("short write while storing evidence")
                view = view[written:]
            os.fsync(descriptor)
        except Exception:
            os.close(descriptor)
            try:
                path.unlink()
            except OSError:
                pass
            raise
        else:
            os.close(descriptor)
        return digest

    def get(self, digest: str) -> bytes:
        path = self._path_for(digest)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
        finally:
            os.close(descriptor)
        content = b"".join(chunks)
        if self.digest(content) != digest:
            raise EvidenceIntegrityError("stored evidence digest verification failed")
        return content

    def contains(self, digest: str) -> bool:
        try:
            self.get(digest)
        except FileNotFoundError:
            return False
        return True
