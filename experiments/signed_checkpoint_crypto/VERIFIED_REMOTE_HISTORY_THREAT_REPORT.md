# Verified remote checkpoint history — experimental threat report

## Scope and evidence status

This branch is an isolated experiment based on the Ed25519/JCS prototype. It does not integrate with ResearchMemory or AnnotationHistory, migrate data, generate/deploy keys, or change main. No CI success is claimed in this report until a run for this branch is observed and its logs inspected.

## Implemented in this branch

- Fetches one recursive Git tree pinned to a full commit SHA, then fetches each checkpoint blob by its Git object ID.
- Rejects truncated tree responses, malformed paths, duplicate sequence numbers, gaps, missing records, oversized responses/blobs and a chain shorter than the retained witness.
- Parses strict JSON envelopes and verifies Ed25519 signatures against one explicitly supplied trusted public key.
- Checks session identity, sequence, predecessor record hash, increasing event_count, and constant key identity (key rotation is intentionally unsupported).
- Requires a caller-supplied independently trusted witness and confirms that the remote chain contains its exact sequence/hash.
- Recovery rejects plain mappings and requires a VerifiedRemoteHistory object; it checks old, candidate and offline witnesses against the verified history, and requires remote head to equal the candidate before modifying local state.
- The GitHub API source is injectable, enabling deterministic positive and adversarial tests without claiming that a mock is a live GitHub test.

## Threats addressed by the intended verifier

- Silent omission of a sequence in the checkpoint directory.
- Sequence reorder, duplicate sequence, session substitution, implicit key change, predecessor mismatch and signature tampering.
- Truncated remote history below an independently retained witness.
- Accidental use of a plain dictionary as recovery evidence.

## Important limits / open review items

- A Python object type is not a cryptographic capability against hostile code in the same interpreter. The VerifiedRemoteHistory class is an API guard against accidental/untyped caller input, not a sandbox boundary. A production design should keep verifier and recovery behind a narrow trusted module/process boundary.
- The trusted witness and trusted public key must be provisioned independently. Trust-on-first-use and key rotation are not implemented here.
- The source trusts the supplied commit SHA as the selected snapshot. The caller must obtain and retain that SHA through its trusted policy; GitHub admins can rewrite refs and delete objects. A commit-pinned tree prevents a moving-ref race, not malicious selection of an old commit.
- GitHub API availability, authentication/rate limits, pagination limits, malicious API responses, and real repository behavior are not tested by the mock suite. The tree endpoint's explicit `truncated=false` is required; very large trees fail closed.
- The verifier uses one key for the complete history. Signed key transitions need a separately audited epoch-transition protocol.
- Recovery still relies on local POSIX filesystem and advisory-lock assumptions. `durable_witness.write` remains a low-level single-writer primitive; direct callers can bypass the lock wrapper. A production facade must close this bypass.
- Physical power loss, kernel panic, storage faults, filesystem recovery, hostile local users, lock-file attacks, distributed filesystems and simultaneous rollback of all witnesses remain untested.
- Ed25519/JCS selected RFC vectors are not a complete independent implementation interoperability test. No second implementation or fuzz campaign has been run.
- No live GitHub API integration test has been performed.

## Required tests before any integration decision

1. Positive source tests using real Ed25519 signatures and a controlled GitHub API response fixture.
2. Negative tests for absent records, gaps, duplicate paths, wrong session, wrong key, invalid signature, broken predecessor, truncated tree and history shorter than the trusted witness.
3. Recovery tests proving that a plain mapping is rejected and that only a verified chain ending at the candidate can authorize recovery.
4. CI across supported Python versions, with full logs inspected.
5. Independent Ed25519/JCS implementation vectors and a separately scoped filesystem fault campaign.

## Decision

Prototype only. Do not integrate. Passing mocked-source tests would establish verifier logic against the fixture, not GitHub authenticity/availability or physical durability. Keep main, PR #149 and existing Grimoria memory unchanged.
