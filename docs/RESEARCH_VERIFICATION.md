# Research artifact verifier

Install the project and run the verifier against an archived run directory:

```bash
python -m pip install -e ".[dev]"
hv5-verify research/results/daily/51406614244-1
```

The verifier reads `manifest.json`, validates each listed filename and SHA-256 digest,
parses the JSON artifacts, and checks selected internal invariants:

- P vs NP records agree with their recorded expected SAT/UNSAT classifications.
- Max-Cut heuristic objectives do not exceed the exact reference optimum, and recorded gaps are consistent.
- Finite-domain fixture statuses are recognized and selected numerical invariants are internally consistent.
- Missing files, invalid hashes, malformed JSON, unsafe manifest paths, and inconsistent results fail closed.

Write a machine-readable report with:

```bash
hv5-verify research/results/daily/51406614244-1 --output research/verification/latest.json
```

Exit code is 0 only when all checks pass; it is 1 when evidence fails verification.
The verifier does **not** prove a Millennium conjecture, validate an asymptotic claim,
independently rerun an experiment, or replace a formal proof checker. A passing result
means only that the archived files match their manifest and satisfy the implemented
finite-data checks.
