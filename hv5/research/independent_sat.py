"""A second, certificate-producing DPLL implementation for bounded SAT checks.

This implementation intentionally uses shortest-clause branching and no pure-literal
elimination. Its UNSAT certificate is a binary decision tree whose leaves are
contradictions under unit propagation. The verifier checks the tree independently.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence


CNF = tuple[tuple[int, ...], ...]


def _normalize(cnf: Sequence[Sequence[int]]) -> CNF:
    rows: list[tuple[int, ...]] = []
    for raw in cnf:
        clause = tuple(raw)
        if any(not isinstance(lit, int) or isinstance(lit, bool) or lit == 0 for lit in clause):
            raise ValueError("literals must be non-zero integers")
        if len(set(clause)) != len(clause):
            clause = tuple(dict.fromkeys(clause))
        if any(-lit in clause for lit in clause):
            continue
        rows.append(clause)
    return tuple(rows)


@dataclass(frozen=True)
class IndependentSATResult:
    satisfiable: bool
    assignment: tuple[tuple[int, bool], ...]
    decisions: int
    propagations: int
    conflicts: int
    certificate: dict[str, Any] | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "satisfiable": self.satisfiable,
            "assignment": {str(k): v for k, v in self.assignment},
            "decisions": self.decisions,
            "propagations": self.propagations,
            "conflicts": self.conflicts,
            "certificate": self.certificate,
        }


def _reduce(clauses: CNF, assignment: dict[int, bool]) -> CNF | None:
    remaining: list[tuple[int, ...]] = []
    for clause in clauses:
        pending = []
        satisfied = False
        for literal in clause:
            value = assignment.get(abs(literal))
            if value is None:
                pending.append(literal)
            elif value == (literal > 0):
                satisfied = True
                break
        if not satisfied:
            if not pending:
                return None
            remaining.append(tuple(pending))
    return tuple(remaining)


def _propagate(clauses: CNF, assignment: dict[int, bool], stats: dict[str, int]):
    current = clauses
    values = dict(assignment)
    while True:
        if any(not clause for clause in current):
            stats["conflicts"] += 1
            return None
        units = [clause[0] for clause in current if len(clause) == 1]
        if not units:
            return current, values
        literal = units[0]
        variable, value = abs(literal), literal > 0
        previous = values.get(variable)
        if previous is not None:
            if previous != value:
                stats["conflicts"] += 1
                return None
            # A satisfied unit should have disappeared during reduction.
            current = _reduce(current, values)
            if current is None:
                stats["conflicts"] += 1
                return None
            continue
        values[variable] = value
        stats["propagations"] += 1
        current = _reduce(current, values)
        if current is None:
            stats["conflicts"] += 1
            return None


def solve_with_certificate(cnf: Sequence[Sequence[int]]) -> IndependentSATResult:
    """Solve a CNF and emit a checkable decision-tree certificate when UNSAT."""
    formula = _normalize(cnf)
    variables = sorted({abs(literal) for clause in formula for literal in clause})
    stats = {"decisions": 0, "propagations": 0, "conflicts": 0}

    def visit(clauses: CNF, assignment: dict[int, bool]):
        propagated = _propagate(clauses, assignment, stats)
        if propagated is None:
            return None, {"kind": "conflict"}
        reduced, values = propagated
        if not reduced:
            return values, None
        # Shortest clause first; lexicographic tie-break is stable.
        chosen = min(reduced, key=lambda row: (len(row), tuple(row)))
        variable = min(abs(literal) for literal in chosen)
        stats["decisions"] += 1
        false_model, false_proof = visit(reduced, {**values, variable: False})
        if false_model is not None:
            return false_model, None
        stats["decisions"] += 1
        true_model, true_proof = visit(reduced, {**values, variable: True})
        if true_model is not None:
            return true_model, None
        return None, {
            "kind": "branch",
            "variable": variable,
            "false": false_proof,
            "true": true_proof,
        }

    model, proof = visit(formula, {})
    assignment = ()
    if model is not None:
        assignment = tuple((variable, model.get(variable, False)) for variable in variables)
    return IndependentSATResult(
        satisfiable=model is not None,
        assignment=assignment,
        decisions=stats["decisions"],
        propagations=stats["propagations"],
        conflicts=stats["conflicts"],
        certificate=proof,
    )


def verify_unsat_certificate(cnf: Sequence[Sequence[int]], certificate: dict[str, Any]) -> bool:
    """Verify an UNSAT decision tree without trusting solver search decisions."""
    formula = _normalize(cnf)

    def verify_node(clauses: CNF, assignment: dict[int, bool], node: Any) -> bool:
        if not isinstance(node, dict):
            return False
        current = clauses
        values = dict(assignment)

        # Checker-side unit propagation is deliberately separate from solver stats.
        while True:
            unit = next((row[0] for row in current if len(row) == 1), None)
            if unit is None:
                break
            variable, value = abs(unit), unit > 0
            old = values.get(variable)
            if old is not None and old != value:
                return node.get("kind") == "conflict"
            values[variable] = value
            simplified = []
            for row in current:
                if any(values.get(abs(lit)) == (lit > 0) for lit in row):
                    continue
                residual = tuple(lit for lit in row if abs(lit) not in values)
                if not residual:
                    return node.get("kind") == "conflict"
                simplified.append(residual)
            current = tuple(simplified)

        # Detect a conflict even when it is not exposed as a unit.
        simplified = []
        for row in current:
            if any(values.get(abs(lit)) == (lit > 0) for lit in row):
                continue
            residual = tuple(lit for lit in row if abs(lit) not in values)
            if not residual:
                return node.get("kind") == "conflict"
            simplified.append(residual)
        current = tuple(simplified)

        if node.get("kind") == "conflict":
            return False
        if not current:
            return False
        if node.get("kind") != "branch":
            return False
        variable = node.get("variable")
        if not isinstance(variable, int) or isinstance(variable, bool) or variable <= 0:
            return False
        if variable in values or not any(abs(lit) == variable for row in current for lit in row):
            return False
        return (
            verify_node(current, {**values, variable: False}, node.get("false"))
            and verify_node(current, {**values, variable: True}, node.get("true"))
        )

    return verify_node(formula, {}, certificate)
