import hashlib
import tempfile
import unittest
from pathlib import Path

from hv5.grimoria_memory import ResearchMemory


class ResearchMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.memory = ResearchMemory(self.temp.name)
        self.memory.add_source(
            source_id="bl-harley", title="Harley MS 2407 catalogue",
            source_type="institutional_catalogue", repository="British Library",
            locator="https://example.invalid/catalogue", accessed_at="2026-12-26",
            rights="catalogue metadata; image rights separate",
        )

    def add_asset(self, asset_id="harley-16v", content=b"original image bytes"):
        return self.memory.add_asset(
            asset_id=asset_id, source_id="bl-harley", content=content,
            media_type="image/jpeg", original_uri="https://example.invalid/image.jpg",
            repository="British Library", shelfmark="Harley MS 2407",
            folio="16v", side="verso", retrieved_at="2026-12-26T20:00:00Z",
            rights="rights not yet established", width=1200, height=1800,
        )

    def test_asset_is_content_addressed_and_verifiable(self):
        record = self.add_asset()
        self.assertEqual(record.sha256, hashlib.sha256(b"original image bytes").hexdigest())
        self.assertEqual(self.memory.verify_assets(), [])
        blob = Path(self.temp.name) / "objects" / "sha256" / record.sha256[:2] / record.sha256
        self.assertEqual(blob.read_bytes(), b"original image bytes")

    def test_duplicate_blob_can_have_distinct_asset_record(self):
        first = self.add_asset()
        second = self.memory.add_asset(
            asset_id="harley-16v-alt-record", source_id="bl-harley",
            content=b"original image bytes", media_type="image/jpeg",
            original_uri="https://example.invalid/other-uri",
            repository="British Library", shelfmark="Harley MS 2407",
            folio="16v-copy", side="verso", retrieved_at="2026-12-26",
            rights="unknown",
        )
        self.assertEqual(first.sha256, second.sha256)
        self.assertEqual(self.memory.verify_assets(), [])

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(Exception):
            self.memory.add_asset(
                asset_id="orphan", source_id="missing", content=b"x",
                media_type="image/png", original_uri="https://example.invalid/x",
                repository="Library", shelfmark="MS", folio="1r", side="recto",
                retrieved_at="today", rights="unknown",
            )

    def test_original_asset_records_are_append_only(self):
        self.add_asset()
        with self.assertRaises(Exception):
            with self.memory._connect() as db:
                db.execute("UPDATE assets SET folio='1r' WHERE asset_id='harley-16v'")
        with self.assertRaises(Exception):
            with self.memory._connect() as db:
                db.execute("DELETE FROM assets WHERE asset_id='harley-16v'")

    def test_correction_is_a_new_event_not_an_overwrite(self):
        self.memory.append_event(
            event_id="obs-1", event_type="observation",
            entity_type="asset", entity_id="harley-16v",
            payload={"statement": "Initial reading", "status": "tentative"},
            created_at="2026-12-26T20:00:00Z",
        )
        self.memory.append_event(
            event_id="correction-1", event_type="correction",
            entity_type="asset", entity_id="harley-16v",
            payload={"statement": "Corrected reading", "reason": "closer inspection"},
            supersedes_event_id="obs-1", created_at="2026-12-26T21:00:00Z",
        )
        events = self.memory.export_manifest()["research_events"]
        self.assertEqual(len(events), 2)
        self.assertEqual(events[1]["supersedes_event_id"], "obs-1")

    def test_events_are_append_only(self):
        self.memory.append_event(
            event_id="e1", event_type="unknown", entity_type="hypothesis",
            entity_id="h1", payload={"claim": "not established"},
        )
        with self.assertRaises(Exception):
            with self.memory._connect() as db:
                db.execute("DELETE FROM research_events WHERE event_id='e1'")

    def test_invalid_folio_side_and_dimensions_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.add_asset(
                asset_id="bad", source_id="bl-harley", content=b"x",
                media_type="image/png", original_uri="https://example.invalid/x",
                repository="Library", shelfmark="MS", folio="1r", side="front",
                retrieved_at="today", rights="unknown",
            )
        with self.assertRaises(ValueError):
            self.memory.add_asset(
                asset_id="bad2", source_id="bl-harley", content=b"x",
                media_type="image/png", original_uri="https://example.invalid/x",
                repository="Library", shelfmark="MS", folio="1r", side="recto",
                retrieved_at="today", rights="unknown", width=True,
            )

    def test_manifest_export_is_deterministic(self):
        self.add_asset()
        self.memory.append_event(
            event_id="e1", event_type="observation", entity_type="asset",
            entity_id="harley-16v", payload={"z": 1, "a": 2},
            created_at="2026-12-26T20:00:00Z",
        )
        self.assertEqual(self.memory.to_json(), self.memory.to_json())
        self.assertIn('"sha256"', self.memory.to_json())


if __name__ == "__main__":
    unittest.main()
