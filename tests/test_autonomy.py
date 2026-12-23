import json

import pytest

from hv5.autonomy.controller import PromotionPolicy, run_evolution_cycle
from hv5.evolution.engine import EvolutionConfig, Hypothesis


def objective(hypothesis: Hypothesis) -> float:
    x, y = hypothesis.parameters
    return -((x - 4) ** 2 + (y - 2) ** 2)


def confirmation(hypothesis: Hypothesis) -> float:
    # Separate held-out confirmation metric with the same optimum.
    return objective(hypothesis)


def test_autonomy_promotes_only_after_confirmation_and_gate(tmp_path):
    result = run_evolution_cycle(
        objective, confirmation, profile_name="demo", family="demo",
        baseline=(0, 0), bounds=((0, 5), (0, 5)), seed=19,
        evolution_config=EvolutionConfig(population_size=10, generations=8,
                                         elite_count=2, evaluation_budget=80),
        promotion_policy=PromotionPolicy(minimum_improvement=0.1),
        quality_gate=lambda candidate: True, output_dir=tmp_path,
    )
    assert result.promoted
    active = json.loads((tmp_path / "profiles" / "demo.json").read_text())
    assert active["parameters"] == list(result.candidate_parameters)
    assert (tmp_path / active["history_file"]).is_file()


def test_autonomy_rejects_candidate_without_quality_gate(tmp_path):
    result = run_evolution_cycle(
        objective, confirmation, profile_name="rejected", family="demo",
        baseline=(0, 0), bounds=((0, 5), (0, 5)), seed=19,
        evolution_config=EvolutionConfig(population_size=10, generations=8,
                                         elite_count=2, evaluation_budget=80),
        quality_gate=lambda candidate: False, output_dir=tmp_path,
    )
    assert not result.promoted
    assert result.reason == "candidate_failed_quality_gate"
    assert not (tmp_path / "profiles" / "rejected.json").exists()


def test_autonomy_rejects_non_improving_candidate(tmp_path):
    result = run_evolution_cycle(
        lambda h: 1.0, lambda h: 1.0, profile_name="flat", family="demo",
        baseline=(0, 0), bounds=((0, 2), (0, 2)), seed=1,
        evolution_config=EvolutionConfig(population_size=5, generations=2,
                                         elite_count=1, evaluation_budget=10),
        quality_gate=lambda candidate: True, output_dir=tmp_path,
    )
    assert not result.promoted
    assert result.reason == "candidate_failed_independent_improvement_threshold"


def test_autonomy_requires_gate_by_default(tmp_path):
    with pytest.raises(ValueError, match="quality_gate"):
        run_evolution_cycle(objective, confirmation, profile_name="no-gate",
                            family="demo", baseline=(0, 0),
                            bounds=((0, 5), (0, 5)), output_dir=tmp_path)


def test_profile_name_path_traversal_rejected(tmp_path):
    with pytest.raises(ValueError, match="profile_name"):
        run_evolution_cycle(objective, confirmation, profile_name="../escape",
                            family="demo", baseline=(0, 0),
                            bounds=((0, 5), (0, 5)), quality_gate=lambda h: True,
                            output_dir=tmp_path)


def test_autonomy_never_replaces_a_better_active_profile(tmp_path):
    config = EvolutionConfig(population_size=10, generations=8,
                             elite_count=2, evaluation_budget=80)
    run_evolution_cycle(
        objective, confirmation, profile_name="stable", family="demo",
        baseline=(0, 0), bounds=((0, 5), (0, 5)), seed=19,
        evolution_config=config, quality_gate=lambda candidate: True,
        output_dir=tmp_path,
    )
    before = json.loads((tmp_path / "profiles" / "stable.json").read_text())
    result = run_evolution_cycle(
        objective, confirmation, profile_name="stable", family="demo",
        baseline=(0, 0), bounds=((0, 5), (0, 5)), seed=20,
        evolution_config=config, quality_gate=lambda candidate: True,
        output_dir=tmp_path,
    )
    after = json.loads((tmp_path / "profiles" / "stable.json").read_text())
    assert not result.promoted
    assert result.reason == "candidate_not_better_than_active_profile"
    assert after == before
