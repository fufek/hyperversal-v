"""Single-host POSIX locking and recovery gated by cryptographically verified history."""
import os
from pathlib import Path
from durable_witness import read, validate, locked, _write_unlocked
from verified_remote_history import VerifiedRemoteHistory


def advance(path, candidate, expected):
    with locked(path):
        _write_unlocked(path, candidate, expected=expected)


def recover(path, old, candidate, offline, verified_remote):
    """Only verifier-produced history may authorize recovery."""
    if not isinstance(verified_remote, VerifiedRemoteHistory) or not verified_remote.is_authentic():
        raise TypeError("recovery requires VerifiedRemoteHistory, not caller-supplied data")
    for witness in (old, candidate, offline):
        validate(witness)
        if witness["session_id"] != verified_remote.session_id or witness["key_id"] != verified_remote.key_id:
            raise ValueError("witness epoch differs from verified remote history")
        if verified_remote.record_hash(witness["sequence"]) != witness["record_hash"]:
            raise ValueError("witness is not present in verified remote history")
    if candidate["sequence"] != old["sequence"] + 1:
        raise ValueError("candidate must advance exactly one sequence")
    if offline["sequence"] > old["sequence"]:
        raise ValueError("offline witness cannot be ahead of active predecessor")
    if verified_remote.highest_sequence != candidate["sequence"]:
        raise ValueError("remote history must end exactly at recovery candidate")
    with locked(path):
        active = read(path)
        if active != old and active != candidate:
            raise ValueError("unexpected active witness")
        if active == old:
            _write_unlocked(path, candidate, expected=old)
        else:
            directory = os.open(Path(path).parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        if read(path) != candidate:
            raise OSError("recovery readback mismatch")
        return candidate
