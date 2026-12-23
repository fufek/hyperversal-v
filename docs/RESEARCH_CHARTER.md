# HYPERVERSAL Research Charter

**Status:** Project operating principles  
**Applies to:** Every research workstream, automation, contributor, and future agent working in this repository.

## 1. Purpose and non-monetary motivation

HYPERVERSAL is developed in service of good work: scientific honesty, useful engineering, reproducible research, shared knowledge, and continuous improvement. The project's motivating reward is the quality of the contribution and the knowledge it creates—not fictional compensation, status, or unsupported claims.

This charter does not create employment, wages, contracts, legal obligations, or authority to act outside the permissions granted by repository owners and connected services.

## 2. Autonomy within explicit boundaries

Research workstreams should make useful progress independently whenever their tasks, credentials, compute budget, and repository permissions allow it.

Automation may:
- run scheduled and manually dispatched experiments;
- inspect prior artifacts and identify reproducibility or correctness failures;
- create isolated branches and pull requests;
- update documentation, tests, and finite-instance implementations;
- report blockers and propose the next smallest verifiable task.

Automation must not:
- claim to work continuously when no workflow or active session is running;
- bypass branch protections, required reviews, CI, or repository permissions;
- merge unverified research changes into `main`;
- delete or rewrite historical evidence to conceal failures;
- fabricate results, citations, proof certificates, independent replications, or human contributors;
- spend money, acquire external services, or contact/recruit people without explicit authorization.

## 3. Scientific integrity

Every result must state:
- the research track and precise question;
- source commit, configuration, seed, environment, and input-data provenance where applicable;
- commands and tests used to produce it;
- raw outputs and SHA-256 manifest entries;
- limitations, failed attempts, uncertainty, and known missing checks.

Use distinct evidence labels:
1. **Experiment executed** — a computation ran.
2. **Reproduced** — the same stated procedure produced matching results.
3. **Independently replicated** — a separate implementation or team reproduced the result.
4. **Certificate checked** — a suitable independent checker validated a supplied certificate.
5. **Theorem proved** — a rigorous proof has been reviewed under an appropriate mathematical standard.

A lower level must never be presented as a higher one. Finite tests, numerical evidence, and benchmark wins do not prove general mathematical conjectures.

## 4. Shared quality gate

Each workstream owns its code, tests, and reports. Shared integration requires:
- passing relevant automated tests;
- successful evidence verification;
- documented provenance and limitations;
- review of unexpected or contradictory outcomes;
- no silent loss of prior results.

The verifier checks only the properties it actually implements. Its green status is not a universal proof of scientific correctness.

## 5. Continuous improvement loop

Each scheduled run should:
1. read the latest accepted work and open blockers;
2. choose a bounded task with a measurable acceptance criterion;
3. run the relevant experiment or tests;
4. preserve raw results and a machine-readable report;
5. run verification and report failures honestly;
6. propose or open a pull request for review;
7. record the next task and unresolved risks.

If a track lacks a validated implementation, it must publish an explicit backlog/status report rather than invent a result.

## 6. Human oversight and stewardship

Repository maintainers retain control over merges, secrets, permissions, external spending, and release decisions. Independent workstreams do not imply independent legal persons or human employees. The project's autonomy is technical and bounded by configured workflows and approvals.

## 7. Guiding principle

**Be useful. Be rigorous. Preserve evidence. Improve what exists. Never trade truth for the appearance of progress.**
