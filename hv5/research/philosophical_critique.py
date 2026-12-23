"""Philosophical critique lenses for adversarial review of dialectical research cases.

The lenses are operational question sets inspired by published philosophical traditions.
They are not simulations of historical people, psychological diagnoses, or authorities
whose names can settle a claim. They expose different classes of assumptions and risk.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

from hv5.research.dialectic import analyze_case


LENSES: dict[str, dict[str, Any]] = {
    "kantian": {
        "tradition": "Kantian critical philosophy",
        "focus": "conditions and limits of justified knowledge",
        "questions": [
            "What must be assumed for the evidence and inference to be possible?",
            "Which parts of the claim concern observable experience, and which exceed what this method can establish?",
            "Are the categories, measurements, and definitions being applied consistently?",
            "What would count as a legitimate boundary on the conclusion?",
        ],
        "failure_modes": ["confusing a model or representation with the thing itself", "claiming more than the method can warrant"],
    },
    "nietzschean": {
        "tradition": "Nietzschean genealogy and perspectivism",
        "focus": "origins, interests, values, and framing of claims",
        "questions": [
            "Who benefits if this proposition is accepted, and who bears the cost?",
            "Which values are hidden inside the choice of metric, baseline, or definition of success?",
            "What historical or institutional conditions shaped the accepted framing?",
            "Can the same evidence be interpreted from a different perspective without distorting it?",
        ],
        "failure_modes": ["mistaking an origin story for a refutation", "reducing truth to power or interest"],
    },
    "freudian": {
        "tradition": "Freudian-inspired critique of motivated reasoning",
        "focus": "possible defensive motives, selective attention, and disavowed assumptions",
        "questions": [
            "Which result would the research team find emotionally or institutionally hardest to accept?",
            "Is evidence being selectively emphasized or ignored because it protects a favored hypothesis?",
            "What unspoken assumption is doing important work in the argument?",
            "Would the same evidential standard be accepted if the result favored the opposing side?",
        ],
        "failure_modes": ["speculating about private motives without evidence", "treating psychological interpretation as proof or diagnosis"],
        "caution": "This is a non-clinical bias-audit heuristic. It must never diagnose a person or infer an individual's unconscious motives.",
    },
    "socratic": {
        "tradition": "Socratic elenchus",
        "focus": "definitions, consistency, and consequences",
        "questions": [
            "What exactly do the key terms mean, operationally?",
            "Can the claimant state the strongest counterexample?",
            "Do the premises remain consistent when applied to a neighboring case?",
            "What observation would make the claimant withdraw or revise the claim?",
        ],
        "failure_modes": ["confusing rhetorical pressure with a valid refutation", "allowing ambiguous definitions to shift mid-argument"],
    },
    "popperian": {
        "tradition": "Popperian critical rationalism",
        "focus": "risky predictions and potential falsifiers",
        "questions": [
            "What specific observation would falsify this hypothesis?",
            "Does the test expose the claim to a genuine risk of failure?",
            "Were the prediction and acceptance criteria fixed before observing the result?",
            "Could an independent team reproduce the test and obtain a meaningful failure?",
        ],
        "failure_modes": ["immunizing a claim against every possible counterexample", "treating one failed test as automatic disproof of a complex theory"],
    },
    "humean": {
        "tradition": "Humean empiricism and skepticism",
        "focus": "induction, causal inference, and evidential strength",
        "questions": [
            "How far does the sample support generalization beyond the observed cases?",
            "Does the evidence show correlation, causal influence, or only coexistence?",
            "Which background assumptions connect observations to the conclusion?",
            "How sensitive is the conclusion to alternative explanations and sampling choices?",
        ],
        "failure_modes": ["assuming the future must resemble the past", "inferring causation from association alone"],
    },
}


def critique_case(data: Any, *, selected_lenses: Sequence[str] | None = None) -> dict[str, Any]:
    """Run structured philosophical audits against an already valid dialectical case."""
    analysis = analyze_case(data)
    names = tuple(selected_lenses) if selected_lenses is not None else tuple(LENSES)
    unknown = sorted(set(names) - LENSES.keys())
    if unknown:
        raise ValueError(f"unknown critique lens: {', '.join(unknown)}")
    if len(set(names)) != len(names):
        raise ValueError("critique lenses must be unique")
    arguments = analysis["argument_evidence_map"]
    results = []
    for name in names:
        spec = LENSES[name]
        results.append({
            "lens_id": name,
            "tradition": spec["tradition"],
            "focus": spec["focus"],
            "questions": list(spec["questions"]),
            "failure_modes_to_check": list(spec["failure_modes"]),
            "case_targets": [
                {"argument_id": item["argument_id"], "side": item["side"], "claim": item["claim"]}
                for item in arguments
            ],
            "caution": spec.get("caution", "A critique question identifies an issue to investigate; it is not itself evidence that the issue is present."),
            "assessment_status": "questions_only_requires_researcher_review",
        })
    return {
        "schema_version": "1.0",
        "method": "HYPERVERSAL philosophical adversarial review",
        "proposition": analysis["proposition"],
        "scope": analysis["scope"],
        "dialectical_analysis": analysis,
        "critique_lenses": results,
        "interpretation_policy": [
            "Historical thinkers are represented by bounded question sets, not impersonated agents or final authorities.",
            "A question is not a finding; each suspected flaw needs evidence and a test.",
            "Do not infer personal psychological states or diagnose participants.",
            "No philosophical lens can replace domain expertise, empirical validation, or formal proof.",
            "Retain disagreements between lenses; do not average incompatible philosophical positions into a synthetic verdict.",
        ],
        "overall_verdict": "undetermined_pending_evidence_and_human_review",
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply philosophical critique lenses to a HYPERVERSAL dialectical case.")
    parser.add_argument("case", type=Path, help="dialectical case JSON")
    parser.add_argument("--lens", action="append", choices=tuple(LENSES), help="select one or more lenses; default: all")
    parser.add_argument("--output", type=Path, help="write report to a new file")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.case.read_text(encoding="utf-8"))
        report = critique_case(data, selected_lenses=args.lens)
        rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(rendered)
        else:
            print(rendered, end="")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"hv5-philosophical-critique: error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
