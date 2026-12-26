import unittest

from hv5.grimoria_transmission import (
    Comparison, EvidenceItem, EvidenceKind, Folio, IllustrationWitness,
    Manuscript, ReviewStatus, TransmissionAssessment, TransmissionCorpus,
    TransmissionHypothesis,
)


class TransmissionCorpusTests(unittest.TestCase):
    def setUp(self):
        self.c = TransmissionCorpus()
        self.c.add_manuscript(Manuscript(
            "h", "Harley MS 2407", "British Library",
            "second half 15th c.", "catalogue", "alchemical miscellany",
        ))
        self.c.add_manuscript(Manuscript(
            "e", "Egerton MS 845", "British Library",
            "15th-16th c.", "catalogue", "composite codex",
        ))
        self.c.add_folio(Folio("hf", "h", "57v"))
        self.c.add_folio(Folio("ef", "e", "15v"))
        self.c.add_witness(IllustrationWitness("hw", "hf", "diagram", "human-described form"))
        self.c.add_witness(IllustrationWitness("ew", "ef", "diagram", "human-described form"))
        self.c.add_evidence(EvidenceItem(
            "cat", EvidenceKind.CATALOG_ATTESTATION, "BL catalogue",
            "Catalogue lists these folios as corresponding.",
        ))

    def test_links_validate(self):
        self.c.add_comparison(Comparison(
            "c1", "hw", "ew", evidence_ids=("cat",),
            status=ReviewStatus.REQUIRES_IMAGE_INSPECTION,
        ))
        with self.assertRaises(ValueError):
            self.c.add_comparison(Comparison("c2", "hw", "missing"))

    def test_unknown_folio_rejected(self):
        with self.assertRaises(ValueError):
            self.c.add_folio(Folio("x", "missing", "1r"))

    def test_assessment_requires_existing_comparison_and_evidence(self):
        self.c.add_comparison(Comparison("c1", "hw", "ew", evidence_ids=("cat",)))
        self.c.add_assessment(TransmissionAssessment(
            "a1", "c1", TransmissionHypothesis.DIRECT_COPY,
            "Provisional: distinctive shared error needs checking.",
            supporting_evidence_ids=("cat",),
            alternatives_considered=("common_ancestor", "shared_convention"),
        ))
        with self.assertRaises(ValueError):
            self.c.add_assessment(TransmissionAssessment(
                "a2", "missing", TransmissionHypothesis.UNRESOLVED, "No evidence",
            ))

    def test_similarity_does_not_auto_create_assessment(self):
        self.c.add_comparison(Comparison(
            "c1", "hw", "ew", visual_observations=("similar circular layout",),
        ))
        self.assertEqual(self.c.assessments, {})

    def test_support_and_counter_evidence_preserved_as_json_arrays(self):
        self.c.add_evidence(EvidenceItem(
            "counter", EvidenceKind.NEGATIVE_EVIDENCE,
            "inspection log", "A distinctive label differs.",
        ))
        self.c.add_comparison(Comparison("c1", "hw", "ew"))
        self.c.add_assessment(TransmissionAssessment(
            "a1", "c1", TransmissionHypothesis.UNRESOLVED, "Evidence conflicts.",
            supporting_evidence_ids=("cat",), counter_evidence_ids=("counter",),
        ))
        row = self.c.export()["assessments"][0]
        self.assertEqual(row["supporting_evidence_ids"], ["cat"])
        self.assertEqual(row["counter_evidence_ids"], ["counter"])

    def test_deterministic_cautious_export(self):
        self.assertEqual(self.c.to_json(), self.c.to_json())
        self.assertIn("not independent visual inspection", self.c.to_json())
        self.assertIn("No aggregate similarity score", self.c.to_json())
        self.c.add_comparison(Comparison("c1", "hw", "ew", evidence_ids=("cat",)))
        self.c.add_assessment(TransmissionAssessment(
            "a1", "c1", TransmissionHypothesis.UNRESOLVED,
            "Insufficient image evidence.", supporting_evidence_ids=("cat",),
        ))
        encoded = self.c.to_json()
        self.assertIn('"kind": "catalog_attestation"', encoded)
        self.assertIn('"hypothesis": "unresolved"', encoded)
        self.assertIn('"status": "unreviewed"', encoded)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            self.c.add_manuscript(Manuscript(
                "h", "Other", "Library", "date", "basis", "description",
            ))

    def test_uncertain_date_preserved_as_text(self):
        self.assertEqual(self.c.manuscripts["e"].date_note, "15th-16th c.")

    def test_sequence_index_requires_non_negative_integer(self):
        for invalid in (True, -1, 1.5, "2"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    Folio("bad", "h", "1r", sequence_index=invalid)
        self.assertEqual(Folio("ok", "h", "1r", sequence_index=0).sequence_index, 0)

    def test_tuple_fields_reject_lists_and_non_text_items(self):
        with self.assertRaises(ValueError):
            EvidenceItem("e2", EvidenceKind.VISUAL_OBSERVATION, "src", "obs", limitations=["weak"])
        with self.assertRaises(ValueError):
            Comparison("c", "a", "b", visual_observations=("valid", 3))

    def test_optional_text_fields_are_type_checked(self):
        with self.assertRaises(ValueError):
            Folio("f", "h", "1r", quire_note=None)
        with self.assertRaises(ValueError):
            IllustrationWitness("w", "f", "motif", "desc", image_uri=123)

    def test_enum_fields_are_type_checked(self):
        with self.assertRaises(ValueError):
            IllustrationWitness("w", "f", "motif", "desc", annotation_status="reviewed")
        with self.assertRaises(ValueError):
            Comparison("c", "a", "b", status="reviewed")

    def test_assessment_rejects_duplicate_evidence_across_sides(self):
        with self.assertRaises(ValueError):
            TransmissionAssessment(
                "a", "c", TransmissionHypothesis.UNRESOLVED, "rationale",
                supporting_evidence_ids=("cat",), counter_evidence_ids=("cat",),
            )

    def test_corpus_methods_reject_wrong_record_types(self):
        with self.assertRaises(TypeError):
            self.c.add_manuscript(object())
        with self.assertRaises(TypeError):
            self.c.add_evidence("not evidence")

    def test_assessment_rejects_unknown_counter_evidence(self):
        self.c.add_comparison(Comparison("c1", "hw", "ew"))
        with self.assertRaises(ValueError):
            self.c.add_assessment(TransmissionAssessment(
                "a1", "c1", TransmissionHypothesis.UNRESOLVED, "rationale",
                counter_evidence_ids=("missing",),
            ))


if __name__ == "__main__":
    unittest.main()
