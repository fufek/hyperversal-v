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


## Autonomous module registry

Inspect the independently managed program units and their dependency contracts:

```bash
hv5-modules
hv5-modules --json
hv5-modules --unit A14
hv5-modules --validate-report path/to/unit-report.json
```

See [the module autonomy map](docs/MODULE_AUTONOMY_MAP.md) for the full decomposition and acceptance criteria. The registry is declarative and does not execute modules dynamically.
