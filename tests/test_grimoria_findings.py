import pytest

from hv5.grimoria_findings import ResearchFinding, ResearchSource, finding_to_json


def sample_finding(**overrides):
    values = dict(
        finding_id="F1", claim="A documented claim", finding_type="literature_claim",
        status="extracted", source_ids=("S1",), method="textual_review",
        scope_key="folio:16v", assertion_key="copying", polarity="positive",
    )
    values.update(overrides)
    return ResearchFinding(**values)


def test_finding_requires_provenance():
    with pytest.raises(ValueError, match="at least one source"):
        sample_finding(source_ids=()).validate()


def test_assertion_key_requires_explicit_polarity():
    with pytest.raises(ValueError, match="explicit polarity"):
        sample_finding(polarity="unknown").validate()


def test_finding_json_is_stable_and_keeps_limitations():
    finding = sample_finding(limitations=("Direction is not established.",))
    first = finding_to_json(finding)
    assert first == finding_to_json(finding)
    assert "Direction is not established." in first


def test_source_keeps_external_discovery_separate_from_verification():
    source = ResearchSource(
        source_id="S-NEW", title="New article", source_type="article",
        locator="https://example.org/article", channel="external_discovery",
        status="discovered", discovered_at="2026-12-26T00:00:00Z",
    )
    source.validate()
    assert source.status == "discovered"


def test_invalid_sha256_is_rejected():
    source = ResearchSource(
        source_id="S", title="T", source_type="article", locator="https://example.org",
        channel="external_discovery", status="discovered", discovered_at="now",
        content_sha256="not-a-hash",
    )
    with pytest.raises(ValueError, match="SHA-256"):
        source.validate()
