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
