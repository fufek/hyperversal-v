# Signed external checkpoints — design and threat model

**Status:** design prototype only; not integrated with `ResearchMemory` or `AnnotationHistory`.
**Parent:** checkpoint prototype PR #148.
**Decision under evaluation:** Ed25519 signatures made with a private key kept outside the repository and Grimoria database; GitHub stores signed checkpoint records.
**Non-goals:** migration, database changes, automatic signing in GitHub Actions, production key generation, or integration.

## 1. Design summary

A checkpoint is a small, signed commitment to the current head of one annotation session. It contains no annotation text and no source documents.

The signed payload should contain:

- `schema_version` and a fixed domain/version identifier;
- an opaque, random `session_id` (not a manuscript title or user identifier);
- a monotonically increasing `sequence`;
- `event_count`, `last_event_id`, and `head_hash` for the event chain;
- `previous_record_hash`, linking this checkpoint to the preceding signed record;
- `key_id`, identifying the expected public key;
- `created_at_claim`, an informational clock claim only (not a trusted timestamp).

The signature is detached or embedded in an envelope. The signature covers the canonical bytes of the complete payload, including the domain/version identifier. The record hash is SHA-256 over the canonical envelope including the signature. The next checkpoint refers to that record hash, not merely to the payload hash.

### Cryptographic choice

Use Ed25519:
- private key: signs checkpoints; never committed, uploaded as an artifact, placed in GitHub Actions secrets, or stored in the Grimoria database;
- public key: may be published in the repository for discovery, but its fingerprint must also be pinned in a local trust configuration that is not fetched blindly from the same GitHub location;
- `key_id`: SHA-256 fingerprint of the raw public key;
- signature: 64-byte Ed25519 signature, encoded as base64 in the envelope.

The signing message should be domain-separated, e.g. `GRIMORIA-SIGNED-CHECKPOINT-V1\0 || canonical_payload`. Canonical serialization must be fixed by specification and tested across implementations before production use. A Python-only sorted-JSON encoding is not, by itself, a cross-language canonicalization standard; RFC 8785/JCS or an equivalently precise profile must be selected.

This PR's tests use a deliberately fake test signer to exercise protocol logic. They do **not** implement or validate Ed25519. Production crypto-library selection and interoperability tests remain a separate decision.

## 2. Roles and data flow

1. Grimoria computes a `ChainHead` after a successful event append.
2. A local signer reads the head and the last verified signed checkpoint.
3. The signer verifies the complete available checkpoint chain and checks its local monotonic witness.
4. The signer constructs the next sequence, signs the payload locally, and emits a signed record.
5. The signed record is committed to a dedicated GitHub branch, one immutable-by-convention file per session and sequence (for example `anchors/<opaque-session-id>/<sequence>.json`).
6. A verifier fetches the records, verifies signatures and predecessor links, and compares the newest checkpoint with the live database head.
7. The verifier updates its local witness only after successful verification and durable receipt of the new record.

GitHub Actions must not receive the private signing key. The first prototype should assume explicit local signing and publication by the operator. This avoids turning a repository-controlled workflow into an authority that can sign arbitrary history.

GitHub is a storage and distribution location, not the cryptographic trust root. A dedicated branch and non-force-push conventions reduce accidental rewrites, but repository administrators can still delete refs, rewrite history, or remove files.

## 3. What the model protects

Assuming the private key and locally pinned public-key fingerprint remain trustworthy:

- **Database-only alteration:** an attacker who changes database events or the current head cannot create a matching valid signature for a new checkpoint.
- **Checkpoint payload alteration:** changing a signed field invalidates the signature.
- **Record substitution or reordering:** predecessor hashes and sequence checks expose gaps, forks, and reordered records in the verified chain.
- **GitHub-side content modification:** altered payloads or signatures fail verification.
- **Tail deletion / rollback:** detectable when the verifier has retained a trusted local witness containing at least the highest previously accepted sequence and record hash. A GitHub history that ends before that witness is a rollback, not a valid current history.

The signature proves that the holder of the private key signed those bytes. It does not prove that the underlying annotation, source attribution, or adjudication was correct.

## 4. What the model does not protect

- **No witness, no proof of latestness:** if an attacker deletes the newest GitHub records and the verifier has no independently retained last-seen sequence/hash, the remaining older signed prefix still verifies. Signatures alone cannot reveal that a later record once existed.
- **Full host compromise:** if the attacker controls the machine while the private key is available, they may sign fabricated checkpoints. Keeping the key outside the repository and database does not protect against a compromised signing host.
- **Key theft or misuse:** anyone with the private key can produce valid signatures until the key is revoked or superseded through a trusted process.
- **GitHub deletion / outage:** signatures do not provide availability. GitHub administrators or account compromise can delete records or make them inaccessible; a local witness can detect rollback but cannot restore deleted bytes.
- **Trusted time:** `created_at_claim`, Git commit timestamps, and ordinary GitHub upload times are not trusted timestamp authority evidence.
- **Confidentiality:** signatures do not encrypt records. A public repository exposes every stored manifest. Keep records minimal and opaque; never include manuscript content, annotation text, personal data, or sensitive identifiers.
- **Correctness of the source chain:** a valid signature authenticates a commitment, not the correctness or completeness of the events represented by it.
- **Denial of service:** a malicious repository administrator can block publication, delete a branch, or refuse access.
- **Compromise of both signing key and witness:** an attacker who can replace the key/trust configuration and the independent witness may be able to construct an apparently valid alternate history.

## 5. The local witness is essential

The verifier must retain a small witness outside GitHub:
`(session_id, highest_accepted_sequence, highest_accepted_record_hash, key_id)`.

The witness must not be silently reconstructed from GitHub after a verification failure. If GitHub's latest sequence is below the witness, or the same sequence has a different hash, verification fails closed and reports rollback/fork.

A local witness stored beside the database is useful against a GitHub-only rewrite, but not against a full compromise of that computer. For stronger separation, periodically export or back up the witness to a separate offline location. The signing key and witness should not be treated as independent if they are both accessible to the same compromised host.

After an event append succeeds but checkpoint signing or publication fails, the state is `checkpoint_out_of_sync`. Do not silently create a replacement checkpoint from the shortened or current database state. Recovery requires inspection and an explicit operator decision.

## 6. Key custody and lifecycle

Initial low-cost operating assumption:
- generate an Ed25519 key pair on a trusted local machine;
- keep the private key encrypted and offline when not signing (for example, on removable storage with a separate backup);
- never put the private key in Git, the database, GitHub Actions variables/secrets, or logs;
- pin the public-key fingerprint locally; a public key committed to GitHub is a convenience copy, not the sole trust source;
- sign only after verifying the current chain and local witness;
- keep old public keys available for historical verification.

Key rotation must be an explicit, signed transition: the currently trusted key signs a transition naming the next key fingerprint and activation sequence. The new key must be independently confirmed before trust changes. If the old key is lost or suspected compromised, do not silently replace it; mark the chain as requiring manual recovery and record the trust break.

A hardware token could reduce private-key exposure but is not required for this design and may add cost or setup burden. No paid service is assumed.

## 7. GitHub storage rules

- Store one signed record per sequence; never overwrite a prior record.
- Use opaque session IDs and minimal manifests.
- Publish to a dedicated branch, separate from `main` and the existing research branches.
- Require fast-forward publication and reject an unexpected branch tip; serialize writers to avoid concurrent sequence allocation.
- Verify downloaded bytes locally; do not trust filenames, branch names, commit messages, or GitHub timestamps.
- Keep an independently retained local witness.
- Treat branch protection, rulesets, tags, releases, and repository permissions as operational friction, not cryptographic immutability.
- Do not use a GitHub Actions workflow to sign unless a later, separately reviewed design introduces a genuinely external signing authority.

Because the repository is currently public, publishing even opaque checkpoint metadata is a disclosure decision. This design must not publish manuscript names, annotation content, user identifiers, or raw database event payloads.

## 8. Failure policy

| Condition | Required result |
|---|---|
| Valid signature, valid sequence/link, matches witness progression | Accept |
| Invalid signature or unknown key | Reject; do not update witness |
| Sequence gap, duplicate with different hash, or predecessor mismatch | Reject; report fork/gap |
| GitHub history shorter than local witness | Reject; report rollback/tail deletion |
| Same sequence as witness but different record hash | Reject; report fork |
| No witness on first use | Require explicit trust-on-first-use confirmation; do not silently trust remote latest |
| Database head differs from latest verified checkpoint | Report mismatch; do not auto-re-anchor |
| Append succeeded but signing/publication failed | Mark `checkpoint_out_of_sync`; require explicit recovery |

## 9. Synthetic test plan

The accompanying tests exercise the protocol state machine with a test-only signer and synthetic records. Required cases:

1. valid signature and linked record accepted;
2. signed payload modification rejected;
3. signature modification rejected;
4. unknown key rejected;
5. sequence gap or predecessor mismatch rejected;
6. same-sequence fork rejected;
7. GitHub tail deletion detected when a local witness exists;
8. the same tail deletion is **not** detectable from the remaining signed prefix alone (documented limitation);
9. a witness is not advanced after any verification failure.

These tests do not establish Ed25519 security, cross-language canonicalization, GitHub branch protection, or production key custody. Those require separate implementation and operational reviews.

## 10. Decision gates before integration

Integration with `ResearchMemory` or `AnnotationHistory` is out of scope until all of the following are separately reviewed:

- exact canonicalization profile and Ed25519 implementation;
- key generation, encrypted storage, backup, rotation, revocation, and recovery;
- local witness location and backup procedure;
- GitHub publication concurrency and fast-forward enforcement;
- privacy review of public metadata;
- behavior for interrupted event/checkpoint writes;
- failure-injection tests and independent verification from a clean environment.

No migration, existing-memory modification, or `main` change is authorized by this design.
