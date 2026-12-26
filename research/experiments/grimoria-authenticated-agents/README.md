# Grimoria authenticated agent economy

**Status:** authenticated service-boundary experiment; no live agents or balances activated.  
**Currency:** internal GRT only; no external monetary value, blockchain, wallet, or cash-out.

## What is implemented

- Per-agent and per-human HMAC-SHA256 credentials (minimum 32 bytes), loaded from deployment environment.
- Short-lived one-use actor tokens, role separation, and persistent replay protection.
- Immutable task expectation: allow-listed repository + exact full commit SHA.
- GitHub Actions verification: same-repository `push`, approved workflow ID, completed successful conclusion, exact head SHA.
- HTTP/WSGI adapter for task creation, assignment, authenticated agent task inbox, submission, independent review, human reward approval, and balance reads.
- Task creation stores instructions, repository, and expected commit atomically; an agent inbox returns only tasks assigned to the authenticated agent.
- Request size limits, bearer-token authentication, no-store responses, no credential logging, and generic internal-error responses.
- Built-in development server binds to loopback only.

## HTTP endpoints

| Method | Path | Role |
|---|---|---|
| GET | `/health` | public liveness only |
| POST | `/v1/tasks` | human approver |
| POST | `/v1/tasks/{task_id}/assign` | human approver |
| POST | `/v1/tasks/{task_id}/submissions` | assigned agent |
| POST | `/v1/submissions/{submission_id}/review` | independent agent |
| POST | `/v1/submissions/{submission_id}/approve` | human approver |
| GET | `/v1/agents/me/tasks` | authenticated agent |
| GET | `/v1/balances` | human approver |

All protected routes require `Authorization: Bearer <one-use-actor-token>`. Request bodies are JSON. Tokens are signed client-side with each actor's own secret; the service verifies them against its private registry. There is deliberately no token-minting endpoint.

## Runtime configuration

Required environment variables:

- `GRIMORIA_AGENT_SECRETS_JSON`: JSON map actor ID → base64url secret (32+ random bytes).
- `GRIMORIA_HUMAN_SECRETS_JSON`: JSON map human ID → base64url secret (32+ random bytes).
- `GRIMORIA_GITHUB_READ_TOKEN`: read-only token for Actions metadata.
- `GRIMORIA_ALLOWED_WORKFLOWS_JSON`: JSON map full repository name → list of approved workflow IDs.
- `GRIMORIA_DATABASE_PATH`: persistent SQLite path.
- Optional `GRIMORIA_BIND_HOST` (default `127.0.0.1`) and `GRIMORIA_PORT` (default `8765`).

Run with `python -m hv5.grimoria_agent_http`. The built-in server refuses non-loopback binds. Remote agents require a separately configured TLS reverse proxy, network policy, request authentication, rate limiting, and protected secret provisioning. Do not expose the WSGI development server directly to the internet.

## Security and operational boundaries

- The HTTP service is a trusted boundary. Never mount the full credential registry into an agent worker.
- Agent workers receive only their own secret; human approver secret remains with the operator.
- The server's GitHub token is read-only and never sent to workers.
- Use durable backed-up storage and restrict database permissions to the service.
- No live agents, credentials, initial balances, or issuance are provisioned by this change.
- No scheduler, background workers, autonomous task market, or automatic reward approval.
- The existing Python library remains callable by trusted in-process code; production must isolate it behind this service.
- GRT remains internal-only and non-monetary.

## Acceptance criteria

- Invalid signatures, wrong roles, expired tokens, unknown actors, and replayed nonces are rejected.
- Task repository and commit expectation are immutable.
- Non-success, wrong-repository, unapproved-workflow, PR-event, or wrong-commit CI runs cannot be submitted or rewarded.
- Only the assigned authenticated agent can submit.
- Independent review and separate human approval are mandatory.
- No secrets or live token issuance in tests/CI.
