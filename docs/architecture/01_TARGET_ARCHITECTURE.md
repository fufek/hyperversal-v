# HTA-1 Target Architecture

## Architectural planes

### Constitution plane
Owns versioned invariants, policy schemas, identity roots, trust anchors and compatibility rules. Specifications are shared and signed; enforcement is local and does not depend on a remote coordinator.

### Coordination plane
Schedules work, routes tasks, manages regional coordination and reconciles state. Coordinators are optional, replaceable and not privileged policy authorities.

### Intelligence plane
Contains reasoning agents, research workflows, planning, experiment execution and bounded evolution proposals. Agents are untrusted principals: every requested operation passes through policy enforcement.

### Infrastructure plane
Provides storage, messaging, compute isolation, resource accounting, observability and backup/restore.

## Component map

| Component | Responsibility | Boundary |
|---|---|---|
| HV-CORE | Shared types, protocol versions, compatibility | No privileged execution |
| HV-CONSTITUTION | Signed policy baseline and invariants | Owner-approved policy releases only |
| HV-IDENTITY | Node identities, keys, credentials | Private keys isolated from agents |
| HV-GOVERNANCE | Policy decisions, approvals, audit | Cannot approve for owner |
| HV-MIND | Reasoning and planning | Proposal-only by default |
| HV-RESEARCH | Bounded experiments and verification | Sandboxed execution |
| HV-MEMORY | Evidence and derived knowledge | Immutable evidence interface |
| HV-NETWORK | Message transport and queues | Authenticated, schema-validated envelopes |
| HV-COORDINATION | Task allocation and synchronization | Cannot override local policy |
| HV-RESOURCES | Quotas and admission control | Enforced outside agent process |
| HV-EVOLUTION | Change proposals and validation | Cannot self-merge, publish or deploy |
| HV-SIMULATION | Fault and scale simulation | Separate from production |

## Topology
Hybrid topology consists of a logical global standards/constitution layer, zero or more regional coordinators, autonomous nodes with local policy snapshots and durable queues, and optional direct node links. No component is a mandatory global runtime dependency.

## Flows
Research: proposal → policy check → resource admission → sandboxed execution → artifact creation → evidence verification → memory indexing.

Change: improvement proposal → isolated workspace → tests → independent validation → owner approval → reviewed PR → owner-controlled merge/release.

Message: construct and sign → enqueue → transport/store-and-forward → authenticate → validate → deduplicate → policy-check requested action → accept, reject or quarantine.

## Consistency classes
- Immutable artifacts: content-addressed; never overwritten.
- Derived indexes: rebuildable and eventually consistent.
- Task leases: bounded expiry; duplicate execution must be safe or deduplicated.
- Trust revocations and critical policy: explicit freshness/expiry rules; fail closed for privileged actions.
- Resource reservations: locally authoritative; remote requests are advisory until admitted locally.

## Deployment progression
Single process → isolated single node → local multi-process simulation → multi-machine test network → partition/delay simulation → limited real-world pilot after separate approval. Interplanetary and interstellar operation remain conceptual horizons.
