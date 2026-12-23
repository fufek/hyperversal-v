# HYPERVERSAL Workstream Contract

This contract applies to every independently developed research workstream.

## Required workstream record

Each workstream maintains a `research/README.md` containing:

1. **Scope:** questions included and explicitly excluded.
2. **Owner and maintainers:** accountable repository roles; do not imply that virtual roles are human staff.
3. **Entry points:** package, CLI, workflow, and documentation paths.
4. **Dependencies:** shared module IDs and other workstreams, with reasons.
5. **Inputs:** data sources, licenses, versions, retrieval timestamps, and validation.
6. **Experiments:** methods, assumptions, bounds, seeds, and resource limits.
7. **Acceptance criteria:** automated tests and independent checks.
8. **Evidence:** report locations, evidence level, replication status, and limitations.
9. **Operations:** how to run, inspect, stop, and resume work safely.
10. **Roadmap:** planned, experimental, verified, blocked, and retired capabilities.

## Required run record

Use the versioned `UnitReport` envelope and schema. Every run must identify its source commit, module version, configuration, inputs, start/end timestamps, outputs, checks, limitations, next step, and evidence level.

A failed, blocked, inconclusive, or negative result is a valid outcome. Never replace a failure with a success-shaped placeholder.

## Dependency rules

- Depend on stable contracts, not another workstream's private files.
- Declare dependencies by stable module ID and compatible contract version.
- Avoid circular dependencies.
- Shared services must not import domain-specific assumptions.
- Cross-disciplinary work belongs in an explicit integration workstream.

## Quality gates

Before proposing integration:
- tests pass for the changed scope;
- new dependencies are justified and pinned appropriately;
- data provenance and licensing are documented;
- reproducibility information is present;
- claims match the evidence level;
- security and resource limits are reviewed;
- generated artifacts do not contain secrets or private data.

## Pull request expectations

A workstream PR explains the question, change, evidence, tests, limitations, risk, and rollback path. A green CI check is necessary but does not by itself establish scientific validity. The repository owner decides whether to merge or publish.

## Prohibited shortcuts

- no silent cross-branch coupling;
- no self-approval or automatic merge to `main`;
- no claims of independent replication from repeated runs of the same code and seed;
- no claim that a hash proves truth;
- no execution of generated code outside an approved sandbox;
- no bypass of STOP, permissions, or owner review.
