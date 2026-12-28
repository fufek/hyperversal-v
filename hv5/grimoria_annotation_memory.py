"""Durable append-only persistence and replay for annotation/adjudication histories.

Uses ResearchMemory's existing append-only research_events table. This adapter
never migrates existing records and never rewrites first-pass annotations.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import hashlib
import json
from typing import Any

from hv5.grimoria_memory import ResearchMemory


ENTITY_TYPE = "annotation_session"
SESSION_EVENT = "annotation_session_created"
ADJUDICATION_EVENT = "adjudication_recorded"
SCHEMA = "grimoria.annotation_history.v1"


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(event_id: str, event_type: str, entity_type: str, entity_id: str,
            created_at: str, supersedes_event_id: str | None,
            previous_hash: str | None, record: dict[str, Any]) -> str:
    envelope = {
        "event_id": event_id,
        "event_type": event_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "created_at": created_at,
        "supersedes_event_id": supersedes_event_id,
        "previous_hash": previous_hash,
        "record": record,
    }
    return hashlib.sha256(_canonical(envelope).encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class AnnotationHistory:
    """Persist and replay one independent-annotation session in ResearchMemory."""

    def __init__(self, memory: ResearchMemory, session_id: str):
        if not isinstance(memory, ResearchMemory):
            raise ValueError("memory must be a ResearchMemory")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be non-empty")
        self.memory = memory
        self.session_id = session_id

    def _events(self) -> list[dict[str, Any]]:
        rows = [
            row for row in self.memory.export_manifest()["research_events"]
            if row["entity_type"] == ENTITY_TYPE and row["entity_id"] == self.session_id
        ]
        return sorted(rows, key=lambda row: (row["created_at"], row["event_id"]))

    def _append(self, *, event_id: str, event_type: str, record: dict[str, Any],
                supersedes_event_id: str | None = None) -> str:
        events = self._events()
        if any(row["event_id"] == event_id for row in events):
            raise ValueError(f"duplicate annotation history event_id: {event_id}")
        previous_hash = None
        if events:
            previous_payload = events[-1]["payload"]
            previous_hash = previous_payload["integrity"]["event_hash"]
        created_at = _now()
        event_hash = _digest(
            event_id, event_type, ENTITY_TYPE, self.session_id, created_at,
            supersedes_event_id, previous_hash, record,
        )
        payload = {
            "schema": SCHEMA,
            "record": record,
            "integrity": {
                "algorithm": "sha256",
                "previous_hash": previous_hash,
                "event_hash": event_hash,
            },
        }
        self.memory.append_event(
            event_id=event_id, event_type=event_type,
            entity_type=ENTITY_TYPE, entity_id=self.session_id,
            payload=payload, supersedes_event_id=supersedes_event_id,
            created_at=created_at,
        )
        return event_hash

    def append_session(self, session: Any, *, event_id: str | None = None) -> str:
        """Append the immutable first-pass session snapshot exactly once."""
        if getattr(session, "session_id", None) != self.session_id:
            raise ValueError("session_id does not match the annotation session")
        events = self._events()
        if events:
            raise ValueError("annotation session history already exists")
        snapshot = session.export()
        return self._append(
            event_id=event_id or f"ANNOTATION-SESSION:{self.session_id}",
            event_type=SESSION_EVENT,
            record={"record_type": "independent_annotation_session", "session": snapshot},
        )

    def append_adjudication(self, event: Any) -> str:
        """Append a previously constructed immutable adjudication event.

        The event is revalidated against the persisted first-pass snapshot and
        latest event before it is written. Corrections must supersede the latest
        adjudication event; no prior event is modified.
        """
        if not is_dataclass(event):
            raise ValueError("event must be an AdjudicationEvent dataclass")
        data = asdict(event)
        events = self._events()
        if not events or events[0]["event_type"] != SESSION_EVENT:
            raise ValueError("first-pass annotation session must be persisted first")
        # Read the immutable root snapshot directly; replay intentionally exposes
        # the reconstructed public view rather than its internal root envelope.
        session = events[0]["payload"]["record"]["session"]
        annotations = session["annotations"]
        annotation_by_id = {item["annotation_id"]: item for item in annotations}
        considered_ids = data["considered_annotation_ids"]
        if data["session_id"] != self.session_id or data["material_id"] != session["material_id"]:
            raise ValueError("adjudication does not match persisted session/material")
        if len(considered_ids) < 2 or not set(considered_ids).issubset(annotation_by_id):
            raise ValueError("adjudication must cite at least two known annotations")
        considered = [annotation_by_id[item] for item in considered_ids]
        if data["adjudicator_id"] in {item["annotator_id"] for item in considered}:
            raise ValueError("adjudicator must be independent of considered annotators")
        if not set(data["selected_annotation_ids"]).issubset(considered_ids):
            raise ValueError("selected annotations must be among those considered")
        known_evidence = {
            evidence_id for item in annotations for evidence_id in item["evidence_ids"]
        }
        if not set(data["evidence_ids"]).issubset(known_evidence):
            raise ValueError("adjudication cites evidence absent from the persisted session")
        for decision in data["field_decisions"]:
            if not set(decision["evidence_ids"]).issubset(known_evidence):
                raise ValueError("field decision cites evidence absent from the persisted session")
            if decision["outcome"] == "supports_annotation_value":
                values = {repr(annotation[decision["field"]]) for annotation in considered}
                if repr(decision["selected_value"]) not in values:
                    raise ValueError("field decision selects a value absent from considered annotations")
        prior_adjudications = [
            row for row in events if row["event_type"] == ADJUDICATION_EVENT
        ]
        latest_id = prior_adjudications[-1]["event_id"] if prior_adjudications else None
        if data["supersedes_event_id"] != latest_id:
            if latest_id is None:
                raise ValueError("first adjudication must not supersede another event")
            raise ValueError("correction must supersede the latest adjudication event")
        if any(row["event_id"] == data["event_id"] for row in events):
            raise ValueError(f"duplicate annotation history event_id: {data['event_id']}")
        return self._append(
            event_id=data["event_id"], event_type=ADJUDICATION_EVENT,
            record={"record_type": "adjudication", "event": data},
            supersedes_event_id=data["supersedes_event_id"],
        )

    def verify_integrity(self) -> dict[str, Any]:
        """Verify the complete ordered SHA-256 chain and event linkage."""
        events = self._events()
        previous_hash = None
        failures: list[dict[str, str]] = []
        latest_adjudication_id = None
        for index, row in enumerate(events):
            payload = row["payload"]
            integrity = payload.get("integrity", {})
            record = payload.get("record", {})
            expected_type = SESSION_EVENT if index == 0 else ADJUDICATION_EVENT
            expected_supersedes = None if index == 0 else latest_adjudication_id
            if row["event_type"] != expected_type:
                failures.append({"event_id": row["event_id"], "problem": "unexpected_event_type"})
            if row["supersedes_event_id"] != expected_supersedes:
                failures.append({"event_id": row["event_id"], "problem": "supersession_link_mismatch"})
            expected_record_type = "independent_annotation_session" if index == 0 else "adjudication"
            if record.get("record_type") != expected_record_type:
                failures.append({"event_id": row["event_id"], "problem": "record_type_mismatch"})
            if index > 0 and isinstance(record.get("event"), dict):
                latest_adjudication_id = record["event"].get("event_id")
            expected = _digest(
                row["event_id"], row["event_type"], row["entity_type"],
                row["entity_id"], row["created_at"], row["supersedes_event_id"],
                previous_hash, record,
            )
            if integrity.get("algorithm") != "sha256":
                failures.append({"event_id": row["event_id"], "problem": "unsupported_hash_algorithm"})
            if integrity.get("previous_hash") != previous_hash:
                failures.append({"event_id": row["event_id"], "problem": "previous_hash_mismatch"})
            if integrity.get("event_hash") != expected:
                failures.append({"event_id": row["event_id"], "problem": "event_hash_mismatch"})
            if index == 0 and row["supersedes_event_id"] is not None:
                failures.append({"event_id": row["event_id"], "problem": "session_root_must_not_supersede"})
            previous_hash = integrity.get("event_hash")
        return {
            "schema": "grimoria.annotation_history_integrity.v1",
            "session_id": self.session_id,
            "event_count": len(events),
            "valid": not failures and bool(events),
            "failures": failures,
            "latest_hash": previous_hash,
            "limitations": [
                "SHA-256 chaining detects altered events that remain in the session query; it is not a digital signature.",
                "Without an independently stored chain-head checkpoint, deletion of a trailing event cannot be detected from the remaining prefix alone.",
                "Because events are selected by entity_type and entity_id, changing a trailing event's identity fields can make it disappear from this session's query without invalidating the remaining prefix.",
                "A database administrator able to rewrite all rows and recompute the chain can defeat this check.",
                "The SQLite append-only triggers and this hash chain do not provide access control or trusted external timestamping.",
            ],
        }

    def replay(self, *, as_of_event_id: str | None = None) -> dict[str, Any]:
        """Reconstruct original disagreement and adjudication state at a chosen event."""
        integrity = self.verify_integrity()
        if not integrity["valid"]:
            raise ValueError("cannot replay annotation history with failed integrity verification")
        events = self._events()
        if not events or events[0]["event_type"] != SESSION_EVENT:
            raise ValueError("annotation session root event is missing")
        if as_of_event_id is not None:
            ids = [row["event_id"] for row in events]
            if as_of_event_id not in ids:
                raise ValueError("as_of_event_id is not part of this annotation history")
            events = events[:ids.index(as_of_event_id) + 1]
        session = events[0]["payload"]["record"]["session"]
        adjudications = []
        for row in events[1:]:
            record = row["payload"]["record"]
            if record.get("record_type") != "adjudication":
                raise ValueError("unexpected record type in annotation history")
            adjudications.append(record["event"])
        return {
            "schema": "grimoria.annotation_history_replay.v1",
            "session_id": self.session_id,
            "replayed_through_event_id": events[-1]["event_id"],
            "original_annotations": session["annotations"],
            "original_annotations_mutated": False,
            "disagreement_report": session["disagreement_report"],
            "adjudication_events": adjudications,
            "latest_adjudication_event_id": adjudications[-1]["event_id"] if adjudications else None,
            "current_adjudication": adjudications[-1] if adjudications else None,
            "integrity": integrity,
            "limitations": [
                "Replay reconstructs the recorded scholarly process, not historical truth.",
                "A correction supersedes the prior decision for current-state display but never deletes it from the event history.",
            ],
        }
