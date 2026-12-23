"""Seeded classical parallel tempering for finite Ising models.

This is a classical Metropolis replica-exchange algorithm, not quantum hardware.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from hv5.problems.ising import IsingModel


@dataclass(frozen=True)
class ParallelTemperingResult:
    best_spins: tuple[int, ...]
    best_energy: float
    replicas: int
    sweeps: int
    local_acceptance_rate: float
    swap_acceptance_rate: float


def parallel_tempering(
    model: IsingModel,
    *,
    replicas: int = 6,
    sweeps: int = 200,
    seed: int = 0,
    minimum_temperature: float = 0.25,
    maximum_temperature: float = 4.0,
) -> ParallelTemperingResult:
    """Minimize Ising energy with geometric temperatures and replica swaps."""
    if replicas < 2:
        raise ValueError("replicas must be >= 2")
    if sweeps < 1:
        raise ValueError("sweeps must be >= 1")
    if not (0 < minimum_temperature < maximum_temperature < math.inf):
        raise ValueError("temperatures must be finite and satisfy 0 < min < max")

    rng = random.Random(seed)
    temperatures = [
        minimum_temperature
        * (maximum_temperature / minimum_temperature) ** (index / (replicas - 1))
        for index in range(replicas)
    ]
    spins = [
        [rng.choice((-1, 1)) for _ in range(model.spin_count)]
        for _ in range(replicas)
    ]
    energies = [model.energy(state) for state in spins]
    best_index = min(range(replicas), key=energies.__getitem__)
    best_spins = tuple(spins[best_index])
    best_energy = energies[best_index]
    local_attempts = local_accepts = swap_attempts = swap_accepts = 0

    # Precompute each spin's incident interactions for O(degree) flip deltas.
    neighbours: list[list[tuple[int, float]]] = [[] for _ in model.fields]
    for i, j, coupling in model.couplings:
        neighbours[i].append((j, coupling))
        neighbours[j].append((i, coupling))

    for sweep in range(sweeps):
        for replica in range(replicas):
            state = spins[replica]
            temperature = temperatures[replica]
            order = list(range(model.spin_count))
            rng.shuffle(order)
            for index in order:
                local_field = model.fields[index] + sum(
                    coupling * state[other] for other, coupling in neighbours[index]
                )
                delta = -2.0 * state[index] * local_field
                local_attempts += 1
                if delta <= 0 or rng.random() < math.exp(-delta / temperature):
                    state[index] = -state[index]
                    energies[replica] += delta
                    local_accepts += 1
                    if energies[replica] < best_energy:
                        best_energy = energies[replica]
                        best_spins = tuple(state)

        parity = sweep % 2
        for left in range(parity, replicas - 1, 2):
            right = left + 1
            beta_left = 1.0 / temperatures[left]
            beta_right = 1.0 / temperatures[right]
            log_acceptance = (beta_left - beta_right) * (energies[left] - energies[right])
            swap_attempts += 1
            if log_acceptance >= 0 or rng.random() < math.exp(log_acceptance):
                spins[left], spins[right] = spins[right], spins[left]
                energies[left], energies[right] = energies[right], energies[left]
                swap_accepts += 1

    return ParallelTemperingResult(
        best_spins=best_spins,
        best_energy=float(best_energy),
        replicas=replicas,
        sweeps=sweeps,
        local_acceptance_rate=local_accepts / local_attempts if local_attempts else 0.0,
        swap_acceptance_rate=swap_accepts / swap_attempts if swap_attempts else 0.0,
    )
