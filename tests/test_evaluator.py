import hashlib
import pytest

from hv5.architecture.evaluator import EvaluationCriterion, EvaluationError, EvaluationPolicy, evaluate_candidate
from hv5.architecture.variation import configuration_digest


def policy(*criteria, require_evidence=False, allowed_paths=("/strategy",)):
    return EvaluationPolicy(
        allowed_paths=allowed_paths,
        criteria=tuple(criteria) or (EvaluationCriterion("iterations-cap", "/strategy/iterations", "max", 20),),
        require_evidence=require_evidence,
    )


def evaluate(baseline, candidate, *, paths=("/strategy/iterations",), rules=None,
             version="v1", proposal_version="v1", proposal_digest=None,
             evidence=None, evidence_digest=None):
    return evaluate_candidate(
        baseline, candidate, baseline_version=version,
        proposal_baseline_version=proposal_version,
        proposal_baseline_digest=proposal_digest or configuration_digest(baseline),
        declared_paths=paths, policy=rules or policy(),
        evidence=evidence, evidence_digest=evidence_digest,
    )


def test_accepts_candidate_when_independent_checks_pass():
    baseline = {"strategy": {"iterations": 10}, "limits": {"cpu": 5}}
    candidate = {"strategy": {"iterations": 8}, "limits": {"cpu": 5}}
    report = evaluate(baseline, candidate, rules=policy(
        EvaluationCriterion("iterations-lower", "/strategy/iterations", "max", 9),
        EvaluationCriterion("cpu-unchanged", "/limits/cpu", "must_not_change"),
    ))
    assert report.outcome == "ACCEPT"
    assert report.changed_paths == ("/strategy/iterations",)
    assert report.baseline_digest != report.candidate_digest
    assert all(check.passed for check in report.checks)


def test_rejects_candidate_that_fails_preregistered_criterion():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 30}}
    report = evaluate(baseline, candidate, rules=policy(EvaluationCriterion("cap", "/strategy/iterations", "max", 20)))
    assert report.outcome == "REJECT"
    assert not next(c for c in report.checks if c.check_id == "cap").passed


def test_rejects_stale_baseline_binding():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 8}}
    report = evaluate(baseline, candidate, proposal_version="old")
    assert report.outcome == "REJECT"


def test_rejects_undeclared_or_unallowlisted_changes():
    baseline = {"strategy": {"iterations": 10}, "limits": {"cpu": 5}}
    candidate = {"strategy": {"iterations": 8}, "limits": {"cpu": 2}}
    report = evaluate(baseline, candidate, paths=("/strategy/iterations",), rules=policy(allowed_paths=("/strategy",)))
    assert report.outcome == "REJECT"
    assert "/limits/cpu" in report.changed_paths


@pytest.mark.parametrize("path", ["/strategy/trust", "/strategy/policy", "/strategy/permissions", "/strategy/resource_ceiling", "/strategy/security"])
def test_rejects_changes_to_protected_fields(path):
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 10}}
    parts = path.strip("/").split("/")
    cursor = candidate
    for part in parts[:-1]:
        cursor = cursor.setdefault(part, {})
    cursor[parts[-1]] = {"enabled": True}
    report = evaluate(baseline, candidate, paths=(path,))
    assert report.outcome == "REJECT"
    assert not next(c for c in report.checks if c.check_id == "authority_invariants").passed


def test_rejects_nested_protected_keys_inside_added_value():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 10, "new": {"nested": {"permissions": {"admin": True}}}}}
    report = evaluate(baseline, candidate, paths=("/strategy/new",))
    assert report.outcome == "REJECT"
    assert any("permissions" in path for path in report.changed_paths)


def test_rejects_removing_ancestor_that_contains_protected_fields():
    baseline = {
        "strategy": {
            "iterations": 10,
            "nested": {"policy": {"version": "v1"}},
        }
    }
    candidate = {}
    report = evaluate(
        baseline, candidate, paths=("/strategy",),
        policy=make_policy(allowed_paths=("/strategy",)),
    )
    assert report.outcome == "REJECT"
    assert any("policy" in path for path in report.changed_paths)
    assert not next(c for c in report.checks if c.check_id == "authority_invariants").passed


def test_requires_and_verifies_evidence():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 8}}
    rules = policy(require_evidence=True)
    assert evaluate(baseline, candidate, rules=rules).outcome == "INCONCLUSIVE"
    evidence = b"independent measurement artifact"
    digest = hashlib.sha256(evidence).hexdigest()
    assert evaluate(baseline, candidate, rules=rules, evidence=evidence, evidence_digest=digest).outcome == "ACCEPT"
    assert evaluate(baseline, candidate, rules=rules, evidence=evidence, evidence_digest="0" * 64).outcome == "INCONCLUSIVE"


def test_hard_failure_is_reject_even_when_evidence_is_missing():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 30}}
    rules = policy(EvaluationCriterion("cap", "/strategy/iterations", "max", 20), require_evidence=True)
    assert evaluate(baseline, candidate, rules=rules).outcome == "REJECT"


def test_candidate_size_limit_is_enforced():
    baseline = {"strategy": {"iterations": 10, "mode": "a"}}
    candidate = {"strategy": {"iterations": 8, "mode": "a" * 500}}
    rules = EvaluationPolicy(allowed_paths=("/strategy",), criteria=(
        EvaluationCriterion("mode-exists", "/strategy/mode", "exists"),
    ), max_candidate_bytes=64)
    report = evaluate(baseline, candidate, paths=("/strategy/iterations", "/strategy/mode"), rules=rules)
    assert report.outcome == "REJECT"
    assert not next(c for c in report.checks if c.check_id == "candidate_size").passed


def test_requires_preregistered_criteria_and_host_allowlist():
    with pytest.raises(EvaluationError):
        EvaluationPolicy(allowed_paths=("/strategy",), criteria=())
    with pytest.raises(EvaluationError):
        EvaluationPolicy(allowed_paths=(), criteria=(EvaluationCriterion("exists", "/strategy/x", "exists"),))


def test_rejects_duplicate_criterion_ids():
    item = EvaluationCriterion("same", "/strategy/x", "exists")
    with pytest.raises(EvaluationError):
        EvaluationPolicy(allowed_paths=("/strategy",), criteria=(item, item))


def test_reports_are_deterministic():
    baseline = {"strategy": {"iterations": 10}}
    candidate = {"strategy": {"iterations": 8}}
    assert evaluate(baseline, candidate) == evaluate(baseline, candidate)
