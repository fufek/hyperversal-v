"""Cross-domain, provenance-preserving synthesis for Grimoria."""
from __future__ import annotations
import hashlib, json, re
from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Literal

Domain = Literal["text","image","symbol","alchemy","astrology","botany","mathematics","chronology","codicology","provenance","other"]
EvidenceStatus = Literal["catalog_report","transcribed","human_observed","instrument_measured","secondary_literature","synthetic_example"]
Assessment = Literal["supports","refutes","unresolved","not_comparable"]
_STOPWORDS = {"the","and","of","in","on","at","to","a","an","with","for","from","or","is","are","by","as","this","that","about","folio","manuscript","page"}

def _required(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")

def _tokens(value: str) -> frozenset[str]:
    return frozenset(t for t in re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE)
                     if len(t) > 1 and t not in _STOPWORDS)

@dataclass(frozen=True)
class ResearchArtifact:
    artifact_id: str
    manuscript_id: str
    folio: str
    domain: Domain
    artifact_type: str
    label: str
    description: str
    source_id: str
    source_url: str
    evidence_status: EvidenceStatus
    date_note: str = "unknown"
    def __post_init__(self):
        for f in ("artifact_id","manuscript_id","folio","artifact_type","label","description","source_id","source_url","date_note"):
            _required(getattr(self,f), f)
        if self.domain not in {"text","image","symbol","alchemy","astrology","botany","mathematics","chronology","codicology","provenance","other"}:
            raise ValueError("unsupported domain")
        if self.evidence_status not in {"catalog_report","transcribed","human_observed","instrument_measured","secondary_literature","synthetic_example"}:
            raise ValueError("unsupported evidence_status")
        if not self.source_url.startswith("https://"):
            raise ValueError("source_url must use HTTPS")

@dataclass(frozen=True)
class SynthesisCandidate:
    candidate_id: str
    left_artifact_id: str
    right_artifact_id: str
    domains: tuple[str,str]
    lexical_overlap: float
    shared_terms: tuple[str,...]
    rationale: str
    status: Literal["requires_human_review"] = "requires_human_review"

@dataclass(frozen=True)
class CandidateAssessment:
    candidate_id: str
    decision: Assessment
    rationale: str
    reviewer: str
    supporting_source_ids: tuple[str,...]

class CrossDomainSynthesis:
    """Append-only register; lexical matches are retrieval leads, never findings."""
    def __init__(self):
        self.artifacts: dict[str,ResearchArtifact] = {}
        self.assessments: dict[str,CandidateAssessment] = {}
    def add_artifact(self, artifact: ResearchArtifact) -> None:
        if not isinstance(artifact, ResearchArtifact): raise ValueError("artifact must be a ResearchArtifact")
        if artifact.artifact_id in self.artifacts: raise ValueError("duplicate artifact_id")
        self.artifacts[artifact.artifact_id] = artifact
    def generate_candidates(self, *, max_candidates: int = 500, minimum_overlap: float = 0.15) -> tuple[SynthesisCandidate,...]:
        if isinstance(max_candidates,bool) or not isinstance(max_candidates,int) or max_candidates < 1:
            raise ValueError("max_candidates must be a positive integer")
        if isinstance(minimum_overlap,bool) or not isinstance(minimum_overlap,(int,float)) or not 0 <= minimum_overlap <= 1:
            raise ValueError("minimum_overlap must be between 0 and 1")
        out=[]
        items=sorted(self.artifacts.values(),key=lambda x:x.artifact_id)
        for left,right in combinations(items,2):
            if left.domain == right.domain: continue
            a=_tokens(left.label+" "+left.description); b=_tokens(right.label+" "+right.description)
            shared=tuple(sorted(a & b)); union=a|b
            score=len(shared)/len(union) if union else 0.0
            if not shared or score < minimum_overlap: continue
            digest=hashlib.sha256(f"{left.artifact_id}\0{right.artifact_id}".encode()).hexdigest()[:16]
            out.append(SynthesisCandidate(
                f"candidate:{digest}",left.artifact_id,right.artifact_id,
                (left.domain,right.domain),score,shared,
                "Lexical co-occurrence is a retrieval signal only; inspect cited folios and sources before interpretation."
            ))
        out.sort(key=lambda x:(-x.lexical_overlap,x.left_artifact_id,x.right_artifact_id))
        return tuple(out[:max_candidates])
    def assess_candidate(self,candidate:SynthesisCandidate,*,decision:Assessment,rationale:str,reviewer:str,supporting_source_ids:tuple[str,...])->CandidateAssessment:
        if not isinstance(candidate,SynthesisCandidate): raise ValueError("candidate must be a SynthesisCandidate")
        _required(rationale,"rationale"); _required(reviewer,"reviewer")
        if decision not in ("supports","refutes","unresolved","not_comparable"): raise ValueError("invalid assessment decision")
        if not isinstance(supporting_source_ids,tuple) or not supporting_source_ids: raise ValueError("supporting_source_ids must be a non-empty tuple")
        known={x.source_id for x in self.artifacts.values()}
        if any(not isinstance(x,str) or not x.strip() or x not in known for x in supporting_source_ids):
            raise ValueError("assessment references a source not present in the synthesis set")
        if candidate.candidate_id in self.assessments: raise ValueError("candidate already assessed")
        if candidate.left_artifact_id not in self.artifacts or candidate.right_artifact_id not in self.artifacts:
            raise ValueError("candidate artifacts must exist in this synthesis set")
        result=CandidateAssessment(candidate.candidate_id,decision,rationale,reviewer,tuple(dict.fromkeys(supporting_source_ids)))
        self.assessments[candidate.candidate_id]=result
        return result
    def export(self)->dict:
        return {"schema":"grimoria.cross-domain-synthesis.v1",
            "artifacts":[asdict(x) for x in sorted(self.artifacts.values(),key=lambda x:x.artifact_id)],
            "candidates":[asdict(x) for x in self.generate_candidates()],
            "assessments":[asdict(x) for x in sorted(self.assessments.values(),key=lambda x:x.candidate_id)],
            "limitations":["Lexical overlap is not semantic equivalence.","Catalog descriptions and secondary literature are not direct visual observations.","Chronological precedence does not establish influence or transmission.","Candidate links require human source-critical review.","No supernatural efficacy, historical identity, or causal relationship is inferred."]}
    def to_json(self)->str:
        return json.dumps(self.export(),ensure_ascii=False,sort_keys=True,indent=2)
