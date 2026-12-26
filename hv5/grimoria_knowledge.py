"""Grimoria's evidence-aware knowledge graph and bounded discovery cycle.

Documents are ingested as source material, not silently promoted to facts.
Claims require explicit evidence links. Research callbacks are supplied by the
caller; this module never executes generated source or runs arbitrary commands.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Literal, Sequence


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    name: str
    media_type: str
    digest_sha256: str
    content: str


@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    source_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    claim_id: str
    source_id: str
    polarity: Literal["supports", "refutes"]
    description: str


@dataclass(frozen=True)
class ResearchQuestion:
    question_id: str
    claim_id: str
    kind: Literal["unsupported_claim", "conflicting_evidence"]
    question: str


@dataclass(frozen=True)
class ResearchProposal:
    proposal_id: str
    question_id: str
    hypothesis: str
    method: str


@dataclass(frozen=True)
class ExperimentResult:
    outcome: Literal["supports", "refutes", "inconclusive"]
    observation: str
    limitations: str


@dataclass(frozen=True)
class DiscoveryCycleReport:
    questions: tuple[ResearchQuestion, ...]
    proposals: tuple[ResearchProposal, ...]
    completed: tuple[dict, ...]
    remaining_gaps: tuple[str, ...]


class KnowledgeGraph:
    """Append-only in-memory graph. Persistence/export is intentionally separate."""

    def __init__(self) -> None:
        self.sources: dict[str, SourceRecord] = {}
        self.claims: dict[str, Claim] = {}
        self.evidence: dict[str, Evidence] = {}
        self.proposals: dict[str, ResearchProposal] = {}
        self.observations: dict[str, tuple[str, str]] = {}

    def add_source(self, source: SourceRecord) -> None:
        if not isinstance(source, SourceRecord):
            raise ValueError("source must be a SourceRecord")
        if source.source_id in self.sources:
            raise ValueError("duplicate source_id")
        if not source.source_id.strip() or not source.name.strip() or not source.content:
            raise ValueError("source fields must be non-empty")
        digest = hashlib.sha256(source.content.encode("utf-8")).hexdigest()
        if source.digest_sha256 != digest:
            raise ValueError("source digest does not match content")
        self.sources[source.source_id] = source

    def ingest_file(self, path: str | Path, *, source_id: str) -> SourceRecord:
        """Read a local text/CSV/JSON/GraphML file and retain its exact digest.

        The original content is preserved. Structured formats are validated
        enough to produce searchable observations, but no claim is inferred.
        """
        file_path = Path(path)
        suffix = file_path.suffix.lower()
        allowed = {".txt", ".md", ".csv", ".json", ".graphml"}
        if suffix not in allowed:
            raise ValueError(f"unsupported source format: {suffix}")
        raw = file_path.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("source file is empty")
        if suffix == ".json":
            json.loads(raw, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
        elif suffix == ".csv":
            list(csv.reader(raw.splitlines()))
        elif suffix == ".graphml":
            root = ET.fromstring(raw)
            if root.tag.rsplit("}", 1)[-1] != "graphml":
                raise ValueError("GraphML source must have graphml root")
        media = {".txt": "text/plain", ".md": "text/markdown", ".csv": "text/csv",
                 ".json": "application/json", ".graphml": "application/graphml+xml"}[suffix]
        source = SourceRecord(source_id, file_path.name, media,
                              hashlib.sha256(raw.encode("utf-8")).hexdigest(), raw)
        self.add_source(source)
        lines = tuple(line.strip() for line in raw.splitlines() if line.strip())
        self.observations[source_id] = (source_id, "\\n".join(lines))
        return source

    def add_claim(self, claim: Claim) -> None:
        if not isinstance(claim, Claim) or not claim.claim_id.strip() or not claim.text.strip():
            raise ValueError("claim requires non-empty ID and text")
        if claim.claim_id in self.claims:
            raise ValueError("duplicate claim_id")
        if not isinstance(claim.source_ids, tuple) or any(
            not isinstance(source_id, str) or not source_id.strip()
            for source_id in claim.source_ids
        ):
            raise ValueError("claim source_ids must be a tuple of non-empty strings")
        if len(set(claim.source_ids)) != len(claim.source_ids):
            raise ValueError("claim source_ids must be unique")
        if any(source_id not in self.sources for source_id in claim.source_ids):
            raise ValueError("claim references an unknown source")
        self.claims[claim.claim_id] = claim

    def add_evidence(self, item: Evidence) -> None:
        if not isinstance(item, Evidence) or not item.evidence_id.strip() or not item.description.strip():
            raise ValueError("evidence requires non-empty ID and description")
        if item.evidence_id in self.evidence:
            raise ValueError("duplicate evidence_id")
        if item.claim_id not in self.claims or item.source_id not in self.sources:
            raise ValueError("evidence must reference an existing claim and source")
        if item.polarity not in ("supports", "refutes"):
            raise ValueError("evidence polarity must be supports or refutes")
        self.evidence[item.evidence_id] = item

    def detect_gaps(self) -> tuple[ResearchQuestion, ...]:
        questions = []
        for claim_id, claim in sorted(self.claims.items()):
            related = [item for item in self.evidence.values() if item.claim_id == claim_id]
            has_support = any(item.polarity == "supports" for item in related)
            has_refutation = any(item.polarity == "refutes" for item in related)
            if not related:
                questions.append(ResearchQuestion(
                    f"gap:{claim_id}", claim_id, "unsupported_claim",
                    f"What evidence could independently test this claim: {claim.text}",
                ))
            elif has_support and has_refutation:
                questions.append(ResearchQuestion(
                    f"conflict:{claim_id}", claim_id, "conflicting_evidence",
                    f"Which conditions explain the conflicting evidence for: {claim.text}",
                ))
        return tuple(questions)

    def export(self) -> dict:
        return {
            "schema_version": "1.0",
            "kind": "grimoria-knowledge-graph",
            "sources": [vars(item) for item in self.sources.values()],
            "claims": [vars(item) for item in self.claims.values()],
            "evidence": [vars(item) for item in self.evidence.values()],
            "proposals": [vars(item) for item in self.proposals.values()],
            "gaps": [vars(item) for item in self.detect_gaps()],
            "limitations": [
                "Ingested text is source material, not automatically verified knowledge.",
                "Claim extraction and source credibility assessment require explicit review.",
                "Evidence links record provenance but do not prove truth.",
                "The graph is in-memory; durable storage and signed provenance are not implemented.",
            ],
        }


Researcher = Callable[[ResearchQuestion], ResearchProposal]
Investigator = Callable[[ResearchProposal], ExperimentResult]


def run_discovery_cycle(
    graph: KnowledgeGraph,
    researcher: Researcher,
    investigator: Investigator,
    *,
    max_questions: int = 8,
) -> DiscoveryCycleReport:
    """Run one bounded propose/test cycle and preserve inconclusive outcomes."""
    if not isinstance(graph, KnowledgeGraph):
        raise ValueError("graph must be a KnowledgeGraph")
    if isinstance(max_questions, bool) or not isinstance(max_questions, int) or max_questions < 1:
        raise ValueError("max_questions must be a positive integer")
    if not callable(researcher) or not callable(investigator):
        raise ValueError("researcher and investigator must be callable")

    questions = graph.detect_gaps()[:max_questions]
    proposals: list[ResearchProposal] = []
    completed: list[dict] = []
    for question in questions:
        proposal = researcher(question)
        if not isinstance(proposal, ResearchProposal):
            raise ValueError("researcher must return a ResearchProposal")
        if proposal.question_id != question.question_id:
            raise ValueError("proposal must refer to the current question")
        if not proposal.proposal_id.strip() or not proposal.hypothesis.strip() or not proposal.method.strip():
            raise ValueError("proposal fields must be non-empty")
        if proposal.proposal_id in graph.proposals:
            raise ValueError("duplicate proposal_id")
        graph.proposals[proposal.proposal_id] = proposal
        proposals.append(proposal)

        result = investigator(proposal)
        if not isinstance(result, ExperimentResult):
            raise ValueError("investigator must return an ExperimentResult")
        if result.outcome not in ("supports", "refutes", "inconclusive"):
            raise ValueError("invalid experiment outcome")
        if not result.observation.strip() or not result.limitations.strip():
            raise ValueError("experiment observation and limitations are required")

        source_id = f"experiment:{proposal.proposal_id}"
        content = json.dumps({
            "proposal": proposal.proposal_id,
            "hypothesis": proposal.hypothesis,
            "method": proposal.method,
            "outcome": result.outcome,
            "observation": result.observation,
            "limitations": result.limitations,
        }, sort_keys=True, ensure_ascii=False)
        source = SourceRecord(
            source_id, source_id, "application/vnd.hyperversal.experiment+json",
            hashlib.sha256(content.encode("utf-8")).hexdigest(), content,
        )
        graph.add_source(source)
        if result.outcome != "inconclusive":
            graph.add_evidence(Evidence(
                f"evidence:{proposal.proposal_id}", question.claim_id,
                source_id, result.outcome, result.observation,
            ))
        completed.append({
            "proposal_id": proposal.proposal_id,
            "claim_id": question.claim_id,
            "outcome": result.outcome,
            "observation": result.observation,
            "limitations": result.limitations,
            "source_id": source_id,
        })
    return DiscoveryCycleReport(
        questions=questions,
        proposals=tuple(proposals),
        completed=tuple(completed),
        remaining_gaps=tuple(item.question_id for item in graph.detect_gaps()),
    )



def main(argv: Sequence[str] | None = None) -> int:
    """Ingest source files and reviewed claims, then emit an auditable graph."""
    parser = argparse.ArgumentParser(description="Build a Grimoria evidence knowledge graph")
    parser.add_argument("sources", nargs="+", help="TXT, Markdown, CSV, JSON, or GraphML files")
    parser.add_argument("--claims", help="JSON file containing a list of reviewed claim objects")
    parser.add_argument("--output", default="grimoria-knowledge.json")
    args = parser.parse_args(argv)
    graph = KnowledgeGraph()
    try:
        for index, source_path in enumerate(args.sources):
            graph.ingest_file(source_path, source_id=f"source-{index + 1}")
        if args.claims:
            claim_data = json.loads(Path(args.claims).read_text(encoding="utf-8"))
            if not isinstance(claim_data, list):
                raise ValueError("claims file must contain a JSON list")
            for item in claim_data:
                if not isinstance(item, dict):
                    raise ValueError("each claim must be a JSON object")
                graph.add_claim(Claim(
                    item["claim_id"], item["text"], tuple(item.get("source_ids", ()))
                ))
        report = graph.export()
        rendered = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\\n"
        Path(args.output).write_text(rendered, encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"hv5-grimoria-knowledge: error: {exc}\\n")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
