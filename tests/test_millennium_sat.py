import pytest

from hv5.research.millennium.sat import (
    evaluate_cnf, pigeonhole_cnf, solve_dpll, validate_cnf,
)
from hv5.research.millennium.p_vs_np_study import run_study


def test_sat_solver_finds_satisfiable_model():
    cnf = ((1, 2), (-1, 2), (1, -2))
    result = solve_dpll(cnf)
    assert result.satisfiable
    assert evaluate_cnf(cnf, dict(result.assignment))


def test_sat_solver_detects_unsatisfiable_formula():
    result = solve_dpll(((1,), (-1,)))
    assert not result.satisfiable
    assert result.conflicts >= 1


@pytest.mark.parametrize("pigeons", range(2, 7))
def test_pigeonhole_formulas_are_unsatisfiable(pigeons):
    cnf = pigeonhole_cnf(pigeons)
    assert not solve_dpll(cnf).satisfiable


def test_pigeonhole_generator_rejects_invalid_size():
    with pytest.raises(ValueError):
        pigeonhole_cnf(1)


def test_cnf_validation_rejects_zero_and_drops_tautologies():
    with pytest.raises(ValueError):
        validate_cnf(((0,),))
    assert validate_cnf(((1, -1), (2,))) == ((2,),)


def test_study_is_deterministic_and_records_expected_status():
    first = run_study(2, 6)
    second = run_study(2, 6)
    assert first == second
    assert all(row["expectation_matches"] for row in first["records"])


def test_empty_clause_is_unsatisfiable():
    result = solve_dpll(((),))
    assert not result.satisfiable
