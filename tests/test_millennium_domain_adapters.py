import math

import pytest

from hv5.research.millennium.domain_adapters import (
    elliptic_curve_point_count_mod_prime,
    p1xp1_intersection,
    periodic_incompressible_diagnostics,
    u1_gauge_transform,
    u1_wilson_action,
)


def test_elliptic_curve_point_count_includes_infinity_and_is_exact():
    # y^2 = x^3 - x over F_5 has 8 points including infinity.
    assert elliptic_curve_point_count_mod_prime(-1, 0, 5) == 8


def test_elliptic_curve_rejects_bad_fields_and_singular_models():
    with pytest.raises(ValueError):
        elliptic_curve_point_count_mod_prime(1, 1, 9)
    with pytest.raises(ValueError):
        elliptic_curve_point_count_mod_prime(0, 0, 5)


def test_p1xp1_intersection_pairing_is_exact_and_symmetric():
    assert p1xp1_intersection((1, 0), (0, 1)) == 1
    assert p1xp1_intersection((2, 3), (5, 7)) == 29
    assert p1xp1_intersection((2, 3), (5, 7)) == p1xp1_intersection((5, 7), (2, 3))


def test_periodic_constant_velocity_is_divergence_free():
    u = [[2.0] * 4 for _ in range(4)]
    v = [[-1.0] * 4 for _ in range(4)]
    result = periodic_incompressible_diagnostics(u, v)
    assert result["kinetic_energy_mean"] == pytest.approx(2.5)
    assert result["divergence_l2"] == 0.0
    assert result["divergence_linf"] == 0.0


def test_u1_wilson_action_is_gauge_invariant():
    n = 3
    ax = [[0.13 * (i + 2 * j) for j in range(n)] for i in range(n)]
    ay = [[-0.07 * (2 * i + j) for j in range(n)] for i in range(n)]
    alpha = [[0.19 * (i - j) for j in range(n)] for i in range(n)]
    transformed = u1_gauge_transform(ax, ay, alpha)
    assert u1_wilson_action(*transformed, beta=1.7) == pytest.approx(
        u1_wilson_action(ax, ay, beta=1.7), abs=1e-12
    )


def test_u1_zero_field_has_zero_action():
    zeros = [[0.0] * 2 for _ in range(2)]
    assert u1_wilson_action(zeros, zeros, beta=2.0) == 0.0
