# HTA-1 Failure Model and Recovery

## Assumptions
Nodes, links, coordinators, storage devices and software versions can fail independently. Messages may be delayed, duplicated, reordered or lost. Clocks may drift. Data may be corrupted. An authenticated node may still behave incorrectly.

## Failure behavior

| Failure | Required behavior |
|---|---|
| Coordinator unavailable | Continue already-authorized local tasks; queue coordination messages |
| Network partition | Preserve local policy; queue signed artifacts; no new privileges |
| Duplicate message | Deduplicate or execute idempotently |
| Invalid signature/schema | Reject or quarantine; audit |
| Stale policy/revocation state | Deny privileged actions; allow only explicitly permitted offline work |
| Resource exhaustion | Stop admission; checkpoint/terminate bounded tasks safely |
| Evidence digest mismatch | Quarantine artifact; preserve forensic metadata |
| Node compromise suspected | Revoke/quarantine, rotate credentials, investigate |
| Conflicting knowledge claims | Preserve both versions; request validation |
| Partial upgrade | Keep compatibility boundary; rollback or isolate incompatible node |

## Recovery
Contain → preserve logs/evidence → identify affected identities and artifacts → revoke/rotate as needed → restore from verified backup → validate software and policy → start quarantined → run conformance checks → approve limited reactivation.

## Partition reconciliation
Immutable artifacts merge by digest; derived indexes can be rebuilt; concurrent task state uses explicit lease/idempotency rules; trust and authorization conflicts use conservative policy resolution. Never apply generic last-write-wins to security state.

## Resilience testing
Simulate crashes, coordinator loss, delayed links, message duplication/reordering, clock skew, disk-full conditions, corrupted artifacts, key revocation during partition and incompatible schema versions. Record deterministic seeds and traces.
