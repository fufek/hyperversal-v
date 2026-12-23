import pytest

from hv5.research.philosophical_critique import critique_case


def case():
    return {
        "proposition": "Algorithm A is better than algorithm B.",
        "scope": "A fixed set of 20 benchmark instances.",
        "arguments": [
            {"argument_id": "T", "side": "thesis", "claim": "A has lower mean error.",
             "reasoning": "The measured mean is lower.", "evidence_ids": ["E"]},
            {"argument_id": "A", "side": "antithesis", "claim": "The sample is biased.",
             "reasoning": "Only one dataset family was used.", "evidence_ids": ["E"]},
        ],
        "evidence": [{"evidence_id": "E", "description": "Benchmark results",
                      "source": "results.json", "method": "paired experiment",
                      "limitations": "One dataset family"}],
    }


def test_default_review_includes_freud_kant_nietzsche_and_other_lenses():
    report = critique_case(case())
    ids = {item["lens_id"] for item in report["critique_lenses"]}
    assert {"freudian", "kantian", "nietzschean", "socratic", "popperian", "humean"} <= ids
    assert report["overall_verdict"] == "undetermined_pending_evidence_and_human_review"


def test_freudian_lens_explicitly_forbids_diagnosis():
    report = critique_case(case(), selected_lenses=["freudian"])
    lens = report["critique_lenses"][0]
    assert "must never diagnose" in lens["caution"]


def test_lenses_generate_questions_not_findings():
    report = critique_case(case(), selected_lenses=["nietzschean"])
    lens = report["critique_lenses"][0]
    assert lens["assessment_status"] == "questions_only_requires_researcher_review"
    assert lens["questions"]
    assert report["interpretation_policy"]


def test_unknown_or_duplicate_lenses_are_rejected():
    with pytest.raises(ValueError, match="unknown critique lens"):
        critique_case(case(), selected_lenses=["oracle"])
    with pytest.raises(ValueError, match="unique"):
        critique_case(case(), selected_lenses=["kantian", "kantian"])
