# HYPERVERSAL V — Project Dossier

**Documentation snapshot:** 2026-12-26  
**Document status:** Maintained project overview; implementation status must be checked against the referenced source, tests, and current CI.  
**Repository:** https://github.com/fufek/hyperversal-v  
**Integration baseline:** integration/consolidated

## 1. Purpose

HYPERVERSAL V is a reproducible computational research and optimization workbench. Its engineering goal is to make experiments bounded, inspectable, repeatable, and reviewable: define a problem, record inputs and configuration, run a controlled method, preserve evidence, verify supported invariants, and report limitations.

The long-term research-laboratory vision adds hypothesis generation, adversarial review, independent replication, guarded optimization, and controlled replication of software instances. These are staged goals, not a claim that the current software is an unrestricted autonomous scientist.

**Project charter:** Be useful. Be rigorous. Preserve evidence. Improve what exists. Never trade truth for the appearance of progress.

## 2. Current software at a glance

The Python package is named hyperversal-v, currently version 0.4.0.dev0 in pyproject.toml, and requires Python 3.10 or newer. The core package is hv5.

Implemented capabilities visible in the integration baseline include:

- Shared research/problem contracts and bounded task scheduling.
- Optimization problem models and search algorithms, including Max-Cut and Knapsack-related work.
- Bounded evolutionary search over data-only parameter representations.
- Benchmark adapters and command-line runners.
- GraphML validation and reproducible experiment manifests/archives.
- Dataset analysis and SHA-256 integrity checks.
- A guarded autonomy controller for parameter/profile evolution.
- Public World Bank data retrieval and verification through an allowlisted provider.
- A structured dialectical argument/evidence model and bounded Max-Cut plus pigeonhole SAT experiments.
- Six-lens philosophical/adversarial critique as a question-generating review aid.
- A declarative module registry and report-envelope validation.
- GitHub Actions workflows for tests, scheduled research, and review-gated automation.

The list describes the code present in the integration baseline. It does not imply every feature is merged to the default branch, deployed as a service, independently validated, or production-ready.

## 3. Architecture and responsibilities

| Area | Package/location | Responsibility |
|---|---|---|
| Application and CLI | hv5/__main__.py, pyproject.toml | User-facing commands and dispatch |
| Core | hv5/core | Shared contracts, scheduling, module registry |
| Problems | hv5/problems | Problem definitions, constraints, objective evaluation |
| Algorithms | hv5/algorithms | Search procedures and candidate generation |
| Evolution | hv5/evolution | Bounded data-only candidate search |
| Autonomy | hv5/autonomy | Guarded cycle orchestration and profile promotion |
| Benchmarks | hv5/benchmarks | Benchmark adapters and runner |
| Analysis | hv5/analysis | Dataset inspection and summaries |
| I/O | hv5/io | GraphML and structured input/output |
| Data | hv5/data | Allowlisted public-data adapters |
| Research | hv5/research | Experiment orchestration, dialectics, verification, Millennium tracks |
| Tests | tests | Unit, integration, and contract regression tests |
| Automation | .github/workflows | CI and bounded scheduled/manual workflows |
| Evidence | research/ | Experiment reports, manifests, archives and outputs |

The detailed module inventory and contracts are in MODULE_AUTONOMY_MAP.md. Architecture decisions are in ARCHITECTURE.md and REPRODUCIBLE_RESEARCH.md.

## 4. Research tracks and what they can establish

### 4.1 Optimization and benchmark research

Max-Cut experiments compare heuristic methods on finite instances and may use exact enumeration for small graphs as a reference. Knapsack and other problem families have their own bounded evaluators and tests. A benchmark result is conditional on its instance family, seed, implementation, objective, budget, and machine environment. It does not establish universal superiority.

### 4.2 Dialectical experiments

The dialectical runner connects a structured thesis/antithesis and evidence model to:
- A finite Max-Cut comparison of simulated annealing and tabu search against exact enumeration.
- A bounded pigeonhole SAT study using the existing DPLL implementation.

It records configuration, observed outcomes, argument/evidence structure, falsification plans, and an evidence digest. A SHA-256 digest detects byte changes; it does not prove truth or authenticate an external source. The SAT study checks expected classifications on bounded instances; it does not provide independently checked UNSAT proof certificates and does not resolve P versus NP.

### 4.3 Millennium-problem work

The repository includes finite-domain adapters, research plans, and verification utilities for Millennium-problem-related tracks. These are computational fixtures and bounded checks. They are not solutions or proofs of the corresponding open mathematical problems. Riemann-hypothesis verification, for example, remains explicitly unimplemented until a suitable certified interval-zero verifier exists, as documented in RESEARCH_VERIFICATION.md.

### 4.4 Global data

The current global-data adapter uses the World Bank Open Data API. It records provider/request provenance and the source response digest, checks structure and supported quality conditions, and preserves missing values. Verification establishes consistency with the archived source response and implemented schema checks; it does not establish that a measurement is unbiased, correct, or independently confirmed. Additional providers are candidates until implemented and tested.

### 4.5 Astronomy and Voyager workstreams

Astronomy archive adapters, federated search, and Voyager communication/ephemeris/Linux prototypes are tracked in separate pull requests and dependent branches. Treat them as proposals or prototypes until their code is integrated and their own tests, live-service behavior, and limitations are verified. The Voyager communication work is a ground-side simulation, not a spacecraft command or transmission system. HYPERVERSAL has no authority or capability to transmit arbitrary messages to Voyager.

## 5. Autonomy model

Autonomy is deliberately layered:

1. **Run:** execute a declared experiment with fixed inputs and budgets.
2. **Analyze:** summarize outcomes and identify discrepancies or missing evidence.
3. **Propose:** generate a bounded candidate configuration or code change.
4. **Verify:** run tests, exact finite references, independent checks where available, and quality gates.
5. **Submit:** preserve outputs and open a reviewable pull request.
6. **Integrate:** a repository owner reviews and decides whether to merge.

The current evolutionary engine changes data-only parameter/profile representations, not arbitrary Python source. The GitHub autonomy workflow is a separate automation path; its exact evaluator and permissions are documented in GITHUB_AUTONOMY.md. A research workflow that opens a PR is not the same as a system that autonomously modifies and deploys itself.

No background progress is implied when a chat session is inactive. Scheduled work occurs only when a configured GitHub Actions workflow is enabled and a run is actually recorded.

## 6. Evidence levels and claim discipline

Use these labels in reports:

- **Executed:** the stated computation ran and produced an output.
- **Tested:** automated tests passed for the tested code paths and environment.
- **Reproduced:** the same declared procedure produced matching results.
- **Independently replicated:** a separate implementation or team reproduced the finding.
- **Certificate checked:** an independent checker validated a suitable certificate.
- **Proved:** a rigorous proof has been reviewed under an appropriate mathematical standard.

Do not promote a claim to a higher level without the corresponding evidence. Passing tests are evidence about tested behavior, not a proof of all system properties. Finite examples do not establish asymptotic complexity results or universal mathematical claims.

## 7. Safety, authority, and governance

- The repository owner retains final authority over merges, releases, permissions, secrets, external spending, and external communications.
- Automation uses least privilege and bounded compute/time limits.
- Experiments preserve failed, tied, and inconclusive outcomes.
- Historical evidence is not silently overwritten.
- Generated changes are isolated in branches and submitted for review.
- No workflow may merge its own changes or publish/deploy without explicit authorization.
- Replicas, if implemented, must start stopped or quarantined, use pinned source revisions, verify integrity, and receive no inherited secrets by default.
- A STOP control and owner review must take precedence over autonomous continuation.
- External contact, spacecraft operations, or paid services require explicit human authorization and appropriate independent controls.

See SECURITY_GOVERNANCE.md and RESEARCH_CHARTER.md.

## 8. Installation and first run

Requirements: Python 3.10+. Development/test extra installs pytest.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest
python -m hv5
~~~

On Windows PowerShell, activate with .venv\\Scripts\\Activate.ps1. Some optional workflows require Fish shell or network access to the configured public data provider.

## 9. Command-line interface

The console scripts declared in pyproject.toml are:

| Command | Purpose |
|---|---|
| hv5 | Main application CLI |
| hv5-benchmark-evolve | Bounded benchmark/evolution runner |
| hv5-maxcut-study | Max-Cut research study |
| hv5-pvsnp-study | Bounded SAT/P-vs-NP study |
| hv5-millennium-run | Millennium track orchestration |
| hv5-analyze | Dataset analysis |
| hv5-verify | Research artifact verification |
| hv5-modules | Inspect/validate module registry |
| hv5-data | World Bank data selection, fetch, and verify |
| hv5-dialectic | Evaluate a structured dialectical case |
| hv5-dialectic-experiment | Run bounded dialectical experiments |
| hv5-philosophical-critique | Apply structured adversarial review lenses |

Run any command with --help for its authoritative options. Examples and schemas are maintained in the linked topic documents; do not infer options from this summary.

## 10. Reproducibility and evidence storage

A research run should record at minimum:
- Source commit SHA and, where applicable, release/version.
- Exact command, configuration, seed, and declared resource budget.
- Input dataset identifiers, source URLs/provider, retrieval time, and content hashes.
- Runtime/dependency environment where relevant.
- Raw output, machine-readable summary, verification result, and limitations.
- Unique run identifier and non-overwriting output location.

Use the experiment manifest and archive interfaces described in REPRODUCIBLE_RESEARCH.md and EXPERIMENT_MANIFEST.md. Use RESEARCH_VERIFICATION.md for verifier scope and exit codes. A digest only establishes byte-level integrity relative to the digest; it is not a truth certificate.

## 11. CI and automation

The default development quality gate is the Python test suite. GitHub Actions workflows are defined under .github/workflows. Some workflows download repository source through the GitHub API instead of git checkout because this repository uses SHA-256 object format and conventional checkout clients may be incompatible.

A green run means the steps in that specific workflow completed successfully for that commit. Always inspect the workflow name, event, commit SHA, job steps, artifacts, and test output. Do not treat unrelated successful workflows as proof that a new feature was tested.

## 12. Known limitations

- The platform is a research prototype, not a generally available hosted service.
- Exact solvers are exponential and suitable only for small instances.
- Some scheduling/execution components are synchronous and not a distributed worker queue.
- Evolution is bounded and data-only; it is not unrestricted recursive source-code self-improvement.
- The synthetic autonomy demo evaluator is not a scientific benchmark.
- Data verification is provider/provenance/schema verification, not independent truth validation.
- Finite SAT/Max-Cut/Millennium checks do not prove general mathematical claims.
- Independent replication and proof-certificate validation remain future work for relevant tracks.
- Several astronomy/Voyager/desktop/architecture workstreams remain open PRs and may depend on other unmerged branches.
- Product security, deployment, support, and production readiness require further review.

## 13. Roadmap and acceptance discipline

The roadmap in ROADMAP.md describes the progression from reproducible local research core to usability, dashboard, multi-worker execution, and pilot readiness. A milestone is complete only when:
1. the implementation exists on the target integration branch;
2. relevant tests and CI pass on the exact commit;
3. evidence and limitations are preserved;
4. documentation matches actual behavior;
5. the owner approves integration where required.

## 14. Documentation map

- ARCHITECTURE.md — component boundaries and design.
- ROADMAP.md — staged milestones.
- RESEARCH_CHARTER.md — operating principles and evidence discipline.
- MODULE_AUTONOMY_MAP.md — module inventory and contracts.
- REPRODUCIBLE_RESEARCH.md — manifests and archives.
- RESEARCH_VERIFICATION.md — evidence verifier scope.
- AUTONOMOUS_EVOLUTION.md — guarded parameter evolution.
- GITHUB_AUTONOMY.md — GitHub workflow behavior and permissions.
- GLOBAL_DATA_VERIFICATION.md — World Bank data pipeline.
- DIALECTICAL_RESEARCH.md and DIALECTICAL_EXPERIMENTS.md — argument model and finite experiments.
- PHILOSOPHICAL_CRITIQUE.md — adversarial review lenses.
- MILLENNIUM_*.md and P_VS_NP_RESEARCH_PLAN.md — mathematical research plans and finite adapters.
- SECURITY_GOVERNANCE.md — safety, authority, secrets, and STOP rules.
- OPERATIONS_RUNBOOK.md — installation, commands, run handling, troubleshooting.
- PROJECT_STATUS.md — dated audit snapshot and open integration state.

## 15. Change policy

Update the relevant documentation in the same pull request as any change to public commands, schemas, workflows, data sources, safety boundaries, or evidence semantics. Prefer linking to the canonical topic document over duplicating detailed instructions. Keep this dossier as the high-level source map, not as a substitute for tests or implementation.
