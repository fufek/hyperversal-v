# Reproducible Research Core

HYPERVERSAL V records experiment inputs and their SHA-256 identity before execution.
The v0.4 core provides GraphML validation, versioned JSON manifests, dataset integrity
checks, and a local non-overwriting experiment archive.

## Quick start

```bash
python -m hv5 validate-graph data/example.graphml
python -m hv5 graph-info data/example.graphml
python -m hv5 experiment init --dataset data/example.graphml --algorithm parallel-tempering --seed 42
python -m hv5 experiment list
python -m hv5 experiment verify <experiment_id>
```

The archive is created under `research/experiments/<experiment_id>/`. An initialized
manifest records the input hash and validation report. It does not claim that an
algorithm has run or that historical results have been reproduced.

## Legacy GraphML

The validator accepts standard GraphML key declarations and, by default, supports
legacy files with undeclared data keys. Such use is reported as a warning. Use the
strict API option `allow_undeclared_keys=False` when standard key declarations are
required. Validation never rewrites the input file.
