import tempfile
import unittest
from pathlib import Path

from hv5.grimoria_checkpoint_prototype import (
    ChainHead,
    FileCheckpointStore,
    verify_chain_head,
)


class CheckpointPrototypeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = FileCheckpointStore(Path(self.temp.name) / "external" / "anchors.jsonl")
        self.complete = ChainHead(
            session_id="SYNTH-SESSION-01",
            event_count=3,
            last_event_id="EV-003",
            head_hash="a" * 64,
        )
        self.store.append(self.complete, checkpoint_id="CP-001")

    def test_exact_chain_head_matches_external_checkpoint(self):
        result = verify_chain_head(self.complete, self.store)
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "anchored")

    def test_deleted_trailing_events_are_detected_even_if_prefix_is_valid(self):
        shortened = ChainHead(
            session_id="SYNTH-SESSION-01",
            event_count=2,
            last_event_id="EV-002",
            head_hash="b" * 64,
        )
        result = verify_chain_head(shortened, self.store)
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "chain_head_mismatch")
        self.assertIn("event_count_mismatch", result["mismatches"])
        self.assertIn("last_event_id_mismatch", result["mismatches"])
        self.assertIn("head_hash_mismatch", result["mismatches"])

    def test_modified_chain_head_hash_is_detected(self):
        changed = ChainHead(
            session_id="SYNTH-SESSION-01",
            event_count=3,
            last_event_id="EV-003",
            head_hash="c" * 64,
        )
        result = verify_chain_head(changed, self.store)
        self.assertFalse(result["valid"])
        self.assertEqual(result["mismatches"], ["head_hash_mismatch"])

    def test_missing_checkpoint_fails_closed(self):
        result = verify_chain_head(
            ChainHead("NO-ANCHOR", 1, "EV-001", "d" * 64), self.store
        )
        self.assertFalse(result["valid"])
        self.assertEqual(result["status"], "checkpoint_missing")

    def test_checkpoint_log_tampering_is_detected(self):
        path = self.store.path
        content = path.read_text(encoding="utf-8").replace('"event_count":3', '"event_count":2')
        path.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "checkpoint hash mismatch"):
            self.store.latest("SYNTH-SESSION-01")

    def test_checkpoint_history_is_monotonic_and_linked(self):
        next_head = ChainHead("SYNTH-SESSION-01", 4, "EV-004", "e" * 64)
        checkpoint = self.store.append(next_head, checkpoint_id="CP-002")
        self.assertEqual(checkpoint.sequence, 2)
        self.assertEqual(checkpoint.previous_checkpoint_hash, self.store.latest("SYNTH-SESSION-01").previous_checkpoint_hash)
        self.assertEqual(self.store.latest("SYNTH-SESSION-01").head, next_head)


if __name__ == "__main__":
    unittest.main()
