# HYPERVERSAL 2026 literature and replication programme

Status: **proposal / preregistration draft**. No experiment in this directory has been run by virtue of this document. The protocol must be frozen (commit SHA + timestamp) before execution. Changes after freeze create a new protocol version and are reported as deviations.

## Research question

Can HYPERVERSAL's bounded research workflow produce results that are (a) reproducible from preserved inputs, (b) independently checkable, and (c) robust to adversarial attempts to falsify the conclusion?

The programme separates four evaluation layers:

1. **Scientific-agent replication** — reproduce a preselected computational result from a paper, preserving the paper's environment, data, and evaluation rubric.
2. **SAT proof verification** — validate SAT witnesses and UNSAT certificates with an external, independently maintained checker and a standard proof format.
3. **Max-Cut benchmark** — compare heuristics on public instances with preregistered seeds, budgets, hardware, and metrics.
4. **Full-cycle benchmark** — evaluate the complete research process, including source retrieval, protocol compliance, execution, evidence integrity, interpretation, and reproducibility.

## Repository mapping

| Research capability | Existing HYPERVERSAL area | Proposed integration |
|---|---|---|
| Experiment contracts, deterministic execution, archives | `hv5.research`, `hv5.io` | Common run manifest and immutable artifact index |
| Dialectical hypotheses and falsification | dialectical research engine | Store competing hypotheses and explicit rejection criteria |
| Bounded SAT/P-vs-NP experiments | `hv5.research.millennium.p_vs_np_study` and independent SAT module | Export standard proof logs/certificates; verify externally |
| Max-Cut heuristic experiment | dialectical Max-Cut track | Public instance adapters, matched budgets, multi-seed analysis |
| Next-experiment selection | Research Decision Engine | Candidate ranking only; never treat heuristic score as probability |
| CI / review-gated automation | GitHub Actions workflows | Publish reports/artifacts; no self-merge or deployment |

## Literature catalogue

See [literature-catalog.md](literature-catalog.md). It distinguishes peer-reviewed papers, preprints, competition specifications, and technical proof-checker documents. Preprints are not described as peer-reviewed unless independently verified.

## Preregistration

See [preregistration.md](preregistration.md) for the three proposed experiments, hypotheses, endpoints, and falsification criteria.

## Shared evidence requirements

Every run must preserve:
- exact source revision and protocol version;
- source URLs, DOI/arXiv identifiers, retrieval date, and local SHA-256 for downloaded source artifacts;
- dataset name, version, original URL, license, checksum, and inclusion/exclusion log;
- complete configuration, random seeds, software/runtime versions, hardware and resource budget;
- stdout/stderr, exit status, raw results, derived results, and analysis code;
- proof/certificate bytes and independent checker version/output where applicable;
- deviations from preregistration, including failed and incomplete runs.

A SHA-256 digest detects byte changes relative to a known digest; it does not prove that a source is true, authentic, complete, or scientifically valid.

## Decision policy

A result is:
- **reproduced** only when the preregistered endpoint is met under the specified protocol;
- **partially reproduced** when only explicitly identified endpoints are met;
- **not reproduced** when a required endpoint fails;
- **inconclusive** when required data, compute, or validation is unavailable.

Do not convert missing evidence into a positive result. Report all attempts, not only the best seed or successful run. No claim about general scientific autonomy, algorithmic superiority, or P vs NP follows from these bounded studies.
