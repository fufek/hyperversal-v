# GitHub Autonomous Evolution

This feature adds an opt-in/manual and weekly GitHub Actions cycle.

## What happens

1. The workflow downloads the source archive through the GitHub API (it does not
   use git checkout, avoiding the repository's SHA-256 object-format incompatibility).
2. It installs the project and runs the full test suite.
3. It runs a bounded, seeded evolutionary search with a fixed 80-evaluation budget.
4. It records an immutable run history, a promoted demo profile (only if the
   independent confirmation and quality gate pass), and a machine-readable report.
5. It creates a branch and Pull Request containing those records for human review.

## Important scope boundary

The current evaluator is a synthetic two-parameter quadratic demonstration.
It validates the end-to-end automation and audit trail; it is not a real HV5
scientific benchmark and does not evolve Python source code. The workflow does
not edit application source, merge its own PR, publish a release, or deploy
anything. A human must review and merge every generated PR.

## Triggering

- Pushes to the integration branch `feature/github-autonomous-evolution` run an end-to-end integration cycle. The workflow publishes a dedicated results branch and attempts to open a PR against `feature/reproducible-research-core`.
- Manual: Actions → Autonomous Evolution → Run workflow.
- Scheduled: once weekly (Monday at 04:23 UTC).
- The run has a 15-minute timeout, an 80-call search budget, and serialized
  concurrency. GitHub token permissions are limited to repository contents and
  pull requests.

## Repository permission required for automatic PR creation

The workflow token has `contents: write` and `pull-requests: write`, but GitHub also enforces a repository-level Actions policy. If the run reports that Actions is not permitted to create PRs, enable **Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and approve pull requests**. Until then, each run still publishes its report/profile/history branch; a maintainer can open the review PR manually.

## Next engineering gate

Replace the demonstration evaluator only with reviewed, deterministic adapters
for actual HV5 problem families. Each adapter must define objective direction,
held-out confirmation data/seeds, resource limits, and regression/security
quality gates before it can promote a production profile.
