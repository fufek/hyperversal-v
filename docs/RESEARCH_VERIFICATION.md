# Research artifact verifier

Install the project and run the verifier against an archived run directory:

\`\`\`bash
python -m pip install -e ".[dev]"
hv5-verify research/results/daily/51406614244-1
\`\`\`

The verifier is shared infrastructure for the independent HYPERVERSAL research
tracks. It reads \`manifest.json\`, validates the manifest schema and source
commit identifier, rejects unsafe paths and symlinks, checks SHA-256 digests,
and parses every listed JSON artifact.

The current required dataset set is:

- \`p_vs_np.json\`: recorded SAT/UNSAT classifications, numeric solver counters,
  and the expected pigeonhole-principle classification for each finite instance.
- \`maxcut.json\`: exact-reference objective, algorithm results, non-negative
  gaps, consistency of absolute/relative gaps, and optimality-hit flags.
- \`finite_domain_checks.json\`: presence and recognized status of BSD, Hodge,
  Navier–Stokes, Riemann, and Yang–Mills tracks, plus selected finite invariants.

Missing required tracks, malformed JSON, non-standard JSON numeric constants,
invalid hashes, symlinked artifacts, unsafe manifest paths, and inconsistent
finite results fail closed.

Write a machine-readable report with:

\`\`\`bash
hv5-verify research/results/daily/51406614244-1 --output research/verification/latest.json
\`\`\`

Exit code is 0 only when all checks pass; it is 1 when evidence fails
verification; and 2 when the command encounters an operational error.

## Scientific scope

A passing report means only that the archived files match their manifest and
satisfy the implemented finite-data checks. It does **not** establish a
Millennium conjecture, validate an asymptotic claim, independently rerun an
experiment, or replace a formal proof checker.

In particular, SAT/UNSAT labels are not independently checked proof
certificates. The Riemann track remains explicitly \`not_implemented\` until a
certified interval-zero verifier exists. Finite examples for BSD, Hodge,
Navier–Stokes, and Yang–Mills are bounded fixtures, not general proofs.
