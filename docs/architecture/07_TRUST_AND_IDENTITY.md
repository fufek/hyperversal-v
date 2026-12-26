# HTA-1 Trust and Identity

## Identity
Each node has a stable logical node ID and one or more cryptographic key identities. Keys are generated and stored outside agent-controlled processes. Rotation preserves an auditable link between old and new keys; revocation records are distributed and cached under explicit freshness rules.

A node ID is not a trust level. Possession of a valid key proves control of that key, not benign behavior or truthfulness.

## Trust states
- QUARANTINED: default for new, restored or suspicious nodes; no production task authority.
- VERIFIED: identity and software/manifest checks passed; no broad execution privilege implied.
- TRUSTED_LIMITED: approved narrow capabilities and budgets.
- TRUSTED: broader explicitly granted scope, still constrained by policy.
- REVOKED: trust withdrawn; privileged actions denied.

Trust and operational state are separate.

## Authorization
Authorization binds principal/node identity, action, resource and scope, policy version, resource budget, expiry/validity conditions and approval record when required. Use least privilege and short-lived scoped credentials. Agents do not see long-lived signing keys or repository secrets.

## Revocation and partitions
Revocation is signed and versioned. Nodes track last-known policy and revocation state. If freshness cannot be established, privileged operations fail closed; low-risk local computation may continue under a bounded offline policy. Define maximum offline authorization windows per capability.

## Supply chain
Record source revision, build provenance, dependency inventory, artifact digest and signature for releases. Attestation is an additional signal, not a substitute for policy or review.

## Bootstrap
Operator provisions identity → node starts STOPPED/QUARANTINED → build and manifest verified → conformance suite runs in isolation → owner-approved trust grant defines exact capabilities and quotas → local policy admits activation.
