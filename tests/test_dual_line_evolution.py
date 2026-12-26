import itertools

import pytest

from hv5.evolution import DualLineConfig, EvolutionConfig, Hypothesis, evolve_dual_lines


def test_two_roots_are_independent_and_reproducible():
    config = DualLineConfig(
        evolution=EvolutionConfig(population_size=4, generations=2, elite_count=1,
                                  evaluation_budget=8, mutation_probability=0.5),
        max_generations=2, max_lines=2,
    )

    def score_a(h):
        return float(h.parameters[0])

    def score_b(h):
        return float(-h.parameters[0])

    args = dict(
        family="dual_test", bounds=((0, 10),),
        initial_a=Hypothesis("dual_test", (0,)),
        initial_b=Hypothesis("dual_test", (10,)),
        seed=17, config=config,
    )
    first = evolve_dual_lines(score_a, score_a, score_b, score_b, **args)
    second = evolve_dual_lines(score_a, score_a, score_b, score_b, **args)
    assert first == second
    assert first.roots == ("A", "B")
    assert [line.line_id for line in first.lines] == ["A", "B"]
    assert first.lines[0].seed != first.lines[1].seed


def test_confirmed_improvements_can_create_multiple_generations():
    search_calls_a = itertools.count()
    search_calls_b = itertools.count()
    confirm_calls_a = itertools.count()
    confirm_calls_b = itertools.count()

    def increasing(counter):
        return lambda hypothesis: float(next(counter))

    config = DualLineConfig(
        evolution=EvolutionConfig(population_size=3, generations=1, elite_count=1,
                                  evaluation_budget=3, mutation_probability=1.0),
        max_generations=3, max_lines=6,
    )
    result = evolve_dual_lines(
        increasing(search_calls_a), increasing(confirm_calls_a),
        increasing(search_calls_b), increasing(confirm_calls_b),
        family="branch_test", bounds=((0, 5),),
        initial_a=Hypothesis("branch_test", (0,)),
        initial_b=Hypothesis("branch_test", (5,)),
        seed=3, config=config,
    )
    assert len(result.lines) > 2
    assert any(line.parent_id is not None for line in result.lines)
    assert max(line.generation for line in result.lines) >= 2
    for line in result.descendants:
        assert line.parent_id in {parent.line_id for parent in result.lines}


def test_no_descendants_are_created_without_confirmed_improvement():
    config = DualLineConfig(
        evolution=EvolutionConfig(population_size=3, generations=1, elite_count=1,
                                  evaluation_budget=3),
        max_generations=4, max_lines=10,
    )
    result = evolve_dual_lines(
        lambda h: 1.0, lambda h: 1.0,
        lambda h: 1.0, lambda h: 1.0,
        family="flat_test", bounds=((0, 2),),
        initial_a=Hypothesis("flat_test", (0,)),
        initial_b=Hypothesis("flat_test", (2,)),
        config=config,
    )
    assert len(result.lines) == 2
    assert not result.descendants


def test_non_finite_confirmation_is_rejected():
    config = DualLineConfig(
        evolution=EvolutionConfig(population_size=2, generations=1, elite_count=1,
                                  evaluation_budget=2),
    )
    with pytest.raises(ValueError, match="non-finite"):
        evolve_dual_lines(
            lambda h: 1.0, lambda h: float("nan"),
            lambda h: 1.0, lambda h: 1.0,
            family="finite_test", bounds=((0, 1),),
            initial_a=Hypothesis("finite_test", (0,)),
            initial_b=Hypothesis("finite_test", (1,)),
            config=config,
        )


def test_line_cap_must_fit_both_roots():
    with pytest.raises(ValueError, match="max_lines"):
        DualLineConfig(max_lines=1)
