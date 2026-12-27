# Signed external checkpoints — protocol, trust model, recovery, and threat model

**Status:** design prototype only; not integrated with `ResearchMemory` or `AnnotationHistory`.
**Parent:** checkpoint prototype PR #148.
**Decision under evaluation:** Ed25519 signatures made locally with a private key kept outside the repository and Grimoria database; GitHub stores signed checkpoint records.
**Non-goals:** migration, database changes, automatic signing in GitHub Actions, production key generation, or integration.

## 1. Security objective and limits

A checkpoint is a signed commitment to a specific annotation-event-chain head. It is intended to make later alteration or rollback detectable, provided the verifier retains an independent trust anchor (the local witness) and the signing key remains trustworthy.

The signature proves only that the holder of a particular private key signed the exact checkpoint bytes. It does **not** prove that annotations, source attributions, adjudications, or the database history were true, complete, or correctly interpreted.

GitHub is storage and distribution, not the trust root. A local witness is required to detect deletion of the remote tail. A witness stored only on the same computer is not protection against full compromise or restoration of both the database and witness to an older snapshot.

## 2. Normative record protocol (v1)

There is exactly one envelope format. Detached signatures and alternative encodings are not permitted in protocol v1.

### 2.1 Payload

The JSON envelope has exactly two top-level members: `payload` and `signature`. The payload has exactly these members:

- `protocol`: the literal string `grimoria.signed-checkpoint.v1`;
- `session_id`: 32 lowercase hexadecimal characters generated uniformly at random; it is not derived from a manuscript, person, or database identifier;
- `sequence`: positive JSON integer, starting at 1 and increasing by exactly one;
- `event_count`: non-negative JSON integer;
- `head_hash`: 64 lowercase hexadecimal characters, the digest of the event-chain head under the separately specified AnnotationHistory chain format;
- `previous_record_hash`: null only for sequence 1; otherwise 64 lowercase hexadecimal characters;
- `key_id`: 64 lowercase hexadecimal characters, defined below;
- `created_at_claim`: RFC 3339 timestamp in the protocol's restricted UTC-`Z` profile (`YYYY-MM-DDTHH:MM:SS[.fraction]Z`, 1–9 fractional digits when present). Calendar-invalid dates, offsets other than `Z`, lowercase `z`, missing seconds, and leap seconds are rejected by this profile. It is diagnostic only, not trusted time and not used to establish ordering.

The protocol deliberately omits the internal `last_event_id`. It can expose database structure and is not needed when the verifier compares the recomputed event count and head hash. If a future protocol needs a last-event reference, it must be a random, session-scoped external identifier—not a raw internal database ID—and requires a versioned protocol change.

Unknown or missing members, duplicate JSON object keys, booleans in integer fields, negative values, floating-point values, non-canonical hex, invalid UTF-8, and timestamps outside the restricted RFC 3339 UTC profile are rejected. Implementations must not silently coerce types. Across one session chain, `event_count` MUST increase strictly at every sequence; equal or decreasing counts are invalid, even if signatures and predecessor hashes otherwise verify.

### 2.2 Canonicalization and signature

- Canonicalization: RFC 8785 JSON Canonicalization Scheme (JCS), applied to the payload and envelope. No implementation-specific sorted-JSON substitute is allowed.
- Character encoding: UTF-8.
- Algorithm: Ed25519 only in protocol v1.
- Public key: exactly 32 raw Ed25519 bytes, represented as base64 in a separately distributed key document.
- Signature: exactly 64 raw Ed25519 bytes, represented as standard padded base64 in the envelope's `signature` member.
- `key_id`: lowercase hex SHA-256 of the 32 raw public-key bytes.
- Signing message: the exact byte concatenation `GRIMORIA-SIGNED-CHECKPOINT-V1\0` followed by JCS(payload).
- Record hash: lowercase hex SHA-256 of JCS(the complete envelope, including the base64 signature).

The verifier must validate the envelope schema and canonicalization rules before signature verification. It must derive `key_id` from the trusted raw public key and compare it to the payload. It must not accept an algorithm chosen by an untrusted payload. There is no algorithm negotiation in v1.

The test suite uses the same envelope member name (`signature`) but fills it with Base64-encoded synthetic test bytes of a different length. This is explicitly a test-only encoding and is not accepted by a production Ed25519 verifier. The test double does not validate Ed25519, Base64 interoperability, JCS implementations, or cryptographic-library behavior. Those require a later implementation and independent interoperability vectors.

## 3. Trust boundaries and signing authorization

### 3.1 Roles

1. **Database / Grimoria:** stores research events and computes a candidate chain head. It is treated as mutable and potentially compromised input, not as an authority.
2. **Verifier:** validates the previously signed checkpoint chain, local witness, and the current database event chain.
3. **Local signer / operator:** holds or unlocks the private key and explicitly authorizes signing a verified candidate state.
4. **GitHub:** stores and distributes signed envelopes. It is not trusted to establish authenticity, ordering, or latestness.
5. **Local witness:** records the highest accepted remote record independently of GitHub. It is a rollback detector, not a signing key.

### 3.2 Required pre-sign checks

The signer MUST NOT sign a `ChainHead` merely because Grimoria or the database supplied it. Before signing sequence N+1, the signing procedure must:

1. Verify the complete available signed-record chain from sequence 1 through N, including signatures, exact sequence progression, predecessor hashes, one constant `session_id`, and one pinned `key_id` for the chain.
2. Compare that chain with the local witness. A missing witness on an established installation, a lower remote sequence, or a same-sequence hash mismatch is a hard failure. First use is a separate explicit trust-on-first-use ceremony.
3. Independently read a consistent, read-only snapshot/export of the database event history and recompute its event-chain integrity using the AnnotationHistory chain rules. Do not trust a cached head or a head returned by the append operation alone.
4. For an existing session, recompute the prefix ending at the previous signed checkpoint's `event_count`; it MUST equal the previous checkpoint's `event_count` and `head_hash`. Then validate every subsequent event and recompute the candidate head. This binds the new checkpoint to the previously anchored prefix and detects edits to already anchored history.
5. Reject missing, duplicated, reordered, malformed, or invalidly linked events; reject a candidate whose sequence/count does not represent a valid extension of the prior checkpoint.
6. Display the candidate session, sequence, event count, and head fingerprint to the operator. Require explicit operator approval before invoking the signing key.

For the first checkpoint, there is no prior signed prefix. The operator must explicitly attest that the complete source history has been reviewed and verified under the declared local procedure. This is trust-on-first-use, not proof against a previously compromised database.

If the event store cannot provide a consistent snapshot, verification must stop. The design does not prescribe a database locking implementation; that belongs to a later integration review.

### 3.3 Critical distinction

A valid signature over a head supplied by a compromised database would authenticate the operator's signature, not the truth of that head. The independent history recomputation and comparison with the previous signed prefix are therefore mandatory security steps, not optional diagnostics.

## 4. Local witness: persistence and anti-rollback

The witness is an exact four-member JSON object with no extension fields:

- `session_id`: 32 lowercase hexadecimal characters;
- `sequence`: positive integer (booleans are not integers for this schema);
- `record_hash`: 64 lowercase hexadecimal characters;
- `key_id`: 64 lowercase hexadecimal characters.

This represents `(session_id, highest_accepted_sequence, highest_accepted_record_hash, key_id)`. The verifier MUST validate the complete schema and all types before comparison, persistence, or recovery. A malformed witness is not partially repaired or coerced.

It must be stored outside GitHub and separately from the Grimoria database. The private key and witness should not be treated as independent if both are accessible to the same compromised host.

### 4.1 Durable update protocol

A witness update is permitted only after the entire remote record chain has been verified and the new record bytes have been durably received. The update procedure is:

1. Validate the candidate witness and monotonic progression against the currently trusted active witness. Within one epoch, session and key identity MUST remain constant and the sequence MUST advance exactly by one. The active file MUST equal the independently supplied expected-current witness; otherwise stop.
2. Write the complete new witness to a uniquely named temporary file in the same directory as the active witness.
3. Flush userspace buffers and call `fsync` on the temporary file.
4. Atomically replace the active witness with the temporary file using same-filesystem rename/replace.
5. Call `fsync` on the containing directory where supported.
6. Re-read and validate the active witness before reporting success.

A failed write before atomic replacement must leave the prior witness intact and must not report advancement. If a crash occurs after replacement but before directory synchronization, the outcome is indeterminate across power loss: after restart, read and strictly validate the active witness, read and validate the offline lower-bound witness, and independently verify the remote signed chain against both. If active equals the new candidate, the candidate must be exactly one sequence beyond the previously trusted active witness and the active record must match the verified remote chain; the verifier may then treat the candidate as present but MUST record that durability was previously uncertain. If active remains exactly the previously trusted value, do not advance and retry only after full reconciliation. If active is malformed, missing, older than offline, or conflicts at equal sequence, fail closed and require operator-led recovery. Never infer the outcome from leftover temporary files, in-memory state, or GitHub alone. The process-level tests below cannot prove which rename survives an actual power failure.

This is a design requirement, not a claim that the current prototype implements durable witness storage. Filesystem semantics differ; production behavior must be tested on the target platform.

### 4.2 Backup rollback and witness loss

The offline copy is a **periodic lower-bound checkpoint**, not a continuously synchronized mirror. The active witness may legitimately be newer than the offline copy. The comparison rules are therefore:

- session and key-epoch identity must match;
- active sequence lower than offline sequence is rollback and fails closed;
- equal sequence with different record hashes is a fork and fails closed;
- active sequence greater than offline sequence is permitted, but the offline copy only proves that the accepted state must be at least as new as its own sequence;
- after a verified advancement, refresh the offline copy through a deliberate operator-controlled backup procedure.

If either trusted copy is missing, inconsistent, or cannot be reconciled, fail closed and require explicit recovery. Never reconstruct a missing witness automatically from GitHub. If both copies are lost, latestness cannot be proven from GitHub's valid signed prefix alone. A second copy on the same disk or in the same account is not an independent anti-rollback boundary. A stronger remote witness service would require a separately reviewed trust and availability model; none is assumed here.

## 5. GitHub publication and concurrency

- Store one envelope per session and sequence on a dedicated branch, for example `anchors/<session_id>/<sequence>.json`.
- Never overwrite an existing sequence file.
- Publish only by fast-forward update from the expected branch tip. Reject unexpected tip changes and serialize writers.
- Verify downloaded bytes locally; filenames, branch names, commit messages, and GitHub timestamps are not evidence.
- Treat branch protection, rulesets, tags, releases, and repository permissions as operational friction, not cryptographic immutability.
- Do not give the private key to GitHub Actions. Initial signing is an explicit local operator action.
- A publication failure after signing leaves the local state pending/out-of-sync. Retain the signed bytes safely and require explicit retry/reconciliation; do not silently create a different record for the same sequence.

The repository is public. Opaque identifiers do not guarantee anonymity. Sequence numbers, event counts, timestamps, publication cadence, and repeated hashes may reveal activity patterns or enable correlation. Publish the minimum metadata possible; never include manuscript names, annotation content, personal identifiers, raw event payloads, or internal database IDs. A privacy review is required before any real records are published.

## 6. Key lifecycle, rotation, and compromise

- Generate the Ed25519 key pair locally on a trusted machine.
- Keep the private key encrypted and offline when not signing; keep a backup under separate physical custody.
- Never store private key material in Git, the database, GitHub Actions secrets, artifacts, or logs.
- Pin the expected public-key fingerprint in local trust configuration obtained independently of the GitHub copy.
- Retain old public keys for historical verification.

A protocol-v1 checkpoint chain has exactly one pinned `key_id`; a key change inside that chain is rejected. A normal rotation uses a separate control-plane object with this exact logical payload schema:

- `protocol`: `grimoria.key-epoch-transition.v1`;
- `previous_epoch`: exactly `session_id`, `key_id`, `final_sequence`, `final_record_hash`;
- `next_epoch`: exactly `session_id`, `key_id`, `activation_sequence` (must be `1`);
- `created_at_claim`: restricted RFC 3339 UTC-`Z` profile, diagnostic only.

The transition envelope contains exactly `payload`, `old_key_signature`, `approval_key_id`, and `independent_approval_signature`. Verification MUST receive the independently trusted final witness of the old epoch and require exact equality with the declared `previous_epoch` tuple; a self-declared old head is not sufficient. It MUST also receive the independently pinned fingerprint of the replacement public key and require exact equality with `next_epoch.key_id`. The approval fingerprint must be valid lowercase SHA-256 hex and must identify an independently pinned approval public key distinct from both the old and new epoch keys. `activation_sequence` must be exactly a JSON integer 1 (not a boolean or float). Both signatures cover `GRIMORIA-KEY-EPOCH-TRANSITION-V1\\0 || JCS(payload)` in a future production implementation. The old signature binds the final record of the previous epoch to the new session/key; the independent approval signature must be made by a separately pinned approval authority and independently confirm the replacement key fingerprint. The new epoch starts at sequence 1 in a new session; no old/new records are spliced into one v1 chain. Activation occurs only once, while the old epoch is still the locally active trust epoch, and only after both signatures, exact previous-epoch head linkage, independent fingerprint confirmation, and explicit operator approval are verified. The verifier must atomically advance its local active-epoch trust state to the new session/key and record the accepted transition hash. Once advanced, the old epoch is no longer current and the same transition or another transition from that old epoch must be rejected; this prevents replay. The synthetic state-machine test models this one-time transition, but does not implement durable trust-state storage. The current synthetic tests model these checks with test doubles only; they do not establish cryptographic separation or key custody. A production verifier must derive all three key fingerprints from independently trusted raw public-key bytes and verify that the approval key is not either epoch key. A transition signed by an old key is **not sufficient** if that old key may already be compromised. In that case use out-of-band recovery and establish a new trust epoch without claiming continuity.

If a key is suspected stolen, stop accepting new records under it, preserve evidence, mark a trust break, and require an out-of-band recovery ceremony: independently verify the replacement public-key fingerprint, establish a new trust epoch, and document which historical records remain trusted. Do not claim that a new key retroactively repairs signatures made during a possible compromise window. If the old key is lost but not known compromised, recovery is still manual and must not silently rewrite history.

## 7. Threat model

### Protected, under stated assumptions

- Database-only modification of events already covered by a prior checkpoint: detected when the verifier recomputes the anchored prefix and compares it with the signed head.
- Modification of a signed payload or signature: rejected by signature verification.
- Record substitution, reordering, gaps, or forks: rejected by sequence and predecessor checks.
- GitHub-side content modification: rejected by signature/hash verification.
- GitHub tail deletion or rollback: detected when the verifier retains an independently trusted witness at or beyond the deleted tail.
- Modification of the database after the last checkpoint: detected only if the independent event-chain validation finds an invalid chain; a valid but factually false new annotation still requires human research adjudication.

### Not protected

- A fully compromised signing host while the private key is available.
- Theft or misuse of the private key before compromise is detected and trust is reset.
- False or misleading source annotations that are validly entered and explicitly signed.
- First-checkpoint trust-on-first-use against a database already compromised before anchoring.
- Tail deletion when all independent witnesses are lost or rolled back together.
- Simultaneous compromise of the signing key and all witness/trust copies.
- GitHub deletion, account lockout, outage, or denial of service; witnesses detect rollback but cannot restore unavailable bytes.
- Trusted time: `created_at_claim`, Git commit timestamps, and ordinary GitHub upload times are not trusted timestamp evidence.
- Confidentiality or anonymity of public metadata.

## 8. Recovery matrix

| Incident | Required response |
|---|---|
| Invalid signature, unknown key, malformed envelope | Reject; do not update witness; preserve bytes and diagnostics |
| Sequence gap, predecessor mismatch, fork | Reject; stop publication; investigate branch and local copies |
| Remote history shorter than witness | Reject as rollback/tail deletion; do not re-anchor |
| Active witness older than offline witness | Reject as rollback; restore only after comparing trusted copies and documenting recovery |
| Active witness newer than periodic offline copy | Accept only if the remote chain validates and the active witness is consistent; refresh offline copy deliberately |
| Both witness copies lost | Latestness is unprovable; require explicit new trust ceremony and mark the gap |
| Private key lost, no compromise suspected | Stop signing; manual key-recovery/rotation procedure; no silent replacement |
| Private key suspected compromised | Stop trusting new signatures from that key; establish out-of-band new trust epoch |
| Database differs from last signed checkpoint | Reject candidate; preserve DB snapshot; investigate; no auto-reanchor |
| Event append succeeded, signing failed | Mark `checkpoint_out_of_sync`; preserve event history; explicit recovery required |
| Signing succeeded, GitHub publication failed | Retain exact signed envelope; retry publishing the same bytes only after verifying expected branch tip |
| Crash during witness update | Inspect active and offline witnesses; never infer advancement from partial/temp files |

## 9. Synthetic test requirements

The design tests must cover at least:

1. valid synthetic signature and linked record accepted;
2. signed payload modification rejected;
3. signature modification rejected;
4. unknown key rejected;
5. sequence gap and predecessor mismatch rejected;
6. same-sequence fork rejected by the witness;
7. remote tail deletion detected with a retained witness;
8. the same deletion is not detectable from the valid prefix alone;
9. failed verification does not advance witness;
10. database alteration to an already anchored prefix is rejected before signing;
11. signing is denied without explicit operator approval;
12. witness write failure before atomic replacement leaves the old witness intact;
13. rollback of the active witness relative to the offline copy is detected;
14. key replacement inside a v1 chain is rejected; a new trust epoch requires a separately approved transition.
15. records with mixed session IDs are rejected.
16. a witness for a different session is rejected.
17. malformed timestamps, key IDs, hashes, booleans in integer fields, unknown envelope members, and duplicate JSON keys are rejected.
18. failure after atomic rename but before directory `fsync` is reported as an uncertain commit; restart recovery strictly re-reads active and offline witnesses, verifies the complete remote chain, and classifies only the exact prior state or exact candidate state;
19. `event_count` must increase strictly across every record in a complete chain;
20. witness schema and types are validated before comparison and persistence;
21. key-epoch transition payload/envelope schema, equality with an independently trusted previous-epoch witness, independently pinned new-key fingerprint, distinct approval authority, independent approval signature, and activation-at-sequence-1 are validated.
22. transition activation advances the active trust epoch exactly once and rejects replay after activation.
23. witness advancement is rejected unless the active witness equals the expected trusted predecessor and the candidate advances exactly one sequence without changing session/key identity.
24. restart reconciliation accepts only a verified candidate exactly one sequence beyond the prior active witness or the exact prior witness; malformed, skipped, forked, or otherwise divergent state fails closed.

Tests that use synthetic signers are state-machine tests only. The envelope shape is exercised using the normative member name `signature`, but the synthetic Base64 value is not a 64-byte Ed25519 signature. The transition tests use synthetic signers for both authorities and do not prove that the authorities are operationally independent. The JSON helper is sorted Python JSON, not RFC 8785/JCS. The filesystem tests inject process-level failures before rename, after rename, and after directory synchronization. A restart-recovery decision helper re-reads active/offline witness files and validates the remote signed chain; it is still a deterministic process model, not an actual reboot or power-loss simulation. These tests do not simulate storage-controller caches, filesystem journal recovery, or guarantee durability on every platform.

A future production Ed25519 verifier MUST independently enforce, at minimum: strict duplicate-key-rejecting UTF-8 JSON parsing; exact envelope/payload schemas and primitive types; the documented RFC 3339 profile; canonical RFC 8785/JCS bytes; exact 32-byte raw Ed25519 public keys and 64-byte signatures with canonical standard Base64; key fingerprint derivation from raw public-key bytes; domain-separated signature verification; record-hash and predecessor linkage; strict sequence and monotonic `event_count`; constant session and pinned key identity per epoch; complete witness schema and anti-rollback comparison; and the separate two-authority key-epoch transition rules. It must reject malformed input before state changes. Interoperability vectors and negative tests must be produced against a real Ed25519 library and at least two independent JCS implementations before integration. The current tests do not prove any of those cryptographic or cross-implementation properties, nor hardware-backed key custody, GitHub branch protection, or correctness of manuscript research.

## 10. Decision gates before implementation

No integration with `ResearchMemory` or `AnnotationHistory` until a separate review confirms:

- an Ed25519 implementation and published cross-language JCS test vectors;
- exact event-chain recomputation against a consistent database snapshot;
- operator review and explicit approval in the signing workflow;
- encrypted key storage, offline backup, rotation, revocation, and compromise recovery;
- active and offline witness storage, filesystem-specific durability tests, and restore procedure;
- GitHub fast-forward publication and concurrency handling;
- privacy review of public metadata;
- failure-injection tests on the target filesystem and clean-environment verification.

No migration, existing-memory modification, or `main` change is authorized by this design.
