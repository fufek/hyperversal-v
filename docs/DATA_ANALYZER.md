# HYPERVERSAL Research Data Analyzer

## Purpose

The analyzer turns experiment CSV/JSON data into deterministic, auditable descriptive reports. It computes numeric summaries, missing/non-numeric counts, quartiles, IQR outlier flags, pairwise Pearson correlations, and a SHA-256 digest of the canonicalized input records.

## Usage

```bash
hv5-analyze results.csv --output research/analysis/results.json
hv5-analyze results.json --iqr-factor 2.0
```

JSON input may be a list of objects or an object containing a `records` array. CSV input uses the first row as headers. Numeric JSON values are analyzed; CSV values are strings and therefore currently counted as non-numeric unless parsed upstream into numeric values. (Use JSON for numeric experiment outputs.)

## Interpretation

- IQR outliers are review candidates, not automatically bad measurements.
- Pearson correlation is descriptive and does not establish causality.
- Missing/non-numeric values are excluded from each numeric calculation.
- This first version does not calculate p-values, confidence intervals, Bayesian posteriors, causal effects, or formal proof certificates.
- Statistical analysis cannot prove a Millennium conjecture.

## Research workflow

Keep the original dataset immutable, hash it, run the analyzer, then preserve the JSON report beside the experiment manifest and raw outputs. Compare reports only when input schema and experimental protocol are compatible.
