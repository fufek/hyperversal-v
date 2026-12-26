"""Deterministic Successive Halving for staged research candidate allocation.

Consumes preregistered per-rung scores; it does not execute experiments or spend
resources. Promotion is a ranking decision, not a claim of scientific truth.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence


def successive_halving(
    round_scores: Sequence[Mapping[str, float]],
    budgets: Sequence[int],
    *,
    eta: int = 2,
) -> dict:
    """Rank candidates at increasing budgets and promote the top ceil(n / eta).

    round_scores[0] must contain all candidates. Each later mapping must contain
    exactly the candidates promoted by the previous round. Scores are preregistered,
    comparable values in [0, 1]. Ties are broken lexicographically by candidate ID.
    """
    if isinstance(eta, bool) or not isinstance(eta, int) or eta < 2:
        raise ValueError("eta must be an integer >= 2")
    if not isinstance(round_scores, Sequence) or isinstance(round_scores, (str, bytes)) or not round_scores:
        raise ValueError("round_scores must be a non-empty sequence")
    if not isinstance(budgets, Sequence) or isinstance(budgets, (str, bytes)):
        raise ValueError("budgets must be a sequence")
    if len(round_scores) != len(budgets):
        raise ValueError("one budget is required for each score round")
    if len(budgets) < 2:
        raise ValueError("at least two increasing budget rungs are required")

    clean_budgets = []
    for budget in budgets:
        if isinstance(budget, bool) or not isinstance(budget, int) or budget <= 0:
            raise ValueError("budgets must be positive integers")
        clean_budgets.append(budget)
    if any(a >= b for a, b in zip(clean_budgets, clean_budgets[1:])):
        raise ValueError("budgets must be strictly increasing")

    first = round_scores[0]
    if not isinstance(first, Mapping) or len(first) < 2:
        raise ValueError("the first round must contain at least two candidates")

    active = set(first)
    if any(not isinstance(key, str) or not key for key in active):
        raise ValueError("candidate IDs must be non-empty strings")
    rounds = []

    for index, raw_scores in enumerate(round_scores):
        if not isinstance(raw_scores, Mapping):
            raise ValueError("each round must be a candidate-to-score mapping")
        if set(raw_scores) != active:
            raise ValueError("each round must score exactly the currently active candidates")
        clean = {}
        for candidate, score in raw_scores.items():
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ValueError("scores must be numeric")
            value = float(score)
            if not 0.0 <= value <= 1.0:
                raise ValueError("scores must be between 0 and 1")
            clean[candidate] = value

        ranking = sorted(active, key=lambda candidate: (-clean[candidate], candidate))
        if index == len(round_scores) - 1:
            promoted = ranking
            eliminated = []
        else:
            keep = max(1, (len(ranking) + eta - 1) // eta)
            promoted = ranking[:keep]
            eliminated = ranking[keep:]

        rounds.append({
            "rung": index + 1,
            "budget": clean_budgets[index],
            "ranking": ranking,
            "scores": clean,
            "promoted": promoted,
            "eliminated": eliminated,
        })
        active = set(promoted)

    return {
        "algorithm": "successive_halving",
        "algorithm_version": "1.0",
        "eta": eta,
        "rounds": rounds,
        "finalists": rounds[-1]["ranking"],
        "selected_candidate": rounds[-1]["ranking"][0],
        "interpretation": (
            "Selection is conditional on the supplied preregistered scores and budget "
            "rungs. It is not a probability, proof of scientific merit, or authorization "
            "to run experiments, spend resources, inherit changes, or deploy."
        ),
    }
