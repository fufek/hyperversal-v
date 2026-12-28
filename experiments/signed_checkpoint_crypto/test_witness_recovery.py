import pathlib
import os
import multiprocessing
import tempfile
import unittest
from unittest.mock import patch
from durable_witness import read, write
from witness_recovery import advance, locked, recover
from verified_remote_history import VerifiedRemoteHistory, _VERIFIER_SEAL
from types import MappingProxyType


def writer(path, candidate, expected, start, results):
    start.wait(10)
    try:
        advance(path, candidate, expected)
        results.put("committed")
    except (RuntimeError, ValueError):
        results.put("rejected")


def crash_writer(path, candidate, old, phase):
    import durable_witness as dw
    if phase == "before":
        original = dw.os.replace
        def stop(src, dst):
            os._exit(91)
        dw.os.replace = stop
    else:
        original = dw.os.fsync
        calls = 0
        def stop(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                os._exit(92)
            return original(fd)
        dw.os.fsync = stop
    advance(path, candidate, old)

class RecoveryTests(unittest.TestCase):
    def fixtures(self):
        old = dict(session_id="a"*32, sequence=1, record_hash="b"*64, key_id="c"*64)
        new = dict(old, sequence=2, record_hash="d"*64)
        return old, new, VerifiedRemoteHistory(old["session_id"], old["key_id"], MappingProxyType({1: old["record_hash"], 2: new["record_hash"]}), _seal=_VERIFIER_SEAL)

    def test_plain_mapping_is_not_accepted_as_verified_history(self):
        old, new, _ = self.fixtures()
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            write(p, old, expected=None)
            with self.assertRaises(TypeError):
                recover(p, old, new, old, {1: old["record_hash"], 2: new["record_hash"]})
            self.assertEqual(read(p), old)

    def test_unsealed_history_object_is_rejected(self):
        old, new, _ = self.fixtures()
        forged = VerifiedRemoteHistory.__new__(VerifiedRemoteHistory)
        object.__setattr__(forged, "session_id", old["session_id"])
        object.__setattr__(forged, "key_id", old["key_id"])
        object.__setattr__(forged, "_records", {1: old["record_hash"], 2: new["record_hash"]})
        object.__setattr__(forged, "_seal", None)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            write(p, old, expected=None)
            with self.assertRaises(TypeError):
                recover(p, old, new, old, forged)
            self.assertEqual(read(p), old)

    def test_public_write_cannot_bypass_canonical_lock(self):
        old, new, _ = self.fixtures()
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            write(p, old, expected=None)
            with locked(p):
                with self.assertRaises(RuntimeError):
                    write(p, new, expected=old)
            self.assertEqual(read(p), old)

    def test_lock_excludes_second_writer(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            with locked(p):
                with self.assertRaises(RuntimeError):
                    with locked(p):
                        pass


    def test_independent_processes_cannot_commit_same_predecessor(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            old, new, remote = self.fixtures()
            other = dict(new, record_hash="e"*64)
            write(p, old, expected=None)
            ctx = multiprocessing.get_context("spawn")
            start = ctx.Event()
            results = ctx.Queue()
            processes = [ctx.Process(target=writer, args=(p, c, old, start, results)) for c in (new, other)]
            for proc in processes:
                proc.start()
            start.set()
            outcomes = [results.get(timeout=15) for _ in processes]
            for proc in processes:
                proc.join(15)
                self.assertEqual(proc.exitcode, 0)
            self.assertCountEqual(outcomes, ["committed", "rejected"])
            self.assertIn(read(p), (new, other))
            results.close()


    def test_process_death_before_and_after_rename(self):
        for phase in ("before", "after"):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as d:
                p = pathlib.Path(d) / "w"
                old, new, remote = self.fixtures()
                write(p, old, expected=None)
                proc = multiprocessing.get_context("spawn").Process(target=crash_writer, args=(p, new, old, phase))
                proc.start()
                proc.join(15)
                self.assertEqual(proc.exitcode, 91 if phase == "before" else 92)
                self.assertEqual(read(p), old if phase == "before" else new)
                self.assertEqual(recover(p, old, new, old, remote), new)

    def test_restored_old_witness_with_missing_remote_tail_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            old, new, remote = self.fixtures()
            write(p, old, expected=None)
            with self.assertRaises(ValueError):
                recover(p, old, new, old, VerifiedRemoteHistory(old["session_id"], old["key_id"], MappingProxyType({1: remote.record_hash(1)}), _seal=_VERIFIER_SEAL))
            self.assertEqual(read(p), old)

    def test_restart_recovery_from_old_and_new(self):
        for already_replaced in (False, True):
            with self.subTest(already_replaced=already_replaced), tempfile.TemporaryDirectory() as d:
                p = pathlib.Path(d) / "w"
                old, new, remote = self.fixtures()
                write(p, old, expected=None)
                if already_replaced:
                    advance(p, new, old)
                self.assertEqual(recover(p, old, new, old, remote), new)
                self.assertEqual(read(p), new)

    def test_remote_mismatch_does_not_change_disk(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            old, new, remote = self.fixtures()
            write(p, old, expected=None)
            remote = VerifiedRemoteHistory(old["session_id"], old["key_id"], MappingProxyType({1: old["record_hash"], 2: "e"*64}), _seal=_VERIFIER_SEAL)
            with self.assertRaises(ValueError):
                recover(p, old, new, old, remote)
            self.assertEqual(read(p), old)

    def test_unknown_active_state_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            old, new, remote = self.fixtures()
            other = dict(old, sequence=3, record_hash="e"*64)
            write(p, other, expected=None)
            with self.assertRaises(ValueError):
                recover(p, old, new, old, remote)
            self.assertEqual(read(p), other)


    def test_post_rename_recovery_fsync_failure_is_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "w"
            old, new, remote = self.fixtures()
            write(p, old, expected=None)
            advance(p, new, old)
            with patch("witness_recovery.os.fsync", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    recover(p, old, new, old, remote)
            self.assertEqual(read(p), new)
            self.assertEqual(recover(p, old, new, old, remote), new)

if __name__ == "__main__":
    unittest.main()
