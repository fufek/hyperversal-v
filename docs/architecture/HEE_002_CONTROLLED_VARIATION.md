# HEE-002 — Controlled data-only variation

**Status:** Prototype implementation; draft PR. This stage creates structured proposals only.

## Contract

- A variation is a bounded set of JSON-data changes against a named, SHA-256-addressed baseline.
- Supported operations are `add`, `replace`, and `remove` on nested object paths (with `add` targeting a missing key).
- A proposal contains a rationale, expected effects, baseline version, baseline digest, schema version and deterministic proposal digest.
- Application is copy-on-write: the baseline is never mutated.
- Stale baselines, duplicate paths, unsafe path segments, unsupported JSON values, non-finite numbers, excessive nesting and more than 32 changes are rejected.
- Applying a proposal requires a non-empty host-supplied allowlist of mutable path roots. Each entry permits only that exact object path and descendants. There is no implicit default allowlist; missing or empty allowlists fail closed.
- Authority-bearing path segments are always forbidden at every depth: trust, policy, permissions, resource ceilings, owner, approval, authorization, capabilities, identity, governance, security and secrets.
- The resulting candidate is data, not executable code. This module has no imports, eval, subprocess, filesystem, network or plugin execution path.

## Deliberate boundaries

HEE-002 does not generate source code, execute candidates, score their scientific quality, decide constitutional acceptability, approve changes, alter node permissions, or merge/deploy anything. It provides a deterministic input format and structural comparison for a future independent evaluator.

The host allowlist must be constructed and retained by a trusted host component outside the proposal generator's control. Passing an allowlist from the generator would defeat this boundary. The reserved-path denylist is an additional conservative guard, not a substitute for host policy enforcement.

The path syntax is intentionally narrower than full RFC 6901 JSON Pointer: object keys only, no arrays, escaping or root replacement. This reduces ambiguity in the first prototype.

## Intended pipeline

Observation artifact → baseline configuration → variation proposal → deterministic candidate materialization → independent evaluation → adversarial verification → owner approval → separately controlled inheritance.

The evaluator must not trust the proposal's rationale or claimed expected effects as evidence. It must recompute candidate digests and assess measured outcomes independently.

## Tests

Unit tests cover copy-on-write behavior, deterministic digests, stale baseline rejection, add/replace/remove semantics, nested object paths, allowlist enforcement, protected authority paths, malformed paths, non-JSON values, duplicate paths and proposal-size limits.

No claim is made that the variation improves performance, safety, truthfulness or wellbeing. Those claims require separate preregistered experiments.
