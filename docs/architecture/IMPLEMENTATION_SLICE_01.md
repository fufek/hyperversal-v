# HTA-1 Implementation Slice 01

**Status:** Initial executable contracts and local policy prototype.

## Implemented in this slice
- Typed Python contracts for resource budgets, node manifests, operation requests, approval records, policy decisions and research artifacts.
- New node bootstrap validation enforces STOPPED and QUARANTINED.
- Resource budget validation rejects negative values, booleans and zero values for required execution dimensions.
- Deterministic SHA-256 digest and canonical metadata for research artifact bytes.
- Local constitutional policy evaluator with deny-by-default grants, trust-state checks, policy-version matching, expiry, resource ceilings and privileged-action approval checks.
- Approval verification is injected as a callback; absent verifier means privileged operations are denied.

## Deliberate limitations
- No cryptographic key generation, signature implementation or certificate validation.
- No persistent audit log or immutable on-disk evidence store yet.
- No process/container sandbox or OS-enforced resource limits.
- Policy grants are in-memory configuration and are not yet loaded from signed policy bundles.
- This is not a security certification. The approval verifier must be a trusted host-side component; an agent must not be able to supply or replace it.
- The prototype does not activate nodes, send network messages, merge code or deploy.

## Next slice
Add versioned JSON schemas and conformance fixtures; implement a host-owned append-only audit interface; then build an immutable local evidence store with safe path handling and retrieval verification.
