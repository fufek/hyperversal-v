"""Run a small deterministic smoke experiment with the reference problems."""
from __future__ import annotations

from hv5.problems.knapsack import Knapsack
from hv5.problems.maxcut import MaxCut


def main() -> None:
    graph = MaxCut(3, ((0, 1, 1.0), (1, 2, 2.0), (0, 2, 1.5)))
    _, cut = graph.exact_solve()
    bag = Knapsack((2, 3, 4), (3.0, 4.0, 5.0), 5)
    _, pack = bag.exact_solve()
    print(f"Max-Cut optimum: {cut.objective}")
    print(f"Knapsack optimum: {pack.objective}")


if __name__ == "__main__":
    main()
