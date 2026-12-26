"""Deterministic budget-matched benchmark for research allocation policies.

The benchmark consumes synthetic or previously recorded score profiles. It never
executes experiments. All strategies are compared under the same total resource budget.
"""
from __future__ import annotations

import random
from collections.abc import Mapping


def compare_allocation_strategies(
    profiles: Mapping[str, Mapping[int, float]],
    prior_scores: Mapping[str, float],
    *,
    eta: int = 2,
    seed: int = 0,
) -> dict:
    """Compare Successive Halving, equal split, prior ranking, and random allocation.

    For n candidates, the successive-halving schedule uses per-rung allocations
    1, 2, 4, ... and promotes ceil(n / eta) each rung. The total cost is the sum
    of active-candidate-count times that rung's allocation. Other policies receive
    exactly this total budget: equal split divides it across all candidates, while
    prior and random ranking assign it to one candidate.
    
    Each profile must contain scores at every budget required by the benchmark.
    Scores must be comparable values in [0, 1].
    """
    if not isinstance(profiles, Mapping) or len(profiles) < 2:
        raise ValueError("profiles must contain at least two candidates")
    if any(not isinstance(key, str) or not key for key in profiles):
        raise ValueError("candidate IDs must be non-empty strings")
    if set(prior_scores) != set(profiles):
        raise ValueError("prior_scores must cover exactly the profile candidates")
    if isinstance(eta, bool) or not isinstance(eta, int) or eta < 2:
        raise ValueError("eta must be an integer >= 2")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")

    n = len(profiles)
    active = set(profiles)
    rung_allocations = []
    rung_counts = []
    allocation = 1
    while True:
        rung_allocations.append(allocation)
        rung_counts.append(len(active))
        if len(active) == 1:
            break
        keep = max(1, (len(active) + eta - 1) // eta)
        active = set(sorted(active)[:keep])
        allocation *= 2
    total_budget = sum(count * amount for count, amount in zip(rung_counts, rung_allocations))
    equal_budget = total_budget // n
    if equal_budget < 1:
        raise ValueError("total budget is too small for equal allocation")

    required = set(rung_allocations) | {equal_budget, total_budget}
    clean_profiles = {}
    for candidate, raw in profiles.items():
        if not isinstance(raw, Mapping) or not required.issubset(raw):
            raise ValueError(f"{candidate} is missing one or more required budget scores")
        clean = {}
        for budget, score in raw.items():
            if isinstance(budget, bool) or not isinstance(budget, int) or budget <= 0:
                raise ValueError("profile budget keys must be positive integers")
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ValueError("profile scores must be numeric")
            value = float(score)
            if not 0.0 <= value <= 1.0:
                raise ValueError("profile scores must be between 0 and 1")
            clean[budget] = value
        if not required.issubset(clean):
            raise ValueError(f"{candidate} is missing one or more required budget scores")
        clean_profiles[candidate] = clean

    clean_priors = {}
    for candidate, score in prior_scores.items():
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError("prior scores must be numeric")
        value = float(score)
        if not 0.0 <= value <= 1.0:
            raise ValueError("prior scores must be between 0 and 1")
        clean_priors[candidate] = value

    active = set(profiles)
    rounds = []
    eliminated = []
    for rung, budget in enumerate(rung_allocations):
        ranked = sorted(active, key=lambda candidate: (-clean_profiles[candidate][budget], candidate))
        if len(active) == 1:
            promoted = ranked
            dropped = []
        else:
            keep = max(1, (len(ranked) + eta - 1) // eta)
            promoted, dropped = ranked[:keep], ranked[keep:]
        rounds.append({
            "rung": rung + 1,
            "per_candidate_budget": budget,
            "ranking": ranked,
            "promoted": promoted,
            "eliminated": dropped,
        })
        eliminated.extend(dropped)
        active = set(promoted)

    sh_winner = rounds[-1]["ranking"][0]
    equal_winner = min(profiles, key=lambda c: (-clean_profiles[c][equal_budget], c))
    prior_winner = min(profiles, key=lambda c: (-clean_priors[c], c))
    random_winner = random.Random(seed).choice(sorted(profiles))
    oracle_winner = min(profiles, key=lambda c: (-clean_profiles[c][total_budget], c))

    methods = {
        "successive_halving": {
            "selected_candidate": sh_winner,
            "candidate_budget": rung_allocations[-1],
            "total_budget": total_budget,
            "observed_score": clean_profiles[sh_winner][rung_allocations[-1]],
        },
        "equal_allocation": {
            "selected_candidate": equal_winner,
            "candidate_budget": equal_budget,
            "total_budget": equal_budget * n,
            "observed_score": clean_profiles[equal_winner][equal_budget],
        },
        "weighted_prior_ranking": {
            "selected_candidate": prior_winner,
            "candidate_budget": total_budget,
            "total_budget": total_budget,
            "observed_score": clean_profiles[prior_winner][total_budget],
        },
        "random_selection": {
            "selected_candidate": random_winner,
            "candidate_budget": total_budget,
            "total_budget": total_budget,
            "observed_score": clean_profiles[random_winner][total_budget],
        },
        "oracle_upper_bound": {
            "selected_candidate": oracle_winner,
            "candidate_budget": total_budget,
            "total_budget": total_budget,
            "observed_score": clean_profiles[oracle_winner][total_budget],
        },
    }
    eliminated_winners = [
        candidate for candidate in eliminated
        if clean_profiles[candidate][total_budget] > methods["successive_halving"]["observed_score"]
    ]
    return {
        "benchmark": "budget_matched_allocation",
        "benchmark_version": "1.0",
        "data_kind": "caller_supplied_profiles_not_live_experiment_results",
        "eta": eta,
        "seed": seed,
        "total_budget": total_budget,
        "rung_allocations": rung_allocations,
        "rung_candidate_counts": rung_counts,
        "rounds": rounds,
        "methods": methods,
        "successive_halving_premature_elimination_warning": {
            "eliminated_candidates_that_outscore_finalist_at_full_budget": sorted(eliminated_winners),
            "count": len(eliminated_winners),
        },
        "interpretation": (
            "Synthetic or supplied profile comparison only. Results depend on the "
            "profiles and score comparability; they do not establish empirical "
            "superiority or justify real resource allocation."
        ),
    }
