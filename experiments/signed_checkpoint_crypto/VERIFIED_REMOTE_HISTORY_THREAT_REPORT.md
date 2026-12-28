# Verified remote checkpoint history — experimental threat report

## Scope and evidence status

This is an isolated experiment based on the Ed25519/JCS prototype. It does not integrate with ResearchMemory or AnnotationHistory, migrate data, generate/deploy keys, or change main. CI status must be read from runs for the exact current head; queued or missing runs are not evidence of success.

## Implemented

- Fetches commit metadata and a recursive Git tree pinned to one full commit SHA, then fetches each checkpoint blob by Git object ID.
- Fails closed on a truncated tree response, malformed checkpoint paths, duplicate sequence numbers, gaps, missing first records, oversized responses/blobs, and a chain shorter than the independently retained witness.
- Parses strict JSON envelopes and verifies Ed25519 signatures against one explicitly supplied trusted public key.
- Checks session identity, sequence, predecessor record hash, increasing event_count, and constant key identity. Key rotation is intentionally unsupported.
- Requires an independently trusted witness and confirms the remote chain contains its exact sequence/hash.
- Recovery rejects plain mappings and requires a verifier-issued result. It checks old, candidate and offline witnesses and requires remote head to equal the candidate.
- `durable_witness.write()` now acquires the canonical advisory lock itself. `advance()` and `recover()` use the same lock and the private `_write_unlocked()` primitive while holding it. A regression test verifies a direct public write cannot enter while the lock is held.
- Controlled GitHub API fixtures exercise the verifier using actual Ed25519 signatures.
- An opt-in Actions smoke test makes real GitHub REST requests for the exact workflow commit and its recursive tree. This tests live API read access/tree resolution, not the existence or availability of a deployed signed checkpoint history.
- Added cross-implementation Ed25519 checks using PyNaCl/libsodium alongside the cryptography implementation, and an independent ECMAScript/Node canonicalization cross-check for selected JCS numeric and Unicode cases.

## Test matrix authored

Negative remote-history cases include missing records, sequence gaps, session substitution, key substitution, invalid signatures, truncated trees, and a wrong trusted public key. Recovery tests reject plain mappings and unsealed objects. Existing witness tests cover process contention, process termination before/after rename, restart reconciliation and rollback against an incomplete remote history.

## Trust boundaries and remaining limitations

- The in-process verifier-result marker is an API guard against accidental/untyped caller input, not a security boundary against hostile Python code in the same interpreter. Python introspection and private module symbols can be bypassed. A production design should put verification and recovery behind a narrow trusted process/module boundary with no caller-supplied "verified" object constructor.
- The independently trusted witness and public key must be provisioned outside the GitHub repository. The commit SHA itself must also be selected and retained by trusted policy. A commit-pinned tree prevents moving-ref races but does not prove that the selected commit is the latest legitimate one.
- GitHub administrators can delete data, rewrite refs, or deny access. Signatures do not guarantee availability or freshness. The live smoke test is a limited API connectivity/tree-read check, not an end-to-end live signed-checkpoint retrieval test.
- The recursive Git tree endpoint is not paginated; a truncated response is rejected. Large repository trees may therefore fail closed.
- The verifier uses one key for the whole history; signed key transitions are not implemented.
- `_write_unlocked()` is a private internal primitive and can still be imported by arbitrary Python code. Public `write()` now serializes writers, but this is not protection against malicious same-process code. POSIX advisory locking assumes cooperating processes and a trusted directory.
- Lock-file ownership/mode/link-count hardening, hostile local users, symlinked parent directories and distributed filesystems have not been tested.
- No physical power loss, kernel panic, storage-device fault, filesystem crash recovery, or hardware durability test has been performed.
- Ed25519 cross-checks cover selected vectors/messages with two implementations, not exhaustive fuzzing or formal verification. JCS cross-checks cover selected numeric and Unicode examples, not the complete RFC corpus.
- No production key custody, key rotation/revocation, source-chain recomputation, or Grimoria database integration is implemented.

## Evidence still required

1. Inspect complete dedicated and general CI logs for the exact PR head SHA, including the live GitHub API smoke step.
2. Verify independent Ed25519 and JCS cross-checks actually execute (not skip) in CI.
3. Review a successful live GitHub API smoke run; do not infer live end-to-end checkpoint verification from it.
4. Independent security review of the verifier/recovery process boundary and commit-selection policy.
5. Separate filesystem fault campaign; physical power-loss resistance remains unproven.


## Verified CI evidence — commit 30a22f02164d12bf65838f76fd0c4ebb661c3e40beb54c34e27779124657e9a0

The following results were inspected from GitHub Actions job status and decoded job logs for this exact source commit:

- Dedicated workflow run [52295306807](https://github.com/fufek/hyperversal-v/actions/runs/52295306807): all four Python jobs (3.10, 3.11, 3.12, 3.13) succeeded.
- Each dedicated matrix job ran 33 unit tests successfully (one opt-in live test is skipped during discovery), then ran the separate live API smoke test: 1 test, OK.
- The live API test successfully fetched commit metadata and its recursive tree from GitHub REST API using the exact Actions commit SHA, and confirmed the expected verifier source path exists in that tree. This is live evidence of API read access and commit/tree resolution only; it does not fetch or verify a real published checkpoint sequence.
- Independent Ed25519/libsodium cross-implementation test executed successfully in the unit-test run; independent ECMAScript/Node JCS comparison also executed successfully. Neither was skipped.
- General Python CI run [52295306684](https://github.com/fufek/hyperversal-v/actions/runs/52295306684): all seven jobs succeeded. Python 3.10–3.13 each reported 331 passed and 22 subtests passed; the three manuscript audit jobs also succeeded.
- The previous dedicated run [52290623372](https://github.com/fufek/hyperversal-v/actions/runs/52290623372) failed because the wrong-public-key negative test supplied a witness/key mismatch to the constructor, so validation failed before the verifier was exercised. The test was corrected to assert rejection at trust-configuration time. This was a test-fixture expectation issue, not evidence of a signature-verification bypass.

These results close the CI and limited live API evidence items for this exact commit. They do not establish physical durability, hostile same-interpreter resistance, GitHub service guarantees, availability/freshness, complete production checkpoint retrieval, or integration readiness.

## Decision

Experimental prototype only. Do not integrate. Green CI establishes only the tested software behavior. Mocked source tests establish fixture-level logic; the live smoke test establishes limited GitHub API read access. Neither proves physical durability, latestness, or production trust-boundary security. Keep main, PR #149 and existing Grimoria memory unchanged.


## Verified evidence — commit 7293b425d174816b3615fe83e4feee8b489ab2034efed7a0073b7f71f260a3c6

Inspected complete job statuses and relevant log output for this exact commit:

### Dedicated signed-checkpoint workflow

Run [52295856090](https://github.com/fufek/hyperversal-v/actions/runs/52295856090) completed successfully. All four Python jobs (3.10, 3.11, 3.12, 3.13) succeeded.

Each matrix job:
- ran 35 unit tests; one opt-in live test is skipped during unit discovery by design;
- executed the independent Ed25519/libsodium comparison (the log explicitly reports it as `ok`);
- executed the ECMAScript/Node JCS comparison (the log explicitly reports it as `ok`);
- executed RFC 8032 vectors and local real-Ed25519 remote-chain tests;
- then separately ran the opt-in live GitHub API smoke test, which reported one test and `OK`.

The live test retrieved the exact Actions commit, its recursive tree, the verifier source blob, and verified the Git object ID from the downloaded blob bytes. This is live evidence for commit/tree/blob API reads and Git object identity. It is not evidence that a complete production checkpoint history has been published and retrieved from GitHub.

### General Python CI

Run [52295856071](https://github.com/fufek/hyperversal-v/actions/runs/52295856071) completed with overall conclusion `failure`, but the failure was isolated to the unrelated `ash-mole-page350` external-source job. Its log shows HTTP 500 from the Internet Archive PDF host `dn760005.eu.archive.org` while retrieving the Ashmole 1652 source.

All four general Python matrix jobs succeeded, each reporting 331 passed and 22 subtests passed. The Sloane source-trace and legacy-catalogue jobs also succeeded. The failing Ashmole retrieval produced no report artifact because the download step failed; this is an external retrieval failure, not a Python test failure.

### Interpretation

The dedicated cryptographic, witness, remote-history and live GitHub blob smoke tests are green for this exact commit. The general CI is not fully green because of an external manuscript-source endpoint failure. Do not describe the overall Python CI run as successful.

This evidence does not establish physical power-loss durability, security against hostile code in the same Python interpreter, complete live retrieval of a signed checkpoint sequence, GitHub availability guarantees, or production readiness. No integration or migration was performed.
