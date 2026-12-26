"""Deterministic evolutionary search with a strict global evaluation budget.

Hypotheses are plain data. This module never executes generated source code.
The evaluator is a trusted callable provided by the application.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, Sequence


@dataclass(frozen=True)
class Hypothesis:
    family: str
    parameters: tuple[int, ...]


@dataclass(frozen=True)
class EvolutionConfig:
    population_size: int = 8
    generations: int = 5
    elite_count: int = 2
    evaluation_budget: int = 40
    mutation_probability: float = 0.25

    def __post_init__(self) -> None:
        if self.population_size < 2:
            raise ValueError("population_size must be >= 2")
        if self.generations < 1:
            raise ValueError("generations must be >= 1")
        if not 1 <= self.elite_count < self.population_size:
            raise ValueError("elite_count must be in [1, population_size)")
        if self.evaluation_budget < 1:
            raise ValueError("evaluation_budget must be >= 1")
        if not 0.0 <= self.mutation_probability <= 1.0:
            raise ValueError("mutation_probability must be between 0 and 1")


@dataclass(frozen=True)
class EvolutionResult:
    best: Hypothesis
    best_fitness: float
    evaluations: int
    generations_completed: int
    history: tuple[tuple[float, ...], ...]


def _validate_bounds(bounds: Sequence[tuple[int, int]]) -> None:
    if not bounds:
        raise ValueError("at least one parameter bound is required")
    for low, high in bounds:
        if low > high:
            raise ValueError("parameter lower bound exceeds upper bound")


def _random_hypothesis(
    rng: random.Random, family: str, bounds: Sequence[tuple[int, int]]
) -> Hypothesis:
    return Hypothesis(family, tuple(rng.randint(low, high) for low, high in bounds))


def _mutate(
    rng: random.Random,
    parent: Hypothesis,
    bounds: Sequence[tuple[int, int]],
    probability: float,
) -> Hypothesis:
    values = list(parent.parameters)
    for index, (low, high) in enumerate(bounds):
        if rng.random() < probability:
            values[index] = rng.randint(low, high)
    return Hypothesis(parent.family, tuple(values))


def _crossover(
    rng: random.Random, left: Hypothesis, right: Hypothesis
) -> Hypothesis:
    if left.family != right.family or len(left.parameters) != len(right.parameters):
        raise ValueError("parents must have matching family and parameter dimensions")
    genes = tuple(
        a if rng.random() < 0.5 else b
        for a, b in zip(left.parameters, right.parameters)
    )
    return Hypothesis(left.family, genes)


def evolve(
    evaluator: Callable[[Hypothesis], float],
    *,
    family: str,
    bounds: Sequence[tuple[int, int]],
    config: EvolutionConfig = EvolutionConfig(),
    seed: int = 0,
    initial_hypotheses: Sequence[Hypothesis] = (),
) -> EvolutionResult:
    """Search a bounded integer parameter space.

    The evaluation budget counts evaluator calls across the entire run,
    including initial population and all generations. Higher fitness is better.
    """
    if not family or not family.replace("_", "").isalnum():
        raise ValueError("family must be a non-empty allow-listed identifier")
    _validate_bounds(bounds)
    rng = random.Random(seed)
    if len(initial_hypotheses) > config.population_size:
        raise ValueError("initial_hypotheses cannot exceed population_size")
    for candidate in initial_hypotheses:
        if candidate.family != family or len(candidate.parameters) != len(bounds):
            raise ValueError("initial hypotheses must match family and parameter dimensions")
        if any(not low <= value <= high for value, (low, high) in zip(candidate.parameters, bounds)):
            raise ValueError("initial hypothesis parameters must lie within bounds")
    population = list(initial_hypotheses) + [
        _random_hypothesis(rng, family, bounds)
        for _ in range(config.population_size - len(initial_hypotheses))
    ]
    fitness_cache: dict[Hypothesis, float] = {}
    evaluations = 0
    history: list[tuple[float, ...]] = []
    best: Hypothesis | None = None
    best_fitness = float("-inf")
    completed = 0

    def score(candidate: Hypothesis) -> float | None:
        nonlocal evaluations, best, best_fitness
        if candidate in fitness_cache:
            return fitness_cache[candidate]
        if evaluations >= config.evaluation_budget:
            return None
        value = float(evaluator(candidate))
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("evaluator must return a finite fitness value")
        fitness_cache[candidate] = value
        evaluations += 1
        if value > best_fitness:
            best, best_fitness = candidate, value
        return value

    initial_scores: list[tuple[Hypothesis, float]] = []
    for candidate in population:
        value = score(candidate)
        if value is None:
            break
        initial_scores.append((candidate, value))
    if not initial_scores:
        raise ValueError("evaluation budget did not permit an initial evaluation")

    population = [item[0] for item in sorted(initial_scores, key=lambda x: x[1], reverse=True)]
    history.append(tuple(item[1] for item in sorted(initial_scores, key=lambda x: x[1], reverse=True)))

    while completed < config.generations and evaluations < config.evaluation_budget:
        scored = [(candidate, fitness_cache[candidate]) for candidate in population]
        scored.sort(key=lambda item: item[1], reverse=True)
        elites = [item[0] for item in scored[:config.elite_count]]
        next_population = list(elites)
        while len(next_population) < config.population_size and evaluations < config.evaluation_budget:
            left = rng.choice(elites)
            right = rng.choice(scored)[0]
            child = _crossover(rng, left, right)
            child = _mutate(rng, child, bounds, config.mutation_probability)
            value = score(child)
            if value is None:
                break
            next_population.append(child)
        if len(next_population) == len(elites):
            break
        population = next_population
        generation_scores = tuple(
            fitness_cache[item]
            for item in sorted(population, key=lambda h: fitness_cache[h], reverse=True)
        )
        history.append(generation_scores)
        completed += 1

    assert best is not None
    return EvolutionResult(
        best=best,
        best_fitness=best_fitness,
        evaluations=evaluations,
        generations_completed=completed,
        history=tuple(history),
    )
