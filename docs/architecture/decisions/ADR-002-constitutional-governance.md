# ADR-002: Constitutional Governance

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision owner:** Repository owner

## Context
Autonomous research and evolution require limits that remain effective when agents are mistaken, compromised or disconnected.

## Decision
Use versioned constitutional invariants enforced outside agent processes. Human approval is required for critical changes and external effects. New replicas start STOPPED/QUARANTINED. No self-escalation, self-approval, self-merge, self-publish or self-deploy.

## Consequences
Benefits: safety constraints do not depend on agent cooperation; privileged actions are auditable; bounded offline policies are possible.

Costs: approval workflows add latency; policy rollout and offline revocation require careful design; constitutional changes need compatibility plans.

## Alternatives rejected
Agent-enforced rules alone provide insufficient separation of duties. Always-online central authorization is unsuitable for long partitions. Unrestricted local autonomy is incompatible with bounded accountability.
