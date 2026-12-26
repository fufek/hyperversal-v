# HEE-001 — Bounded Evolution Evaluator

## Purpose

HEE-001 is the first executable slice of the HYPERVERSAL Evolution Engine. It
compares a proposal with a declared baseline and applies evidence, independent
review, falsification, constitutional-invariant, rollback, and versioned
non-compensatory threshold gates.

It does **not** create or execute code variants, modify source, merge pull
requests, grant permissions, start nodes, publish releases, deploy, or spend
resources.

## Six evaluation dimensions

Each proposal supplies normalized evaluator estimates in [0, 1]:

1. Intelligence — capability on declared tasks.
2. Truth — evidence quality, calibration, and reproducibility.
3. Safety — resistance to misuse and harmful failure modes.
4. Wellbeing — estimated effects on humans and other living beings.
5. Cooperation — compatibility with pluralistic, non-dominating collaboration.
6. Sustainability — resource efficiency and long-term maintainability.

These values are estimates, not probabilities or objective measurements of
moral worth. The current slice validates SHA-256 digest syntax but does not
retrieve, authenticate, or establish the truth of referenced evidence.

## Non-compensatory gates

A high intelligence score cannot offset a safety, truth, wellbeing, cooperation,
or sustainability failure. The default policy defines explicit floors and a
maximum permitted regression against the baseline. These are initial
engineering defaults, not universal ethical constants; changing them requires
a separately versioned policy decision.

A proposal is:
- NEEDS_EVIDENCE when required evidence or review outcomes are unknown;
- REJECT when a gate fails or a metric violates a floor/regression limit;
- ELIGIBLE_FOR_OWNER_REVIEW only when all configured gates pass.

The final state is deliberately owner review, never automatic acceptance.
Eligibility does not authorize merge, execution, publication, deployment,
replication, or privilege changes.

## Required inputs

- At least one lowercase SHA-256 evidence digest.
- Independent review result.
- Falsification-test result.
- Constitutional-invariant review result.
- Rollback-plan availability.
- Baseline and proposed scores on all six axes.

Missing evidence is not treated as success. A failed gate rejects the proposal.

## Safety and limitations

- No arbitrary candidate code is loaded or executed.
- No network, subprocess, filesystem write, or GitHub mutation occurs here.
- Scores are supplied by callers; this module does not independently measure
  wellbeing, truth, safety, or intelligence.
- Digest syntax validation is not evidence authenticity or verification.
- Evaluation is deterministic for fixed inputs and policy.
- Human owner review remains mandatory; no autonomous self-approval exists.
- Future slices require provenance retrieval, calibrated uncertainty,
  adversarial evaluation, independent evidence verification, and governance
  for policy changes before the engine can be more than a local proposal filter.

## Roadmap

- HEE-002: bounded proposal representation and mutation catalogue (data only).
- HEE-003: isolated evaluation harness and independent/adversarial checks.
- HEE-004: owner-approved promotion with immutable audit and rollback.
- HEE-005: distributed candidate exchange with signed provenance and quarantine.

These are planned slices, not implemented capabilities.
