# Grimoria self-recovery for IIIF retrieval

This experiment adds a bounded recovery layer around the existing IIIF
manifest downloader.

## Behavior

- Retries temporary DNS/network failures, timeouts, HTTP 408/425/429 and 5xx.
- Uses capped exponential backoff; attempt count and terminal error category
  are exposed to the caller.
- Fails fast for permanent HTTP responses (for example 403), invalid URLs,
  invalid JSON, invalid IIIF structure, and other validation errors.
- Does not disable TLS, bypass access controls, rewrite the institutional URL,
  switch to an unverified mirror, or claim success without a parsed manifest.

## API

`fetch_iiif_manifest_with_recovery(url, policy=RecoveryPolicy())` returns a
`RecoveryResult` containing the verified manifest, attempt count, and whether
a retry was needed. Exhaustion raises `ManifestRecoveryError` with
`category`, `attempts`, and the original cause.

The fetcher and sleeper are injectable for deterministic tests.

## Important limitation

Retries can recover from transient outages, but cannot repair a persistent
DNS outage, a server-side deletion, access denial, or an invalid source. Those
conditions require a separately authorized infrastructure/source correction.
This module does not run continuously in the background; it recovers within
the retrieval call only. It also does not download folio images.
