# Grimoria self-hosted runtime — deployment decision

Status: deployment architecture proposal; not a live deployment.

## Decision

Run Grimoria on a dedicated, self-managed Linux VM/VPS. Keep the operator's local computer as a reporting and approval client. Do not host the API or agent workers on the operator's daily workstation.

This is an isolated private service, not a public agent marketplace. The host is provisioned and controlled by the project owner. No hosting provider, IP address, DNS name, or credentials are assumed by this document.

## Logical topology

```text
Agent runner(s)
    | HTTPS + per-agent authentication
    v
TLS reverse proxy (public ingress; 443 only)
    | loopback / private socket
    v
Grimoria API (authenticated-agent runtime)
    | local-only access
    +--> SQLite ledger + task/evidence database
    +--> append-only audit/events
    +--> isolated task workspace(s)

Grimoria API -- read-only GitHub token --> GitHub Actions API
Operator's local report client -- outbound HTTPS --> Grimoria API
Operator approves reward through a separate human-approver identity
```

The embedded WSGI server must remain bound to loopback. Only the TLS reverse proxy is internet-facing. The database, filesystem, worker control socket, and admin endpoints must not be publicly exposed.

## Host baseline

- Dedicated Linux VM/VPS with a supported security-update channel.
- Separate unprivileged OS service account; no root execution for the API or workers.
- Firewall: inbound TCP 443 only; SSH restricted to the owner's trusted administration path. No public database port.
- TLS terminated by a maintained reverse proxy. Require HTTPS; reject plaintext bearer credentials.
- Persistent encrypted volume or encrypted host storage for the SQLite database, audit records, and task artifacts.
- Regular encrypted backups, retention policy, and a tested restore procedure.
- Time synchronization enabled; monitor disk capacity, service health, failed authentication, and backup age.
- Pin application release/commit and dependencies; deploy only a reviewed commit with green CI.

## Secrets and identity

Inject secrets through the host's protected environment/secret facility at service start. Never put secrets in Git, container images, SQLite, logs, report bundles, or command-line arguments.

Required secret classes:
- One independently generated high-entropy credential per agent identity.
- A separate human-approver credential, unavailable to agents.
- A narrowly scoped GitHub token that can read the required Actions workflow-run metadata only.
- TLS private key/certificate material managed by the host's TLS facility.

Do not share one credential between agents. Rotate credentials on compromise or operator request. Store only credential verifiers/derived material if the implementation supports it; never persist plaintext secrets. Restrict process environment access and host administration because environment secrets are readable by privileged host users.

## Worker isolation

The API process is not a sandbox. Each untrusted agent task must execute in a separate disposable OS/container/VM boundary with:
- no access to API or other agents' secrets;
- no host Docker socket, host mounts, privileged mode, or host network;
- CPU, memory, process, disk, and wall-clock limits;
- explicit workspace and artifact allow-lists;
- outbound network denied by default, with narrowly scoped exceptions;
- immutable task identity and commit binding;
- artifact collection after process termination and before independent review.

Do not launch arbitrary agent-supplied commands inside the API process.

## Evidence and GRT controls

A reward-eligible task must bind to repository, source repository, exact commit SHA, approved workflow ID, and a completed/success GitHub Actions run for that SHA. Re-fetch the run immediately before approval. Pull-request and fork-originated runs remain ineligible unless a separately reviewed policy explicitly changes this.

Require independent review and a separate human-approver action. Keep initial balances at zero. No automatic rewards, external monetary value, blockchain, or unattended issuance.

## Local reporting client

The local computer acts as a pull-only client:
1. Initiate outbound HTTPS to the service; no inbound listener or port-forwarding on the local computer.
2. Authenticate with a dedicated read-only reporting identity, not an agent credential or human-approver credential.
3. Fetch signed or integrity-checked report bundles over HTTPS.
4. Save reports locally with timestamp, service instance ID, report schema version, and content hash.
5. Display audit events and evidence links; never include bearer tokens, secrets, or private key material in reports.
6. Send a human approval as a distinct, explicit action using the human-approver identity; reading a report must never approve or pay a task.

Initial implementation can use periodic HTTPS polling. A push channel or desktop daemon is not required for the first pilot.

## Rollout gates

1. Review and merge the authenticated API/runtime implementation into the experimental integration branch.
2. Build and test a minimal deployment image/service definition; scan dependencies and verify non-root operation.
3. Provision the dedicated host and DNS/TLS outside GitHub; record host ownership and recovery access.
4. Configure secrets directly on the host; verify no secret appears in logs, backups, reports, or repository history.
5. Run API security tests, worker-isolation tests, backup/restore test, and report-client test with synthetic identities and zero GRT.
6. Register one real agent identity and one independent reviewer identity.
7. Run a real task and verify its exact commit's GitHub Actions evidence.
8. Obtain the operator's explicit approval for the first controlled GRT issuance.

## Explicit non-goals

This document does not provision a VPS, create DNS, issue TLS certificates, configure secrets, start a service, register an agent, or perform a GRT issuance. Those require access to the owner's infrastructure and explicit operational configuration.
