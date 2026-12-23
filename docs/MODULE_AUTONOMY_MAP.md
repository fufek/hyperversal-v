# HYPERVERSAL — Autonomous Module Decomposition

**Status:** Architecture proposal and implementation map  
**Target branch:** `integration/consolidated` (submitted through an isolated pull request)  
**Scope:** Every source-code package, command entry point, workflow, research artifact, and test family present in the repository at the time this map was created.

This document decomposes the existing program into independently understandable and testable work units. “Autonomous” means a module owns a bounded responsibility, explicit inputs and outputs, tests, and failure reporting. It does **not** mean every module may rewrite shared state, merge itself, access secrets, or claim scientific conclusions without review.

## 1. System-level decomposition

| ID | Autonomous unit | Existing implementation | Responsibility | Primary output |
|---|---|---|---|---|
| A01 | Core contracts | `hv5/core/contracts.py` | Shared types, invariants, and interfaces | Validated domain objects/contracts |
| A02 | Core scheduler | `hv5/core/scheduler.py` | Deterministic task scheduling | Ordered task execution plan |
| A03 | Problem models | `hv5/problems/*` | Encode optimization problems | Canonical problem instances and objective functions |
| A04 | Search algorithms | `hv5/algorithms/*` | Search candidate solutions | Candidate solutions, traces, metrics |
| A05 | Benchmark adapters | `hv5/benchmarks/adapters.py` | Normalize benchmark inputs/outputs | Comparable benchmark records |
| A06 | Benchmark runner | `hv5/benchmarks/runner.py` | Execute benchmark suites | Benchmark result sets |
| A07 | Dataset analysis | `hv5/analysis/dataset.py` | Inspect and summarize datasets | Dataset statistics and diagnostics |
| A08 | GraphML I/O | `hv5/io/graphml.py` | Import/export graph instances | Validated graph data / GraphML |
| A09 | Autonomy controller | `hv5/autonomy/controller.py` | Coordinate bounded autonomy cycles | Decisions, task states, audit events |
| A10 | Evolution engine | `hv5/evolution/engine.py` | Propose and evaluate algorithm/configuration changes | Candidate improvements with evaluation evidence |
| A11 | Research integrity | `hv5/research/integrity.py` | Integrity primitives for research data | Integrity checks |
| A12 | Research manifest | `hv5/research/manifest.py` | Record provenance and file digests | Reproducibility manifest |
| A13 | Research archive | `hv5/research/archive.py` | Preserve experiment outputs | Immutable run archive |
| A14 | Research verifier | `hv5/research/verify.py` | Validate archived evidence against implemented rules | Verification report and exit status |
| A15 | Millennium registry | `hv5/research/millennium/registry.py` | Declare research tracks and their capabilities | Track registry |
| A16 | Millennium domain adapters | `hv5/research/millennium/domain_adapters.py` | Encode finite-domain fixtures/adapters | Domain-specific finite checks |
| A17 | SAT/P-vs-NP study | `hv5/research/millennium/sat.py`, `p_vs_np_study.py` | Generate and solve bounded SAT/pigeonhole instances | Instance-level solver outcomes |
| A18 | Millennium verification | `hv5/research/millennium/verification.py` | Check supported finite research conditions | Finite verification findings |
| A19 | Research orchestrator | `hv5/research/millennium/orchestrator.py` | Coordinate track execution | Combined run report |
| A20 | Max-Cut study | `hv5/research/maxcut_study.py` | Run seeded Max-Cut experiments | Instance metrics and algorithm comparisons |
| A21 | CLI/application entry points | `hv5/__main__.py`, `hv5/autonomy_demo.py`, `pyproject.toml` | Expose supported user commands | CLI behavior and exit codes |
| A22 | Autonomy cycle script | `scripts/run_autonomy_cycle.py` | Invoke a bounded autonomy cycle | Cycle report |
| A23 | CI quality gate | `.github/workflows/python-ci.yml` | Install, test, lint/type-check where configured, verify archived evidence | Pass/fail checks |
| A24 | Scheduled research workflows | `.github/workflows/maxcut-research.yml`, `millennium-compute.yml` | Run bounded research jobs | Versioned workflow artifacts |
| A25 | Autonomous evolution workflow | `.github/workflows/autonomous-evolution.yml` | Trigger and audit bounded evolution work | Workflow run and audit outputs |
| A26 | Documentation and operating policy | `docs/*`, `README.md` | Define interfaces, claims, setup, and limitations | Maintained project knowledge |
| A27 | Regression and contract tests | `tests/*` | Guard module behavior and interfaces | Automated pass/fail evidence |
| A28 | Historical research evidence | `research/results/**` | Preserve prior experiment inputs/results/reports | Traceable, non-overwritten evidence |
| A29 | Executable module registry and report contract | `hv5/core/modules.py` | Expose unit metadata, validate dependency graph, and validate common report envelopes | Machine-readable unit catalog and validated report envelope |

## 2. Module contracts and autonomy boundaries

Every unit should implement the same operational contract:

1. **Own one responsibility.** Avoid hidden side effects and unrelated cross-module edits.
2. **Declare inputs.** Include types, required fields, valid ranges, defaults, and provenance.
3. **Declare outputs.** Use stable schemas; include status, source revision, configuration, and limitations where applicable.
4. **Be deterministic where practical.** Accept explicit random seeds; record environment and dependency versions for experiments.
5. **Fail closed.** Invalid inputs, missing artifacts, inconsistent hashes, or unsupported modes produce a non-zero exit or explicit failure state.
6. **Test in isolation.** Unit tests cover normal, boundary, malformed, and failure cases.
7. **Integrate through contracts.** Communicate through public functions, typed records, files with versioned schemas, or workflow artifacts—not by reaching into another module's private internals.
8. **Preserve evidence.** Never silently replace prior research output; write a new run directory and retain provenance.
9. **Request review for shared changes.** Modules may propose changes in branches/PRs; they may not bypass repository protections.
10. **State evidence level honestly.** A passing finite experiment is not a theorem proof or an independent replication.

### 2.1 Core and scheduling (A01–A02)

- **A01 Core contracts:** owns canonical interfaces and shared validation. It must not own business logic for a particular research track. Acceptance: contract tests pass and consumers do not duplicate incompatible definitions.
- **A02 Scheduler:** owns task ordering, eligibility, and scheduling decisions. It must not execute arbitrary untrusted shell commands. Acceptance: deterministic ordering for a fixed input and explicit handling of empty/invalid schedules.

### 2.2 Optimization domain and algorithms (A03–A08)

- **A03 Problem models:** each problem (Ising, Knapsack, Max-Cut) owns its objective, constraints, and instance validation. Acceptance: known small instances have independently calculable expected values.
- **A04 Search algorithms:** simulated annealing, tabu search, and parallel tempering own search mechanics, not problem-specific reporting. Acceptance: valid candidate output, reproducible seeded runs, and no objective/constraint regression.
- **A05 Benchmark adapters:** normalize external or internal benchmark formats; preserve source identifiers and units. Acceptance: malformed records are rejected and equivalent inputs normalize consistently.
- **A06 Benchmark runner:** orchestrates adapter + algorithm execution and aggregates metrics. It must not silently compare incompatible instances or metrics. Acceptance: run metadata and per-instance results are retained.
- **A07 Dataset analysis:** owns descriptive statistics and dataset diagnostics; it does not infer scientific validity from correlations. Acceptance: missing/empty/invalid datasets have explicit outcomes.
- **A08 GraphML I/O:** owns parsing and serialization only. Acceptance: round-trip tests, malformed XML rejection, and stable handling of supported graph attributes.

### 2.3 Autonomy and evolution (A09–A10, A22, A25)

- **A09 Autonomy controller:** selects from explicitly permitted tasks and tracks state. It cannot grant itself new permissions or credentials. Acceptance: each decision is logged with reason, allowed action, and outcome.
- **A10 Evolution engine:** proposes candidate changes and evaluates them against a fixed baseline. It cannot promote a candidate solely because one noisy run improved. Acceptance: baseline comparison, repeated seeded evaluation, regression guard, and candidate provenance.
- **A22 Cycle script:** is a thin, bounded entry point that invokes documented modules. It must not duplicate business logic.
- **A25 Workflow:** schedules the cycle, applies time/permission bounds, uploads evidence, and creates reviewable proposals only when configured. It must not auto-merge unverified research changes.

### 2.4 Research evidence and Millennium workstreams (A11–A20)

- **A11 Integrity:** owns digest and integrity helpers; it does not decide whether a mathematical claim is true.
- **A12 Manifest:** records source revision, run identity, seed/configuration, filenames, and SHA-256 digests. Acceptance: manifest is deterministic for the same declared inputs and rejects malformed entries.
- **A13 Archive:** writes each run to a unique location and preserves raw outputs. Acceptance: no overwrite of earlier run evidence and complete manifest coverage.
- **A14 Verifier:** checks only explicitly implemented integrity/schema/semantic invariants. Its report must list checks and failures. A green report is not a proof checker unless a suitable formal proof checker is actually integrated.
- **A15 Registry:** declares tracks, status, owners/work units, and capability boundaries. It must distinguish implemented, experimental, backlog, and externally validated capabilities.
- **A16 Domain adapters:** isolate each mathematical domain's finite fixtures and exact/numerical conventions. Acceptance: domain-specific tests and explicit assumptions.
- **A17 SAT/P-vs-NP study:** owns bounded instance generation and solver experiments. Reports must state instance size and solver scope; no extrapolation to P vs NP.
- **A18 Millennium verification:** validates only the finite checks currently implemented. It must identify unsupported proof obligations.
- **A19 Orchestrator:** coordinates track execution and aggregates status; it must not convert missing work into success.
- **A20 Max-Cut study:** owns seeded instance generation, search execution, and comparison against exact optima where feasible. Acceptance: report instance parameters, seed, baseline, gap calculation, and repeatability.

For research tracks without a validated implementation, the correct output is an explicit `not_implemented`/backlog report with a next step—not a fabricated result.

### 2.5 Interfaces, CI, docs, and tests (A21, A23–A28)

- **A21 CLI:** exposes stable commands and clear exit codes. CLI tests must cover argument parsing and output paths.
- **A23 CI:** is the integration gate. It runs tests and evidence checks on proposed changes. It should use the repository-compatible source retrieval method and must not weaken checks to hide failures.
- **A24 Scheduled research:** each workflow owns one bounded experiment family, pins its source revision, records inputs/seeds, uploads artifacts, and reports failures.
- **A26 Docs:** each module's public contract and limitations are documented near its implementation; architecture maps must be updated when modules or interfaces change.
- **A27 Tests:** tests are grouped by contract/domain; regression tests accompany bug fixes. Tests must not merely repeat implementation logic as their oracle.
- **A28 Evidence:** historical results are append-only. Corrections are new reports referencing the original artifact, not silent edits.

## 3. Dependency direction

Preferred dependency direction:

```text
CLI / Workflows
      |
      v
Orchestrators / Autonomy Controller
      |
      +------> Scheduler
      +------> Research Registry
      +------> Benchmark Runner
      |
      v
Domain Models / Research Adapters
      |
      v
Core Contracts

Research execution ---> Manifest ---> Archive ---> Verifier
         |                                  |
         +----------> Reports <-------------+
Tests exercise each layer; CI gates integration.
```

Rules:
- Core contracts must not import research tracks, workflows, or CLI code.
- Problem models must not depend on benchmark reporting.
- Algorithms operate against problem interfaces rather than importing each problem's private implementation.
- The verifier must not trust a report's own `verified` field; it recomputes checks from the underlying evidence.
- Workflows call documented CLIs/modules and exchange versioned artifacts.
- Tests may inspect public behavior; avoid tests coupled to private implementation details unless testing a security invariant.

## 4. Independent workstream layout

The following workstreams can progress independently and integrate through explicit contracts:

| Workstream | Owns | Required hand-off |
|---|---|---|
| Core & API | A01, A02, A21 | Versioned contracts and CLI compatibility |
| Optimization | A03, A04 | Problem/algorithm interface and seeded candidate records |
| Benchmarks & data | A05, A06, A07, A08 | Normalized instance and metric schemas |
| Autonomy & evolution | A09, A10, A22, A25 | Bounded task proposals, evaluation evidence, audit log |
| Evidence & verification | A11–A14 | Manifest, immutable archive, verification report |
| Millennium research | A15–A20 | Track-specific experiments and explicit proof boundaries |
| Quality & stewardship | A23, A26–A28 | CI results, documentation, tests, retained evidence |

A workstream may create a branch and PR for its changes. Shared interfaces require coordination; workstreams must not independently redefine the same schema.

## 5. Required report schema for autonomous units

The following fields are the minimum logical contract for a future common report format (not yet a claim that every existing module emits this schema):

- `schema_version`
- `unit_id` and `unit_version`
- `status`: `success`, `failed`, `blocked`, or `not_implemented`
- `source_commit`
- `inputs` and `configuration`
- `started_at` and `finished_at` (UTC)
- `outputs` (paths/identifiers, not embedded unbounded payloads)
- `checks` with individual names and outcomes
- `limitations`
- `next_step`
- `evidence_level`: experiment, reproduced, independently_replicated, certificate_checked, or theorem_proved

A report must not use a stronger evidence level than the checks and review actually support.

## 6. Integration and acceptance gates

A module is considered independently integrable only when:

- its public contract is documented;
- unit and boundary tests pass;
- its outputs are schema-validated;
- deterministic behavior is tested where applicable;
- errors are explicit and actionable;
- provenance is recorded for research/benchmark runs;
- no forbidden dependency direction or hidden shared-state mutation is introduced;
- CI passes on the proposed integration revision.

A full program release additionally requires end-to-end tests across CLI → orchestration → execution → archive → verifier, plus a review of permissions and scheduled workflows.

## 7. Known gaps and implementation sequence

This map describes the repository's existing components; it does not imply that all components already meet the contracts above. The next engineering sequence is:

1. **Inventory and contract tests:** add/strengthen tests for public inputs/outputs of each unit.
2. **Versioned report schema:** implement one shared schema and validate reports at workflow boundaries.
3. **Registry-driven execution:** make orchestrators consume the research registry instead of duplicating track definitions.
4. **Independent verification:** separate integrity verification from domain-specific semantic checks and add independent reference calculations for small instances.
5. **Evolution safety:** require repeated runs, fixed baselines, resource limits, and regression thresholds before proposing algorithm changes.
6. **Workflow hardening:** validate each artifact's exact track identity/schema; retain failure logs and avoid treating missing jobs as success.
7. **End-to-end integration:** exercise the complete pipeline from CLI to archived evidence and verification.

### Explicit non-goals

- No claim that current experiments solve any Millennium Prize Problem.
- No claim that numerical or finite-instance checks establish general theorems.
- No self-granted permissions, automatic secret access, or unreviewed production deployment.
- No claim of background work outside an active session or configured GitHub Actions run.
- No silent merging of experimental work into `main`.

## 8. Maintenance rule

When adding, removing, or changing a module, update this map in the same pull request. Every new autonomous unit must declare its owner/workstream, contract, dependencies, tests, output schema, failure behavior, and evidence level.


## 9. Executable registry and report contract

The decomposition is now exposed as a read-only runtime catalog in `hv5.core.modules`:

- `hv5-modules` lists all registered units and their dependencies.
- `hv5-modules --json` emits the catalog for automation.
- `hv5-modules --unit A14` inspects one unit.
- `hv5-modules --validate-report PATH` validates a version 1.0 unit-report envelope.
- `write_unit_report(report, path)` validates and writes a report using exclusive file creation, so prior evidence is not silently overwritten.

The registry validates duplicate identifiers, unknown dependencies, invalid statuses, and dependency cycles. It does not dynamically import or execute registered code. This is intentional: discovery must not run arbitrary module code.

The report validator checks structural metadata and evidence-level labels. It does not certify the scientific validity of outputs. A `theorem_proved` label is rejected by this generic envelope; formal proof claims require a separately reviewed proof artifact and proof-checking process.

Automated coverage lives in `tests/test_module_registry.py`.


## 10. Global data acquisition and provenance

A29 is implemented by the initial World Bank adapter in \`hv5/data/worldbank.py\`:

- \`hv5-data countries\` lists the provider's country/aggregate catalog.
- \`hv5-data countries --region REGION\` filters that catalog by region name or provider region code.
- \`hv5-data fetch\` selects all countries, explicit ISO-3 codes, or a region and downloads a named indicator over a year range.
- \`hv5-data verify\` rechecks a saved report's source allowlist, metadata, record schema, finite values, duplicates, and record counts.

The adapter stores the exact request URL, provider, indicator, retrieval timestamp, response SHA-256, pagination metadata, resolved geographic selection, and data-quality checks. Reports are append-only at the file level.

The current provider is World Bank Open Data only. This is a working global selector over the World Bank catalog, not a universal connector to every national database. A second independent provider and value-level cross-source comparison remain future work. Source attribution and a matching digest prove provenance/integrity of the captured response, not the truth of its underlying measurements. See \`GLOBAL_DATA_VERIFICATION.md\`.
