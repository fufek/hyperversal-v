# HTA-1 Threat Model

## Assets
Constitution and policy bundles; node identities and private keys; research evidence; source code and build provenance; resource budgets; operator approvals; network messages; audit records; external integrations.

## Trust boundaries
1. Agent/reasoning process ↔ policy enforcement.
2. Workload sandbox ↔ host/runtime.
3. Node ↔ network/relay.
4. Node ↔ coordinator.
5. Evidence store ↔ derived knowledge index.
6. Build pipeline ↔ release artifact.
7. Operator approval channel ↔ automated proposal system.

## Threats and controls

| Threat | Primary controls |
|---|---|
| Prompt/data injection | Treat inputs as untrusted data; tool allowlists; external policy checks |
| Agent privilege escalation | Least privilege; separate policy process; no self-grants |
| Compromised node | Quarantine/revocation; scoped keys; resource isolation |
| Replay or forged message | Signatures, nonces/idempotency, key status, expiry |
| Malicious/faulty coordinator | Local admission control; signed policy; no policy override |
| Evidence tampering | Content digests, signatures, append-only audit, independent copies |
| Supply-chain compromise | Dependency inventory, provenance, pinned builds, review, signed artifacts |
| Runaway workload | Hard quotas, concurrency caps, watchdog and emergency stop |
| Stale trust data | Offline validity bounds; fail closed for privileged actions |
| Collusion/correlated errors | Independent implementations, external verification, diverse sources |

## Residual risks
Signatures do not prove a node is honest. Hashes do not prove evidence is true. Independent implementations may share bugs or assumptions. Offline revocation has unavoidable latency. Resource measurement may be incomplete. Human approval can be mistaken or compromised.

## Security acceptance
Before multi-node operation, test authorization bypass, malformed envelopes, replay, revoked keys, quota escape, sandbox assumptions, evidence corruption and partition recovery. Unit tests are not a security audit.
