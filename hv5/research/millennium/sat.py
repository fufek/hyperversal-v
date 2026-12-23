"""Small deterministic DPLL SAT solver and pigeonhole CNF generator.

Literal encoding: positive integers are variables; negative integers are
negated variables. A CNF is a tuple of clauses, each a tuple of literals.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence


@dataclass(frozen=True)
class SATResult:
    satisfiable: bool
    assignment: tuple[tuple[int, bool], ...]
    decisions: int
    propagations: int
    conflicts: int
    variables: int
    clauses: int

    def as_dict(self) -> dict:
        return {
            "satisfiable": self.satisfiable,
            "assignment": {str(k): v for k, v in self.assignment},
            "decisions": self.decisions,
            "propagations": self.propagations,
            "conflicts": self.conflicts,
            "variables": self.variables,
            "clauses": self.clauses,
        }


def validate_cnf(cnf: Sequence[Sequence[int]]) -> tuple[tuple[int, ...], ...]:
    normalized = []
    for clause in cnf:
        row = tuple(clause)
        if any(not isinstance(lit, int) or isinstance(lit, bool) or lit == 0 for lit in row):
            raise ValueError("literals must be non-zero integers")
        if len(set(row)) != len(row):
            row = tuple(dict.fromkeys(row))
        if any(-lit in row for lit in row):
            # Tautological clauses impose no constraint.
            continue
        normalized.append(row)
    return tuple(normalized)


def pigeonhole_cnf(pigeons: int) -> tuple[tuple[int, ...], ...]:
    """Encode placing n pigeons into n-1 holes, at most one per hole."""
    if pigeons < 2:
        raise ValueError("pigeons must be >= 2")
    holes = pigeons - 1
    variable = lambda pigeon, hole: pigeon * holes + hole + 1
    clauses: list[tuple[int, ...]] = []
    # Each pigeon occupies at least one hole.
    for p in range(pigeons):
        clauses.append(tuple(variable(p, h) for h in range(holes)))
    # Each pigeon occupies at most one hole.
    for p in range(pigeons):
        for h1 in range(holes):
            for h2 in range(h1 + 1, holes):
                clauses.append((-variable(p, h1), -variable(p, h2)))
    # Each hole contains at most one pigeon.
    for h in range(holes):
        for p1 in range(pigeons):
            for p2 in range(p1 + 1, pigeons):
                clauses.append((-variable(p1, h), -variable(p2, h)))
    return tuple(clauses)


def solve_dpll(cnf: Sequence[Sequence[int]]) -> SATResult:
    """Solve a CNF exactly using DPLL with unit/pure propagation.

    The solver is intentionally small and transparent. It is not optimized
    for large SAT instances and does not emit a formal proof certificate.
    """
    formula = validate_cnf(cnf)
    variables = sorted({abs(lit) for clause in formula for lit in clause})
    stats = {"decisions": 0, "propagations": 0, "conflicts": 0}
    if any(not clause for clause in formula):
        return SATResult(False, (), 0, 0, 1, len(variables), len(formula))

    def simplify(clauses: tuple[tuple[int, ...], ...], assignment: dict[int, bool]):
        reduced = []
        for clause in clauses:
            satisfied = False
            remaining = []
            for lit in clause:
                value = assignment.get(abs(lit))
                if value is None:
                    remaining.append(lit)
                elif value == (lit > 0):
                    satisfied = True
                    break
            if not satisfied:
                if not remaining:
                    return None
                reduced.append(tuple(remaining))
        return tuple(reduced)

    def propagate(clauses, assignment):
        while True:
            units = [clause[0] for clause in clauses if len(clause) == 1]
            if units:
                lit = units[0]
                value = lit > 0
                existing = assignment.get(abs(lit))
                if existing is not None and existing != value:
                    stats["conflicts"] += 1
                    return None
                if existing is None:
                    assignment[abs(lit)] = value
                    stats["propagations"] += 1
                    clauses = simplify(clauses, assignment)
                    if clauses is None:
                        stats["conflicts"] += 1
                        return None
                    continue
            polarity: dict[int, set[bool]] = {}
            for clause in clauses:
                for lit in clause:
                    polarity.setdefault(abs(lit), set()).add(lit > 0)
            pure = next((var for var in sorted(polarity)
                         if len(polarity[var]) == 1 and var not in assignment), None)
            if pure is None:
                return clauses, assignment
            assignment[pure] = next(iter(polarity[pure]))
            stats["propagations"] += 1
            clauses = simplify(clauses, assignment)
            if clauses is None:
                stats["conflicts"] += 1
                return None

    def search(clauses, assignment):
        reduced = propagate(clauses, assignment)
        if reduced is None:
            return None
        clauses, assignment = reduced
        if not clauses:
            return assignment
        # Deterministic maximum-occurrence branching; ties choose smallest id.
        frequency: dict[int, int] = {}
        for clause in clauses:
            for lit in clause:
                frequency[abs(lit)] = frequency.get(abs(lit), 0) + 1
        variable = min(frequency, key=lambda v: (-frequency[v], v))
        for value in (True, False):
            stats["decisions"] += 1
            candidate = dict(assignment)
            candidate[variable] = value
            next_clauses = simplify(clauses, candidate)
            if next_clauses is None:
                stats["conflicts"] += 1
                continue
            result = search(next_clauses, candidate)
            if result is not None:
                return result
        return None

    model = search(formula, {})
    assignment = tuple(sorted((var, model.get(var, False)) for var in variables)) if model is not None else ()
    return SATResult(
        satisfiable=model is not None,
        assignment=assignment,
        decisions=stats["decisions"],
        propagations=stats["propagations"],
        conflicts=stats["conflicts"],
        variables=len(variables),
        clauses=len(formula),
    )


def evaluate_cnf(cnf: Sequence[Sequence[int]], assignment: dict[int, bool]) -> bool:
    formula = validate_cnf(cnf)
    return all(any(assignment.get(abs(lit), False) == (lit > 0) for lit in clause)
               for clause in formula)
