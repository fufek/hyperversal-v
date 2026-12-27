"""Single-host POSIX locking and fail-closed witness reconciliation."""
import fcntl
import os
from contextlib import contextmanager
from pathlib import Path
from durable_witness import read, validate, write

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

def advance(path, candidate, expected):
    with locked(path):
        write(path, candidate, expected=expected)

def recover(path, old, candidate, offline, verified_remote):
    """verified_remote is a mapping of sequence to record hash from independently verified chain."""
    for witness in (old, candidate, offline):
        validate(witness)
        if witness["session_id"] != old["session_id"] or witness["key_id"] != old["key_id"]:
            raise ValueError("epoch mismatch")
        if verified_remote.get(witness["sequence"]) != witness["record_hash"]:
            raise ValueError("witness not in verified remote chain")
    if candidate["sequence"] != old["sequence"] + 1 or offline["sequence"] > old["sequence"]:
        raise ValueError("invalid recovery bounds")
    with locked(path):
        active = read(path)
        if active != old and active != candidate:
            raise ValueError("unexpected active witness")
        if active == old:
            write(path, candidate, expected=old)
        else:
            # Prior rename may not have reached durable directory storage.
            directory = os.open(Path(path).parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        if read(path) != candidate:
            raise OSError("recovery readback mismatch")
        return candidate
