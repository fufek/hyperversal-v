# HYPERVERSAL V

A reproducible research engine with bounded evolutionary optimization and a
review-gated GitHub automation path.

## Current capabilities

- Typed research contracts, deterministic reference problems, and bounded scheduling.
- Bounded evolutionary search over data-only integer parameter spaces.
- GraphML validation, SHA-256 dataset integrity, experiment manifests, and archives.
- Guarded profile promotion with independent confirmation, a quality gate, and audit history.
- A GitHub Actions autonomy demonstration that runs tests, records a bounded candidate
  profile, and opens a Pull Request for human review.

## Quick start

Python 3.10+:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m hv5
```

See [Research Artifact Verification](docs/RESEARCH_VERIFICATION.md),
[Reproducible Research](docs/REPRODUCIBLE_RESEARCH.md),
[Guarded Autonomous Evolution](docs/AUTONOMOUS_EVOLUTION.md), and
[GitHub Autonomous Evolution](docs/GITHUB_AUTONOMY.md).

## Important scope and safety boundary

The GitHub automation currently exercises the pipeline with a synthetic quadratic
demonstration objective. It does **not** rewrite or execute generated source code,
and it is not evidence of autonomous software self-development. Automated runs
publish auditable result artifacts through Pull Requests; they never merge their
own changes or publish releases. Production evaluator adapters must be reviewed,
tested on real workloads, and supplied with independent confirmation data before
they can promote operational profiles.

## Architecture

- `hv5.core`: shared contracts and scheduling
- `hv5.problems`: optimization problem models and exact reference solvers
- `hv5.evolution`: deterministic bounded evolutionary search
- `hv5.autonomy`: guarded profile promotion
- `hv5.io` and `hv5.research`: dataset validation and reproducible archives
- `docs`: architecture, research formats, safety, and roadmap

## Autonomous module registry

Inspect the independently managed program units and their dependency contracts:

```bash
hv5-modules
hv5-modules --json
hv5-modules --unit A14
hv5-modules --validate-report path/to/unit-report.json
```

See [the module autonomy map](docs/MODULE_AUTONOMY_MAP.md) for the full decomposition and acceptance criteria. The registry is declarative and does not execute modules dynamically.

## Global data acquisition and verification

HYPERVERSAL can retrieve public World Bank indicators for selected countries, regions, or the global catalog, while preserving source provenance and quality checks:

    hv5-data countries
    hv5-data countries --region "Europe & Central Asia"
    hv5-data fetch --indicator SP.POP.TOTL --countries POL,DEU,JPN --from-year 2000 --to-year 2025 --output research/data/population.json
    hv5-data fetch --indicator NY.GDP.MKTP.CD --region "Latin America & Caribbean" --from-year 2010 --to-year 2025 --output research/data/gdp.json
    hv5-data fetch --indicator SP.POP.TOTL --countries all --from-year 2020 --to-year 2025 --output research/data/world-population.json
    hv5-data verify research/data/population.json

See [Global Data Ingestion and Verification](docs/GLOBAL_DATA_VERIFICATION.md). The first adapter checks source attribution, response integrity, structure, duplicates, and missing values. It does not claim independent confirmation of the truth of measurements and does not yet compare multiple providers.

### One-command Fish Shell runner

On Linux/macOS with Fish 3.4+ and Python 3.10+, from the repository root:

    fish scripts/hv5-data.fish setup
    fish scripts/hv5-data.fish wizard

The wizard installs the project into `.venv`, prompts for global/region/country selection, indicator, years and output path, then fetches and verifies the report in one run. For non-interactive use:

    fish scripts/hv5-data.fish run --indicator SP.POP.TOTL --countries all --from-year 2020 --to-year 2025 --output research/data/world-population.json

The script also provides `countries`, `fetch`, and `verify` subcommands. See `scripts/hv5-data.fish`.

## Dialectical research engine

Structure competing claims as a testable thesis/antithesis case, map each argument to traceable evidence, identify unsupported claims, and record falsification steps:

```bash
hv5-dialectic path/to/case.json
hv5-dialectic path/to/case.json --output research/dialectics/case-result.json
```

The experimental orchestration layer connects this method to the existing Max-Cut and bounded SAT/P-vs-NP research tracks:

```bash
hv5-dialectic-experiment --track all --seed 20261223 \
  --maxcut-vertices 10 --maxcut-instances 4 \
  --min-pigeons 2 --max-pigeons 7 \
  --output research/dialectics/experiment.json
```

Use `--track maxcut` or `--track pvsnp` for one line. See [Dialectical Research Engine](docs/DIALECTICAL_RESEARCH.md) and [Dialectical Experiments](docs/DIALECTICAL_EXPERIMENTS.md). The output preserves both hypotheses, finite experiment reports, falsification plans and a SHA-256 integrity digest. A digest is not proof of truth. Max-Cut observations do not establish universal algorithm superiority; bounded SAT experiments do not settle P vs NP.

## Philosophical adversarial review

Apply six structured critique lenses to a dialectical case: Freudian-inspired motivated-reasoning audit, Kantian epistemic limits, Nietzschean genealogy and values, Socratic questioning, Popperian falsifiability, and Humean scrutiny of induction and causation.

```bash
hv5-philosophical-critique path/to/case.json
hv5-philosophical-critique path/to/case.json \
  --lens freudian --lens kantian --lens nietzschean \
  --output research/dialectics/philosophical-review.json

# Deterministic contract test of all six lenses and safety boundaries
hv5-philosophical-critique --self-test \
  --output research/dialectics/philosophical-self-test.json
```

These are question-generating frameworks, not impersonations of historical philosophers or automated verdicts. In particular, the Freudian-inspired lens is not clinical and must not diagnose people or infer private unconscious motives. A question is not a finding; every suspected flaw requires evidence and review. See [Philosophical Adversarial Review](docs/PHILOSOPHICAL_CRITIQUE.md).


## Integrated owner-controlled research cycle

The integrated research runner composes the module registry, provenance-aware knowledge records, hypothesis planning, dialectical analysis, philosophical critique, counterfactual comparison, and optional bounded experiments. It requires the local owner-control latch to be explicitly resumed; reports remain local and append-only.

See [Integrated Research Cycle](docs/INTEGRATED_RESEARCH_CYCLE.md) and [Owner-Controlled Autonomous Research](docs/OWNER_CONTROLLED_AUTONOMOUS_RESEARCH.md).

```bash
hv5-control init  # one-time setup; save the owner token securely
export HV5_OWNER_TOKEN='...'
hv5-control resume
hv5-integrated-research request.json
hv5-integrated-research request.json --run-experiments  # explicit finite experiments
hv5-control stop
```

This is an experimental integration. The STOP latch gates the integrated runner and scheduler when explicitly wired; it does not yet preempt every already-running subprocess or provide a GTK/Qt STOP button. Proposed web searches are not executed automatically, and public export remains owner-approved.
