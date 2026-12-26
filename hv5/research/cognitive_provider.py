"""Host-injected hypothesis generation and independent critique boundaries.

Providers may be backed by language models, but this module performs no network
or model calls itself. Provider outputs are untrusted data and are validated.
"""
from __future__ import annotations

import json
from typing import Any, Protocol

from .cognitive_orchestrator import canonical_digest, run_cognitive_cycle


class HypothesisGenerator(Protocol):
    def generate_hypotheses(self, observation: dict[str, Any], context: dict[str, Any]) -> list[dict[str, Any]]:
        """Return candidate hypotheses; implementation is host-supplied."""


class IndependentCritic(Protocol):
    def critique_hypotheses(
        self, observation: dict[str, Any], hypotheses: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Return adversarial critiques; implementation is host-supplied."""


class ProviderContractError(ValueError):
    """A provider returned malformed or incomplete data."""


def _json_copy(value: Any, label: str) -> Any:
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError) as exc:
        raise ProviderContractError(f"{label} must contain JSON-compatible data") from exc


def _provider_name(provider: Any) -> str:
    cls = type(provider)
    return f"{cls.__module__}.{cls.__qualname__}"


def _validate_critiques(critiques: Any, hypothesis_ids: set[str]) -> list[dict[str, Any]]:
    if not isinstance(critiques, list):
        raise ProviderContractError("critic must return a list")
    by_id: dict[str, dict[str, Any]] = {}
    required_lists = ("counterexamples", "alternative_explanations", "missing_evidence")
    for item in critiques:
        if not isinstance(item, dict):
            raise ProviderContractError("each critique must be an object")
        hypothesis_id = item.get("hypothesis_id")
        if not isinstance(hypothesis_id, str) or hypothesis_id not in hypothesis_ids:
            raise ProviderContractError("critique references an unknown hypothesis")
        if hypothesis_id in by_id:
            raise ProviderContractError("critic returned duplicate hypothesis critiques")
        if not isinstance(item.get("challenge"), str) or not item["challenge"].strip():
            raise ProviderContractError("each critique requires a non-empty challenge")
        for field in required_lists:
            value = item.get(field)
            if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
                raise ProviderContractError(f"critique {field} must be a list of non-empty strings")
        by_id[hypothesis_id] = {
            "hypothesis_id": hypothesis_id,
            "challenge": item["challenge"],
            "counterexamples": list(item["counterexamples"]),
            "alternative_explanations": list(item["alternative_explanations"]),
            "missing_evidence": list(item["missing_evidence"]),
        }
    if set(by_id) != hypothesis_ids:
        raise ProviderContractError("critic must return exactly one critique per hypothesis")
    return [by_id[key] for key in sorted(by_id)]


def run_provider_cycle(
    request: dict[str, Any],
    *,
    generator: HypothesisGenerator,
    critic: IndependentCritic,
) -> dict[str, Any]:
    """Generate candidates through a host adapter, then challenge them independently."""
    if generator is critic:
        raise ProviderContractError("generator and critic must be separate provider instances")
    if not isinstance(request, dict) or request.get("schema_version") != "1.0":
        raise ProviderContractError("request must use schema_version 1.0")
    cycle_id = request.get("cycle_id")
    observation = request.get("observation")
    context = request.get("context", {})
    if not isinstance(cycle_id, str) or not cycle_id.strip():
        raise ProviderContractError("cycle_id must be a non-empty string")
    if not isinstance(observation, dict) or not isinstance(context, dict):
        raise ProviderContractError("observation and context must be JSON objects")

    safe_observation = _json_copy(observation, "observation")
    safe_context = _json_copy(context, "context")
    try:
        hypotheses = generator.generate_hypotheses(
            _json_copy(safe_observation, "observation"),
            _json_copy(safe_context, "context"),
        )
    except Exception as exc:
        raise ProviderContractError("hypothesis generator failed") from exc
    hypotheses = _json_copy(hypotheses, "generated hypotheses")
    cycle_payload = {
        "schema_version": "1.0",
        "cycle_id": cycle_id,
        "observation": safe_observation,
        "hypotheses": hypotheses,
    }
    # The deterministic orchestrator validates the full hypothesis contract.
    base_report = run_cognitive_cycle(cycle_payload)
    hypothesis_ids = {item["id"] for item in hypotheses}
    try:
        raw_critiques = critic.critique_hypotheses(
            _json_copy(safe_observation, "observation"),
            _json_copy(hypotheses, "hypotheses"),
        )
    except Exception as exc:
        raise ProviderContractError("independent critic failed") from exc
    critiques = _validate_critiques(
        _json_copy(raw_critiques, "critic output"), hypothesis_ids
    )

    report = dict(base_report)
    report["provider_review"] = {
        "generator": _provider_name(generator),
        "independent_critic": _provider_name(critic),
        "separate_instances": True,
        "critiques_are_untrusted_claims": True,
        "critiques": critiques,
    }
    report.pop("cycle_digest_sha256", None)
    report["cycle_digest_sha256"] = canonical_digest(report)
    return report
