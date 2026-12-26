"""Grimoria: graph decomposition plus bounded Max-Cut solving.

The mode analyzes connected components, solves small components exactly, and
uses seeded heuristic solvers for larger components. It reports whether the
whole result is proven optimal or only heuristic.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

from hv5.algorithms.simulated_annealing import simulated_annealing
from hv5.algorithms.tabu_search import tabu_search
from hv5.problems.maxcut import MaxCut


@dataclass(frozen=True)
class GrimoriaConfig:
    exact_component_limit: int = 18
    annealing_iterations: int = 2000
    tabu_iterations: int = 300
    tabu_tenure: int = 7
    seed: int = 0

    def __post_init__(self) -> None:
        if isinstance(self.exact_component_limit, bool) or not isinstance(self.exact_component_limit, int) or self.exact_component_limit < 0:
            raise ValueError("exact_component_limit must be a non-negative integer")
        for name, value in (("annealing_iterations", self.annealing_iterations),
                            ("tabu_iterations", self.tabu_iterations),
                            ("tabu_tenure", self.tabu_tenure)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("seed must be an integer")


@dataclass(frozen=True)
class GrimoriaResult:
    vertex_count: int
    edge_count: int
    connected_components: int
    partition: tuple[int, ...]
    cut_weight: float
    optimality: str
    components: tuple[dict, ...]
    method: str = "grimoria-graph-maxcut"


def _components(vertex_count: int, edges: tuple[tuple[int, int, float], ...]) -> list[list[int]]:
    adjacency = [[] for _ in range(vertex_count)]
    for left, right, _ in edges:
        adjacency[left].append(right)
        adjacency[right].append(left)
    visited: set[int] = set()
    groups: list[list[int]] = []
    for start in range(vertex_count):
        if start in visited:
            continue
        queue = deque([start])
        visited.add(start)
        group: list[int] = []
        while queue:
            node = queue.popleft()
            group.append(node)
            for neighbour in adjacency[node]:
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)
        groups.append(sorted(group))
    return groups


def solve_graph(
    vertex_count: int,
    edges: Sequence[tuple[int, int, float]],
    *,
    config: GrimoriaConfig = GrimoriaConfig(),
) -> GrimoriaResult:
    """Analyze and solve a weighted undirected Max-Cut instance by components."""
    if isinstance(vertex_count, bool) or not isinstance(vertex_count, int) or vertex_count < 1:
        raise ValueError("vertex_count must be a positive integer")
    try:
        normalized = tuple((u, v, float(weight)) for u, v, weight in edges)
    except (TypeError, ValueError) as exc:
        raise ValueError("edges must contain (u, v, finite_weight) triples") from exc
    seen: set[tuple[int, int]] = set()
    for edge in normalized:
        if len(edge) != 3:
            raise ValueError("edges must contain (u, v, weight) triples")
        u, v, weight = edge
        if isinstance(u, bool) or not isinstance(u, int) or isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("edge endpoints must be integer vertex indices")
        if not (0 <= u < vertex_count and 0 <= v < vertex_count) or u == v:
            raise ValueError("edge endpoints must be distinct valid vertex indices")
        if not math.isfinite(weight) or weight < 0:
            raise ValueError("edge weights must be finite and non-negative")
        pair = (min(u, v), max(u, v))
        if pair in seen:
            raise ValueError(f"duplicate undirected edge: {pair}")
        seen.add(pair)

    groups = _components(vertex_count, normalized)
    partition = [0] * vertex_count
    component_reports: list[dict] = []
    all_exact = True
    total_weight = 0.0

    for index, vertices in enumerate(groups):
        local_index = {node: pos for pos, node in enumerate(vertices)}
        local_edges = tuple(
            (local_index[u], local_index[v], weight)
            for u, v, weight in normalized if u in local_index and v in local_index
        )
        local = MaxCut(len(vertices), local_edges, name=f"grimoria_component_{index}")
        if len(vertices) <= config.exact_component_limit:
            local_partition, evaluation = local.exact_solve(max_vertices=config.exact_component_limit)
            method = "exact"
            optimal = True
        else:
            all_exact = False
            objective = lambda candidate, problem=local: problem.evaluate(candidate).objective
            annealed = simulated_annealing(
                objective, dimension=len(vertices), iterations=config.annealing_iterations,
                seed=config.seed + index * 2,
            )
            tabu = tabu_search(
                objective, dimension=len(vertices), iterations=config.tabu_iterations,
                tenure=config.tabu_tenure, seed=config.seed + index * 2 + 1,
                initial_candidate=annealed.best_candidate,
            )
            if tabu.best_objective >= annealed.best_objective:
                local_partition, score, method = tabu.best_candidate, tabu.best_objective, "tabu_after_annealing"
            else:
                local_partition, score, method = annealed.best_candidate, annealed.best_objective, "simulated_annealing"
            evaluation = local.evaluate(local_partition)
            optimal = False
        for global_node, bit in zip(vertices, local_partition):
            partition[global_node] = bit
        total_weight += evaluation.objective
        component_reports.append({
            "component_index": index,
            "vertices": vertices,
            "vertex_count": len(vertices),
            "edge_count": len(local_edges),
            "isolated": len(local_edges) == 0,
            "method": method,
            "optimality": "proven_optimal" if optimal else "heuristic_not_proven",
            "cut_weight": evaluation.objective,
        })

    verified = MaxCut(vertex_count, normalized).evaluate(partition)
    if not verified.feasible or not math.isclose(verified.objective, total_weight, rel_tol=1e-12, abs_tol=1e-12):
        raise RuntimeError("internal consistency check failed for combined partition")
    return GrimoriaResult(
        vertex_count=vertex_count,
        edge_count=len(normalized),
        connected_components=len(groups),
        partition=tuple(partition),
        cut_weight=verified.objective,
        optimality="proven_optimal" if all_exact else "heuristic_not_proven",
        components=tuple(component_reports),
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grimoria graph analysis and Max-Cut solving mode")
    parser.add_argument("input", help="JSON file with vertex_count and edges [[u,v,weight], ...]")
    parser.add_argument("--output", default="grimoria-result.json")
    parser.add_argument("--exact-component-limit", type=int, default=18)
    parser.add_argument("--annealing-iterations", type=int, default=2000)
    parser.add_argument("--tabu-iterations", type=int, default=300)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        result = solve_graph(
            data["vertex_count"], data["edges"],
            config=GrimoriaConfig(
                exact_component_limit=args.exact_component_limit,
                annealing_iterations=args.annealing_iterations,
                tabu_iterations=args.tabu_iterations,
                seed=args.seed,
            ),
        )
        report = asdict(result)
        Path(args.output).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"hv5-grimoria: error: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
