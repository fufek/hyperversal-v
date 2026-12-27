# Scheduler 72-hour gate: operational dry-run evidence

**Verdict: PASS — limited to the interval gate and dry-run safety path.**

## Run identity

- Repository: `fufek/hyperversal-v`
- GitHub Actions run: [52040203294](https://github.com/fufek/hyperversal-v/actions/runs/52040203294)
- Event: `push`
- Branch: `experiment/workflow-security-hardening`
- Tested commit: `c3eedecbcd1c7379cbab1195fce5cc2d51d14d57e24735fecb1f3621b68b745d`
- Workflow: three-day research scheduler

## Observed evidence

1. **The real `interval-gate` job ran successfully.** Its log records that the helper was fetched through the GitHub Contents API (without Git checkout), and that the artifact list was retrieved using the paginated Actions API.
2. **The gate decision was `due=true`.** The runtime log states: `No unexpired success marker; allowing initial experiment.` The dry-run summary independently reports `DUE: true` and: `The 72-hour gate would allow a research run.`
3. **Dry-run protection was active.** The runtime log says: `Dry-run forced for experimental branch push.` The summary reports: `dry_run=true` and `Dry-run mode: research and publication are disabled.`
4. **Research and publication did not start.** The jobs `resolve-source`, `reproducible-research`, and `publish-report` were skipped. The `dry-run-summary` job completed successfully.
5. **No completion marker was produced by this run.** The run's artifact listing was empty.
6. **No research-result report or new research PR was produced by this run.** Existing PRs with the recurring research-results title were checked and predated this run.
7. **Protected repository state remained unchanged.** PR #134 remained open and Draft, with `merged=false`. The `main` ref remained at `23fc54149c05b27791dcdd41cad8d033f1f3e7c5c99e3e995b8417dabc90b60b`; no update to `main` was performed.

## Acceptance criteria

| Criterion | Result |
|---|---|
| Actual GitHub Actions log for `interval-gate` | PASS |
| Runtime `due=true/false` decision consistent with artifact metadata | PASS — no unexpired marker; `due=true` |
| Research and publishing jobs confirmed not started | PASS — skipped |
| `dry_run=true` active | PASS |
| No research report or new research PR | PASS |
| No completion marker from this run | PASS |
| `main` unchanged and PR #134 unmerged | PASS |

## Scope and limitations

This run verifies the **operational behavior of the 72-hour gate and the dry-run guard** for this specific push-triggered execution.

It does **not** verify:
- execution or scientific correctness of the research pipeline;
- successful generation, validation, or publication of a research report;
- creation of a research-results pull request;
- behavior of a real scheduled run after an actual 72-hour interval.

Those paths were deliberately not executed. This evidence must not be interpreted as proof that the full research-and-publication pipeline works.

## Reproduction pointer

Open the [GitHub Actions run](https://github.com/fufek/hyperversal-v/actions/runs/52040203294) and inspect the `interval-gate` and `dry-run-summary` job logs and the run's jobs/artifacts.

---
Recorded as a limited-scope test result. No merge or change to `main` is authorized by this report.
