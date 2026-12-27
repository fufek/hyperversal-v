# Grimoria local worker runtime

Status: experimental, local-only worker prototype. No agent process is currently
running unattended and no customer work or payment is implied by these files.

## Worker actions

Task instructions are strict JSON, not shell commands or Python source.

### 1. Repository snapshot

```json
{"action":"repository_snapshot","max_files":5000}
```

Creates a deterministic inventory of tracked files in the exact pinned commit:
path, byte count, SHA-256, extension distribution and lexical TODO/FIXME/XXX
counts. It does not copy source contents into the report.

### 2. Python static review

```json
{"action":"python_static_review","max_files":5000}
```

Parses tracked Python files with Python's AST without executing them. It reports
syntax errors and review leads for dynamic `eval/exec`, `os.system`,
`subprocess(..., shell=True)`, bare `except`, and credential-shaped literals.
Credential values are never reproduced. Findings are heuristics, not proof of
a vulnerability or a security certification.

## Local execution

Requirements: Python 3.10+ and Git. No Docker, CUDA, cloud server or external
LLM is required. The worker uses the existing SQLite database and authenticated
agent service.

Bootstrap a private local prototype credential file and load it:

```bash
PYTHONPATH=. python deploy/grimoria/local_credentials.py init
source ~/.config/grimoria/credentials.env
```

The helper creates a mode-0600 file and refuses to overwrite an existing one.
Mint a fresh one-use token immediately before each authenticated command:

```bash
export GRIMORIA_AGENT_TOKEN="$(PYTHONPATH=. python deploy/grimoria/local_credentials.py token --role agent --actor-id agent:local-worker)"
```

For a human-only action such as dispatch, mint a separate token with
`--role human_approver --actor-id local-operator`. Do not reuse tokens; each
nonce is consumed once.

The local process needs:
- `GRIMORIA_AGENT_SECRETS_JSON` and `GRIMORIA_HUMAN_SECRETS_JSON` in the
  base64url-encoded format accepted by `ActorAuthenticator.from_environment`;
- `GRIMORIA_AGENT_TOKEN`: a fresh one-use token for each authenticated action;
- `GRIMORIA_ALLOWED_REPOSITORIES_JSON`, for example
  `["fufek/hyperversal-v"]`;
- for submission only, `GRIMORIA_GITHUB_TOKEN` and
  `GRIMORIA_ALLOWED_WORKFLOWS_JSON` containing the exact approved workflow IDs.

Never put credentials in the repository, task instructions, report files or
shell history. Use a private local environment file with restrictive permissions.
The local prototype stores both agent and human verifier secrets on the same
machine, so it does not provide strong separation between operator and worker.
Use separate credential holders before exposing it to remote agents.

Before running a task, check out the exact expected commit in the local clone.
The worker refuses a mismatched HEAD, a different GitHub origin, or modified
tracked files. It does not switch branches or change the checkout itself.

Example:

```bash
export GRIMORIA_ALLOWED_REPOSITORIES_JSON='["fufek/hyperversal-v"]'
export GRIMORIA_AGENT_TOKEN='<fresh one-use agent token>'
PYTHONPATH=. python deploy/grimoria/worker.py \
  --database ./data/grimoria/grt.sqlite3 \
  --repository-path . \
  --reports ../grimoria-reports \
  run --task-id TASK-001
```

The worker writes a JSON report and a human-readable Markdown summary outside
the repository. Both files are written atomically and their SHA-256 digests are
returned by the CLI. To submit, use a *different fresh* one-use agent
token, a successful allow-listed GitHub Actions run on the exact pinned commit,
and the report file:

```bash
export GRIMORIA_AGENT_TOKEN='<another fresh one-use agent token>'
export GRIMORIA_GITHUB_TOKEN='<read-only GitHub token>'
export GRIMORIA_ALLOWED_WORKFLOWS_JSON='{"fufek/hyperversal-v":[12345678]}'
PYTHONPATH=. python deploy/grimoria/worker.py \
  --database ./data/grimoria/grt.sqlite3 \
  --repository-path . \
  --reports ../grimoria-reports \
  submit --task-id TASK-001 --submission-id SUB-001 \
  --ci-run-id 123456789 --report ../grimoria-reports/TASK-001.REPORT_HASH.json
```

Replace placeholders with actual IDs and the exact report filename. Workflow IDs
must be obtained from the repository's approved Actions workflows; do not guess.

## Integrity and limits

- Only assigned tasks are obtained from the authenticated agent inbox.
- Only two built-in handlers are enabled; arbitrary task-supplied commands/code
  are rejected.
- The worker verifies repository allow-list, GitHub origin, exact commit and
  clean tracked worktree before reading the commit tree.
- File count, individual blob size, total bytes and report size are bounded.
- Reports contain hashes and findings, not source file contents.
- Submission binds both the JSON report and Markdown summary SHA-256 into the evidence references and separately
  verifies the exact successful GitHub Actions run.
- A successful CI run is provenance, not proof that the report's conclusions are
  correct. Independent review remains mandatory.
- The worker does not approve rewards, issue GRT, release escrow or accept money.
- The initial Python static review is a modest review aid, not a penetration test,
  legal/compliance review, or guarantee of security.

## Tests

`tests/test_grimoria_worker_runtime.py` covers pinned-commit verification,
dirty-tree rejection, strict action allow-list, no arbitrary command execution,
report digest binding, source/commit mismatch rejection, static AST findings,
and credential-value redaction.
