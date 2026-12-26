# Live GitHub Actions verification and GRT dashboard

Experimental implementation on `experiment/grimoria-self-hosted-runtime`.
GRT is still an internal accounting unit with no external monetary value.
This work does not execute an issuance transaction.

## Live authenticated GitHub Actions metadata

`hv5.grimoria_github_actions.GitHubActionsClient` reads:
- the exact workflow run by repository and run ID,
- repository, run ID, workflow ID, event, branch, status, conclusion and head SHA,
- artifact IDs/names/expiry attached to that exact run.

It uses the GitHub REST API with a token from `GH_TOKEN` or `GITHUB_TOKEN`.
The token is not logged or persisted. Use a fine-grained token limited to this
repository with Actions: read. Do not commit the token to the repository.

Example:
```bash
export GH_TOKEN='[your read-only GitHub token]'
PYTHONPATH=. python - <<'PY'
from hv5.grimoria_github_actions import GitHubActionsClient
client = GitHubActionsClient()
print(client.verified_run("fufek/hyperversal-v", 123456,
                          artifact_name="grimoria-synthetic-report"))
PY
```

## Evidence review CLI

First download the artifact from the exact run in GitHub Actions and extract it
to a local directory. Do not substitute a locally generated report. Then run:

```bash
PYTHONPATH=. python deploy/grimoria/review_reward.py \
  --bundle ./downloaded-artifact \
  --repository fufek/hyperversal-v \
  --run-id 123456 \
  --artifact-name grimoria-synthetic-report \
  --database ./data/grimoria/grt.sqlite3 \
  --order-id ORDER-123 \
  --agent-id agent:researcher \
  --reviewer-id human:reviewer \
  --decision approved \
  --rationale "Independent evidence review completed." \
  --workflow-ids 1234567 \
  --branches experiment/grimoria-self-hosted-runtime
```

The CLI verifies the local bundle using the report verifier, fetches the run and
artifact list live from GitHub, requires exactly one unexpired artifact with the
expected name attached to that run, and records the independent review. The
workflow ID and branch allowlists are explicit operator configuration, not
inferred from untrusted report contents.

The CLI reports an approval ID; settlement is a separate operation and still
requires a human-confirmed call through the reward gate. An Actions token does
not constitute human approval.

Security boundary: the bundle is expected to be downloaded from the named artifact
of the specified run. The CLI confirms the artifact association and validates
the supplied bundle's manifest/checksums, but it does not yet download/extract the
artifact bytes itself. An operator must preserve that exact association during
download. The current reviewer ID is a CLI input; this CLI is an operator tool,
not a remotely exposed authenticated approval service.

## Local read-only dashboard

Start on the local Linux computer:

```bash
PYTHONPATH=. python -m hv5.grimoria_grt_dashboard \
  ./data/grimoria/grt.sqlite3 --serve
```

Open `http://127.0.0.1:8765/`. It refreshes every 15 seconds and displays:
- common treasury balance and cumulative issuance,
- agent balances and escrow,
- open and accepted exchange offers,
- recent ledger transactions,
- ledger/exchange audit summaries.

The server binds only to loopback. It rejects non-loopback bind addresses and
does not provide write endpoints. JSON is available at `/api/snapshot`.

## Actual issuance

No issuance has been performed by this integration. The dashboard reads actual
ledger entries already present in the selected SQLite database; it does not
create balances. A real internal issuance must be a separate, explicitly
confirmed ledger transaction with a named recipient, amount, task/evidence
references, independent approver and idempotency key. Do not use a test fixture
or synthetic CI artifact as issuance evidence.
