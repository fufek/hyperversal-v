# ADR-001: Hybrid Topology

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision owner:** Repository owner

## Context
A purely centralized architecture creates a global availability and latency dependency. A fully unstructured peer-to-peer architecture complicates policy consistency, identity, interoperability and governance.

## Decision
Adopt a hybrid topology: shared global standards and signed policy releases; autonomous local nodes; optional regional coordinators; and policy-controlled direct node links.

## Consequences
Benefits: local operation during partitions; common protocols and evidence formats; replaceable coordinators; scale-out without a mandatory global runtime.

Costs: reconciliation and version compatibility are more complex; policy freshness must be explicit; local enforcement requires independent testing.

## Constraints
Coordinators cannot grant trust, alter policy or override node-local admission. No global consensus is required for routine local research. Security-sensitive state uses conservative conflict resolution.
