"""POSIX-oriented witness prototype. All public writes acquire the stable advisory lock."""
import fcntl
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

FIELDS = {"session_id", "sequence", "record_hash", "key_id"}

class UncertainCommit(RuntimeError):
    """Replacement may have occurred; reconcile before retrying."""

def validate(w):
    if not isinstance(w, dict) or set(w) != FIELDS:
        raise ValueError("invalid witness fields")
    for field, size in (("session_id", 32), ("record_hash", 64), ("key_id", 64)):
        if not isinstance(w[field], str) or not re.fullmatch(r"[0-9a-f]{" + str(size) + r"}", w[field], re.ASCII):
            raise ValueError("invalid witness " + field)
    if type(w["sequence"]) is not int or w["sequence"] < 1:
        raise ValueError("invalid witness sequence")

def read(path):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError("duplicate witness key")
            result[k] = v
        return result
    value = json.loads(Path(path).read_bytes(), object_pairs_hook=pairs)
    validate(value)
    return value

@contextmanager
def locked(path):
    lock = Path(str(path) + ".lock")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("witness locked by another writer") from exc
        yield
    finally:
        os.close(fd)

def _write_unlocked(path, candidate, *, expected, fail_at=None):
    """Internal primitive. Caller MUST hold locked(path)."""
    validate(candidate)
    if expected is not None:
        validate(expected)
        if candidate["session_id"] != expected["session_id"] or candidate["key_id"] != expected["key_id"]:
            raise ValueError("epoch identity changed")
        if candidate["sequence"] != expected["sequence"] + 1:
            raise ValueError("sequence must advance exactly one")
    path = Path(path)
    if expected is None:
        if path.exists():
            raise ValueError("bootstrap requires absent active witness")
    elif read(path) != expected:
        raise ValueError("active witness differs from trusted predecessor")
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".witness-")
    replaced = False
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps(candidate, sort_keys=True, separators=(",", ":")).encode())
            stream.flush()
            os.fsync(stream.fileno())
        if fail_at == "before_replace":
            raise OSError("injected before replace")
        os.replace(temp, path)
        replaced = True
        if fail_at == "after_replace":
            raise OSError("injected after replace")
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        if fail_at == "after_dirsync":
            raise OSError("injected after directory fsync")
        if read(path) != candidate:
            raise OSError("readback mismatch")
    except OSError as exc:
        if replaced:
            raise UncertainCommit("reconcile active, offline and verified remote chain") from exc
        raise
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def write(path, candidate, *, expected, fail_at=None):
    """Public write API; always serializes writers using the canonical lock."""
    with locked(path):
        return _write_unlocked(path, candidate, expected=expected, fail_at=fail_at)
