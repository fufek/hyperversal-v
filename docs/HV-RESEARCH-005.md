# HV-RESEARCH-005 — Evidence-gated experiment/build loop

This stage adds a repeatable, auditable experiment cycle over research-derived
hypotheses. The host supplies two callbacks: an experiment runner and a builder.

## Cycle
1. Run a baseline/candidate comparison and return named numeric metrics.
2. Compare the candidate against the declared objective and minimum improvement.
3. Only a passing result invokes the builder.
4. Store the report and optional build artifact in SQLite.
5. Verify report and artifact SHA-256 digests before retrieval.

## Safety and scope
- Callbacks are host-provided; this module does not execute generated code.
- The host MUST run experiments in disposable sandboxes with CPU, memory,
  filesystem, process and wall-clock limits, no production secrets, and no
  production write access.
- A staged artifact is data, not an applied patch. No live checkout mutation,
  merge, deployment, network access, or autonomous replication occurs here.
- A passing metric means only that the declared experiment threshold passed;
  it is not proof of scientific truth or general correctness.
- The host must separately run tests, inspect diffs, and obtain human approval
  before integration or deployment.

## Evidence
Each run has a canonical JSON report, a report SHA-256, and (when built) an
artifact SHA-256. Run IDs are immutable and cannot be silently overwritten.
