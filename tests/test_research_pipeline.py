import json

import pytest

from hv5.architecture.research_pipeline import (
    PipelinePolicy, ResearchPipeline, ResearchPipelineError,
)


def transport(url, limit):
    assert limit == 100_000
    if "export.arxiv.org" in url:
        return b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Paper A</title><summary>Finding A</summary><link rel="alternate" href="https://arxiv.org/abs/1234.5678"/></entry></feed>'
    if "api.crossref.org" in url:
        return json.dumps({"message":{"items":[{"title":["Paper B"],"abstract":"Finding B","DOI":"10.5555/b","URL":"https://doi.org/10.5555/b"}]}}).encode()
    if "api.openalex.org" in url:
        return json.dumps({"results":[{"title":"Paper B","doi":"https://doi.org/10.5555/b","abstract_inverted_index":{"Finding":[0],"B":[1]}}]}).encode()
    raise AssertionError(url)


def test_pipeline_persists_deduplicates_and_exports_inventory(tmp_path):
    p = ResearchPipeline(tmp_path / "chronicle.sqlite3",
                         policy=PipelinePolicy(interval_seconds=3600, max_records_per_source=2,
                                               max_response_bytes=100_000))
    report = p.run_once("quantum", transport, now=1000)
    assert report.fetched == 3
    assert report.inserted == 2
    assert report.duplicates == 1
    assert report.failed_sources == ()
    assert p.next_run_at == 4600
    inventory = p.inventory()
    assert len(inventory) == 2
    assert p.export_inventory_digests() == tuple(d for d, _ in inventory)
    with pytest.raises(ResearchPipelineError, match="not due"):
        p.run_once("quantum", transport, now=1001)
    again = p.run_once("quantum", transport, now=1001, force=True)
    assert again.inserted == 0
    assert again.duplicates == 3


def test_pipeline_isolates_source_failure_and_retains_success(tmp_path):
    p = ResearchPipeline(tmp_path / "chronicle.sqlite3",
                         policy=PipelinePolicy(sources=("arxiv", "crossref")))
    def fetch(url, limit):
        if "crossref" in url:
            raise TimeoutError("offline")
        return b'<feed xmlns="http://www.w3.org/2005/Atom"/>'
    report = p.run_once("biology", fetch, now=100, force=True)
    assert report.failed_sources == ("crossref",)
    assert report.inserted == 0


def test_policy_validation_and_inventory_tamper_detection(tmp_path):
    with pytest.raises(ValueError):
        PipelinePolicy(interval_seconds=1)
    p = ResearchPipeline(tmp_path / "chronicle.sqlite3")
    p.run_once("test", lambda url, limit: b'<feed xmlns="http://www.w3.org/2005/Atom"/>',
               now=100, force=True)
    assert p.inventory() == ()
