import tempfile
import unittest

from hv5.grimoria_memory import ResearchMemory
from hv5.grimoria_migrate import apply_migration, build_migration_plan


class GrimoriaMigrationTests(unittest.TestCase):
    def setUp(self):
        self.plan = build_migration_plan()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.memory = ResearchMemory(self.temp.name)

    def test_plan_is_metadata_only_and_has_three_primary_sources(self):
        self.assertEqual(self.plan["counts"]["sources"], 3)
        self.assertEqual(self.plan["binary_policy"]["binary_assets_imported"], 0)
        self.assertTrue(self.plan["binary_policy"]["no_placeholder_bytes"])
        self.assertEqual(len(self.plan["sources"]), 3)

    def test_harley_and_ashmole_hashes_are_preserved_verbatim(self):
        harley = next(s for s in self.plan["sources"] if s["source_id"] == "SRC-BL-HARLEY-2407")
        ash = next(s for s in self.plan["sources"] if s["source_id"] == "SRC-ASHMOLE-TCB-1652")
        self.assertEqual(
            harley["metadata"]["image_sha256_from_existing_register"],
            "5e3bd8d1000cc2c1dce264e3ad0edd22429427f37db6fc9e88d1fd4fbdd45c79",
        )
        self.assertEqual(
            ash["metadata"]["pdf_sha256_from_existing_register"],
            "adb6c34a25a277dc7810724ad6eadc5e6dfd9994bc658528228f7d2233fdb1d6",
        )
        self.assertEqual(
            ash["metadata"]["rendered_png_sha256_from_existing_register"],
            "24dd8b8d1d90acb0125514200914c1f32d87c2eec5d4287330a533e492069d87",
        )

    def test_sloane_is_pending_and_never_promoted_to_an_image(self):
        sloane = next(s for s in self.plan["sources"] if s["source_id"] == "SRC-BL-SLOANE-1171")
        self.assertEqual(sloane["metadata"]["image_status"], "not_located_not_received_not_inspected")
        self.assertFalse(sloane["metadata"]["paid_order_authorized"])
        self.assertIn("120v", sloane["metadata"]["do_not_substitute"])
        self.assertFalse(any("SLOANE" in a["asset_id"].upper() for a in self.plan.get("assets", [])))

    def test_all_legacy_evidence_rows_are_preserved(self):
        self.assertGreaterEqual(len(self.plan["events"]), 20)
        image_record = next(e for e in self.plan["events"] if e["entity_id"] == "EV-HAR-016V-IMAGE")
        self.assertEqual(image_record["payload"]["legacy_record"]["status"], "visually_inspected")
        self.assertIn("977183", image_record["payload"]["legacy_record"]["confidence_note"])
        sloane_record = next(e for e in self.plan["events"] if e["entity_id"] == "EV-SLO-BL-ENQUIRY-SENT")
        self.assertIn("No paid order", sloane_record["payload"]["legacy_record"]["limitations"])

    def test_seed_limitations_are_migrated_as_a_separate_event(self):
        seed_event = next(e for e in self.plan["events"] if e["event_type"] == "legacy_seed_context")
        limitations = seed_event["payload"]["seed_context"]["limitations"]
        self.assertTrue(any("No verified Sloane" in item for item in limitations))
        self.assertTrue(any("does not prove direct copying" in item for item in limitations))

    def test_apply_is_idempotent_and_does_not_create_fake_binary_assets(self):
        first = apply_migration(self.memory, self.plan)
        second = apply_migration(self.memory, self.plan)
        self.assertEqual(first["sources_inserted"], 3)
        self.assertEqual(first["events_inserted"], len(self.plan["events"]))
        self.assertEqual(second, {"sources_inserted": 0, "events_inserted": 0})
        manifest = self.memory.export_manifest()
        self.assertEqual(len(manifest["sources"]), 3)
        self.assertEqual(len(manifest["research_events"]), len(self.plan["events"]))
        self.assertEqual(manifest["assets"], [])
        self.assertEqual(self.memory.verify_assets(), [])

    def test_event_conflict_is_not_silently_overwritten(self):
        with self.memory._connect() as db:
            db.execute(
                "INSERT INTO research_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("legacy-ev-har-016v-image", "other", "other", "other", "{}", "2026-12-26", None),
            )
        with self.assertRaises(ValueError):
            apply_migration(self.memory, self.plan)
        manifest = self.memory.export_manifest()
        self.assertEqual(manifest["sources"], [])
        self.assertEqual(len(manifest["research_events"]), 1)


if __name__ == "__main__":
    unittest.main()
