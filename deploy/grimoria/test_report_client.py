import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("report_client", Path(__file__).with_name("report_client.py"))
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class ReportClientTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / "bundle"
        self.bundle.mkdir()
        self.db = self.root / "receipts.sqlite"
        self.data = b'{"result":"synthetic"}'
        (self.bundle / "report.json").write_bytes(self.data)
        self.m = {"schema": client.SCHEMA, "repository": "example/repo",
                  "workflow_id": 42, "run_id": 123, "commit_sha": "a" * 40,
                  "conclusion": "success",
                  "files": {"report.json": hashlib.sha256(self.data).hexdigest()}}
        self.write_manifest()

    def write_manifest(self):
        (self.bundle / "manifest.json").write_text(json.dumps(self.m), encoding="utf-8")

    def verify(self):
        return client.verify(self.bundle, "example/repo")

    def test_valid_and_idempotent(self):
        m, h, files = self.verify()
        self.assertEqual(files["report.json"], self.data)
        self.assertTrue(client.record(self.db, m, h))
        self.assertFalse(client.record(self.db, m, h))

    def test_sha256_commit_identifier(self):
        self.m["commit_sha"] = "b" * 64
        self.write_manifest()
        manifest, _, _ = self.verify()
        self.assertEqual(len(manifest["commit_sha"]), 64)

    def test_tampering(self):
        (self.bundle / "report.json").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.verify()

    def test_traversal(self):
        self.m["files"] = {"../report.json": "0" * 64}
        self.write_manifest()
        with self.assertRaises(ValueError):
            self.verify()

    def test_unexpected_file(self):
        (self.bundle / "extra").write_text("extra")
        with self.assertRaises(ValueError):
            self.verify()

    def test_failed_run(self):
        self.m["conclusion"] = "failure"
        self.write_manifest()
        with self.assertRaises(ValueError):
            self.verify()

    def test_wrong_repository(self):
        with self.assertRaises(ValueError):
            client.verify(self.bundle, "other/repo")

    def test_conflicting_receipt(self):
        m, h, _ = self.verify()
        client.record(self.db, m, h)
        with self.assertRaises(ValueError):
            client.record(self.db, m, "b" * 64)

    def test_oversized_file(self):
        (self.bundle / "report.json").write_bytes(b"x" * (client.MAX_FILE + 1))
        with self.assertRaises(ValueError):
            self.verify()

    def test_symlink(self):
        (self.bundle / "report.json").unlink()
        (self.bundle / "report.json").symlink_to(self.root / "outside")
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
