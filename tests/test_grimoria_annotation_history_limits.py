"""Boundary tests documenting what the current local hash chain cannot detect.

These tests intentionally capture known limitations, not desired security
properties. They should be inverted if an independently anchored chain head
or equivalent tamper-evident mechanism is introduced.
"""
import tempfile
import unittest

from hv5.grimoria_memory import ResearchMemory
from hv5.grimoria_annotation_memory import AnnotationHistory
from hv5.grimoria_annotation_sessions import (
    AdjudicationEvent,
    IndependentAnnotation,
    IndependentAnnotationSession,
)


def make_history(root):
    session = IndependentAnnotationSession(
        "SESSION-BOUNDARY-01",
        "FIXTURE-BOUNDARY-01",
        "synthetic_test_material_not_manuscript_evidence",
    )
    common = dict(
        session_id=session.session_id,
        material_id=session.material_id,
        text_node_id="TXT-01",
        image_node_id="IMG-01",
        caption_interpretation="Synthetic caption interpretation.",
        caption_target_node_id="IMG-01",
        reference_interpretation="Synthetic reference interpretation.",
        reference_target_node_id="IMG-01",
        proposed_relation_type="illustrates",
        evidence_basis="explicit_caption",
        evidence_ids=("E-01",),
        rationale="Synthetic boundary-test annotation.",
    )
    session.add_annotation(IndependentAnnotation(
        annotation_id="ANN-A", annotator_id="RESEARCHER-A", **common
    ))
    session.add_annotation(IndependentAnnotation(
        annotation_id="ANN-B", annotator_id="RESEARCHER-B",
        **{**common, "caption_interpretation": "Alternative synthetic reading."}
    ))
    memory = ResearchMemory(root)
    history = AnnotationHistory(memory, session.session_id)
    history.append_session(session)
    return memory, history


def make_event(event_id, supersedes=None):
    return AdjudicationEvent(
        event_id=event_id,
        session_id="SESSION-BOUNDARY-01",
        material_id="FIXTURE-BOUNDARY-01",
        adjudicator_id="REVIEWER-C",
        considered_annotation_ids=("ANN-A", "ANN-B"),
        evidence_ids=("E-01",),
        outcome="disagreement_remains_unresolved",
        selected_annotation_ids=(),
        field_decisions=(),
        rationale="Synthetic boundary-test decision.",
        limitations=("Synthetic fixture only.",),
        supersedes_event_id=supersedes,
    )


class AnnotationHistoryLimitTests(unittest.TestCase):
    def test_privileged_tail_deletion_is_not_detected_without_external_anchor(self):
        with tempfile.TemporaryDirectory() as root:
            memory, history = make_history(root)
            history.append_adjudication(make_event("ADJ-1"))
            history.append_adjudication(make_event("ADJ-2", "ADJ-1"))

            with memory._connect() as db:
                db.execute("DROP TRIGGER events_no_delete")
                db.execute("PRAGMA foreign_keys = OFF")
                db.execute("DELETE FROM research_events WHERE event_id='ADJ-2'")

            integrity = history.verify_integrity()
            self.assertTrue(integrity["valid"])
            replayed = history.replay()
            self.assertEqual(
                [item["event_id"] for item in replayed["adjudication_events"]],
                ["ADJ-1"],
            )

    def test_tail_event_identity_change_can_hide_it_from_session_query(self):
        with tempfile.TemporaryDirectory() as root:
            memory, history = make_history(root)
            history.append_adjudication(make_event("ADJ-1"))

            with memory._connect() as db:
                db.execute("DROP TRIGGER events_no_update")
                db.execute(
                    "UPDATE research_events SET entity_id=? WHERE event_id=?",
                    ("SESSION-OTHER", "ADJ-1"),
                )

            integrity = history.verify_integrity()
            self.assertTrue(integrity["valid"])
            replayed = history.replay()
            self.assertEqual(replayed["adjudication_events"], [])
            self.assertIsNone(replayed["current_adjudication"])


if __name__ == "__main__":
    unittest.main()
