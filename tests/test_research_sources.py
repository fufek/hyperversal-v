import json

import pytest

from hv5.architecture.research_sources import (
    ResearchQuery, arxiv_url, crossref_url, openalex_url,
    parse_arxiv, parse_crossref, parse_openalex, search_source,
)


def test_query_urls_are_bounded_and_encoded():
    q = ResearchQuery("climate change", 7)
    assert "max_results=7" in arxiv_url(q)
    assert "rows=7" in crossref_url(q)
    assert "per-page=7" in openalex_url(q)
    with pytest.raises(ValueError):
        ResearchQuery("x", 101)


def test_parse_arxiv_atom():
    raw = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title> A paper </title><summary>Abstract text.</summary>
      <link rel="alternate" href="https://arxiv.org/abs/1234.5678"/>
    </entry></feed>"""
    records = parse_arxiv(raw)
    assert records[0]["title"] == "A paper"
    assert records[0]["claim"] == "Abstract text."


def test_parse_crossref_and_openalex():
    crossref = json.dumps({"message":{"items":[{"title":["Study"],"abstract":"<p>Text</p>","DOI":"10.1234/abc","URL":"https://doi.org/10.1234/abc"}]}}).encode()
    assert parse_crossref(crossref)[0]["sources"] == ["https://doi.org/10.1234/abc"]
    oa = json.dumps({"results":[{"title":"Study","doi":"https://doi.org/10.1234/abc","abstract_inverted_index":{"Evidence":[1],"New":[0]}}]}).encode()
    assert parse_openalex(oa)[0]["claim"] == "New Evidence"


def test_search_uses_injected_transport_once_and_enforces_cap():
    q = ResearchQuery("test", 1)
    calls = []
    def fetch(url, limit):
        calls.append((url, limit))
        return b'<feed xmlns="http://www.w3.org/2005/Atom"/>'
    assert search_source("arxiv", q, fetch) == []
    assert len(calls) == 1
    with pytest.raises(ValueError):
        search_source("unknown", q, fetch)
    with pytest.raises(ValueError):
        search_source("arxiv", q, lambda *_: b"x" * 100, max_bytes=10)
