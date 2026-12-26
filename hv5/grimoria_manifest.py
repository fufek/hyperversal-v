"""Bounded, provenance-aware retrieval of IIIF Presentation manifests.

The helper retrieves manifest JSON only. It does not fetch image bytes,
authenticate the manuscript, or infer canvas-to-folio correspondence.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from math import isfinite
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from hv5.grimoria_visual import IIIFCanvas, parse_iiif_manifest


@dataclass(frozen=True)
class FetchedIIIFManifest:
    requested_url: str
    final_url: str
    byte_count: int
    sha256: str
    payload: dict[str, Any]
    canvases: tuple[IIIFCanvas, ...]


def fetch_iiif_manifest(
    url: str,
    *,
    timeout: float = 20.0,
    max_bytes: int = 25_000_000,
) -> FetchedIIIFManifest:
    """Fetch and validate one HTTPS IIIF Presentation manifest.

    Redirect destinations must remain HTTPS. The response is size-bounded,
    decoded as UTF-8 JSON, and passed through the project's canvas parser.
    Network failures are allowed to propagate to the caller.
    """
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("manifest URL must be an absolute HTTPS URL without credentials")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive finite number")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")

    request = Request(
        url,
        headers={
            "Accept": "application/ld+json, application/json;q=0.9",
            "User-Agent": "HYPERVERSAL-V-Grimoria/0.1",
        },
    )
    with urlopen(request, timeout=float(timeout)) as response:
        final_url = response.geturl()
        final = urlparse(final_url)
        if final.scheme != "https" or not final.netloc:
            raise ValueError("manifest redirect destination must remain HTTPS")
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > max_bytes:
                    raise ValueError("manifest response exceeds max_bytes")
            except ValueError as exc:
                if str(exc) == "manifest response exceeds max_bytes":
                    raise
        raw = response.read(max_bytes + 1)

    if len(raw) > max_bytes:
        raise ValueError("manifest response exceeds max_bytes")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("manifest response must be UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("manifest JSON root must be an object")

    canvases = parse_iiif_manifest(payload)
    return FetchedIIIFManifest(
        requested_url=url,
        final_url=final_url,
        byte_count=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        payload=payload,
        canvases=canvases,
    )
