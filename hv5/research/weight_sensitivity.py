"""Deterministic sensitivity analysis for weighted research rankings.

This module evaluates ranking stability under declared weight perturbations. It does
not estimate statistically optimal weights or alter the production decision policy.
"""
from __future__ import annotations

from typing import Mapping


def _validate_vector(values: Mapping[str, float], *, name: str) -> dict[str, float]:
    if not isinstance(values, Mapping) or not values:
        raise ValueError(f"{name} must be a non-empty mapping")
    result: dict[str, float] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"{name} keys must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} values must be numeric")
        number = float(value)
        if not 0.0 <= number <= 1.0:
            raise ValueError(f"{name} values must be between 0 and 1")
        result[key] = number
    return result


def _normalize(weights: Mapping[str, float]) -> dict[str, float]:
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("weights must have a positive total")
    return {key: value / total for key, value in weights.items()}


def _rank(scores: Mapping[str, Mapping[str, float]], weights: Mapping[str, float]) -> list[str]:
    return sorted(
        scores,
        key=lambda candidate: (
            -sum(weights[k] * scores[candidate][k] for k in weights),
            candidate,
        ),
    )


def analyze_weight_sensitivity(
    scores: Mapping[str, Mapping[str, float]],
    weights: Mapping[str, float],
    *,
    perturbations: tuple[float, ...] = (0.10, 0.20),
) -> dict:
    """Return baseline, equal-weight, and one-criterion-at-a-time rankings.

    For a selected criterion, its weight is multiplied by (1 +/- delta); all other
    weights are rescaled proportionally to preserve a sum of one. If there is only
    one criterion, perturbation is undefined and rejected.
    """
    clean_weights = _validate_vector(weights, name="weights")
    if len(clean_weights) < 2:
        raise ValueError("at least two criteria are required")
    if any(value <= 0 for value in clean_weights.values()):
        raise ValueError("all weights must be positive")
    clean_weights = _normalize(clean_weights)

    if not isinstance(scores, Mapping) or len(scores) < 2:
        raise ValueError("scores must contain at least two candidates")
    clean_scores: dict[str, dict[str, float]] = {}
    for candidate, raw in scores.items():
        if not isinstance(candidate, str) or not candidate:
            raise ValueError("candidate identifiers must be non-empty strings")
        item = _validate_vector(raw, name=f"scores[{candidate}]")
        if set(item) != set(clean_weights):
            raise ValueError("every candidate must define exactly the weighted criteria")
        clean_scores[candidate] = item

    if not isinstance(perturbations, tuple) or not perturbations:
        raise ValueError("perturbations must be a non-empty tuple")
    for delta in perturbations:
        if isinstance(delta, bool) or not isinstance(delta, (int, float)) or not 0 < delta < 1:
            raise ValueError("each perturbation must be between 0 and 1")

    baseline = _rank(clean_scores, clean_weights)
    scenarios = []
    for criterion in clean_weights:
        for delta in perturbations:
            for direction in (-1, 1):
                varied = dict(clean_weights)
                varied[criterion] *= 1 + direction * delta
                remainder = sum(value for key, value in clean_weights.items() if key != criterion)
                target_remainder = 1.0 - varied[criterion]
                if remainder <= 0 or target_remainder <= 0:
                    continue
                for key in varied:
                    if key != criterion:
                        varied[key] = clean_weights[key] * target_remainder / remainder
                ranking = _rank(clean_scores, varied)
                scenarios.append({
                    "criterion": criterion,
                    "relative_change": direction * float(delta),
                    "weights": varied,
                    "ranking": ranking,
                    "top_candidate_changed": ranking[0] != baseline[0],
                })

    equal_weights = {key: 1.0 / len(clean_weights) for key in clean_weights}
    equal_ranking = _rank(clean_scores, equal_weights)
    changed = sum(row["top_candidate_changed"] for row in scenarios)
    return {
        "schema_version": "1.0",
        "method": "one_at_a_time_relative_perturbation_with_proportional_renormalization",
        "baseline_weights": clean_weights,
        "baseline_ranking": baseline,
        "equal_weight_ranking": equal_ranking,
        "equal_weight_top_candidate_changed": equal_ranking[0] != baseline[0],
        "scenario_count": len(scenarios),
        "top_candidate_change_count": changed,
        "top_candidate_stability_fraction": (len(scenarios) - changed) / len(scenarios),
        "scenarios": scenarios,
        "interpretation": (
            "Stability is conditional on the supplied candidate scores, baseline weights, "
            "perturbation sizes, and one-at-a-time method. It is not a probability, "
            "statistical confidence level, or validation of score quality."
        ),
    }
