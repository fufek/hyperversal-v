# Millennium domain adapters: bounded first implementation

This branch adds small, deterministic reference calculations for three tracks.
They are executable test fixtures, not solutions of any Clay problem.

## Birch–Swinnerton-Dyer (BSD)

`elliptic_curve_point_count_mod_prime(a, b, p)` exactly counts points,
including the point at infinity, on the short Weierstrass model
(y^2=x^3+ax+b) over a prime field. It rejects composite moduli and singular
reductions. This is finite-field data only: it does not compute Mordell–Weil
rank, Selmer groups, analytic rank, or prove BSD.

## Hodge

`p1xp1_intersection((a,b),(c,d))` computes the exact divisor intersection
pairing on (mathbb P^1\timesmathbb P^1), using
(H_1^2=H_2^2=0) and (H_1\cdot H_2=1). This verifies a basic algebraic
surface example, not the Hodge conjecture in general.

## Navier–Stokes

`periodic_incompressible_diagnostics(u,v,h)` computes mean kinetic energy
and central-difference divergence norms on a periodic square grid. It is a
diagnostic, not a time integrator, convergence proof, or regularity result.

## Yang–Mills

`u1_wilson_action` computes the 2D periodic U(1) Wilson plaquette action.
`u1_gauge_transform` applies vertex phases to link angles. Tests check gauge
invariance. This is a finite lattice toy model, not non-Abelian 4D Yang–Mills
and not evidence for a continuum mass gap.

## Riemann hypothesis

No certified zero adapter is added here. Ordinary floating-point evaluation
would not satisfy the issue's interval-certification acceptance criterion;
the track must remain unimplemented until rigorous enclosures and an
independent verification path are available.

All routines use Python's standard library. Tests are deterministic and
require no external numerical packages.
