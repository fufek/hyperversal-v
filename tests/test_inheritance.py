import hashlib

import pytest

from hv5.architecture.evaluator import EvaluationCriterion, EvaluationPolicy, evaluate_candidate
from hv5.architecture.inheritance import (
    InheritanceApproval,
    InheritanceError,
    evaluation_report_digest,
    stage_inheritance,
)


class MemoryStore:
    def __init__(self):
        self.items = {}

    def put(self, content):
        digest = hashlib.sha256(content).hexdigest()
        self.items[digest] = content
        return digest


class MemoryAudit:
    def __init__(self, fail_on=None):
        self.events = []
        self.fail_on = fail_on

    def append(self, **event):
        if self.fail_on == event["outcome"]:
            raise OSError("audit unavailable")
        self.events.append(event)


def setup_case():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 8}}
    policy = EvaluationPolicy(
        allowed_paths=("/strategy",),
        criteria=(EvaluationCriterion("iteration-cap", "/strategy/iterations", "max", 9),),
    )
    from hv5.architecture.variation import configuration_digest
    report = evaluate_candidate(
        baseline, candidate, baseline_version="v1", proposal_baseline_version="v1",
        proposal_baseline_digest=configuration_digest(baseline),
        declared_paths=("/strategy/iterations",), policy=policy,
    )
    approval = InheritanceApproval(
        approval_id="approval-001",
        request_id="request-001",
        approved_by="owner-root",
        action="evolution.inherit.stage",
        baseline_digest=report.baseline_digest,
        candidate_digest=report.candidate_digest,
        evaluation_report_digest=evaluation_report_digest(report),
        expires_at=2000,
    )
    return baseline, candidate, report, approval


def stage(baseline, candidate, report, approval, *, store=None, audit=None,
          owner="owner-root", approval_ok=True, evaluation_ok=True, time=1000):
    return stage_inheritance(
        baseline, candidate, owner_id=owner, approval=approval,
        evaluation_report=report,
        approval_verifier=lambda item: approval_ok,
        evaluation_verifier=lambda *args: evaluation_ok,
        evidence_store=store or MemoryStore(),
        audit_sink=audit or MemoryAudit(),
        now=lambda: time,
    )


def test_stages_only_owner_approved_and_independently_verified_candidate():
    baseline, candidate, report, approval = setup_case()
    store, audit = MemoryStore(), MemoryAudit()
    result = stage(baseline, candidate, report, approval, store=store, audit=audit)
    assert result.candidate_digest == report.candidate_digest
    assert result.storage_digest == result.candidate_digest
    assert store.items[result.storage_digest]
    assert [event["outcome"] for event in audit.events] == ["AUTHORIZED", "STAGED"]


def test_rejects_non_owner_approval():
    baseline, candidate, report, approval = setup_case()
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="configured owner"):
        stage(baseline, candidate, report, approval, owner="other-owner", audit=audit)
    assert audit.events[-1]["outcome"] == "DENY"


def test_rejects_invalid_owner_signature():
    baseline, candidate, report, approval = setup_case()
    store, audit = MemoryStore(), MemoryAudit()
    with pytest.raises(InheritanceError, match="could not be verified"):
        stage(baseline, candidate, report, approval, store=store, audit=audit, approval_ok=False)
    assert not store.items
    assert audit.events[-1]["outcome"] == "DENY"


def test_rejects_report_not_independently_verified():
    baseline, candidate, report, approval = setup_case()
    store, audit = MemoryStore(), MemoryAudit()
    with pytest.raises(InheritanceError, match="re-verified"):
        stage(baseline, candidate, report, approval, store=store, audit=audit, evaluation_ok=False)
    assert not store.items
    assert audit.events[-1]["outcome"] == "DENY"


def test_rejects_report_without_accept_outcome():
    baseline, candidate, report, approval = setup_case()
    from dataclasses import replace
    rejected = replace(report, outcome="REJECT")
    changed_approval = replace(
        approval, evaluation_report_digest=evaluation_report_digest(rejected)
    )
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="only an ACCEPT"):
        stage(baseline, candidate, rejected, changed_approval, audit=audit)
    assert audit.events[-1]["outcome"] == "DENY"


def test_rejects_approval_bound_to_different_candidate():
    baseline, candidate, report, approval = setup_case()
    changed = {"strategy": {"iterations": 7}}
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="not bound"):
        stage(baseline, changed, report, approval, audit=audit)
    assert audit.events[-1]["outcome"] == "DENY"


def test_inheritance_rechecks_protected_fields_even_if_verifier_claims_accept():
    from types import SimpleNamespace
    baseline = {"strategy": {"iterations": 10, "nested": {"policy": {"version": "v1"}}}}
    candidate = {}
    baseline_bytes = __import__("json").dumps(
        baseline, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    candidate_bytes = b"{}"
    baseline_digest = hashlib.sha256(baseline_bytes).hexdigest()
    candidate_digest = hashlib.sha256(candidate_bytes).hexdigest()
    report = SimpleNamespace(
        outcome="ACCEPT", evaluator_version="1.0",
        baseline_digest=baseline_digest, candidate_digest=candidate_digest,
        changed_paths=("/strategy", "/strategy/nested/policy"),
        checks=(), evidence_digest=None,
    )
    approval = InheritanceApproval(
        approval_id="approval-protected",
        request_id="request-protected",
        approved_by="owner-root",
        action="evolution.inherit.stage",
        baseline_digest=baseline_digest,
        candidate_digest=candidate_digest,
        evaluation_report_digest=evaluation_report_digest(report),
        expires_at=2000,
    )
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="protected authority"):
        stage(baseline, candidate, report, approval, audit=audit, evaluation_ok=True)
    assert audit.events[-1]["outcome"] == "DENY"


def test_rejects_expired_approval():
    baseline, candidate, report, approval = setup_case()
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="expired"):
        stage(baseline, candidate, report, approval, audit=audit, time=2000)
    assert audit.events[-1]["outcome"] == "DENY"


def test_fails_closed_when_authorization_audit_is_unavailable():
    baseline, candidate, report, approval = setup_case()
    store, audit = MemoryStore(), MemoryAudit(fail_on="AUTHORIZED")
    with pytest.raises(InheritanceError, match="audit failed"):
        stage(baseline, candidate, report, approval, store=store, audit=audit)
    assert not store.items


def test_storage_failure_is_audited_and_not_activated():
    class BrokenStore:
        def put(self, content):
            raise OSError("disk full")
    baseline, candidate, report, approval = setup_case()
    audit = MemoryAudit()
    with pytest.raises(InheritanceError, match="staging write failed"):
        stage(baseline, candidate, report, approval, store=BrokenStore(), audit=audit)
    assert [event["outcome"] for event in audit.events] == ["AUTHORIZED", "STORAGE_FAILED"]


def test_final_audit_failure_never_reports_success():
    baseline, candidate, report, approval = setup_case()
    store, audit = MemoryStore(), MemoryAudit(fail_on="STAGED")
    with pytest.raises(InheritanceError, match="final audit append failed"):
        stage(baseline, candidate, report, approval, store=store, audit=audit)
    assert report.candidate_digest in store.items


def test_report_digest_changes_when_any_evaluation_field_changes():
    baseline, candidate, report, approval = setup_case()
    from dataclasses import replace
    assert evaluation_report_digest(replace(report, outcome="REJECT")) != evaluation_report_digest(report)
