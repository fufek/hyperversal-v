# Independent checkpoint prototype for annotation history

**Status:** synthetic prototype only; not integrated into `AnnotationHistory`.  
**Migration:** none. Existing `ResearchMemory` databases and records are not opened or modified by this prototype.

## Problem

A hash chain can prove that the events still visible form a consistent prefix. It cannot, by itself, prove that the visible prefix is the complete history. If the final event(s) are removed, the remaining prefix may still verify.

## Proposed model

After a durable event append, derive a chain-head summary:

- session identifier;
- total event count;
- last event identifier;
- SHA-256 hash of the final event.

Store this summary in a checkpoint repository outside the research-memory database. On replay, compare the live chain head with the latest checkpoint. A missing suffix changes at least one of the count, final event ID, or head hash and must fail closed.

The prototype is in `hv5/grimoria_checkpoint_prototype.py`:

- `ChainHead` is the canonical summary of a verified event-chain head.
- `FileCheckpointStore` appends JSONL checkpoint records, flushes and fsyncs each append, and links checkpoint records with a SHA-256 predecessor chain.
- `verify_chain_head` compares the current event-chain summary with the latest checkpoint and returns a structured mismatch or an anchored result.

The JSONL store is a development adapter. Its path is chosen independently from the database path; the prototype itself does not enforce filesystem permissions, separate hosts, remote retention, or write-once storage.

## Synthetic test matrix

`tests/test_grimoria_checkpoint_prototype.py` uses only synthetic session/event identifiers and synthetic hashes.

| Scenario | Expected result |
|---|---|
| Live chain exactly matches checkpoint | `anchored` |
| One or more trailing events disappear, leaving a valid prefix | `chain_head_mismatch` |
| Final hash changes but count and event ID remain | `head_hash_mismatch` |
| No checkpoint exists | `checkpoint_missing` (fail closed) |
| Checkpoint record is modified | Checkpoint-log verification raises an error |
| A later checkpoint is appended | Sequence increments and links to previous checkpoint |

## Threat model and limitations

This prototype closes the specific **database-only truncation** gap only when the checkpoint store remains independently intact.

It does not protect against an attacker who can rewrite both the research-memory database and the checkpoint file. The local JSONL file is not a trusted external authority, not a digital signature, and not WORM storage. The checkpoint hash chain also cannot detect deletion of its own trailing checkpoint if the attacker can truncate the checkpoint file itself.

A production-grade anchor needs a separate trust boundary, for example:
- a remote append-only service with separately controlled credentials and retention;
- a protected GitHub release/tag or immutable artifact plus independently controlled access (still subject to repository/organization administrators);
- a signature over the checkpoint using a key not stored beside the database or checkpoint file.

The eventual choice must account for the user's no-paid-infrastructure constraint. A GitHub-hosted anchor may be viable for experiments, but it is not automatically immutable or independent of repository administrators.

## Operational rules before integration

1. Do not silently accept a missing checkpoint for a session that is expected to be anchored.
2. Do not create a new checkpoint automatically when verification fails; that would bless the truncated state.
3. A checkpoint may be advanced only after the current event chain verifies and the new event append has committed.
4. If event append succeeds but checkpoint append fails, report a distinct `checkpoint_out_of_sync` state and require explicit recovery; do not pretend the write is fully anchored.
5. Keep original event history immutable. Checkpointing must not rewrite or migrate it.
6. Integration requires a separate design review of crash ordering, concurrent writers, backup/restore, key custody, and recovery procedures.

## Scope of this PR

This PR adds a standalone prototype, synthetic tests, and this design note. It does not change `ResearchMemory`, `AnnotationHistory`, the scheduler, any existing database, or `main`. It does not claim that the prototype is production-ready.
