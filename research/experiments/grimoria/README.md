# Grimoria graph mode

Grimoria is an experimental graph-analysis-and-solving mode. It currently
accepts a weighted undirected graph and solves its Max-Cut objective.

## Pipeline
1. Validate vertex indices, finite non-negative weights, and duplicate edges.
2. Find connected components and identify isolated vertices.
3. Solve each component exactly when it is within the configured vertex limit.
4. For larger components, run seeded simulated annealing followed by tabu search.
5. Recombine component partitions and independently re-evaluate the full cut.

## Honest result labels
- `proven_optimal`: every connected component was solved exactly, so the sum
  of component optima is a global optimum for this disconnected graph.
- `heuristic_not_proven`: at least one component used heuristics. The returned
  cut is a valid candidate, not a proof of optimality.

## Run
Input JSON:
```json
{"vertex_count": 4, "edges": [[0, 1, 2.0], [1, 2, 1.0], [2, 3, 3.0]]}
```

Then run `hv5-grimoria graph.json --output result.json --seed 42`.

The current mode is deliberately scoped to Max-Cut. GraphML validation exists
in `hv5.io.graphml`, but the validator does not yet convert arbitrary GraphML
files into this solver input. Automatic theorem proving, arbitrary graph
reasoning, and self-modifying algorithms are not claimed.
