import json

import pytest

from hv5.research.research_loop import build_research_plan, write_research_plan


def _request():
    return {
        "topic": "Origins of cellular life",
        "domain": "biology",
        "knowledge_records": [{
            "record_id": "K-101", "title": "Synthetic source record",
            "claim": "A candidate mechanism was reported.",
            "domain": "biology", "epistemic_status": "published_result",
            "source": {"kind": "paper", "locator": "https://example.org/paper", "accessed_at": "2026-12-23"},
            "limitations": ["Small sample size.", "Mechanism not independently replicated."],
        }],
        "candidate_hypotheses": ["Mechanism A explains observation X.", "Mechanism B explains observation X."],
    }


def test_research_plan_generates_questions_queries_and_preserves_uncertainty():
    plan = build_research_plan(_request())
    assert plan["status"] == "planned_not_executed"
    assert len(plan["questions"]) >= 4
    assert len(plan["search_plan"]) == 3
    assert len(plan["candidate_hypotheses"]) == 2
    assert all(item["status"] == "unverified" for item in plan["candidate_hypotheses"])
    assert all(item["status"] == "proposed_not_executed" for item in plan["search_plan"])
    assert plan["knowledge_record_ids"] == ["K-101"]
    assert any("Small sample size" in item for item in plan["evidence_gaps"])
    assert "does not execute web searches" in plan["epistemic_boundary"]


def test_research_plan_without_evidence_explicitly_requests_sources():
    request = {"topic": "Dark matter", "domain": "physics"}
    plan = build_research_plan(request)
    assert any("primary sources and datasets" in q["text"] for q in plan["questions"])
    assert plan["evidence_gaps"]


def test_invalid_evidence_record_is_rejected():
    request = _request()
    request["knowledge_records"][0]["source"]["locator"] = ""
    with pytest.raises(ValueError, match="knowledge_records"):
        build_research_plan(request)


def test_archive_is_append_only(tmp_path):
    plan = build_research_plan(_request())
    path = tmp_path / "attempt.json"
    write_research_plan(plan, path)
    assert json.loads(path.read_text())["attempt_id"] == plan["attempt_id"]
    with pytest.raises(FileExistsError):
        write_research_plan(plan, path)


def test_research_request_domain_and_hypotheses_are_validated():
    with pytest.raises(ValueError, match="domain"):
        build_research_plan({"topic": "x", "domain": "fiction"})
    request = _request()
    request["candidate_hypotheses"] = ["same", "same"]
    with pytest.raises(ValueError, match="duplicates"):
        build_research_plan(request)
