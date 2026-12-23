"""Executable registry and report contract for independently managed HYPERVERSAL units.

The registry is metadata only: it never imports or executes module code. This keeps
discovery safe and lets workstreams evolve behind explicit, reviewable contracts.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

UNIT_STATUSES = frozenset({"implemented", "experimental", "backlog", "infrastructure"})
REPORT_STATUSES = frozenset({"success", "failed", "blocked", "not_implemented"})
EVIDENCE_LEVELS = frozenset({
    "experiment", "reproduced", "independently_replicated",
    "certificate_checked", "theorem_proved", "not_applicable",
})
_UNIT_ID = re.compile(r"^A[0-9]{2}$")
_COMMIT = re.compile(r"^[0-9a-f]{40,64}$")


@dataclass(frozen=True)
class ModuleSpec:
    """Stable metadata for one independently testable unit."""

    unit_id: str
    name: str
    path: str
    responsibility: str
    dependencies: tuple[str, ...]
    status: str
    acceptance: tuple[str, ...]


# This catalog mirrors the source tree and is deliberately declarative.
MODULES: tuple[ModuleSpec, ...] = (
    ModuleSpec("A01", "Core contracts", "hv5/core/contracts.py", "Shared problem and evaluation interfaces.", (), "implemented", ("contract tests pass",)),
    ModuleSpec("A02", "Core scheduler", "hv5/core/scheduler.py", "Deterministic FIFO scheduling under a global budget.", ("A01",), "implemented", ("budget and ordering tests pass",)),
    ModuleSpec("A03", "Problem models", "hv5/problems", "Validate optimization instances and evaluate objectives.", ("A01",), "implemented", ("small-instance objective tests pass",)),
    ModuleSpec("A04", "Search algorithms", "hv5/algorithms", "Search candidate solutions without owning problem definitions.", ("A01", "A03"), "implemented", ("seeded and feasibility tests pass",)),
    ModuleSpec("A05", "Benchmark adapters", "hv5/benchmarks/adapters.py", "Normalize benchmark inputs and outputs.", ("A01", "A03"), "implemented", ("malformed inputs rejected",)),
    ModuleSpec("A06", "Benchmark runner", "hv5/benchmarks/runner.py", "Execute benchmark suites and aggregate per-instance metrics.", ("A04", "A05"), "implemented", ("per-instance provenance retained",)),
    ModuleSpec("A07", "Dataset analysis", "hv5/analysis/dataset.py", "Describe datasets and surface data-quality diagnostics.", ("A05",), "implemented", ("empty and malformed data handled",)),
    ModuleSpec("A08", "GraphML I/O", "hv5/io/graphml.py", "Parse, validate, and serialize graph instances.", ("A01", "A03"), "implemented", ("round-trip and malformed XML tests pass",)),
    ModuleSpec("A09", "Autonomy controller", "hv5/autonomy/controller.py", "Coordinate explicitly permitted bounded tasks.", ("A02", "A21"), "experimental", ("every action has an audit event",)),
    ModuleSpec("A10", "Evolution engine", "hv5/evolution/engine.py", "Propose candidates and evaluate against a fixed baseline.", ("A03", "A04", "A06"), "experimental", ("repeated evaluation and regression gate",)),
    ModuleSpec("A11", "Research integrity", "hv5/research/integrity.py", "Calculate and check artifact digests.", ("A01",), "implemented", ("tampering is detected",)),
    ModuleSpec("A12", "Research manifest", "hv5/research/manifest.py", "Record run provenance, configuration, and hashes.", ("A11",), "implemented", ("manifest schema and digest tests pass",)),
    ModuleSpec("A13", "Research archive", "hv5/research/archive.py", "Store each run without overwriting prior evidence.", ("A11", "A12"), "implemented", ("archive is append-only",)),
    ModuleSpec("A14", "Research verifier", "hv5/research/verify.py", "Recompute integrity and supported finite-instance invariants.", ("A11", "A12", "A13"), "implemented", ("tamper and semantic negative tests pass",)),
    ModuleSpec("A15", "Millennium registry", "hv5/research/millennium/registry.py", "Declare mathematical tracks and proof boundaries.", ("A01",), "implemented", ("all tracks have explicit scope",)),
    ModuleSpec("A16", "Domain adapters", "hv5/research/millennium/domain_adapters.py", "Implement finite-domain fixtures and adapters.", ("A15",), "experimental", ("domain-specific exact fixtures pass",)),
    ModuleSpec("A17", "SAT and P-vs-NP study", "hv5/research/millennium/sat.py", "Generate and solve bounded SAT instances.", ("A15", "A16"), "experimental", ("instance bounds and solver scope recorded",)),
    ModuleSpec("A18", "Millennium verification", "hv5/research/millennium/verification.py", "Check currently supported finite mathematical conditions.", ("A15", "A16"), "experimental", ("unsupported proof obligations explicit",)),
    ModuleSpec("A19", "Research orchestrator", "hv5/research/millennium/orchestrator.py", "Coordinate track execution without upgrading missing work to success.", ("A15", "A17", "A18"), "experimental", ("track outcomes remain distinguishable",)),
    ModuleSpec("A20", "Max-Cut study", "hv5/research/maxcut_study.py", "Run seeded Max-Cut experiments and compare with exact optima where feasible.", ("A03", "A04", "A11", "A12"), "implemented", ("seed, instance, optimum, and gap recorded",)),
    ModuleSpec("A21", "CLI entry points", "hv5/__main__.py", "Expose stable commands and actionable exit codes.", ("A01",), "implemented", ("CLI argument and exit-code tests pass",)),
    ModuleSpec("A22", "Autonomy cycle", "scripts/run_autonomy_cycle.py", "Invoke a bounded cycle through documented interfaces.", ("A09", "A10", "A21"), "experimental", ("bounded run and audit report",)),
    ModuleSpec("A23", "Python CI", ".github/workflows/python-ci.yml", "Gate integration on tests and archived-evidence verification.", ("A14", "A27"), "infrastructure", ("required checks pass",)),
    ModuleSpec("A24", "Scheduled research", ".github/workflows/maxcut-research.yml", "Run bounded, revision-pinned experiment jobs.", ("A20", "A12", "A13"), "infrastructure", ("artifacts include provenance",)),
    ModuleSpec("A25", "Autonomous evolution workflow", ".github/workflows/autonomous-evolution.yml", "Schedule and audit bounded evolution work.", ("A09", "A10", "A23"), "infrastructure", ("no unreviewed production merge",)),
    ModuleSpec("A26", "Documentation", "docs", "Document interfaces, limitations, and operating policy.", ("A01",), "infrastructure", ("public behavior and limitations documented",)),
    ModuleSpec("A27", "Regression tests", "tests", "Exercise unit contracts, boundaries, and regressions.", ("A01",), "infrastructure", ("tests use independent oracles where practical",)),
    ModuleSpec("A28", "Research evidence", "research/results", "Retain immutable experiment artifacts and reports.", ("A11", "A12", "A13"), "infrastructure", ("new runs never overwrite historical runs",)),
    ModuleSpec("A29", "Global data ingestion and provenance", "hv5/data/worldbank.py", "Select, retrieve, attribute, and quality-check public global indicator data.", ("A11", "A12", "A14"), "implemented", ("source allowlist, provenance, region selectors, and data-quality tests pass",)),
    ModuleSpec("A30", "Dialectical research engine", "hv5/research/dialectic.py; hv5/research/dialectical_experiments.py", "Structure competing hypotheses, run bounded Max-Cut and SAT experiments, map evidence, and preserve falsification outcomes.", ("A14", "A17", "A20", "A26", "A27"), "experimental", ("both empirical hypotheses retained; bounded experiments reproducible; evidence digest recorded; theorem claims remain explicitly out of scope",)),
    ModuleSpec("A31", "Philosophical adversarial review", "hv5/research/philosophical_critique.py", "Apply Freudian-inspired, Kantian, Nietzschean, Socratic, Popperian, and Humean critique questions to dialectical cases.", ("A14", "A26", "A27", "A30"), "experimental", ("questions are distinguished from findings; psychological diagnosis prohibited; lens disagreements retained; all conclusions remain evidence-gated",)),
    ModuleSpec("A32", "Physics discovery track", "hv5/research/physics", "Develop physics-specific knowledge, models, predictions, and falsifiable experiments.", ("A14", "A34", "A35", "A37"), "backlog", ("domain-reviewed equations and units; validated reference datasets; discriminating predictions; independent replication",)),
    ModuleSpec("A33", "Biology discovery track", "hv5/research/biology", "Develop biology-specific knowledge, models, predictions, and falsifiable experiments.", ("A14", "A34", "A35", "A37"), "backlog", ("domain-reviewed biological models; validated datasets; controls and confounders; independent replication",)),
    ModuleSpec("A34", "Global knowledge ledger", "hv5/research/knowledge.py", "Preserve sourced scientific claims, epistemic status, limitations, and append-only evidence history.", ("A14", "A26", "A27", "A29"), "experimental", ("source locator and access time required; claims remain typed; negative results retained; no truth inferred from ingestion",)),
    ModuleSpec("A35", "Alternative-world model registry", "hv5/research/alternative_worlds.py", "Represent explicit baseline and counterfactual assumptions without asserting physical instantiation.", ("A30", "A31", "A34"), "experimental", ("counterfactuals identify baseline; assumption diffs deterministic; physical possibility is not inferred",)),
    ModuleSpec("A36", "Counterfactual reasoning", "hv5/research/counterfactual.py", "Derive and compare consequences of changed assumptions using explicit model adapters.", ("A31", "A35", "A37"), "backlog", ("model and assumptions explicit; sensitivity analysis; predictions testable; limitations preserved",)),
    ModuleSpec("A37", "Hypothesis generation and falsification design", "hv5/research/research_loop.py", "Generate evidence-gap questions, proposed source searches, and traceable research plans.", ("A14", "A30", "A31", "A34"), "experimental", ("questions linked to evidence gaps; proposed searches distinguished from executed searches; hypotheses remain unverified; attempts archived append-only",)),
    ModuleSpec("A38", "Cross-disciplinary discovery", "hv5/research/cross_domain.py", "Identify testable connections between domain models while preserving domain-specific assumptions.", ("A32", "A33", "A34", "A36", "A37"), "backlog", ("shared terms and units mapped explicitly; domain experts review; cross-domain predictions tested",)),
    ModuleSpec("A39", "Evidence and reality adjudicator", "hv5/research/adjudication.py", "Track evidence strength, contradictions, replication, uncertainty, and unresolved claims.", ("A14", "A34", "A35", "A36", "A38"), "backlog", ("provenance and independent replication distinguished; uncertainty retained; no automated truth by rhetoric",)),
)


@dataclass(frozen=True)
class UnitReport:
    """Version 1 report envelope emitted by an autonomous unit."""

    unit_id: str
    unit_version: str
    status: str
    source_commit: str
    inputs: dict[str, Any]
    configuration: dict[str, Any]
    started_at: str
    finished_at: str
    outputs: list[str]
    checks: list[dict[str, Any]]
    limitations: list[str]
    next_step: str
    evidence_level: str
    schema_version: str = "1.0"


class ModuleRegistry:
    """Read-only catalog facade with dependency validation."""

    def __init__(self, modules: Iterable[ModuleSpec] = MODULES) -> None:
        items = tuple(modules)
        self._modules = {module.unit_id: module for module in items}
        if len(self._modules) != len(items):
            raise ValueError("duplicate module unit_id")
        self.validate()

    def validate(self) -> None:
        for unit_id, module in self._modules.items():
            if not _UNIT_ID.fullmatch(unit_id) or module.unit_id != unit_id:
                raise ValueError(f"invalid unit id: {unit_id}")
            if module.status not in UNIT_STATUSES:
                raise ValueError(f"invalid status for {unit_id}: {module.status}")
            for dependency in module.dependencies:
                if dependency not in self._modules:
                    raise ValueError(f"{unit_id} depends on unknown unit {dependency}")
                if dependency == unit_id:
                    raise ValueError(f"{unit_id} cannot depend on itself")
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(unit_id: str) -> None:
            if unit_id in visiting:
                raise ValueError(f"dependency cycle detected at {unit_id}")
            if unit_id in visited:
                return
            visiting.add(unit_id)
            for dependency in self._modules[unit_id].dependencies:
                visit(dependency)
            visiting.remove(unit_id)
            visited.add(unit_id)

        for unit_id in self._modules:
            visit(unit_id)

    def list(self) -> list[ModuleSpec]:
        return sorted(self._modules.values(), key=lambda item: item.unit_id)

    def get(self, unit_id: str) -> ModuleSpec:
        try:
            return self._modules[unit_id]
        except KeyError as exc:
            raise KeyError(f"unknown HYPERVERSAL unit: {unit_id}") from exc


def validate_unit_report(data: Any, *, expected_unit_id: str | None = None) -> list[str]:
    """Validate a report envelope; does not validate scientific claims in outputs."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["report must be a JSON object"]
    required = (
        "schema_version", "unit_id", "unit_version", "status", "source_commit",
        "inputs", "configuration", "started_at", "finished_at", "outputs",
        "checks", "limitations", "next_step", "evidence_level",
    )
    for field in required:
        if field not in data:
            errors.append(f"missing required field: {field}")
    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    unit_id = data.get("unit_id")
    if not isinstance(unit_id, str) or unit_id not in {module.unit_id for module in MODULES}:
        errors.append("unit_id must identify a registered unit")
    elif expected_unit_id is not None and unit_id != expected_unit_id:
        errors.append(f"unit_id must be {expected_unit_id}")
    if not isinstance(data.get("unit_version"), str) or not data["unit_version"].strip():
        errors.append("unit_version must be a non-empty string")
    if data.get("status") not in REPORT_STATUSES:
        errors.append("status is not supported")
    if not isinstance(data.get("source_commit"), str) or not _COMMIT.fullmatch(data["source_commit"]):
        errors.append("source_commit must be a 40-64 character lowercase hexadecimal commit id")
    for field in ("inputs", "configuration"):
        if not isinstance(data.get(field), dict):
            errors.append(f"{field} must be an object")
    for field in ("outputs", "checks", "limitations"):
        if not isinstance(data.get(field), list):
            errors.append(f"{field} must be an array")
    failed_checks = False
    if isinstance(data.get("checks"), list):
        for index, check in enumerate(data["checks"]):
            if not isinstance(check, dict) or not isinstance(check.get("name"), str) or check.get("status") not in {"passed", "failed", "skipped"}:
                errors.append(f"checks[{index}] must contain a name and a valid status")
            elif check.get("status") == "failed":
                failed_checks = True
    if data.get("status") == "success" and failed_checks:
        errors.append("a successful report cannot contain failed checks")
    for field in ("started_at", "finished_at", "next_step"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if data.get("evidence_level") not in EVIDENCE_LEVELS:
        errors.append("evidence_level is not supported")
    if data.get("evidence_level") == "theorem_proved":
        errors.append("theorem_proved requires a separately reviewed formal proof artifact; this envelope cannot assert it")
    return errors


def write_unit_report(data: dict[str, Any], destination: str | Path) -> Path:
    """Validate and write one unit report without overwriting existing evidence."""
    errors = validate_unit_report(data)
    if errors:
        raise ValueError("; ".join(errors))
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect HYPERVERSAL autonomous units.")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--unit", help="show one unit by ID, e.g. A14")
    parser.add_argument("--validate-report", type=Path, help="validate a UnitReport JSON file")
    args = parser.parse_args(argv)
    registry = ModuleRegistry()
    if args.validate_report:
        try:
            report = json.loads(args.validate_report.read_text(encoding="utf-8"))
            errors = validate_unit_report(report, expected_unit_id=args.unit)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors = [str(exc)]
        payload = {"valid": not errors, "errors": errors}
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0 if not errors else 1
    modules = [registry.get(args.unit)] if args.unit else registry.list()
    payload = [asdict(module) for module in modules]
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for module in modules:
            print(f"{module.unit_id} [{module.status}] {module.name} — {module.path}")
            print(f"  {module.responsibility}")
            print(f"  depends on: {', '.join(module.dependencies) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
