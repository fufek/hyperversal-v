# HV-COG-001 — Bounded Cognitive Orchestrator

Status: implementation slice / draft PR. This module is a deterministic orchestration layer, not a general autonomous mind.

## Purpose

Coordinate one review cycle over caller-supplied observations and hypotheses:

1. validate the observation and evidence-reference inventory;
2. structurally critique each hypothesis;
3. mark hypotheses eligible for human review or inconclusive;
4. rank eligible hypotheses using declared caller-supplied scores;
5. produce a reflection record with concrete next questions;
6. hash the cycle report for integrity and reproducibility.

## Input contract

JSON schema version 1.0 contains a unique `cycle_id`, an observation with an evidence inventory, and one or more hypotheses. Each hypothesis declares a question, claim, proposed test, falsification conditions, evidence references, limitations, and four scores in [0,1].

Evidence references must resolve to an item in the observation inventory. The inventory stores SHA-256 digests supplied by the caller; this module does not retrieve or independently validate the underlying source bytes.

## Ranking

The fixed transparent weights are knowledge value 35%, falsifiability 30%, feasibility 20%, and resource efficiency 15%. Scores are supplied by the caller. The orchestrator does not infer these values from natural-language content. Ties are resolved by hypothesis ID.

An item is `ELIGIBLE_FOR_REVIEW` only if its required structural checks pass. This is not a finding that its claim is true, its evidence is authentic, or its test is scientifically adequate. A human reviewer must inspect the underlying sources and design.

## Non-goals and safety boundaries

- No LLM invocation or semantic hypothesis generation.
- No experiment execution, external network access, source-code modification, process creation, or agent spawning.
- No permission changes, node activation, inheritance, merge, release, or deployment.
- No automatic memory import or modification of live project state.
- CLI output uses exclusive file creation and refuses to overwrite an existing report.
- No claim of consciousness, persistent background thought, or autonomous self-learning.

The cycle digest provides integrity for the emitted canonical report, not authorship, truth, or tamper resistance against an actor able to replace the entire file. Durable external anchoring and integration with the constitutional audit/evidence services are future work.

## Run

```bash
hv5-cognitive-cycle --input cycle-input.json --output cycle-report.json
```

This runs one bounded cycle on explicit input. Scheduling repeated cycles, generating hypotheses, retrieving new sources, and invoking experiments require separate reviewed components and authorization.
