"""Small exact/numerical reference adapters for Millennium research tracks.

These routines are deliberately bounded demonstrations, not proof engines.
"""
from __future__ import annotations

import math
from typing import Sequence


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def elliptic_curve_point_count_mod_prime(a: int, b: int, p: int) -> int:
    """Count points (including infinity) on y^2=x^3+a*x+b over F_p."""
    if not _is_prime(p):
        raise ValueError("p must be prime")
    if (4 * pow(a, 3, p) + 27 * pow(b, 2, p)) % p == 0:
        raise ValueError("the curve is singular modulo p")
    count = 1  # point at infinity
    for x in range(p):
        rhs = (pow(x, 3, p) + a * x + b) % p
        for y in range(p):
            if (y * y) % p == rhs:
                count += 1
    return count


def p1xp1_intersection(left: tuple[int, int], right: tuple[int, int]) -> int:
    """Exact intersection product for divisor classes aH1+bH2 on P1 x P1."""
    if (len(left), len(right)) != (2, 2) or any(type(v) is not int for v in (*left, *right)):
        raise ValueError("classes must be pairs of integers")
    a, b = left
    c, d = right
    # H1^2=H2^2=0 and H1.H2=1.
    return a * d + b * c


def periodic_incompressible_diagnostics(
    u: Sequence[Sequence[float]],
    v: Sequence[Sequence[float]],
    spacing: float = 1.0,
) -> dict[str, float]:
    """Compute periodic-grid kinetic energy and central-difference divergence norms."""
    n = len(u)
    if n < 3 or len(v) != n or any(len(row) != n for row in u) or any(len(row) != n for row in v):
        raise ValueError("u and v must be equally sized square grids of size >= 3")
    if not math.isfinite(spacing) or spacing <= 0:
        raise ValueError("spacing must be finite and positive")
    div_sq = 0.0
    max_div = 0.0
    energy = 0.0
    for i in range(n):
        for j in range(n):
            div = (
                u[(i + 1) % n][j] - u[(i - 1) % n][j]
                + v[i][(j + 1) % n] - v[i][(j - 1) % n]
            ) / (2.0 * spacing)
            div_sq += div * div
            max_div = max(max_div, abs(div))
            energy += 0.5 * (u[i][j] ** 2 + v[i][j] ** 2)
    cells = n * n
    return {
        "grid_size": float(n),
        "kinetic_energy_mean": energy / cells,
        "divergence_l2": math.sqrt(div_sq / cells),
        "divergence_linf": max_div,
        "spacing": float(spacing),
    }


def u1_wilson_action(
    link_x: Sequence[Sequence[float]],
    link_y: Sequence[Sequence[float]],
    beta: float,
) -> float:
    """Wilson plaquette action for a periodic 2D U(1) lattice."""
    n = len(link_x)
    if n < 2 or len(link_y) != n or any(len(row) != n for row in link_x) or any(len(row) != n for row in link_y):
        raise ValueError("link fields must be equally sized square grids of size >= 2")
    if not math.isfinite(beta) or beta < 0:
        raise ValueError("beta must be finite and non-negative")
    action = 0.0
    for i in range(n):
        for j in range(n):
            plaquette = (
                link_x[i][j] + link_y[(i + 1) % n][j]
                - link_x[i][(j + 1) % n] - link_y[i][j]
            )
            action += beta * (1.0 - math.cos(plaquette))
    return action


def u1_gauge_transform(
    link_x: Sequence[Sequence[float]],
    link_y: Sequence[Sequence[float]],
    gauge_angle: Sequence[Sequence[float]],
) -> tuple[list[list[float]], list[list[float]]]:
    """Apply periodic vertex phases to U(1) link angles."""
    n = len(link_x)
    if n < 2 or len(link_y) != n or len(gauge_angle) != n:
        raise ValueError("all fields must be equally sized square grids")
    if any(len(row) != n for field in (link_x, link_y, gauge_angle) for row in field):
        raise ValueError("all fields must be equally sized square grids")
    gx = [[0.0] * n for _ in range(n)]
    gy = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            gx[i][j] = link_x[i][j] + gauge_angle[i][j] - gauge_angle[(i + 1) % n][j]
            gy[i][j] = link_y[i][j] + gauge_angle[i][j] - gauge_angle[i][(j + 1) % n]
    return gx, gy
