import json
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from hv5.grimoria_memory import ResearchMemory
from hv5.grimoria_annotation_memory import AnnotationHistory
from hv5.grimoria_annotation_sessions import (
    AdjudicationEvent, AdjudicationLedger, FieldAdjudication,
    IndependentAnnotation, IndependentAnnotationSession,
)


def make_session():
    session = IndependentAnnotationSession(
        "SESSION-DURABLE-01", "FIXTURE-PAGE-DURABLE",
        "synthetic_test_material_not_manuscript_evidence",
    )
    common = dict(
        session_id=session.session_id, material_id=session.material_id,
        text_node_id="TXT-01", image_node_id="IMG-01",
        caption_interpretation="Caption likely labels upper diagram.",
        caption_target_node_id="IMG-01",
        reference_interpretation="Text points to upper diagram.",
        reference_target_node_id="IMG-01",
        proposed_relation_type="illustrates", evidence_basis="explicit_caption",
        evidence_ids=("E-CAPTION", "E-TEXT", "E-LAYOUT"),
        rationale="Synthetic first-pass reading.",
    )
    session.add_annotation(IndependentAnnotation(
        annotation_id="ANN-A", annotator_id="RESEARCHER-A", **common
    ))
    session.add_annotation(IndependentAnnotation(
        annotation_id="ANN-B", annotator_id="RESEARCHER-B",
        **{**common, "caption_interpretation": "Caption scope unresolved.",
           "caption_target_node_id": None, "reference_interpretation": "Referent unclear.",
           "reference_target_node_id": None, "proposed_relation_type": "uncertain",
           "evidence_basis": "ambiguous_reference",
           "uncertainty_note": "Two candidate image regions."},
    ))
    return session


def event(event_id="ADJ-1", *, outcome="disagreement_remains_unresolved",
          selected=(), supersedes=None, rationale="Evidence remains insufficient."):
    return AdjudicationEvent(
        event_id=event_id, session_id="SESSION-DURABLE-01",
        material_id="FIXTURE-PAGE-DURABLE", adjudicator_id="REVIEWER-C",
        considered_annotation_ids=("ANN-A", "ANN-B"),
        evidence_ids=("E-CAPTION", "E-TEXT", "E-LAYOUT"),
        outcome=outcome, selected_annotation_ids=selected, field_decisions=(),
        rationale=rationale, limitations=("Synthetic fixture only.",),
        supersedes_event_id=supersedes,
    )


class AnnotationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.memory = ResearchMemory(self.temp.name)
        self.session = make_session()
        self.history = AnnotationHistory(self.memory, self.session.session_id)

    def test_replay_before_after_decision_and_after_correction_preserves_everything(self):
        self.history.append_session(self.session)
        before = self.history.replay()
        self.assertEqual(len(before["original_annotations"]), 2)
        self.assertEqual(before["adjudication_events"], [])
        self.assertIsNone(before["current_adjudication"])
        first = event()
        self.history.append_adjudication(first)
        after_first = self.history.replay()
        self.assertEqual(len(after_first["original_annotations"]), 2)
        self.assertEqual(len(after_first["adjudication_events"]), 1)
        self.assertEqual(after_first["current_adjudication"]["event_id"], "ADJ-1")
        self.assertEqual(after_first["current_adjudication"]["outcome"], "disagreement_remains_unresolved")
        correction = event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
            rationale="A later close inspection supports the first reading in this synthetic fixture.",
        )
        self.history.append_adjudication(correction)
        after_correction = self.history.replay()
        self.assertEqual(len(after_correction["original_annotations"]), 2)
        self.assertEqual([x["event_id"] for x in after_correction["adjudication_events"]], ["ADJ-1", "ADJ-2"])
        self.assertEqual(after_correction["current_adjudication"]["event_id"], "ADJ-2")
        self.assertEqual(after_correction["adjudication_events"][0]["outcome"], "disagreement_remains_unresolved")
        self.assertFalse(after_correction["original_annotations_mutated"])
        self.assertTrue(after_correction["integrity"]["valid"])

    def test_as_of_replay_reconstructs_each_historical_state(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        self.history.append_adjudication(event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
        ))
        root = self.history.replay(as_of_event_id="ANNOTATION-SESSION:SESSION-DURABLE-01")
        first = self.history.replay(as_of_event_id="ADJ-1")
        latest = self.history.replay(as_of_event_id="ADJ-2")
        self.assertEqual(len(root["adjudication_events"]), 0)
        self.assertEqual(len(first["adjudication_events"]), 1)
        self.assertEqual(len(latest["adjudication_events"]), 2)

    def test_append_requires_session_root_and_unique_ids(self):
        with self.assertRaises(ValueError):
            self.history.append_adjudication(event())
        self.history.append_session(self.session)
        with self.assertRaises(ValueError):
            self.history.append_session(self.session)
        self.history.append_adjudication(event())
        with self.assertRaises(ValueError):
            self.history.append_adjudication(event())

    def test_correction_must_supersede_latest_decision(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        self.history.append_adjudication(event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
        ))
        with self.assertRaisesRegex(ValueError, "latest adjudication"):
            self.history.append_adjudication(event(
                "ADJ-3", outcome="disagreement_remains_unresolved",
                supersedes="ADJ-1",
            ))

    def test_persisted_adjudication_rejects_unknown_evidence_and_non_independent_reviewer(self):
        self.history.append_session(self.session)
        bad = event()
        data = asdict(bad)
        data["evidence_ids"] = ("UNREGISTERED",)
        invalid = AdjudicationEvent(**data)
        with self.assertRaisesRegex(ValueError, "evidence absent"):
            self.history.append_adjudication(invalid)
        data = asdict(bad)
        data["adjudicator_id"] = "RESEARCHER-A"
        invalid = AdjudicationEvent(**data)
        with self.assertRaisesRegex(ValueError, "independent"):
            self.history.append_adjudication(invalid)

    def test_hash_chain_detects_deletion_from_middle_of_history(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        self.history.append_adjudication(event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
        ))
        self.history.append_adjudication(event(
            "ADJ-3", outcome="disagreement_remains_unresolved",
            supersedes="ADJ-2", rationale="A subsequent review reopens the question.",
        ))
        with self.memory._connect() as db:
            # Simulate a privileged file-level edit: bypass both the
            # append-only trigger and SQLite's foreign-key enforcement.
            # The latter is normally ON for every ResearchMemory connection.
            db.execute("DROP TRIGGER events_no_delete")
            db.execute("PRAGMA foreign_keys = OFF")
            self.assertEqual(
                db.execute("PRAGMA foreign_keys").fetchone()[0], 0
            )
            db.execute("DELETE FROM research_events WHERE event_id='ADJ-2'")
        integrity = self.history.verify_integrity()
        self.assertFalse(integrity["valid"])
        problems = {item["problem"] for item in integrity["failures"]}
        self.assertTrue(
            {"previous_hash_mismatch", "supersession_link_mismatch"} & problems
        )
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.history.replay()

    def test_hash_chain_detects_reordered_events(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        self.history.append_adjudication(event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
        ))
        with self.memory._connect() as db:
            db.execute("DROP TRIGGER events_no_update")
            # Move ADJ-2 ahead of ADJ-1 in the ordering used by _events().
            db.execute(
                "UPDATE research_events SET created_at=? WHERE event_id='ADJ-2'",
                ("0001-01-01T00:00:00+00:00",),
            )
        integrity = self.history.verify_integrity()
        self.assertFalse(integrity["valid"])
        problems = {item["problem"] for item in integrity["failures"]}
        self.assertTrue(
            {"unexpected_event_type", "previous_hash_mismatch",
             "supersession_link_mismatch", "event_hash_mismatch"} & problems
        )
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.history.replay()

    def test_replay_at_each_event_preserves_the_historical_decision(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        self.history.append_adjudication(event(
            "ADJ-2", outcome="supports_one_or_more_original_readings",
            selected=("ANN-A",), supersedes="ADJ-1",
        ))
        self.history.append_adjudication(event(
            "ADJ-3", outcome="disagreement_remains_unresolved",
            supersedes="ADJ-2", rationale="A later review restores uncertainty.",
        ))
        root = self.history.replay(
            as_of_event_id="ANNOTATION-SESSION:SESSION-DURABLE-01"
        )
        first = self.history.replay(as_of_event_id="ADJ-1")
        second = self.history.replay(as_of_event_id="ADJ-2")
        third = self.history.replay(as_of_event_id="ADJ-3")
        self.assertIsNone(root["current_adjudication"])
        self.assertEqual(first["current_adjudication"]["event_id"], "ADJ-1")
        self.assertEqual(
            first["current_adjudication"]["outcome"],
            "disagreement_remains_unresolved",
        )
        self.assertEqual(second["current_adjudication"]["event_id"], "ADJ-2")
        self.assertEqual(
            second["current_adjudication"]["outcome"],
            "supports_one_or_more_original_readings",
        )
        self.assertEqual(third["current_adjudication"]["event_id"], "ADJ-3")
        self.assertEqual(
            third["current_adjudication"]["outcome"],
            "disagreement_remains_unresolved",
        )
        self.assertEqual(
            [item["event_id"] for item in third["adjudication_events"]],
            ["ADJ-1", "ADJ-2", "ADJ-3"],
        )
        self.assertEqual(len(third["original_annotations"]), 2)
        self.assertFalse(third["original_annotations_mutated"])

    def test_hash_chain_detects_payload_tampering(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        with self.memory._connect() as db:
            row = db.execute(
                "SELECT payload_json FROM research_events WHERE event_id='ADJ-1'"
            ).fetchone()
            payload = json.loads(row["payload_json"])
            payload["record"]["event"]["rationale"] = "Tampered."
            # Ordinary writes are blocked by the append-only trigger.
            with self.assertRaisesRegex(Exception, "append-only"):
                db.execute(
                    "UPDATE research_events SET payload_json=? WHERE event_id='ADJ-1'",
                    (json.dumps(payload),),
                )
            # Simulate privileged database-level tampering to exercise the
            # independent hash-chain detection layer.
            db.execute("DROP TRIGGER events_no_update")
            db.execute(
                "UPDATE research_events SET payload_json=? WHERE event_id='ADJ-1'",
                (json.dumps(payload),),
            )
        integrity = self.history.verify_integrity()
        self.assertFalse(integrity["valid"])
        self.assertIn("event_hash_mismatch", {x["problem"] for x in integrity["failures"]})
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.history.replay()


    def test_history_survives_reopening_the_sqlite_memory(self):
        self.history.append_session(self.session)
        self.history.append_adjudication(event())
        reopened_memory = ResearchMemory(self.temp.name)
        reopened = AnnotationHistory(reopened_memory, self.session.session_id)
        replayed = reopened.replay()
        self.assertEqual(len(replayed["original_annotations"]), 2)
        self.assertEqual(replayed["adjudication_events"][0]["event_id"], "ADJ-1")
        self.assertTrue(replayed["integrity"]["valid"])

    def test_replay_rejects_unknown_as_of_event(self):
        self.history.append_session(self.session)
        with self.assertRaisesRegex(ValueError, "not part"):
            self.history.replay(as_of_event_id="NOT-HERE")


if __name__ == "__main__":
    unittest.main()
