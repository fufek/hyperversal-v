"""Explicit counterfactual scenario records; no claim that a scenario is real.

The engine compares declared model assumptions. It does not simulate nature or infer
that mathematically expressible worlds are physically instantiated.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


def _scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, bool, int, float))


def validate_world(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["world scenario must be a JSON object"]
    for field in ("scenario_id", "title", "model_family", "interpretation"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if data.get("interpretation") not in {"baseline", "counterfactual", "theoretical_model"}:
        errors.append("interpretation must be baseline, counterfactual, or theoretical_model")
    assumptions = data.get("assumptions")
    if not isinstance(assumptions, dict) or not assumptions:
        errors.append("assumptions must be a non-empty object")
    else:
        for key, value in assumptions.items():
            if not isinstance(key, str) or not key.strip() or not _scalar(value):
                errors.append("assumptions must map non-empty names to scalar values")
                break
            if isinstance(value, float) and not math.isfinite(value):
                errors.append(f"assumption {key} must be finite")
    constraints = data.get("constraints", [])
    if not isinstance(constraints, list) or any(not isinstance(x, str) or not x.strip() for x in constraints):
        errors.append("constraints must be an array of non-empty strings")
    predictions = data.get("predictions", [])
    if not isinstance(predictions, list) or any(not isinstance(x, str) or not x.strip() for x in predictions):
        errors.append("predictions must be an array of non-empty strings")
    limitations = data.get("limitations")
    if not isinstance(limitations, list) or not limitations or any(not isinstance(x, str) or not x.strip() for x in limitations):
        errors.append("limitations must be a non-empty array of non-empty strings")
    if data.get("interpretation") == "counterfactual" and not isinstance(data.get("baseline_id"), str):
        errors.append("counterfactual scenarios must identify baseline_id")
    return errors


def compare_worlds(baseline: dict[str, Any], alternative: dict[str, Any]) -> dict[str, Any]:
    """Return a transparent assumption diff, not a physical plausibility verdict."""
    left_errors, right_errors = validate_world(baseline), validate_world(alternative)
    if left_errors or right_errors:
        raise ValueError(f"invalid scenarios: baseline={left_errors}; alternative={right_errors}")
    if baseline["interpretation"] != "baseline":
        raise ValueError("first scenario must have interpretation='baseline'")
    if alternative.get("baseline_id") != baseline["scenario_id"]:
        raise ValueError("alternative baseline_id does not match the baseline scenario_id")
    keys = sorted(set(baseline["assumptions"]) | set(alternative["assumptions"]))
    differences = [
        {"parameter": key, "baseline": baseline["assumptions"].get(key),
         "alternative": alternative["assumptions"].get(key),
         "changed": baseline["assumptions"].get(key) != alternative["assumptions"].get(key)}
        for key in keys
    ]
    return {
        "schema_version": "1.0",
        "comparison_status": "assumption_diff_only",
        "baseline_id": baseline["scenario_id"],
        "alternative_id": alternative["scenario_id"],
        "parameter_differences": differences,
        "changed_parameter_count": sum(item["changed"] for item in differences),
        "epistemic_boundary": (
            "A coherent input record or changed assumption is not evidence that the "
            "scenario is physically possible or instantiated. Predictions require a "
            "specified model, derivation, and discriminating empirical test."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare declared HYPERVERSAL world-model assumptions.")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("alternative", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result = compare_worlds(
            json.loads(args.baseline.read_text(encoding="utf-8")),
            json.loads(args.alternative.read_text(encoding="utf-8")),
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
