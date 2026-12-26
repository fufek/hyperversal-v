"""Proposal-only comparison of independently produced research assessments."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .cognitive_program import ResearchProgramError

_VALID_OUTCOMES = {"supports", "contradicts", "inconclusive"}

def coordinate_research_teams(
    *,
    program_id: str,
    task_id: str,
    assessments: list[dict[str, Any]],
    evidence_verifier: Callable[[dict[str, Any]], bool],
    min_independent_domains: int = 2,
) -> dict[str, Any]:
    """Compare peer assessments without majority voting or automatic resolution.

    Each assessment declares a team, an independently governed trust domain,
    a claim identifier, an outcome, and evidence provenance. A host-owned
    verifier must accept each assessment. Evidence lineage overlap across
    trust domains prevents a claim of independent replication.
    """
    if not isinstance(program_id, str) or not program_id.strip():
        raise ResearchProgramError("program_id must be non-empty")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ResearchProgramError("task_id must be non-empty")
    if not callable(evidence_verifier):
        raise ResearchProgramError("a host-owned evidence_verifier is required")
    if (
        isinstance(min_independent_domains, bool)
        or not isinstance(min_independent_domains, int)
        or min_independent_domains < 2
    ):
        raise ResearchProgramError("min_independent_domains must be an integer >= 2")
    if not isinstance(assessments, list) or not assessments or len(assessments) > 256:
        raise ResearchProgramError("assessments must contain 1..256 items")

    seen_teams: set[str] = set()
    normalized: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    verifier_errors = 0

    for index, item in enumerate(assessments):
        if not isinstance(item, dict):
            raise ResearchProgramError("each assessment must be an object")
        team_id = item.get("team_id")
        domain = item.get("independence_domain")
        claim_id = item.get("claim_id")
        outcome = item.get("outcome")
        evidence = item.get("evidence")
        if any(not isinstance(value, str) or not value.strip() for value in (team_id, domain, claim_id)):
            raise ResearchProgramError("team_id, independence_domain, and claim_id are required")
        if team_id in seen_teams:
            raise ResearchProgramError(f"duplicate team_id: {team_id}")
        seen_teams.add(team_id)
        if not isinstance(outcome, str) or outcome not in _VALID_OUTCOMES:
            raise ResearchProgramError(f"assessment {team_id} has unsupported outcome")
        if not isinstance(evidence, list) or not evidence:
            raise ResearchProgramError(f"assessment {team_id} requires evidence provenance")
        normalized_evidence = []
        for reference in evidence:
            if not isinstance(reference, dict):
                raise ResearchProgramError(f"assessment {team_id} has malformed evidence")
            evidence_id = reference.get("evidence_id")
            digest = reference.get("sha256")
            source_id = reference.get("source_id")
            lineage_id = reference.get("lineage_id")
            if any(not isinstance(value, str) or not value.strip()
                   for value in (evidence_id, source_id, lineage_id)):
                raise ResearchProgramError(f"assessment {team_id} evidence requires id, source_id, and lineage_id")
            if (
                not isinstance(digest, str)
                or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)
            ):
                raise ResearchProgramError(f"assessment {team_id} evidence digest must be lowercase SHA-256")
            normalized_evidence.append({
                "evidence_id": evidence_id,
                "sha256": digest,
                "source_id": source_id,
                "lineage_id": lineage_id,
            })
        if len({entry["evidence_id"] for entry in normalized_evidence}) != len(normalized_evidence):
            raise ResearchProgramError(f"assessment {team_id} has duplicate evidence ids")

        record = {
            "team_id": team_id,
            "independence_domain": domain,
            "claim_id": claim_id,
            "outcome": outcome,
            "evidence": normalized_evidence,
        }
        try:
            accepted = evidence_verifier(dict(item))
        except Exception:
            accepted = False
            verifier_errors += 1
        if accepted is not True:
            rejected.append({"team_id": team_id, "reason": "host evidence verifier rejected assessment"})
            continue
        normalized.append(record)

    by_claim: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for assessment in normalized:
        by_claim[assessment["claim_id"]].append(assessment)

    claim_reports = []
    for claim_id in sorted(by_claim):
        group = by_claim[claim_id]
        outcomes = sorted({item["outcome"] for item in group})
        domains = sorted({item["independence_domain"] for item in group})
        lineage_by_domain: dict[str, set[str]] = defaultdict(set)
        for item in group:
            for reference in item["evidence"]:
                lineage_by_domain[item["independence_domain"]].add(reference["lineage_id"])

        overlaps = []
        for i, left in enumerate(domains):
            for right in domains[i + 1:]:
                shared = sorted(lineage_by_domain[left] & lineage_by_domain[right])
                if shared:
                    overlaps.append({
                        "domain_a": left,
                        "domain_b": right,
                        "shared_lineage_ids": shared,
                    })

        if len(outcomes) > 1:
            status = "DIVERGENT"
        elif overlaps:
            status = "CORRELATED_EVIDENCE"
        elif len(domains) < min_independent_domains:
            status = "INSUFFICIENT_INDEPENDENT_DOMAINS"
        elif outcomes == ["inconclusive"]:
            status = "CONVERGED_INCONCLUSIVE"
        elif outcomes == ["supports"]:
            status = "CONVERGED_SUPPORT"
        else:
            status = "CONVERGED_CONTRADICTION"

        claim_reports.append({
            "claim_id": claim_id,
            "status": status,
            "outcomes": outcomes,
            "team_ids": sorted(item["team_id"] for item in group),
            "independence_domains": domains,
            "independent_domain_count": len(domains),
            "lineage_overlaps": overlaps,
            "evidence_hashes": sorted({
                reference["sha256"]
                for item in group for reference in item["evidence"]
            }),
        })

    if not normalized:
        overall = "INSUFFICIENT_VERIFIED_ASSESSMENTS"
    elif any(item["status"] == "DIVERGENT" for item in claim_reports):
        overall = "DIVERGENT"
    elif any(item["status"] == "CORRELATED_EVIDENCE" for item in claim_reports):
        overall = "CORRELATED_EVIDENCE"
    elif any(item["status"] == "INSUFFICIENT_INDEPENDENT_DOMAINS" for item in claim_reports):
        overall = "INSUFFICIENT_INDEPENDENT_DOMAINS"
    elif any(item["status"] == "CONVERGED_INCONCLUSIVE" for item in claim_reports):
        overall = "CONVERGED_INCONCLUSIVE"
    elif any(item["status"] == "CONVERGED_CONTRADICTION" for item in claim_reports):
        overall = "CONVERGED_CONTRADICTION"
    else:
        overall = "CONVERGED_SUPPORT"

    return {
        "schema_version": "1.0",
        "program_id": program_id,
        "task_id": task_id,
        "overall_status": overall,
        "claim_reports": claim_reports,
        "accepted_assessment_count": len(normalized),
        "rejected_assessments": rejected,
        "verifier_error_count": verifier_errors,
        "resolution": "No majority vote, recency rule, or automatic winner selection is applied.",
        "governance": {
            "executes_research": False,
            "changes_program_plan": False,
            "writes_memory": False,
            "authorizes_resource_use": False,
            "resolves_disagreement_automatically": False,
            "execution_authorized": False,
            "owner_approval_required": True,
        },
        "limitations": [
            "Independence domains are host-reviewed declarations, not proof of organizational independence.",
            "Evidence lineage identifiers must be assigned and checked by a trusted provenance process.",
            "The host verifier must be controlled outside agent processes.",
            "Matching outcomes do not establish scientific truth.",
            "This module does not transport messages or synchronize distributed memory.",
        ],
    }
