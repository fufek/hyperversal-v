import itertools

import pytest

from hv5.research.independent_sat import (
    solve_with_certificate,
    verify_unsat_certificate,
)
from hv5.research.millennium.sat import pigeonhole_cnf, solve_dpll


def test_independent_solver_finds_and_returns_a_valid_sat_model():
    formula = ((1, 2), (-1, 2), (1, -2))
    result = solve_with_certificate(formula)
    assert result.satisfiable
    assignment = dict(result.assignment)
    assert all(any(assignment[abs(lit)] == (lit > 0) for lit in clause) for clause in formula)
    assert result.certificate is None


def test_independent_solver_emits_verifiable_unsat_certificate():
    formula = ((1,), (-1,))
    result = solve_with_certificate(formula)
    assert not result.satisfiable
    assert result.certificate is not None
    assert verify_unsat_certificate(formula, result.certificate)


@pytest.mark.parametrize("pigeons", range(2, 7))
def test_pigeonhole_unsat_is_confirmed_by_second_solver_and_certificate(pigeons):
    formula = pigeonhole_cnf(pigeons)
    first = solve_dpll(formula)
    second = solve_with_certificate(formula)
    assert not first.satisfiable
    assert not second.satisfiable
    assert verify_unsat_certificate(formula, second.certificate)


def test_certificate_checker_rejects_tampering_and_missing_branches():
    formula = ((1,), (-1,))
    result = solve_with_certificate(formula)
    assert not verify_unsat_certificate(formula, {"kind": "conflict"})
    broken = dict(result.certificate)
    broken["true"] = None
    assert not verify_unsat_certificate(formula, broken)


def test_solver_agrees_with_exhaustive_truth_table_for_small_formulas():
    formulas = [
        ((1, 2),),
        ((1,), (-1,)),
        ((1, 2), (-1, 2), (1, -2)),
        ((1, 2), (-1, -2), (1, -2), (-1, 2)),
        ((),),
    ]
    for formula in formulas:
        result = solve_with_certificate(formula)
        satisfiable = any(
            all(any(assignment[abs(lit)] == (lit > 0) for lit in clause) for clause in formula)
            for values in itertools.product((False, True), repeat=2)
            for assignment in ({1: values[0], 2: values[1]},)
        )
        assert result.satisfiable is satisfiable
        if not satisfiable:
            assert verify_unsat_certificate(formula, result.certificate)


def test_invalid_literal_is_rejected():
    with pytest.raises(ValueError):
        solve_with_certificate(((0,),))


def test_empty_clause_is_unsatisfiable_and_certificate_is_verified():
    result = solve_with_certificate(((),))
    assert not result.satisfiable
    assert verify_unsat_certificate(((),), result.certificate)
