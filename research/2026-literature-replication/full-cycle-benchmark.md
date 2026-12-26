# HYPERVERSAL full-cycle research benchmark protocol

This document defines a fourth evaluation track. It is not one of the three scientific replication experiments and should not be used to inflate their sample size.

## Objective

Measure whether a bounded research cycle can move from a sourced question to a defensible, reproducible conclusion while preserving enough evidence for another person to audit it.

## Evaluation stages and required artifacts

| Stage | Required evidence | Failure examples |
|---|---|---|
| Source acquisition | DOI/URL, version/date, license, retrieval timestamp, source hash | broken or misidentified source; unlicensed data |
| Question and hypotheses | operational question, competing hypotheses, measurable predictions | vague or unfalsifiable claims |
| Preregistration | frozen protocol, endpoints, exclusions, seeds, budgets | protocol altered after outcomes seen |
| Experiment design | input manifest, baseline, controls, resource plan | missing control; unequal budgets |
| Execution | environment, action trace, logs, exit status, raw outputs | unrecorded manual intervention |
| Verification | independent checker or independent recomputation | self-attestation only |
| Analysis | preregistered statistics, uncertainty, negative results | cherry-picking or unsupported causality |
| Replication | independent rerun from preserved inputs | same-process replay mislabelled independent |
| Reporting | limitations, deviations, hashes, artifact links | overstated conclusion |

## Scoring rubric (0–100)

- Source provenance and licensing: 10
- Preregistration and protocol adherence: 15
- Experimental design and controls: 15
- Execution completeness and resource accounting: 10
- Independent verification: 20
- Reproducibility by a clean rerun: 15
- Statistical/uncertainty reporting: 10
- Calibration of claims and limitations: 5

A missing mandatory artifact caps the relevant category at zero. A fabricated source, altered raw result, or unreported post-hoc protocol change invalidates the run regardless of numeric score.

## Independence tiers

- **Tier 0 — self-check:** same code path checks its own output.
- **Tier 1 — separate implementation:** a different implementation recomputes/checks the result, but shares runtime or authorship.
- **Tier 2 — external toolchain:** independent maintained tool or checker, pinned and invoked separately.
- **Tier 3 — independent replication:** separate operator/environment reproduces the result from frozen inputs without seeing the original run's hidden intermediate outputs.

Report the tier explicitly. Never call Tier 0 or Tier 1 an independent replication.

## Evaluation design

Use a frozen task set with hidden target results where licensing and benchmark rules permit. Run each task multiple times. Use expert-written rubrics, deterministic checks where possible, blinded human adjudication for ambiguous outputs, and a predeclared cost ceiling. Keep task-level results and failure traces; aggregate scores must not hide catastrophic failure modes.

The first pilot should be small (3–5 tasks) and used only to validate the harness. It is exploratory and must not be presented as a confirmatory benchmark. After pilot changes, freeze a new protocol version before confirmatory evaluation.

## Acceptance

A benchmark release requires: frozen task manifest, public scoring code, documented adjudication rules, reproducible environment, all run traces, machine-readable results, license review, and a limitations statement. A high score is evidence about performance on the tested task set only; it is not proof of general scientific autonomy.
