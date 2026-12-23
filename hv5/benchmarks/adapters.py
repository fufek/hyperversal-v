"""Reproducible evaluator adapters for real HV5 problem families.

Each adapter maps two bounded integer hyperparameters to a deterministic
classical solver run. The first parameter controls independent restarts or
replicas; the second controls local-search steps or Monte Carlo sweeps.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Protocol, Sequence

from hv5.algorithms.parallel_tempering import parallel_tempering
from hv5.core.contracts import Evaluation
from hv5.problems.ising import IsingModel
from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut


class BenchmarkAdapter(Protocol):
    family: str
    baseline_parameters: tuple[int, int]
    bounds: tuple[tuple[int, int], tuple[int, int]]

    def evaluate(self, parameters: Sequence[int], seed: int) -> float: ...
    def quality_gate(self, parameters: Sequence[int], seed: int) -> bool: ...


@dataclass(frozen=True)
class MaxCutAdapter:
    problem: MaxCut
    family: str = "maxcut"
    baseline_parameters: tuple[int, int] = (4, 100)
    bounds: tuple[tuple[int, int], tuple[int, int]] = ((1, 16), (10, 1000))

    def _solve(self, parameters: Sequence[int], seed: int) -> Evaluation:
        if len(parameters) != 2:
            raise ValueError("Max-Cut parameters must be (restarts, local_steps)")
        restarts, local_steps = (int(value) for value in parameters)
        if not (1 <= restarts <= 16 and 1 <= local_steps <= 1000):
            raise ValueError("Max-Cut parameters are outside supported limits")
        rng = random.Random(seed)
        best = self.problem.evaluate(tuple(0 for _ in range(self.problem.vertex_count)))
        for _ in range(restarts):
            state = [rng.randrange(2) for _ in range(self.problem.vertex_count)]
            current = self.problem.evaluate(state)
            for _ in range(local_steps):
                changed = False
                order = list(range(self.problem.vertex_count))
                rng.shuffle(order)
                for vertex in order:
                    gain = sum(
                        weight * (1 if state[u] == state[v] else -1)
                        for u, v, weight in self.problem.edges
                        if u == vertex or v == vertex
                    )
                    if gain > 0:
                        state[vertex] ^= 1
                        current = self.problem.evaluate(state)
                        changed = True
                if not changed:
                    break
            if current.objective > best.objective:
                best = current
        return best

    def evaluate(self, parameters: Sequence[int], seed: int) -> float:
        return self._solve(parameters, seed).objective

    def quality_gate(self, parameters: Sequence[int], seed: int) -> bool:
        first = self._solve(parameters, seed)
        second = self._solve(parameters, seed)
        return first.feasible and math.isfinite(first.objective) and first == second


@dataclass(frozen=True)
class KnapsackAdapter:
    problem: Knapsack
    family: str = "knapsack"
    baseline_parameters: tuple[int, int] = (4, 100)
    bounds: tuple[tuple[int, int], tuple[int, int]] = ((1, 16), (10, 1000))

    def _solve(self, parameters: Sequence[int], seed: int) -> Evaluation:
        if len(parameters) != 2:
            raise ValueError("Knapsack parameters must be (restarts, local_steps)")
        restarts, local_steps = (int(value) for value in parameters)
        if not (1 <= restarts <= 16 and 1 <= local_steps <= 1000):
            raise ValueError("Knapsack parameters are outside supported limits")
        rng = random.Random(seed)
        best = self.problem.evaluate(tuple(0 for _ in self.problem.weights))
        count = len(self.problem.weights)
        for _ in range(restarts):
            jittered = [
                (index, self.problem.values[index] / max(1, self.problem.weights[index])
                 * rng.uniform(0.8, 1.2))
                for index in range(count)
            ]
            order = [index for index, _ in sorted(jittered, key=lambda item: item[1], reverse=True)]
            candidate = [0] * count
            total_weight = 0
            for index in order:
                weight = self.problem.weights[index]
                if total_weight + weight <= self.problem.capacity:
                    candidate[index] = 1
                    total_weight += weight
            current = self.problem.evaluate(candidate)
            for _ in range(local_steps):
                if count < 1:
                    break
                left = rng.randrange(count)
                right = rng.randrange(count)
                if left == right:
                    continue
                proposal = list(candidate)
                proposal[left] ^= 1
                proposal[right] ^= 1
                result = self.problem.evaluate(proposal)
                if result.feasible and result.objective > current.objective:
                    candidate, current = proposal, result
            if current.objective > best.objective:
                best = current
        return best

    def evaluate(self, parameters: Sequence[int], seed: int) -> float:
        return self._solve(parameters, seed).objective

    def quality_gate(self, parameters: Sequence[int], seed: int) -> bool:
        first = self._solve(parameters, seed)
        second = self._solve(parameters, seed)
        return first.feasible and math.isfinite(first.objective) and first == second


@dataclass(frozen=True)
class ParallelTemperingAdapter:
    problem: IsingModel
    family: str = "parallel_tempering"
    baseline_parameters: tuple[int, int] = (4, 100)
    bounds: tuple[tuple[int, int], tuple[int, int]] = ((2, 12), (10, 1000))

    def _solve(self, parameters: Sequence[int], seed: int):
        if len(parameters) != 2:
            raise ValueError("Parallel Tempering parameters must be (replicas, sweeps)")
        replicas, sweeps = (int(value) for value in parameters)
        if not (2 <= replicas <= 12 and 1 <= sweeps <= 1000):
            raise ValueError("Parallel Tempering parameters are outside supported limits")
        return parallel_tempering(self.problem, replicas=replicas, sweeps=sweeps, seed=seed)

    def evaluate(self, parameters: Sequence[int], seed: int) -> float:
        return -self._solve(parameters, seed).best_energy

    def quality_gate(self, parameters: Sequence[int], seed: int) -> bool:
        first = self._solve(parameters, seed)
        second = self._solve(parameters, seed)
        return (
            math.isfinite(first.best_energy)
            and first.best_spins == second.best_spins
            and first.best_energy == second.best_energy
        )
