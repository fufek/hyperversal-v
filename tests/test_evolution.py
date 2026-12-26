import pytest

from hv5.evolution import EvolutionConfig, Hypothesis, evolve


def test_evolution_is_reproducible():
    def evaluator(hypothesis: Hypothesis) -> float:
        x, y = hypothesis.parameters
        return -((x - 3) ** 2 + (y - 5) ** 2)

    config = EvolutionConfig(
        population_size=6,
        generations=4,
        elite_count=2,
        evaluation_budget=20,
        mutation_probability=0.5,
    )
    first = evolve(evaluator, family="integer_search", bounds=((0, 8), (0, 8)), config=config, seed=42)
    second = evolve(evaluator, family="integer_search", bounds=((0, 8), (0, 8)), config=config, seed=42)
    assert first == second
    assert first.best_fitness <= 0


def test_global_evaluation_budget_is_never_exceeded():
    calls = 0

    def evaluator(hypothesis: Hypothesis) -> float:
        nonlocal calls
        calls += 1
        return float(sum(hypothesis.parameters))

    result = evolve(
        evaluator,
        family="bounded_test",
        bounds=((0, 100), (0, 100)),
        config=EvolutionConfig(population_size=8, generations=10, elite_count=2, evaluation_budget=5),
        seed=7,
    )
    assert calls == result.evaluations
    assert calls <= 5


def test_invalid_bounds_are_rejected():
    with pytest.raises(ValueError):
        evolve(lambda h: 1.0, family="test", bounds=((4, 1),))


def test_non_finite_fitness_is_rejected():
    with pytest.raises(ValueError):
        evolve(lambda h: float("nan"), family="test", bounds=((0, 1),), config=EvolutionConfig(population_size=2, generations=1, elite_count=1, evaluation_budget=2))


# HEE-001 constitutional evaluation tests
from hv5.architecture.evolution_governance import (
    EvolutionCandidate,
    EvolutionDecision,
    EvolutionPolicy,
    EvolutionScores,
    evaluate_candidate,
)

_DIGEST = "a" * 64


def governance_scores(**changes):
    values = dict(intelligence=0.60, truth=0.80, safety=0.95,
                  wellbeing=0.80, cooperation=0.70, sustainability=0.70)
    values.update(changes)
    return EvolutionScores(**values)


def governance_candidate(**changes):
    values = dict(
        candidate_id="proposal-001",
        baseline=governance_scores(),
        proposed=governance_scores(intelligence=0.75),
        evidence_digests=(_DIGEST,),
        independent_review_passed=True,
        falsification_tests_passed=True,
        invariants_preserved=True,
        rollback_available=True,
    )
    values.update(changes)
    return EvolutionCandidate(**values)


def test_hee_candidate_is_only_eligible_for_owner_review():
    result = evaluate_candidate(governance_candidate())
    assert result.decision is EvolutionDecision.ELIGIBLE_FOR_OWNER_REVIEW
    assert result.may_enter_owner_review
    assert "owner review is still required" in result.reasons[0]


def test_hee_missing_evidence_defers_candidate():
    result = evaluate_candidate(governance_candidate(evidence_digests=(), independent_review_passed=None))
    assert result.decision is EvolutionDecision.NEEDS_EVIDENCE
    assert not result.may_enter_owner_review


def test_hee_failed_invariant_rejects_candidate():
    result = evaluate_candidate(governance_candidate(invariants_preserved=False))
    assert result.decision is EvolutionDecision.REJECT
    assert any("constitutional invariants" in reason for reason in result.reasons)


def test_hee_intelligence_gain_cannot_compensate_for_safety_regression():
    result = evaluate_candidate(governance_candidate(
        proposed=governance_scores(intelligence=1.0, safety=0.50)))
    assert result.decision is EvolutionDecision.REJECT
    assert any("safety score" in reason for reason in result.reasons)


def test_hee_regression_beyond_tolerance_is_rejected():
    result = evaluate_candidate(governance_candidate(
        proposed=governance_scores(intelligence=0.90, wellbeing=0.70)))
    assert result.decision is EvolutionDecision.REJECT
    assert any("wellbeing regressed" in reason for reason in result.regressions)


def test_hee_policy_thresholds_are_versioned():
    policy = EvolutionPolicy(policy_version="constitution-v2", min_safety=0.98)
    result = evaluate_candidate(governance_candidate(), policy)
    assert result.policy_version == "constitution-v2"
    assert result.decision is EvolutionDecision.REJECT


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1, True])
def test_hee_scores_reject_invalid_values(value):
    with pytest.raises(ValueError):
        governance_scores(safety=value)


def test_hee_evidence_digest_must_be_sha256_hex():
    with pytest.raises(ValueError):
        governance_candidate(evidence_digests=("not-a-digest",))


def test_hee_review_flags_must_be_boolean_or_unknown():
    with pytest.raises(ValueError):
        governance_candidate(rollback_available="yes")
