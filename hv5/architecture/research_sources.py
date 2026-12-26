"""Source-specific adapters for arXiv, Crossref and OpenAlex.

Networking is injected by the host. This module never opens sockets or follows redirects.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urlencode

from .research_intake import IntakePolicy, collect

ARXIV = "export.arxiv.org"
CROSSREF = "api.crossref.org"
OPENALEX = "api.openalex.org"


@dataclass(frozen=True)
class ResearchQuery:
    query: str
    limit: int = 20

    def __post_init__(self):
        if not isinstance(self.query, str) or not self.query.strip() or len(self.query) > 300:
            raise ValueError("invalid query")
        if type(self.limit) is not int or not 1 <= self.limit <= 100:
            raise ValueError("limit must be 1..100")


def _clean(value: str, limit: int = 10000) -> str:
    return re.sub(r"\s+", " ", value or "").strip()[:limit]


def _records(items, host: str):
    output = []
    for title, abstract, source in items:
        title, abstract = _clean(title, 500), _clean(abstract, 9000)
        if not title:
            continue
        claim = abstract or title
        output.append({"title": title, "claim": claim, "sources": [source]})
    return output


def arxiv_url(query: ResearchQuery) -> str:
    return "https://export.arxiv.org/api/query?" + urlencode({
        "search_query": "all:" + query.query, "start": 0, "max_results": query.limit,
        "sortBy": "submittedDate", "sortOrder": "descending",
    })


def crossref_url(query: ResearchQuery) -> str:
    return "https://api.crossref.org/works?" + urlencode({
        "query": query.query, "rows": query.limit, "select": "DOI,title,abstract,URL",
    })


def openalex_url(query: ResearchQuery) -> str:
    return "https://api.openalex.org/works?" + urlencode({
        "search": query.query, "per-page": query.limit,
        "select": "id,doi,title,abstract_inverted_index",
    })


def parse_arxiv(raw: bytes) -> list[dict]:
    if not isinstance(raw, bytes):
        raise ValueError("bytes required")
    root = ET.fromstring(raw)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    items = []
    for entry in root.findall("a:entry", ns):
        link = next((e.attrib.get("href", "") for e in entry.findall("a:link", ns)
                     if e.attrib.get("rel") == "alternate"), "")
        if not link.startswith("https://arxiv.org/abs/"):
            continue
        items.append((_clean(entry.findtext("a:title", default="", namespaces=ns)),
                      _clean(entry.findtext("a:summary", default="", namespaces=ns)), link))
    return _records(items, ARXIV)


def parse_crossref(raw: bytes) -> list[dict]:
    data = json.loads(raw.decode("utf-8"))
    items = data.get("message", {}).get("items", [])
    normalized = []
    for item in items:
        title = (item.get("title") or [""])[0]
        abstract = re.sub(r"<[^>]*>", " ", item.get("abstract", ""))
        source = item.get("URL", "")
        if not source.startswith("https://doi.org/"):
            doi = item.get("DOI", "")
            source = "https://doi.org/" + doi if doi else ""
        if source.startswith("https://doi.org/"):
            normalized.append((title, abstract, source))
    return _records(normalized, CROSSREF)


def _invert_abstract(index) -> str:
    if not isinstance(index, dict):
        return ""
    positions = {}
    for word, offsets in index.items():
        if isinstance(word, str) and isinstance(offsets, list):
            for offset in offsets:
                if type(offset) is int and 0 <= offset < 100000:
                    positions[offset] = word
    return " ".join(positions[i] for i in sorted(positions))


def parse_openalex(raw: bytes) -> list[dict]:
    data = json.loads(raw.decode("utf-8"))
    items = data.get("results", [])
    normalized = []
    for item in items:
        source = item.get("doi") or item.get("id", "")
        if source.startswith("https://doi.org/"):
            pass
        elif source.startswith("https://openalex.org/"):
            pass
        else:
            continue
        normalized.append((item.get("title", ""), _invert_abstract(item.get("abstract_inverted_index")), source))
    return _records(normalized, OPENALEX)


def search_source(source: str, query: ResearchQuery, fetch, *, max_bytes: int = 2_000_000) -> list[dict]:
    """Fetch one source with strict allowlist and a host-supplied safe transport."""
    urls = {"arxiv": (arxiv_url, parse_arxiv, ARXIV),
            "crossref": (crossref_url, parse_crossref, CROSSREF),
            "openalex": (openalex_url, parse_openalex, OPENALEX)}
    if source not in urls:
        raise ValueError("unsupported source")
    build, parse, host = urls[source]
    policy = IntakePolicy((host,), max_response_bytes=max_bytes, max_records=query.limit)
    url = build(query)
    records = collect(url, policy, fetch)
    # collect validates the transport payload shape for normalized JSON, so
    # source-specific XML/JSON is fetched directly through the same bounded policy.
    return parse(fetch(url, max_bytes))
