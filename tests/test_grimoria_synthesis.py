import json
import pytest
from hv5.grimoria_synthesis import CrossDomainSynthesis, ResearchArtifact

def artifact(identifier,domain,label,description,source):
    return ResearchArtifact(identifier,"harley-2407","2v",domain,"catalog_note",label,description,source,"https://example.org/catalog","catalog_report")

def test_cross_domain_candidate_is_retrieval_only():
    g=CrossDomainSynthesis()
    g.add_artifact(artifact("text","text","Mercury","poem about Mercury","bl"))
    g.add_artifact(artifact("alchemy","alchemy","Mercury","alchemical Mercury notes","bl"))
    items=g.generate_candidates()
    assert len(items)==1 and items[0].status=="requires_human_review"
    assert "not semantic equivalence" in " ".join(g.export()["limitations"])

def test_same_domain_pairs_are_excluded():
    g=CrossDomainSynthesis()
    g.add_artifact(artifact("a","text","Mercury","planet poem","s1"))
    g.add_artifact(artifact("b","text","Mercury","planet notes","s2"))
    assert g.generate_candidates()==()

def test_candidates_are_deterministic_bounded_and_thresholded():
    g=CrossDomainSynthesis()
    g.add_artifact(artifact("a","text","Mercury planet","planetary poem","s1"))
    g.add_artifact(artifact("b","astrology","Mercury planet","planetary table","s2"))
    g.add_artifact(artifact("c","botany","Mercury herb","herbal correspondence","s3"))
    assert g.generate_candidates(max_candidates=1,minimum_overlap=.1)==g.generate_candidates(max_candidates=1,minimum_overlap=.1)
    assert len(g.generate_candidates(max_candidates=1,minimum_overlap=.1))==1
    assert g.generate_candidates(minimum_overlap=1.0)==()

def test_assessment_is_source_bound_and_append_only():
    g=CrossDomainSynthesis()
    g.add_artifact(artifact("a","text","Mercury","poem Mercury","s1"))
    g.add_artifact(artifact("b","alchemy","Mercury","Mercury recipe","s2"))
    c=g.generate_candidates()[0]
    r=g.assess_candidate(c,decision="unresolved",rationale="Context insufficient.",reviewer="human",supporting_source_ids=("s1","s2"))
    assert r.decision=="unresolved"
    with pytest.raises(ValueError):
        g.assess_candidate(c,decision="supports",rationale="Again",reviewer="human",supporting_source_ids=("s1",))

def test_invalid_domains_and_sources_rejected():
    with pytest.raises(ValueError):
        artifact("x","magic","x","y","s")
    g=CrossDomainSynthesis()
    g.add_artifact(artifact("a","text","Mercury","poem Mercury","s1"))
    g.add_artifact(artifact("b","alchemy","Mercury","Mercury recipe","s2"))
    with pytest.raises(ValueError):
        g.assess_candidate(g.generate_candidates()[0],decision="supports",rationale="x",reviewer="r",supporting_source_ids=("unknown",))

def test_export_json_preserves_evidence_status():
    g=CrossDomainSynthesis(); g.add_artifact(artifact("a","text","Mercury","poem Mercury","s1"))
    data=json.loads(g.to_json())
    assert data["schema"]=="grimoria.cross-domain-synthesis.v1"
    assert data["artifacts"][0]["evidence_status"]=="catalog_report"
