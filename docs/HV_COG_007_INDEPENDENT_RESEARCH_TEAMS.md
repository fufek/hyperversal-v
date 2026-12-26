# HV-COG-007 — Independent research team coordination

Status: draft implementation slice, stacked on HV-COG-006.

## Purpose

Compare independently prepared research assessments while preserving dissent and evidence provenance. The module distinguishes outcome agreement from independent replication.

## Input contract

Each assessment includes:
- unique team identifier;
- host-reviewed independence domain;
- claim identifier and outcome (supports, contradicts, inconclusive);
- evidence references with digest, source identifier, and lineage identifier.

A host-owned evidence verifier must accept each assessment. Rejected records and verifier failures do not contribute to the comparison.

## Comparison rules

- Group assessments by claim identifier.
- Report all distinct outcomes.
- If outcomes differ, report DIVERGENT. Never use majority vote or recency to select a winner.
- If domains share evidence lineage, report CORRELATED_EVIDENCE even if their outcomes agree.
- Require at least two distinct domains without shared lineage before reporting convergence.
- Distinguish convergence on support, contradiction, and inconclusive results.
- Preserve team identifiers, evidence hashes, and lineage-overlap details.

## Governance

The module compares supplied assessments only. It does not launch teams, send messages, execute research, change program plans, write memory, allocate resources, or authorize action. All execution remains separately subject to owner approval.

## Limitations

Independence domains are declarations that require host-side review; they are not cryptographic proof of organizational independence. Lineage identifiers depend on a trusted provenance process. The host verifier must be unavailable for replacement by agents. Agreement does not establish truth. This module does not provide network transport or distributed memory synchronization.
