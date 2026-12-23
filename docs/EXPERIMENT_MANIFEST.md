# Experiment Manifest Schema 1.0

A manifest is UTF-8 JSON with stable key ordering when written by HYPERVERSAL V.
It records the UTC creation time, software version, algorithm identifier, random
seed, parameter objects, dataset SHA-256, dataset dimensions when GraphML validation
succeeds, environment, execution status, results, and provenance.

The initial archive status is `initialized`. This is metadata for a planned run,
not evidence that the experiment has executed. The SHA-256 digest is computed from
the exact original file bytes.
