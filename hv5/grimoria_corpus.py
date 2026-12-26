"""Bounded corpus-level symbol comparison and conservative manuscript chronology.

This module compares human-described witness records across manuscript corpora.
Its scores are lexical retrieval signals, not semantic similarity or evidence of
historical transmission. Chronology is emitted only as a metadata ordering clue.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Literal

from hv5.grimoria_manuscript_comparison import SymbolWitness
from hv5.symbolic_data import SymbolicDataGraph, SymbolicRecord, SymbolicRelation


@dataclass(frozen=True)
class DateEstimate:
    raw: str
    earliest_year: int | None
    latest_year: int | None
    precision: Literal["year", "range", "century", "century_subperiod", "unknown"]
    status: Literal["parsed", "unparsed"]

    @property
    def is_known(self) -> bool:
        return self.status == "parsed" and self.earliest_year is not None and self.latest_year is not None


@dataclass(frozen=True)
class TimelineEntry:
    manuscript_id: str
    approximate_date: str
    earliest_year: int | None
    latest_year: int | None
    date_status: Literal["parsed", "unparsed", "conflicting_metadata"]
    witness_count: int
    source_ids: tuple[str, ...]


@dataclass(frozen=True)
class SymbolMatchCandidate:
    left_witness_id: str
    right_witness_id: str
    label_overlap: float
    form_overlap: float
    exact_form_match: bool
    retrieval_score: float
    signals: tuple[str, ...]
    review_status: Literal["requires_human_review"] = "requires_human_review"


@dataclass(frozen=True)
class ManuscriptPairComparison:
    left_manuscript_id: str
    right_manuscript_id: str
    left_witness_count: int
    right_witness_count: int
    left_witness_ids: tuple[str, ...]
    right_witness_ids: tuple[str, ...]
    label_set_jaccard: float
    candidate_matches: tuple[SymbolMatchCandidate, ...]
    chronology_relation: Literal[
        "left_before_right", "right_before_left", "date_ranges_overlap", "unknown"
    ]
    chronology_note: str
    review_status: Literal["requires_human_review"] = "requires_human_review"


def parse_approximate_date(raw: str) -> DateEstimate:
    """Parse only explicit years, year ranges, and Arabic-numbered centuries."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("date must be a non-empty string")
    value = raw.strip().casefold()

    range_match = re.search(
        r"(?<!\d)(1[0-9]{3}|20[0-9]{2})\s*(?:-|–|—|to)\s*(1[0-9]{3}|20[0-9]{2})(?!\d)",
        value,
    )
    if range_match:
        start, end = map(int, range_match.groups())
        if start <= end:
            return DateEstimate(raw, start, end, "range", "parsed")
        return DateEstimate(raw, None, None, "unknown", "unparsed")

    century_match = re.search(
        r"(?:(early|first half|mid|middle|late|second half)\s+)?(\d{1,2})(?:st|nd|rd|th)?\s*(?:c\.?|century)",
        value,
    )
    if century_match:
        period, century_text = century_match.groups()
        century = int(century_text)
        if not 1 <= century <= 21:
            return DateEstimate(raw, None, None, "unknown", "unparsed")
        start = (century - 1) * 100 + 1
        end = century * 100
        if period in ("early", "first half"):
            end = start + 49
            precision = "century_subperiod"
        elif period in ("mid", "middle"):
            start += 33
            end = (century - 1) * 100 + 67
            precision = "century_subperiod"
        elif period in ("late", "second half"):
            start += 50
            precision = "century_subperiod"
        else:
            precision = "century"
        return DateEstimate(raw, start, end, precision, "parsed")

    year_match = re.fullmatch(r"(?:c\.?\s*|ca\.?\s*|circa\s+)?(1[0-9]{3}|20[0-9]{2})", value)
    if year_match and not value.startswith(("c", "ca", "circa")):
        year = int(year_match.group(1))
        return DateEstimate(raw, year, year, "year", "parsed")

    return DateEstimate(raw, None, None, "unknown", "unparsed")


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))


def _jaccard(left: str, right: str) -> float:
    a, b = _tokens(left), _tokens(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _label_set_jaccard(left: tuple[SymbolWitness, ...], right: tuple[SymbolWitness, ...]) -> float:
    a = {item.symbol_label.casefold().strip() for item in left}
    b = {item.symbol_label.casefold().strip() for item in right}
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class ManuscriptCorpus:
    """Collection of reviewed symbol witnesses with bounded pairwise comparison."""

    def __init__(self) -> None:
        self.witnesses: dict[str, SymbolWitness] = {}

    def add_witness(self, witness: SymbolWitness) -> None:
        if not isinstance(witness, SymbolWitness):
            raise ValueError("witness must be a SymbolWitness")
        fields = (
            witness.witness_id, witness.manuscript_id, witness.symbol_label,
            witness.observed_form, witness.interpretation, witness.passage_reference,
            witness.source_id, witness.language, witness.tradition,
            witness.approximate_date, witness.cultural_context,
        )
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("all witness fields are required; use explicit 'unknown' where needed")
        if witness.witness_id in self.witnesses:
            raise ValueError(f"duplicate witness_id: {witness.witness_id}")
        self.witnesses[witness.witness_id] = witness

    def _by_manuscript(self) -> dict[str, tuple[SymbolWitness, ...]]:
        grouped: dict[str, list[SymbolWitness]] = {}
        for witness in self.witnesses.values():
            grouped.setdefault(witness.manuscript_id, []).append(witness)
        return {
            key: tuple(sorted(items, key=lambda item: item.witness_id))
            for key, items in sorted(grouped.items())
        }

    def timeline(self) -> tuple[TimelineEntry, ...]:
        """Return date-sorted metadata; conflicting dates are never silently merged."""
        entries: list[TimelineEntry] = []
        for manuscript_id, witnesses in self._by_manuscript().items():
            dates = {item.approximate_date.strip() for item in witnesses}
            sources = tuple(sorted({item.source_id for item in witnesses}))
            if len(dates) != 1:
                entries.append(TimelineEntry(
                    manuscript_id, " | ".join(sorted(dates)), None, None,
                    "conflicting_metadata", len(witnesses), sources,
                ))
                continue
            raw = next(iter(dates))
            estimate = parse_approximate_date(raw)
            entries.append(TimelineEntry(
                manuscript_id, raw, estimate.earliest_year, estimate.latest_year,
                estimate.status, len(witnesses), sources,
            ))
        return tuple(sorted(
            entries,
            key=lambda item: (
                item.earliest_year is None,
                item.earliest_year if item.earliest_year is not None else 10**9,
                item.manuscript_id,
            ),
        ))

    def compare_manuscripts(
        self,
        left_manuscript_id: str,
        right_manuscript_id: str,
        *,
        max_candidate_matches: int = 100,
    ) -> ManuscriptPairComparison:
        if left_manuscript_id == right_manuscript_id:
            raise ValueError("a manuscript cannot be compared with itself")
        if isinstance(max_candidate_matches, bool) or not isinstance(max_candidate_matches, int) or max_candidate_matches < 1:
            raise ValueError("max_candidate_matches must be a positive integer")
        grouped = self._by_manuscript()
        if left_manuscript_id not in grouped or right_manuscript_id not in grouped:
            raise ValueError("both manuscript IDs must exist")
        left, right = grouped[left_manuscript_id], grouped[right_manuscript_id]

        candidates: list[SymbolMatchCandidate] = []
        for a in left:
            for b in right:
                label_score = _jaccard(a.symbol_label, b.symbol_label)
                form_score = _jaccard(a.observed_form, b.observed_form)
                exact_form = " ".join(a.observed_form.casefold().split()) == " ".join(b.observed_form.casefold().split())
                score = max(label_score, form_score, 1.0 if exact_form else 0.0)
                if score <= 0:
                    continue
                signals = []
                if label_score > 0:
                    signals.append("symbol_label_lexical_overlap")
                if form_score > 0:
                    signals.append("human_description_lexical_overlap")
                if exact_form:
                    signals.append("exact_human_description_match")
                candidates.append(SymbolMatchCandidate(
                    a.witness_id, b.witness_id, label_score, form_score,
                    exact_form, score, tuple(signals),
                ))
        candidates.sort(key=lambda item: (
            -item.retrieval_score, item.left_witness_id, item.right_witness_id
        ))
        candidates = candidates[:max_candidate_matches]

        left_dates = {item.approximate_date.strip() for item in left}
        right_dates = {item.approximate_date.strip() for item in right}
        if len(left_dates) != 1 or len(right_dates) != 1:
            chronology = "unknown"
            note = "Conflicting date metadata within at least one manuscript; no ordering inferred."
        else:
            ldate = parse_approximate_date(next(iter(left_dates)))
            rdate = parse_approximate_date(next(iter(right_dates)))
            if not ldate.is_known or not rdate.is_known:
                chronology = "unknown"
                note = "At least one date expression could not be parsed conservatively."
            elif ldate.latest_year < rdate.earliest_year:
                chronology = "left_before_right"
                note = "Non-overlapping supplied date ranges suggest ordering only; not influence or transmission."
            elif rdate.latest_year < ldate.earliest_year:
                chronology = "right_before_left"
                note = "Non-overlapping supplied date ranges suggest ordering only; not influence or transmission."
            else:
                chronology = "date_ranges_overlap"
                note = "Supplied date ranges overlap; chronological ordering is unresolved."

        return ManuscriptPairComparison(
            left_manuscript_id, right_manuscript_id, len(left), len(right),
            tuple(item.witness_id for item in left),
            tuple(item.witness_id for item in right),
            _label_set_jaccard(left, right), tuple(candidates), chronology, note,
        )

    def compare_all(
        self, *, max_manuscript_pairs: int = 200, max_candidate_matches: int = 100
    ) -> tuple[ManuscriptPairComparison, ...]:
        if isinstance(max_manuscript_pairs, bool) or not isinstance(max_manuscript_pairs, int) or max_manuscript_pairs < 1:
            raise ValueError("max_manuscript_pairs must be a positive integer")
        manuscript_ids = sorted(self._by_manuscript())
        output = []
        for left, right in combinations(manuscript_ids, 2):
            output.append(self.compare_manuscripts(
                left, right, max_candidate_matches=max_candidate_matches
            ))
            if len(output) >= max_manuscript_pairs:
                break
        return tuple(output)

    def export(self) -> dict:
        return {
            "schema": "grimoria.manuscript-corpus.v1",
            "timeline": [asdict(item) for item in self.timeline()],
            "comparisons": [asdict(item) for item in self.compare_all()],
            "witnesses": [asdict(self.witnesses[key]) for key in sorted(self.witnesses)],
            "limitations": [
                "Witness forms and interpretations are human-supplied descriptions, not OCR or image-recognition output.",
                "Lexical overlap and exact transcription matches are retrieval clues, not semantic equivalence.",
                "Chronology uses only explicitly parseable supplied date expressions; conflicting metadata is retained.",
                "Chronological precedence does not establish historical influence, common origin, or transmission.",
                "All semantic and historical conclusions require source-critical human review.",
                "Comparison is bounded and in-memory; no external archive search or durable persistence is performed.",
            ],
        }


def store_corpus_comparison(
    graph: SymbolicDataGraph,
    comparison: ManuscriptPairComparison,
    *,
    experiment_id: str,
) -> SymbolicRecord:
    """Persist a corpus comparison as a hypothesis with links to all input witnesses."""
    if not isinstance(graph, SymbolicDataGraph):
        raise ValueError("graph must be a SymbolicDataGraph")
    if not isinstance(comparison, ManuscriptPairComparison):
        raise ValueError("comparison must be a ManuscriptPairComparison")
    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("experiment_id must be a non-empty string")

    record_id = f"corpus-comparison:{comparison.left_manuscript_id}:{comparison.right_manuscript_id}"
    existing = {item["record_id"] for item in graph.export()["records"]}
    if record_id in existing:
        raise ValueError(f"duplicate corpus comparison: {record_id}")
    witness_ids = tuple(sorted(set(comparison.left_witness_ids + comparison.right_witness_ids)))
    input_ids = tuple(f"historical-witness:{witness_id}" for witness_id in witness_ids)
    existing_inputs = existing.intersection(input_ids)
    if existing_inputs != set(input_ids):
        missing = sorted(set(input_ids) - existing)
        raise ValueError(f"comparison witness records must be ingested first: {missing}")

    source_ids = tuple(sorted({
        source_id
        for item in graph.export()["records"]
        if item["record_id"] in input_ids
        for source_id in item["source_ids"]
    }))
    payload = asdict(comparison)
    record = SymbolicRecord(
        record_id=record_id,
        role="hypothesis",
        payload=payload,
        source_ids=source_ids,
        experiment_id=experiment_id,
        epistemic_status="corpus_level_retrieval_candidates_not_semantic_findings",
        limitations=(
            "Candidate matches are lexical/transcription retrieval clues, not semantic equivalence.",
            "Chronological order is not evidence of influence or transmission.",
            "Human review of primary sources is required before interpretation.",
        ),
    )
    graph.add_record(record)
    for index, input_id in enumerate(input_ids):
        graph.add_relation(SymbolicRelation(
            f"corpus-comparison-input:{comparison.left_manuscript_id}:{comparison.right_manuscript_id}:{index}",
            record_id, input_id, "derived_from",
            "Input witness for a bounded corpus-level comparison; no semantic identity asserted.",
        ))
    return record
