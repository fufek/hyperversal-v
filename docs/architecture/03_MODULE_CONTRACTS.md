# HTA-1 Module Contracts

## Contract conventions
Every module publishes purpose, versioned interface, input/output schemas, error model, permissions, resource envelope, audit events, compatibility policy and conformance tests. Modules must not access another module's private storage or bypass its public interface.

## Module catalogue

| Module | Public operations | Prohibited authority |
|---|---|---|
| HV-CORE | schema/version discovery; compatibility checks | no execution or policy override |
| HV-CONSTITUTION | retrieve signed policy; verify policy bundle | no agent-authored policy mutation |
| HV-IDENTITY | verify identity; inspect certificate status; sign permitted envelopes | no key export or self-assigned trust |
| HV-GOVERNANCE | evaluate operation; record approval; append audit event | cannot approve on behalf of owner |
| HV-MIND | propose plan; explain rationale; generate hypotheses | no privileged side effects |
| HV-RESEARCH | submit bounded task; inspect run; export artifact | no unbounded execution |
| HV-MEMORY | store immutable artifact; retrieve by digest; index derived view | no evidence overwrite |
| HV-NETWORK | enqueue; receive; acknowledge; quarantine message | no execution of payload |
| HV-COORDINATION | propose assignment; report lease; reconcile task state | cannot override local admission |
| HV-RESOURCES | reserve; account; release; report quota | cannot exceed signed budget |
| HV-EVOLUTION | submit change proposal; run validation; produce release candidate | no self-merge, publish or deploy |
| HV-SIMULATION | configure deterministic scenario; run fault model; export trace | no production side effects |

## Common operation envelope
Every operation is evaluated against authenticated principal, action, target resource, requested scope, policy/schema versions, resource budget, expiry/deadline, approval reference where required, idempotency key and correlation ID.

## Common result
A result carries status (accepted, rejected, deferred or failed), stable error code, explanation, operation ID, policy version, audit reference and optional artifact digest. A transport acknowledgment is not execution authorization.

## Illustrative interfaces
The following are design-level interfaces, not existing implementations:

- PolicyEngine.evaluate(OperationRequest) → PolicyDecision
- EvidenceStore.put_immutable(ResearchArtifact) → ArtifactReceipt
- EvidenceStore.get_by_digest(digest) → ResearchArtifact
- NodeRuntime.manifest() → NodeManifest
- NodeRuntime.status() → NodeStatus
- NodeRuntime.submit_task(ResearchTask) → TaskReceipt
- NodeRuntime.stop(reason) → StopReceipt

## Error handling
Use typed errors: invalid schema, unauthenticated, unauthorized, stale policy, revoked identity, quota exceeded, duplicate, expired, integrity failure, unavailable dependency and internal failure. Never silently downgrade security checks.

## Compatibility
Use explicit major/minor schema versions. Unknown major versions are rejected. Unknown optional fields may be ignored only when explicitly permitted. Breaking changes require migration documentation and compatibility tests.
