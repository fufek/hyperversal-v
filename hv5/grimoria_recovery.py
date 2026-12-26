"""Bounded recovery orchestration for transient IIIF manifest retrieval failures.

This layer retries transient transport/server failures with capped exponential
backoff. It never rewrites URLs, bypasses TLS, changes source identity, or
pretends that an unavailable manifest was retrieved.
"""
from __future__ import annotations

from dataclasses import dataclass
from time import sleep
from typing import Callable
from urllib.error import HTTPError, URLError

from hv5.grimoria_manifest import FetchedIIIFManifest, fetch_iiif_manifest


@dataclass(frozen=True)
class RecoveryPolicy:
    max_attempts: int = 4
    initial_delay: float = 1.0
    maximum_delay: float = 8.0

    def __post_init__(self) -> None:
        if isinstance(self.max_attempts, bool) or not isinstance(self.max_attempts, int) or self.max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        if self.initial_delay < 0 or self.maximum_delay < 0:
            raise ValueError("retry delays must be non-negative")
        if self.initial_delay > self.maximum_delay:
            raise ValueError("initial_delay cannot exceed maximum_delay")


@dataclass(frozen=True)
class RecoveryResult:
    manifest: FetchedIIIFManifest
    attempts: int
    recovered_after_retry: bool


class ManifestRecoveryError(RuntimeError):
    """Terminal retrieval failure with machine-readable diagnostic context."""

    def __init__(self, category: str, attempts: int, cause: Exception):
        self.category = category
        self.attempts = attempts
        self.cause = cause
        super().__init__(
            f"IIIF manifest retrieval failed after {attempts} attempt(s): "
            f"{category}: {cause}"
        )


def _category(error: Exception) -> str:
    if isinstance(error, HTTPError):
        if error.code == 429:
            return "rate_limited"
        if error.code in (408, 425):
            return "http_temporary"
        if 500 <= error.code <= 599:
            return "server_error"
        return "http_permanent"
    if isinstance(error, URLError):
        reason = error.reason
        if isinstance(reason, TimeoutError):
            return "timeout"
        # URLError may wrap DNS, connection-refused, or temporary network errors.
        return "network_or_dns"
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, ConnectionError):
        return "connection"
    return "validation_or_unexpected"


def _retryable(error: Exception) -> bool:
    category = _category(error)
    return category in {
        "rate_limited", "http_temporary", "server_error",
        "timeout", "network_or_dns", "connection",
    }


def fetch_iiif_manifest_with_recovery(
    url: str,
    *,
    policy: RecoveryPolicy = RecoveryPolicy(),
    fetcher: Callable[..., FetchedIIIFManifest] = fetch_iiif_manifest,
    sleeper: Callable[[float], None] = sleep,
    timeout: float = 20.0,
    max_bytes: int = 25_000_000,
) -> RecoveryResult:
    """Fetch with bounded retry; validation and permanent HTTP errors fail fast.

    Delay grows exponentially and is capped. Sleeper and fetcher are injectable
    so retry behavior can be tested without real network access.
    """
    for attempt in range(1, policy.max_attempts + 1):
        try:
            manifest = fetcher(url, timeout=timeout, max_bytes=max_bytes)
            return RecoveryResult(
                manifest=manifest,
                attempts=attempt,
                recovered_after_retry=attempt > 1,
            )
        except Exception as error:
            category = _category(error)
            if not _retryable(error) or attempt >= policy.max_attempts:
                raise ManifestRecoveryError(category, attempt, error) from error
            delay = min(
                policy.initial_delay * (2 ** (attempt - 1)),
                policy.maximum_delay,
            )
            if delay:
                sleeper(delay)

    raise AssertionError("unreachable")
