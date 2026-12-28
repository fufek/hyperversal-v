# Durable annotation and adjudication history

**Schema:** `grimoria.annotation_history.v1`  
**Status:** experimental integration with the existing SQLite research-memory event ledger.  
**Migration status:** none; no existing memory database is migrated or rewritten.

## Storage design

The adapter `hv5/grimoria_annotation_memory.py` stores annotation history in the existing `research_events` append-only table from `ResearchMemory`. It does not create a new database, alter schema version, import legacy records, or run a migration.

Each session has one root event (`annotation_session_created`) containing the complete independent first-pass session snapshot, including every annotation and the field-level disagreement report. Adjudications are separate events (`adjudication_recorded`). Corrections append a new adjudication event and link it to the latest prior decision with `supersedes_event_id`.

The database's existing no-update/no-delete triggers apply. Each event also carries a SHA-256 digest over its identity, type, entity, timestamp, supersession link, canonical record payload and previous event hash. Replay verifies the ordered chain of events that the adapter can retrieve for the session.

## Required replay test

The synthetic acceptance test reconstructs:
1. the original disagreement before any decision;
2. the first adjudication;
3. a later correction that supersedes the first decision.

At every point it asserts that both original first-pass annotations remain byte-for-byte equivalent at the serialized-record level. The earlier adjudication remains in the history after correction. `replay(as_of_event_id=...)` reconstructs each historical state.

## Integrity and limits

- Duplicate event IDs are rejected.
- Adjudication must refer to the persisted session, at least two known annotations, evidence IDs present in those annotations, and an independent reviewer.
- Corrections must supersede the latest adjudication, not an arbitrary earlier event.
- Hash-chain verification detects altered payloads, timestamps, event identities, ordering links and missing/replaced events **when the affected rows remain visible to the session query** and the attacker has not recomputed the entire chain.
- Existing SQLite triggers reject ordinary UPDATE and DELETE operations on research events.
- **Known boundary: trailing-event deletion is not detectable from the remaining chain prefix alone.** Without an independently stored checkpoint of the expected chain head (or equivalent external anchor), a privileged deletion of the last event can leave a valid-looking shorter history.
- **Known boundary: event identity filtering can hide a tampered trailing event.** The adapter selects rows by `entity_type` and `entity_id`; changing those fields on the final event can make it disappear from the query while the earlier prefix still verifies.
- The current hash chain is not a digital signature, trusted timestamp, access-control system, or protection against a database administrator who can rewrite all rows and recompute hashes. External anchoring/signatures are future work.

The boundary tests in `tests/test_grimoria_annotation_history_limits.py` deliberately reproduce the two known limitations. They document current behavior; they are not claims that the limitations are desirable.

## Non-goals

- No migration of existing Grimoria memory.
- No changes to `main`; no merge of PR #133.
- No real Sloane 1171 annotations are created by these synthetic tests.
- No adjudication outcome is treated as historical truth.
