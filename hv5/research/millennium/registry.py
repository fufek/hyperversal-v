"""Registry of the seven Clay Millennium Prize Problems."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ProblemTrack:
    key: str
    name: str
    status: str
    computational_focus: str
    proof_boundary: str


TRACKS = (
    ProblemTrack("p-vs-np", "P versus NP", "open", "SAT, proof complexity, lower-bound experiments", "Finite benchmarks do not establish asymptotic complexity bounds."),
    ProblemTrack("riemann", "Riemann Hypothesis", "open", "Certified interval arithmetic and zeta-zero verification", "Checking finitely many zeros cannot prove the statement for all nontrivial zeros."),
    ProblemTrack("navier-stokes", "Navier-Stokes existence and smoothness", "open", "Verified PDE numerics, energy estimates, regularity diagnostics", "Numerical trajectories do not prove global existence, smoothness, or blow-up."),
    ProblemTrack("hodge", "Hodge Conjecture", "open", "Exact cohomology and algebraic-cycle examples", "Examples in finite dimensions do not establish the universal algebraicity claim."),
    ProblemTrack("birch-swinnerton-dyer", "Birch and Swinnerton-Dyer Conjecture", "open", "Exact elliptic-curve arithmetic, ranks, Selmer groups", "Finite curve computations do not prove the conjectural equality for all curves."),
    ProblemTrack("yang-mills", "Yang-Mills existence and mass gap", "open", "Lattice experiments and constructive-QFT estimates", "Finite-lattice simulations do not establish the continuum theory or mass gap."),
    ProblemTrack("poincare", "Poincare Conjecture", "solved", "Historical proof study and formal verification", "Do not present it as an open problem; Perelman's proof resolved it."),
)


def get_track(key: str) -> ProblemTrack:
    for track in TRACKS:
        if track.key == key:
            return track
    raise KeyError(f"unknown Millennium track: {key}")
