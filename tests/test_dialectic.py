import pytest

from hv5.research.dialectic import analyze_case


def valid_case():
    return {
        "proposition": "Method X outperforms method Y on the stated benchmark.",
        "scope": "The fixed benchmark suite, version 1, with declared seeds.",
        "arguments": [
            {"argument_id": "T1", "side": "thesis", "claim": "X has lower median runtime.",
             "reasoning": "The measured median is lower under the declared protocol.", "evidence_ids": ["E1"]},
            {"argument_id": "A1", "side": "antithesis", "claim": "X is less reliable.",
             "reasoning": "A larger failure rate may outweigh runtime.", "evidence_ids": ["E2"]},
        ],
        "evidence": [
            {"evidence_id": "E1", "description": "Benchmark runtime table", "source": "results/runtime.csv",
             "method": "paired seeded benchmark", "limitations": "One hardware platform"},
            {"evidence_id": "E2", "description": "Failure log", "source": "results/failures.json",
             "method": "count failed runs", "limitations": "Small sample"},
        ],
        "contradictions_to_test": ["Runtime advantage versus reliability"],
        "falsification_plan": ["Repeat on a second platform", "Increase sample size"],
    }


def test_dialectical_analysis_preserves_both_sides_and_stays_neutral():
    result = analyze_case(valid_case())
    assert [item["side"] for item in result["thesis_antithesis"]] == ["thesis", "antithesis"]
    assert result["synthesis"]["status"] == "underdetermined"
    assert len(result["argument_evidence_map"]) == 2


def test_rejects_missing_antithesis():
    case = valid_case()
    case["arguments"] = case["arguments"][:1]
    with pytest.raises(ValueError, match="thesis and antithesis"):
        analyze_case(case)


def test_rejects_unknown_evidence_reference():
    case = valid_case()
    case["arguments"][0]["evidence_ids"] = ["MISSING"]
    with pytest.raises(ValueError, match="unknown evidence"):
        analyze_case(case)


def test_flags_unsupported_argument_without_inventing_support():
    case = valid_case()
    case["arguments"][1]["evidence_ids"] = []
    result = analyze_case(case)
    assert result["gaps"][0]["type"] == "unsupported_argument"
    assert result["synthesis"]["status"] == "underdetermined"


def test_rejects_duplicate_evidence_ids():
    case = valid_case()
    case["evidence"].append(dict(case["evidence"][0]))
    with pytest.raises(ValueError, match="unique"):
        analyze_case(case)


def test_rejects_missing_scope():
    case = valid_case()
    case["scope"] = ""
    with pytest.raises(ValueError, match="scope"):
        analyze_case(case)
