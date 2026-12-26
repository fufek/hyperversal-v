import hashlib
import json

import pytest

from hv5.grimoria_knowledge import (
    Claim, Evidence, ExperimentResult, KnowledgeGraph, ResearchProposal,
    SourceRecord, run_discovery_cycle,
)


def source(source_id="src", content="paper says result"):
    return SourceRecord(source_id, "paper.txt", "text/plain",
                        hashlib.sha256(content.encode()).hexdigest(), content)


def test_ingestion_preserves_source_digest_without_asserting_claims(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("# Observation\nA measured value is 4.", encoding="utf-8")
    graph = KnowledgeGraph()
    item = graph.ingest_file(path, source_id="notes")
    assert item.digest_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert graph.claims == {}
    assert graph.observations["notes"][1].startswith("# Observation")


def test_graph_finds_unsupported_and_conflicting_claims():
    graph = KnowledgeGraph()
    graph.add_source(source())
    graph.add_claim(Claim("c1", "claim without evidence", ("src",)))
    graph.add_claim(Claim("c2", "contested claim", ("src",)))
    graph.add_evidence(Evidence("e1", "c2", "src", "supports", "measurement A"))
    graph.add_evidence(Evidence("e2", "c2", "src", "refutes", "measurement B"))
    gaps = graph.detect_gaps()
    assert [(item.claim_id, item.kind) for item in gaps] == [
        ("c1", "unsupported_claim"), ("c2", "conflicting_evidence")
    ]


def test_discovery_cycle_records_experiment_and_updates_evidence_graph():
    graph = KnowledgeGraph()
    graph.add_source(source())
    graph.add_claim(Claim("c1", "candidate claim", ("src",)))

    def researcher(question):
        return ResearchProposal("p1", question.question_id, "test the claim", "repeat measurement")

    def investigator(proposal):
        return ExperimentResult("supports", "three repeated runs agree", "small sample")

    report = run_discovery_cycle(graph, researcher, investigator)
    assert report.completed[0]["outcome"] == "supports"
    assert "evidence:p1" in graph.evidence
    assert report.remaining_gaps == ()


def test_inconclusive_results_are_preserved_but_not_counted_as_support():
    graph = KnowledgeGraph()
    graph.add_source(source())
    graph.add_claim(Claim("c1", "candidate claim", ("src",)))
    report = run_discovery_cycle(
        graph,
        lambda q: ResearchProposal("p1", q.question_id, "hypothesis", "method"),
        lambda p: ExperimentResult("inconclusive", "no clear signal", "underpowered"),
    )
    assert report.completed[0]["outcome"] == "inconclusive"
    assert graph.evidence == {}
    assert report.remaining_gaps == ("gap:c1",)


def test_ingestion_rejects_bad_json_and_unknown_sources(tmp_path):
    path = tmp_path / "bad.json"
    graph = KnowledgeGraph()
    with pytest.raises((ValueError, json.JSONDecodeError)):
        path.write_text("{bad", encoding="utf-8")
        graph.ingest_file(path, source_id="bad")
    with pytest.raises(ValueError, match="unknown source"):
        graph.add_claim(Claim("c", "claim", ("missing",)))


def test_cycle_is_bounded():
    graph = KnowledgeGraph()
    graph.add_source(source())
    for i in range(3):
        graph.add_claim(Claim(f"c{i}", f"claim {i}", ("src",)))
    report = run_discovery_cycle(
        graph,
        lambda q: ResearchProposal(f"p-{q.claim_id}", q.question_id, "h", "m"),
        lambda p: ExperimentResult("inconclusive", "uncertain", "limited"),
        max_questions=2,
    )
    assert len(report.questions) == 2
    assert len(report.completed) == 2
    assert len(report.remaining_gaps) == 3



def test_cli_builds_exportable_graph_from_sources_and_reviewed_claims(tmp_path):
    source_path = tmp_path / "paper.md"
    claims_path = tmp_path / "claims.json"
    output_path = tmp_path / "graph.json"
    source_path.write_text("A measured observation.", encoding="utf-8")
    claims_path.write_text(json.dumps([
        {"claim_id": "c1", "text": "A reviewed claim", "source_ids": ["source-1"]}
    ]), encoding="utf-8")
    from hv5.grimoria_knowledge import main
    assert main([str(source_path), "--claims", str(claims_path),
                 "--output", str(output_path)]) == 0
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["claims"][0]["claim_id"] == "c1"
    assert report["gaps"][0]["kind"] == "unsupported_claim"
