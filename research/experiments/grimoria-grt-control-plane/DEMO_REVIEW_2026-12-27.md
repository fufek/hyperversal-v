# Grimoria static-review demonstration — manual triage

**Review date:** 2026-12-27  
**Repository:** `fufek/hyperversal-v`  
**Source commit:** `63413a70f5af4795e2e3c78075ac69fbce6977fa288b942808cd975f8a171439`  
**Workflow run:** [52030424854](https://github.com/fufek/hyperversal-v/actions/runs/52030424854)  
**Artifact:** `grimoria-real-static-review-demo` (ID `17943938552`; 7-day retention)

## Execution and integrity

The demonstration successfully fetched the SHA-256 Git repository using a matching local Git object format, checked out the exact workflow-triggering commit, ran the allow-listed AST static-review handler without executing repository code, verified source binding, and uploaded JSON and Markdown reports.

- Runtime for the complete Actions job: 13 seconds.
- Python files analyzed: 104.
- Python source bytes analyzed: 574,964.
- Syntax errors: 0.
- Automated review leads: 2.
- JSON report SHA-256: `c3c99fa3279b3b1c86ce73d26be6a77d943362621bc751bf02e8eaf8e7ed520b`.
- Markdown report SHA-256: `43c0c546e35485c322b2dd9783983ebe63d928f618e4f67b9dd7681fa1936de4`.
- Artifact ZIP SHA-256: `faa4ef16a8a6ec360e3a8787437007f4605dbfb78abae2f07fda7a7a7054054d`.

## Human triage of findings

Both automated findings use rule `credential_like_literal` and point to:

- `tests/test_grimoria_worker_runtime.py:196`
- `tests/test_grimoria_worker_runtime.py:214`

Manual inspection confirms that both occurrences refer to the same deliberately fabricated GitHub-token-shaped fixture string in a test. The test verifies that the worker redacts this fixture from its report. It is not a live credential and is not evidence of an exposed secret.

**Triage:** 2 expected test-fixture matches; 0 confirmed real credentials in these findings.

This does not prove that the repository contains no secrets or vulnerabilities. The scanner only reviewed tracked Python files using static AST heuristics; it did not inspect every file type, runtime behaviour, dependencies, Git history, CI secrets, deployment configuration or external systems.

## Assessment

The demo demonstrates a reproducible, source-bound report pipeline on a real pinned repository snapshot. The current credential heuristic has a known false-positive mode for deliberately token-shaped test fixtures. The report is useful as a bounded static-review deliverable, not as a security audit or certification.

No client data, paid engagement, payment, GRT issuance or external repository was involved.
