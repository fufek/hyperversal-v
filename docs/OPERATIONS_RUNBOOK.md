# HYPERVERSAL V — Operations Runbook

This runbook covers local development and the current GitHub-based research workflow. It is not a deployment guide for a production service.

## 1. Environment

- Python 3.10 or newer.
- Git and access to the repository.
- pytest via the development extra.
- Network access only for workflows that retrieve external datasets or GitHub resources.
- Fish 3.4+ only for the Fish data runner.

## 2. Install and test

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest
~~~

The test suite is configured under tests/ in pyproject.toml. Record Python version, OS, source commit, and test output when reporting a result.

## 3. Main CLI

~~~bash
python -m hv5 --help
hv5-modules --help
hv5-verify --help
hv5-data --help
hv5-dialectic --help
hv5-dialectic-experiment --help
hv5-philosophical-critique --help
~~~

The command list in PROJECT_DOSSIER.md is a map. The command's own --help output and topic document are authoritative for exact options.

## 4. Reproducible research workflow

1. Select a research question and define a falsifiable outcome.
2. Record source commit, dataset provenance, configuration, seed, and budget.
3. Use a unique output directory or filename. Evidence-writing commands may use exclusive creation; do not reuse an existing path.
4. Run the experiment and retain raw outputs.
5. Run the relevant verifier and tests.
6. Write a summary containing observed result, negative/tied outcomes, limitations, and follow-up falsification.
7. Archive the complete run; do not retain only the favorable summary.

For GraphML and experiment archive usage, see REPRODUCIBLE_RESEARCH.md. For manifest fields, see EXPERIMENT_MANIFEST.md. For the verifier contract, see RESEARCH_VERIFICATION.md.

## 5. Dialectical experiment example

~~~bash
hv5-dialectic-experiment --track all --seed 20261226 \
  --maxcut-vertices 10 --maxcut-instances 4 \
  --min-pigeons 2 --max-pigeons 7 \
  --output research/dialectics/experiment-20261226.json
~~~

Use a fresh output path for each run. The Max-Cut result is a finite heuristic comparison against exact enumeration on bounded instances. The pigeonhole SAT result is a finite solver classification check. Neither track establishes a general theorem.

## 6. World Bank data example

~~~bash
hv5-data countries
hv5-data fetch --indicator SP.POP.TOTL --countries POL,DEU,JPN \
  --from-year 2000 --to-year 2025 \
  --output research/data/population-2026.json
hv5-data verify research/data/population-2026.json
~~~

The source response companion file must be retained with the report. Verification checks the saved source bytes and supported data structure, not the truth of the measurements. See GLOBAL_DATA_VERIFICATION.md.

## 7. GitHub Actions operations

For every workflow run, inspect:
- workflow name and file;
- trigger event and ref;
- exact source commit SHA;
- job and step conclusions;
- test counts and experiment output;
- artifact name, digest, and expiry;
- generated branch and pull request, if any.

A successful workflow is scoped to the steps it actually ran. A green unrelated CI job does not validate a separate workflow. Some automation creates a branch or pull request for owner review; no generated change is self-approved or self-merged.

### Repository SHA-256 object format

The repository uses SHA-256 object identifiers. If a Git client or checkout action reports a mismatched SHA-1/SHA-256 object format, do not rewrite the repository format. Use a compatible Git client or the documented GitHub API source-archive method used by supported workflows.

## 8. Failure handling

- **Test failure:** preserve logs, identify the first failing assertion, reproduce on the same commit, and fix on an isolated branch.
- **Missing artifact:** inspect the upload step, artifact path, permissions, retention, and workflow conclusion. Do not claim a result was archived until an artifact exists.
- **External API failure:** record provider, request, status, retrieval time, and retry outcome. Do not silently substitute another provider.
- **Digest mismatch:** stop interpretation, preserve original files, and investigate source/manifest changes.
- **Unsupported track:** report it as not implemented or blocked; do not fabricate a placeholder result.
- **Workflow not triggered:** inspect the event/ref and workflow file availability. GitHub documents event-specific trigger rules; workflow_dispatch availability has default-branch constraints.

## 9. Operational safety

- Never put credentials or tokens in source, reports, issues, or logs.
- Prefer read-only workflow permissions unless a specific reviewed step requires more.
- Set explicit timeout, concurrency, and resource limits.
- Do not execute arbitrary generated source code.
- Do not let automation merge, release, deploy, spend money, or contact third parties without explicit owner approval.
- Keep STOP available and fail closed on invalid state.

## 10. Incident record template

For a failed or anomalous run, record:
- UTC timestamp and run URL/ID;
- repository, branch, commit SHA;
- workflow/job/step;
- exact command and configuration;
- expected versus observed behavior;
- logs and artifact references;
- impact and data-integrity status;
- containment action;
- root cause and corrective change;
- verification of the fix.
