# Grimoria authenticated agent economy

**Status:** authenticated service-boundary experiment; no live agents or balances activated.  
**Currency:** internal GRT only; no external monetary value, blockchain, wallet, or cash-out.

## Why this layer exists

The earlier pilot accepted caller-supplied strings such as `agent:researcher` and `human:owner`. Those labels are not authentication. This layer introduces per-actor credentials, replay protection, immutable task expectations, and verification of actual GitHub Actions runs.

## Identity protocol

- Each agent and human approver has a distinct random secret of at least 32 bytes.
- Secrets are supplied out-of-band as base64url values in `GRIMORIA_AGENT_SECRETS_JSON` and `GRIMORIA_HUMAN_SECRETS_JSON`; load them with `ActorAuthenticator.from_environment(...)`.
- Each JSON value maps a stable actor ID to a distinct random secret of at least 32 bytes. Never commit these values or store them in SQLite.
- Each action carries a short-lived HMAC-SHA256 token with actor ID, role, issue time, and unique nonce.
- Tokens are one-use; consumed nonces are stored append-only to prevent replay.
- Agent and human roles are separate. A caller cannot choose an arbitrary actor ID.
- This is service-level authentication, not an operating-system sandbox. Do not give the verifier's complete secret registry to any agent process.

## CI evidence protocol

- A human creates a task with an allow-listed repository and exact full commit SHA.
- The assigned agent submits a GitHub Actions run ID.
- The verifier calls GitHub's Actions API with a read-only token and checks repository, same-repository `push` event, allow-listed workflow ID, completed status, successful conclusion, and exact head SHA. Pull-request runs and fork-originated runs cannot authorize rewards.
- The verified run URL, workflow ID, and commit SHA are recorded as submission evidence.
- The run is re-verified before reward approval.

## Reward protocol

1. Human-authenticated task creation and assignment.
2. Agent-authenticated submission with verified CI evidence.
3. Independent agent review; self-review is rejected.
4. Human-authenticated reward approval.
5. Existing double-entry GRT ledger enforces idempotency and cumulative per-task cap.

No background agents, scheduler, automatic task market, or automatic issuance are enabled. The service facade is not deployed by this PR; secrets, a read-only GitHub token, and a trusted runtime still need to be provisioned.

## Required deployment configuration

- Per-agent secrets and per-human-approver secrets (minimum 32 random bytes each).
- Read-only GitHub token limited to Actions metadata for the selected repository, supplied to `GitHubActionsEvidenceVerifier` at runtime.
- An explicit `allowed_workflows` mapping from full repository name to approved numeric GitHub Actions workflow IDs.
- Explicit allow-list mapping repository → approved workflow IDs.
- Persistent, backed-up SQLite database with filesystem access restricted to the service.
- A trusted host that authenticates requests and does not expose all secrets to agent workers.

## Acceptance criteria

- Invalid signatures, wrong roles, expired tokens, unknown actors, and replayed nonces are rejected.
- Task repository and commit expectation are immutable.
- Non-success, wrong-repository, unapproved-workflow, or wrong-commit CI runs cannot be submitted or rewarded.
- Only the assigned authenticated agent can submit.
- Independent review and separate human approval are mandatory.
- No live token issuance occurs in tests or CI.
