# HYPERVERSAL — Autonomous, Reproducible and Controlled Research Laboratory

**Status:** architecture proposal; not a claim that all capabilities are implemented.  
**Repository:** https://github.com/fufek/hyperversal-v  
**Owner authority:** the repository owner retains control over STOP, credentials, resource limits, merges, releases, publication and external communication.

## Mission

HYPERVERSAL is intended to become a continuously improving research laboratory that can discover questions, plan bounded investigations, execute reproducible experiments, challenge its own hypotheses, preserve evidence and propose tested improvements. It should support many scientific domains while keeping each result tied to its actual method, data, assumptions and evidence level.

The laboratory is not an oracle. It must be able to return *unknown*, *inconclusive*, *failed to reproduce* and *hypothesis falsified* as valid outcomes.

## Target capabilities

1. **Independent research discovery**
   - Maintain a provenance-aware knowledge graph and a register of unresolved questions.
   - Detect contradictions, stale evidence, missing controls and under-tested claims.
   - Generate candidate questions and hypotheses with explicit assumptions and falsifiable predictions.
   - Distinguish source facts, model-generated suggestions and experimentally observed results.

2. **Research planning**
   - Convert a question into a versioned experiment plan: objectives, hypotheses, variables, controls, datasets, methods, expected outputs, stopping rules and resource budget.
   - Select only registered, versioned modules whose declared contracts and permissions match the plan.
   - Record why a method was selected and what alternatives were rejected.

3. **Bounded execution and falsification**
   - Run experiments in isolated workers with CPU, memory, wall-time, disk, network and concurrency limits.
   - Prefer deterministic seeds and immutable input snapshots.
   - Include negative controls, challenge sets, sensitivity analysis and attempts to disprove the working hypothesis.
   - Terminate workers on STOP, timeout, budget exhaustion or policy violation; record termination reason.

4. **Self-improvement**
   - Treat proposed code or method changes as candidate artifacts, never as trusted updates.
   - Generate a change proposal, run static checks and tests in a disposable sandbox, compare against baseline and challenge suites, and produce a signed/provenance-linked report.
   - Require owner review and normal CI before a candidate can enter a protected integration branch.
   - Never execute arbitrary model-generated source code in the controller or privileged host.

5. **Controlled self-replication**
   - Recreate a laboratory instance from a pinned commit, dependency lock, configuration and reproducible build recipe.
   - Give each replica a unique instance ID, parent ID, creation record, software bill of materials, configuration hash and health report.
   - Verify artifacts and manifests before activation.
   - Default replicas to STOPPED/quarantined; activation requires explicit owner authorization.
   - Replicas inherit least-privilege capabilities and budgets, not secrets or owner credentials.
   - No uncontrolled propagation, credential copying, persistence, stealth, or automatic expansion of compute/network access.

6. **Independent instance collaboration**
   - Dispatch the same experiment specification and immutable inputs to independent workers.
   - Compare outputs, environment differences, seeds, code versions and uncertainty.
   - Preserve disagreements and failed replications rather than averaging them away.
   - Label a result as independently replicated only when execution and provenance support that claim.

## Reference architecture

- **Owner Control Plane:** authenticated STOP/RESUME, policy, approvals, quotas, audit log and release authority.
- **Research Orchestrator:** question queue, planning, scheduling, dependency graph and bounded retries.
- **Knowledge & Evidence Store:** source records, citations, licenses, retrieval times, hashes, claims, contradictions and evidence grades.
- **Module Registry:** typed contracts, version pins, capabilities, resource declarations, tests and maintainers.
- **Worker Runtime:** disposable isolated execution environments; no ambient credentials; explicit filesystem and network allowlists.
- **Experiment Archive:** append-only manifests, raw outputs, logs, metrics, environment fingerprints and integrity checks.
- **Replication Coordinator:** instance lineage, experiment dispatch, independent comparison and reconciliation.
- **Review & Release Gate:** human approval, CI, reproducible build, signed release manifest and rollback path.
- **Interfaces:** CLI first; desktop control surface later. UI controls must reflect the actual control plane and never simulate successful STOP/RESUME.

## Experiment lifecycle

1. Intake question and classify domain/risk.
2. Collect sources and preserve provenance.
3. Identify uncertainty, contradictions and missing evidence.
4. Draft hypothesis and falsifiable predictions.
5. Produce a bounded plan and resource estimate.
6. Obtain approval if required by policy.
7. Snapshot inputs, code, environment and random seeds.
8. Execute in a disposable worker.
9. Run controls, challenge tests and independent checks.
10. Analyze uncertainty and alternative explanations.
11. Archive all evidence, including failures.
12. Produce a report with evidence grade and limitations.
13. Propose follow-up work; do not silently self-merge or self-publish.

## Safety, governance and owner authority

- STOP must be available to the owner and enforced by the scheduler and worker supervisor. It must prevent new work and request termination of active workers; the implementation must report when termination is not confirmed.
- New installations and replicas start STOPPED.
- No worker receives GitHub write permissions, secrets, email permissions or deployment credentials by default.
- External network access is disabled unless a task has an explicit allowlist, rate limit and data policy.
- Budgets are enforced centrally and per worker; workers cannot raise their own limits.
- Changes to protected branches, publication, external messages, paid resources and permissions require owner approval.
- All actions are auditable; logs must not contain secrets.
- A hash proves byte integrity relative to a recorded digest, not scientific truth or source authenticity.
- A simulation, benchmark, finite search or successful test suite is not a general mathematical proof or independent scientific replication.

## Replication record

Every instance should emit a machine-readable record containing:
- instance ID and parent instance ID;
- repository URL, pinned commit and build identifier;
- dependency lock and software bill of materials;
- configuration and policy hashes;
- creation timestamp and operator/approval record;
- declared capabilities, resource quotas and network policy;
- test and health-check results;
- activation status and shutdown/retirement record.

## Evidence model

Reports must distinguish at least:
- **E0 — proposal:** untested idea or generated plan;
- **E1 — source-backed:** claim linked to identifiable sources;
- **E2 — executed:** a bounded run with preserved inputs and outputs;
- **E3 — independently reproduced:** separate execution with comparable provenance;
- **E4 — externally validated/certified:** independent validation under a documented standard;
- **Proof:** a formal proof or machine-checkable certificate, with its exact scope and assumptions.

These levels are not interchangeable. An integrity hash is not a higher evidence grade.

## Delivery roadmap and acceptance gates

### Phase A — reliable core and owner control
- Fix and consolidate existing control-plane work.
- Enforce STOP in scheduler and worker supervisor, including active process termination.
- Define policy, quotas, audit events and recovery semantics.
- Acceptance: tests prove STOP blocks submissions, stops active test workers within a documented bound, survives restart and cannot be bypassed by an ordinary worker.

### Phase B — isolated worker runtime
- Add disposable worker interface and local backend first.
- Add CPU/memory/time/disk limits, cancellation, bounded logs and no ambient secrets.
- Acceptance: adversarial tests for timeout, quota exhaustion, path traversal, network denial and cancellation; no host escape claim without dedicated security review.

### Phase C — evidence and research planning
- Integrate source provenance, question/hypothesis registry, experiment-plan schema and report manifests.
- Acceptance: every report links exact source records, inputs, code commit, parameters, environment and result artifacts; unknown and negative outcomes are supported.

### Phase D — autonomous research cycle
- Enable bounded question generation, planning, execution and falsification through allow-listed modules.
- Acceptance: deterministic end-to-end demonstrations, budget enforcement, challenge-set evaluation, no arbitrary code execution and human review of proposed changes.

### Phase E — controlled replication
- Build reproducible instance packaging, lineage records and quarantine-first activation.
- Acceptance: a second isolated instance can be recreated from a pinned revision, verify its manifest, run a test experiment and return a comparable report without inheriting credentials.

### Phase F — independent collaboration
- Dispatch the same experiment to multiple isolated instances and compare results.
- Acceptance: detect divergent outputs and environment drift; preserve all reports; never label a run independent if it shares the same execution state.

### Phase G — domain expansion and interfaces
- Extend astronomy archive adapters, Voyager data ingestion, mathematics, physics, biology and other domain modules.
- Add desktop interface only after control APIs are reliable.
- Acceptance: each domain module has its own scientific validation plan, data licensing/provenance and domain-specific tests.

## Current implementation boundary

The repository contains experimental components and proposals across research orchestration, knowledge records, astronomy archive adapters, Voyager ground-side simulation, control mechanisms and desktop prototypes. Their presence does **not** mean the complete architecture above is implemented. Each module must be inspected at its current commit and pass its own CI and acceptance tests before being described as operational.

The astronomy adapters have not been established as live-connected merely by passing mocked protocol tests. The Voyager simulator is a ground-side simulator, not a spacecraft connection. The desktop preview is not a production control console. The current STOP implementation must not be described as terminating arbitrary active processes until the worker supervisor proves it.

## External collaboration proposal

HYPERVERSAL may seek technical feedback, open-science collaboration, compute sponsorship or research partnerships. No person or organization is represented as a participant, sponsor, endorser or partner unless they explicitly agree. Outreach must describe the project accurately as an evolving open research-software effort, include the repository link, state current limitations and ask for a modest, specific next step (technical review or exploratory conversation). No funding, endorsement, compute commitment or delivery date is promised.

## Charter

> Be useful. Be rigorous. Preserve evidence. Improve what exists. Never trade truth for the appearance of progress.

> We do not need to know every answer. We need the courage to ask better questions, the tools to test them and the honesty to accept the result.
