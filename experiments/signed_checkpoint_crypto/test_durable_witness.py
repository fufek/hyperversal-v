import pathlib
import tempfile
import unittest
from durable_witness import read, write, UncertainCommit

class WitnessTests(unittest.TestCase):
    def test_interruption_points(self):
        for point, uncertain in [("before_replace", False), ("after_replace", True), ("after_dirsync", True)]:
            with self.subTest(point=point), tempfile.TemporaryDirectory() as d:
                path = pathlib.Path(d) / "witness"
                old = dict(session_id="a"*32, sequence=1, record_hash="b"*64, key_id="c"*64)
                new = dict(old, sequence=2, record_hash="d"*64)
                write(path, old, expected=None)
                with self.assertRaises(UncertainCommit if uncertain else OSError):
                    write(path, new, expected=old, fail_at=point)
                self.assertEqual(read(path), old if not uncertain else new)

    def test_rollback_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "witness"
            old = dict(session_id="a"*32, sequence=2, record_hash="b"*64, key_id="c"*64)
            write(path, old, expected=None)
            with self.assertRaises(ValueError):
                write(path, dict(old, sequence=1), expected=old)
            self.assertEqual(read(path), old)

if __name__ == "__main__":
    unittest.main()
