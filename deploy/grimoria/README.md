# Grimoria local runtime and report delivery — deployment decision

Status: architecture proposal for a no-cost prototype; not a live deployment.

## Decision

Do not require a VPS, paid hosting, a public API, or an always-on server for the prototype.

Use a lightweight local Linux environment as the operator's control, evidence-review, and reporting workspace. Use GitHub Actions as an on-demand execution environment for repository tests and explicitly bounded jobs. Transfer results back as workflow artifacts that the operator downloads to the local machine.

The operator's current machine (8 GB RAM, Intel Core i3 10th generation) is the target for this lightweight workflow. It is not a target for local LLM inference, large models, heavyweight containers, or concurrent autonomous agent fleets.

## Logical topology

```text
Local Linux workstation
  |-- Python standard library / small CLI
  |-- SQLite: local index, report receipts, review decisions
  |-- local evidence and report directory
  |
  | outbound HTTPS; operator starts workflow / downloads artifact
  v
GitHub repository (public)
  |-- GitHub Actions: tests and bounded, reproducible jobs
  |-- workflow artifacts: reports, logs, checksums
  v
Local import + integrity verification
  |-- preserve source run URL, commit SHA, workflow ID
  |-- verify artifact manifest/checksums
  |-- mark imported evidence as CI output, not scientific validation
  v
Human review and explicit approval
```

There is no inbound listener on the workstation, no port forwarding, no public API, and no continuously running service. GitHub Actions runners are temporary workflow execution environments; they are not persistent Grimoria servers, autonomous agents, or an LLM. Any external model/API use is a separate dependency and may incur costs, so it is out of scope unless explicitly approved.

## Local machine baseline

- Linux with Python 3.10+; prefer the Python version already supported by the repository.
- 8 GB RAM and a 10th-generation Intel Core i3 are sufficient for the local control/reporting prototype.
- Use Python's standard-library `sqlite3`, `hashlib`, `json`, `pathlib`, and `argparse` where practical.
- Keep the local database and downloaded reports in a user-owned data directory, outside the Git checkout.
- Keep dependencies small and pinned when third-party packages are necessary.
- Do not require Docker, Kubernetes, a local model server, a GPU, or a background daemon.
- Run one bounded import/validation task at a time; impose file-size and execution limits.

## GitHub Actions execution

- Start workflows manually or through an explicitly reviewed repository event; do not create an always-running polling loop.
- Bind every report to repository, workflow ID, run ID, event type, commit SHA, and completion conclusion.
- Treat pull-request/fork runs as untrusted evidence unless separately reviewed; never treat a green CI result as proof of a scientific claim.
- Upload a machine-readable report manifest and checksums as workflow artifacts.
- Keep secrets out of artifacts and logs. Prefer no secrets for test/report workflows; if a token is required, use the narrowest available permissions.
- Public-repository GitHub Actions standard runners are generally available without runner charges, subject to GitHub's current product terms and any applicable usage restrictions. This does not make external AI inference, third-party APIs, or paid data sources free.
- Artifact retention and availability follow GitHub repository/account settings; the local client must preserve its own verified copy after download.

## Local report import

The first local client can be a small command-line program, not a desktop app or server. It should:

1. Accept a downloaded artifact bundle from a known repository/workflow run.
2. Verify the manifest, file hashes, expected schema version, repository identity, commit SHA, workflow ID, and successful run metadata.
3. Reject path traversal, unexpected files, oversized files, malformed JSON, and hash mismatches.
4. Store the original bundle unchanged and append an import receipt to a local SQLite database.
5. Record provenance: source repository, workflow/run IDs, commit SHA, import time, artifact hashes, and verification outcome.
6. Generate a readable Markdown or JSON summary locally.
7. Keep review status separate from execution status. A passing workflow is not an independent research review.
8. Never issue GRT, approve a reward, or modify a remote branch as a side effect of importing a report.

Repeated import of the same artifact should be idempotent. A conflicting artifact with the same claimed identity but different content must be flagged, not overwritten.

## Local data and security

- Store the local SQLite database and report bundles with user-only filesystem permissions.
- Do not store GitHub tokens, agent credentials, or human-approver secrets in the database, report bundles, command history, or repository.
- Use GitHub's normal authenticated CLI/browser session for artifact retrieval; do not embed credentials in the client.
- The workstation does not expose a network service.
- Back up the local evidence directory if the operator wants durable local retention; a backup is not a substitute for source provenance.
- Imported workflow output remains untrusted data. Parse defensively and never execute scripts found inside an artifact.

## GRT and agent-economy boundary

The existing ledger and authenticated-agent modules remain experimental foundations, not an operating economy. This no-cost prototype does not activate remote agents, create credentials, launch workers, or issue GRT.

Any future GRT issuance still requires:
- a verified task submission tied to an exact commit and qualifying workflow run;
- independent review;
- a separate, explicit human approval;
- a fresh CI verification immediately before issuance;
- a user-approved execution environment and credential plan.

No real issuance, external monetary value, blockchain, unattended rewards, or automatic approval is included.

## Rollout gates

1. Keep this architecture on an experimental branch and review it before integration.
2. Add a minimal local report-import CLI and a documented artifact manifest schema.
3. Test artifact verification with valid, corrupted, duplicate, oversized, and path-traversal fixtures.
4. Add a small GitHub Actions workflow that emits only synthetic test reports.
5. Download one artifact manually and import it on the target Linux machine.
6. Confirm provenance, idempotency, readable reports, and safe failure behavior.
7. Only then consider connecting the importer to the existing research-memory ledger; migration remains dry-run until explicitly approved.
8. Keep all agent activation and GRT issuance disabled until separately authorized and operationally tested.

## Explicit non-goals

This proposal does not provision a VPS, expose an API, install or run an LLM, deploy autonomous agents, configure paid services, migrate the existing research archive, approve rewards, issue GRT, or merge changes to `main`. Those are separate decisions requiring explicit review and approval.
