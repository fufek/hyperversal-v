import hashlib
import json
from io import BytesIO
from unittest.mock import patch

import pytest

from hv5.grimoria_manifest import fetch_iiif_manifest


MANIFEST = {
    "@context": "http://iiif.io/api/presentation/3/context.json",
    "type": "Manifest",
    "items": [{
        "id": "https://example.org/canvas/1",
        "type": "Canvas",
        "label": {"en": ["Folio 2 verso"]},
        "width": 1200,
        "height": 1800,
        "items": [{
            "type": "AnnotationPage",
            "items": [{
                "type": "Annotation",
                "motivation": "painting",
                "body": {
                    "id": "https://example.org/image/full",
                    "type": "Image",
                    "service": [{"id": "https://example.org/iiif/image", "type": "ImageService3"}],
                },
            }],
        }],
    }],
}
RAW = json.dumps(MANIFEST).encode("utf-8")


class FakeResponse(BytesIO):
    def __init__(self, body, final_url="https://example.org/manifest.json", headers=None):
        super().__init__(body)
        self._final_url = final_url
        self.headers = headers or {}

    def geturl(self):
        return self._final_url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def test_fetches_manifest_and_records_hash_size_and_canvas_metadata():
    response = FakeResponse(RAW, headers={"Content-Length": str(len(RAW))})
    with patch("hv5.grimoria_manifest.urlopen", return_value=response) as mocked:
        result = fetch_iiif_manifest("https://example.org/manifest.json")

    assert result.requested_url == "https://example.org/manifest.json"
    assert result.final_url == "https://example.org/manifest.json"
    assert result.byte_count == len(RAW)
    assert result.sha256 == hashlib.sha256(RAW).hexdigest()
    assert result.canvases[0].label == "Folio 2 verso"
    assert result.canvases[0].width == 1200
    mocked.assert_called_once()


@pytest.mark.parametrize("url", [
    "http://example.org/manifest.json",
    "file:///tmp/manifest.json",
    "https://user:pass@example.org/manifest.json",
    "/relative/manifest.json",
])
def test_rejects_non_https_or_credentialed_urls(url):
    with pytest.raises(ValueError, match="HTTPS"):
        fetch_iiif_manifest(url)


def test_rejects_redirect_to_non_https():
    response = FakeResponse(RAW, final_url="http://example.org/manifest.json")
    with patch("hv5.grimoria_manifest.urlopen", return_value=response):
        with pytest.raises(ValueError, match="redirect destination"):
            fetch_iiif_manifest("https://example.org/manifest.json")


def test_rejects_oversized_content_length_before_reading():
    response = FakeResponse(RAW, headers={"Content-Length": "999999"})
    with patch("hv5.grimoria_manifest.urlopen", return_value=response):
        with pytest.raises(ValueError, match="max_bytes"):
            fetch_iiif_manifest("https://example.org/manifest.json", max_bytes=100)


def test_rejects_oversized_stream_without_content_length():
    response = FakeResponse(RAW)
    with patch("hv5.grimoria_manifest.urlopen", return_value=response):
        with pytest.raises(ValueError, match="max_bytes"):
            fetch_iiif_manifest("https://example.org/manifest.json", max_bytes=100)


def test_rejects_non_json_and_json_without_valid_canvas():
    for body in (b"not json", b'{"items": []}'):
        response = FakeResponse(body)
        with patch("hv5.grimoria_manifest.urlopen", return_value=response):
            with pytest.raises(ValueError):
                fetch_iiif_manifest("https://example.org/manifest.json")


@pytest.mark.parametrize("kwargs", [
    {"timeout": 0},
    {"timeout": float("inf")},
    {"max_bytes": 0},
    {"max_bytes": True},
])
def test_rejects_invalid_limits(kwargs):
    with pytest.raises(ValueError):
        fetch_iiif_manifest("https://example.org/manifest.json", **kwargs)
