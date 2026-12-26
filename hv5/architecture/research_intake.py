"""Bounded research intake for the symbolic Akashic chronicle."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from urllib.parse import urlsplit
from typing import Callable, Mapping

from .akashic_chronicle import ResearchRecord, encode_record


@dataclass(frozen=True)
class IntakePolicy:
    allowed_hosts: tuple[str, ...]
    max_response_bytes: int = 1_000_000
    max_records: int = 100

    def __post_init__(self):
        if not self.allowed_hosts or any(not isinstance(h, str) or not h or h != h.lower() for h in self.allowed_hosts):
            raise ValueError("invalid allowlist")
        if type(self.max_response_bytes) is not int or type(self.max_records) is not int or min(self.max_response_bytes, self.max_records) < 1:
            raise ValueError("invalid limits")


def validate_url(url: str, policy: IntakePolicy) -> str:
    """Only explicit HTTPS hosts; transport must enforce redirects separately."""
    if not isinstance(url, str):
        raise ValueError("invalid URL")
    try:
        p = urlsplit(url)
        if p.scheme != "https" or p.hostname not in policy.allowed_hosts or p.username or p.password or p.port not in (None, 443) or p.fragment:
            raise ValueError("source not authorized")
    except ValueError as exc:
        raise ValueError("source not authorized") from exc
    return url


def ingest_json(url: str, raw: bytes, policy: IntakePolicy) -> tuple[tuple[str, bytes], ...]:
    """Accept normalized JSON metadata, not arbitrary publisher responses."""
    validate_url(url, policy)
    if not isinstance(raw, bytes) or len(raw) > policy.max_response_bytes:
        raise ValueError("response exceeds limit")
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("duplicate key")
            out[k] = v
        return out
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(data, list) or len(data) > policy.max_records:
        raise ValueError("invalid record batch")
    result = []
    for item in data:
        if not isinstance(item, dict) or set(item) != {"title", "claim", "sources"} or not isinstance(item["sources"], list):
            raise ValueError("invalid normalized record")
        for source in item["sources"]:
            validate_url(source, policy)
        record = ResearchRecord(title=item["title"], claim=item["claim"],
                                status="hypothesis", sources=tuple(item["sources"]),
                                evidence_digests=())
        result.append(encode_record(record))
    return tuple(sorted(set(result)))


def stage(existing: Mapping[str, bytes], records: tuple[tuple[str, bytes], ...]) -> dict[str, bytes]:
    """Return a new inventory; no live archive writes or truth promotion."""
    result = dict(existing)
    for digest, payload in result.items():
        if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("corrupt existing inventory")
    for digest, payload in records:
        if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("corrupt record")
        if digest in result and result[digest] != payload:
            raise ValueError("digest collision")
        result[digest] = payload
    return result


def collect(url: str, policy: IntakePolicy, fetch: Callable[[str, int], bytes]) -> tuple[tuple[str, bytes], ...]:
    """Host-provided transport; no implicit network or credentials.

    Host must enforce redirect policy, DNS/IP restrictions, timeout and byte cap
    during streaming, not after buffering.
    """
    validate_url(url, policy)
    return ingest_json(url, fetch(url, policy.max_response_bytes), policy)
