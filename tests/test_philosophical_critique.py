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


def test_autonomous_framework_self_test_passes_all_contract_checks():
    from hv5.research.philosophical_critique import run_framework_self_test

    report = run_framework_self_test()
    assert report["test_kind"] == "philosophical_framework_contract_self_test"
    assert report["status"] == "passed"
    assert report["passed_checks"] == report["total_checks"] == 8
    assert all(check["passed"] for check in report["checks"])
    assert "does not test whether" in report["limitations"][0]


def test_self_test_cli_is_machine_readable_and_exit_zero(capsys):
    from hv5.research.philosophical_critique import main

    assert main(["--self-test"]) == 0
    import json
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "passed"
    assert report["total_checks"] == 8
