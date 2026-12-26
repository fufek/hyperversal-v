from urllib.error import HTTPError, URLError
from io import BytesIO

import pytest

from hv5.grimoria_recovery import (
    ManifestRecoveryError,
    RecoveryPolicy,
    fetch_iiif_manifest_with_recovery,
)


def test_recovers_after_transient_dns_or_network_error():
    calls = []
    delays = []
    good = object()

    def fetcher(url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            raise URLError("temporary name resolution failure")
        return good

    result = fetch_iiif_manifest_with_recovery(
        "https://example.org/manifest",
        fetcher=fetcher,
        sleeper=delays.append,
        policy=RecoveryPolicy(max_attempts=3, initial_delay=0.5, maximum_delay=2),
    )
    assert result.manifest is good
    assert result.attempts == 2
    assert result.recovered_after_retry is True
    assert delays == [0.5]


def test_uses_capped_exponential_backoff_then_reports_exhaustion():
    delays = []

    def fetcher(url, **kwargs):
        raise TimeoutError("timed out")

    with pytest.raises(ManifestRecoveryError) as caught:
        fetch_iiif_manifest_with_recovery(
            "https://example.org/manifest",
            fetcher=fetcher,
            sleeper=delays.append,
            policy=RecoveryPolicy(max_attempts=4, initial_delay=1, maximum_delay=2),
        )
    assert caught.value.category == "timeout"
    assert caught.value.attempts == 4
    assert delays == [1, 2, 2]


def test_retries_server_errors_but_fails_fast_on_permanent_http_errors():
    delays = []

    def unavailable(url, **kwargs):
        raise HTTPError(url, 503, "unavailable", {}, BytesIO())

    with pytest.raises(ManifestRecoveryError) as transient:
        fetch_iiif_manifest_with_recovery(
            "https://example.org/manifest", fetcher=unavailable,
            sleeper=delays.append, policy=RecoveryPolicy(max_attempts=2),
        )
    assert transient.value.category == "server_error"
    assert transient.value.attempts == 2

    def forbidden(url, **kwargs):
        raise HTTPError(url, 403, "forbidden", {}, BytesIO())

    with pytest.raises(ManifestRecoveryError) as permanent:
        fetch_iiif_manifest_with_recovery(
            "https://example.org/manifest", fetcher=forbidden,
            sleeper=delays.append, policy=RecoveryPolicy(max_attempts=5),
        )
    assert permanent.value.category == "http_permanent"
    assert permanent.value.attempts == 1


def test_validation_error_is_not_retried():
    delays = []

    def invalid(url, **kwargs):
        raise ValueError("invalid manifest")

    with pytest.raises(ManifestRecoveryError) as caught:
        fetch_iiif_manifest_with_recovery(
            "https://example.org/manifest", fetcher=invalid,
            sleeper=delays.append,
        )
    assert caught.value.category == "validation_or_unexpected"
    assert caught.value.attempts == 1
    assert delays == []


@pytest.mark.parametrize("kwargs", [
    {"max_attempts": 0},
    {"max_attempts": True},
    {"initial_delay": -1},
    {"initial_delay": 3, "maximum_delay": 2},
])
def test_rejects_invalid_recovery_policy(kwargs):
    with pytest.raises(ValueError):
        RecoveryPolicy(**kwargs)
