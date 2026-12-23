# HYPERVERSAL V

> **EXPERIMENTAL RESEARCH PROTOTYPE — NOT A STABLE RELEASE.** HYPERVERSAL Desktop is an ongoing software and scientific experiment. The Qt/GTK interfaces, Rust integration, and experiment launcher are under active development; compatibility, performance, and results have not yet been independently validated across environments. Use only for evaluation and reproducible research, inspect the archived configuration and evidence, and do not rely on outputs as proof of a theorem or as production-grade conclusions. This branch is a public pull request, not a released or merged build.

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

See [Research Artifact Verification](docs/RESEARCH_VERIFICATION.md),\n[Reproducible Research](docs/REPRODUCIBLE_RESEARCH.md),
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


## Native Rust desktop applications

HYPERVERSAL provides **experimental, pre-release** native Qt Quick and GTK 4 desktop frontends in Rust. Both frontends share a core and can launch the seeded Max-Cut exact-reference research study, archiving per-instance results and SHA-256 provenance under `research/desktop-experiments/`. This is a research prototype, not a stable application or a validated scientific result. See [desktop build and experiment instructions](desktop/README.md).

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

The wizard installs the project into \`.venv\`, prompts for global/region/country selection, indicator, years and output path, then fetches and verifies the report in one run. For non-interactive use:

    fish scripts/hv5-data.fish run --indicator SP.POP.TOTL --countries all --from-year 2020 --to-year 2025 --output research/data/world-population.json

The script also provides \`countries\`, \`fetch\`, and \`verify\` subcommands. See \`scripts/hv5-data.fish\`.
