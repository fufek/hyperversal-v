# HYPERVERSAL Modular Platform Architecture

**One platform. Independent research workstreams. Shared contracts. Owner-governed integration.**

## 1. Purpose

HYPERVERSAL is a modular research platform, not one monolithic application and not a collection of unrelated repositories. Domain workstreams should be able to evolve independently while sharing a common execution, evidence, and governance foundation.

The platform provides common infrastructure. Research workstreams provide domain-specific questions, methods, data adapters, experiments, and interpretation.

This document describes the intended architecture. It does not claim that every component or workstream is already implemented.

## 2. Logical architecture

```text
                         HYPERVERSAL
                              |
                    MAIN — Research Hub
               overview · review · owner control
                              |
                 Integration and API contracts
                              |
        +---------------------+---------------------+
        |          |          |         |           |
      Physics   Biology   Mathematics  Data      Algorithms
        |          |          |         |           |
        +----------+----------+---------+-----------+
                              |
                   Cross-disciplinary experiments
                              |
             Shared research and evidence services
                              |
     contracts · registry · scheduler · archive · verifier
           provenance · audit · STOP/control plane
```

The Research Hub is the control and visibility surface. It should show each workstream's declared status, latest reviewed activity, checks, and links to evidence. It must not imply that a branch is healthy merely because it exists.

## 3. Architectural layers

### A. Hub and governance

Responsibilities:
- show the state of workstreams and their pull requests;
- provide links to source, documentation, tests, and experiment reports;
- expose owner-approved actions and a clear STOP state;
- preserve human review for integration and publication.

The first Research Hub index is navigation documentation. A live dashboard and operational controls are future implementation work, not current capabilities.

### B. Shared platform kernel

Responsibilities:
- versioned module and report contracts;
- module registry and dependency validation;
- bounded scheduling and resource budgets;
- common configuration and deterministic seed handling;
- append-only experiment archive;
- integrity and supported semantic verification;
- audit events and owner-controlled execution policy.

The kernel should remain domain-neutral. Domain-specific scientific assumptions belong in workstreams, not in the shared scheduler or archive.

### C. Domain workstreams

Initial workstreams:
- Physics
- Biology
- Mathematics
- Data and provenance
- Algorithms
- Cross-disciplinary experiments
- Visualization and reporting

A workstream owns its hypotheses, domain models, datasets/adapters, experiments, tests, and interpretation. It declares dependencies on shared services and other workstreams explicitly. A workstream must not silently import private implementation details from another workstream.

### D. Evidence and knowledge services

Every research run should preserve, where applicable:
- research question and falsifiable claim;
- hypothesis and competing explanations;
- method, assumptions, and limitations;
- source commit and module version;
- input identifiers, source URLs, licenses, and retrieval time;
- configuration, seed, environment, and resource limits;
- raw outputs, derived outputs, checks, and failure details;
- evidence level and independent replication status.

A hash supports integrity checking; it does not establish truth. A finite experiment supports only the stated instances and conditions. A generated hypothesis is not a discovery.

## 4. Module boundary and contract

Each independently managed unit must declare:
- stable unit ID and semantic version;
- responsibility and supported operations;
- input and output schemas;
- dependency IDs and compatible versions;
- resource and safety limits;
- tests and acceptance criteria;
- evidence level and known limitations.

The existing `ModuleSpec`, `ModuleRegistry`, and `UnitReport` in `hv5/core/modules.py` are the starting point. Extend these contracts deliberately rather than creating competing registries.

The versioned JSON Schema in `schemas/hyperversal-unit-report-v1.schema.json` documents the report envelope. Runtime validation remains authoritative until schema-based validation is wired into the implementation and covered by tests.

## 5. Data and control flow

1. A workstream proposes a bounded task using a registered module.
2. The control plane checks owner policy, STOP state, permissions, and resource budget.
3. The scheduler invokes only trusted, registered application code.
4. The module emits a versioned report and preserves raw outputs.
5. The archive stores the report and its provenance without overwriting prior runs.
6. Integrity and supported semantic checks run independently of the module's own claims.
7. The Hub displays the outcome and evidence links.
8. Integration or publication requires explicit owner review.

No generated source code should be executed merely because a module produced it. Any future code-generation path requires isolation, resource limits, security review, tests, and explicit approval.

## 6. Branch and repository strategy

- `main`: stable public-facing entry point, governance, and reviewed platform releases.
- `integration/consolidated`: integration staging area for coordinated implementation.
- `research/*`: independently developed domain workstreams.
- `architecture/*`, `feature/*`, `visuals/*`: scoped proposals and implementation branches.

A branch is a development boundary, not a security sandbox. All untrusted code still requires isolation. Changes move through pull requests; no workstream self-merges into `main`.

## 7. Operational states

Use explicit, machine-readable states rather than optimistic prose:
- `planned`: scope declared; no implementation claim.
- `experimental`: implementation exists but is not accepted as stable.
- `active`: scheduled or manually running under approved policy.
- `blocked`: required dependency, permission, or check is unavailable.
- `failed`: an execution or acceptance check failed.
- `verified`: defined checks passed for the declared scope; not a claim of scientific truth.
- `archived`: no longer active; historical evidence retained.

A dashboard must show the timestamp and source of every status. Missing status data must be shown as unknown, not success.

## 8. Security and owner control

- The repository owner controls execution, credentials, integrations, publication, and merge decisions.
- STOP must prevent new work from being admitted. Preemption of already-running processes must be implemented and tested separately before claiming a global emergency stop.
- Tokens are least-privilege, scoped, hashed where stored, and never written to reports.
- Workstream workflows must not grant themselves permissions or change repository settings.
- External data and generated artifacts are untrusted inputs and must be validated.
- No automatic merge or release is permitted by this architecture.

## 9. Implementation roadmap

### Stage 1 — Contracts and map
- adopt one module registry and one report schema;
- document dependency ownership and workstream boundaries;
- add contract conformance tests.

### Stage 2 — Shared services
- align scheduler, control plane, archive, provenance, and verifier;
- add common run IDs, source commit, module version, and resource accounting;
- define a stable local API for module invocation.

### Stage 3 — Workstream maturity
- replace branch starter documents with scoped code, data, tests, and reproducible experiments;
- add independent acceptance criteria for each domain;
- keep experimental and verified capabilities distinct.

### Stage 4 — Research Hub operations
- build a read-only status dashboard from GitHub and archived reports;
- add owner-approved manual dispatch only after permission and STOP semantics are tested;
- expose evidence links and failure states; do not auto-merge.

### Stage 5 — Desktop clients
- make Rust/Qt/GTK clients consume the same versioned API;
- run long tasks off the UI thread with progress, cancellation, and explicit STOP behavior;
- verify parity with the CLI and archive.

## 10. Definition of done

The modular platform is not complete until:
- module contracts are versioned and tested;
- dependency cycles and undeclared dependencies are rejected;
- each run is attributable and reproducible within its stated limits;
- archive integrity can be checked independently;
- failures and negative results remain first-class outcomes;
- the Hub reports real status rather than inferred success;
- STOP and owner approval are tested end to end;
- desktop and CLI clients use the same supported interfaces.

**Principle:** one platform, many laboratories, shared evidence, and owner-controlled change.
