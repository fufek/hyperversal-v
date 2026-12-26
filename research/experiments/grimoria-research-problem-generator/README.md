# Grimoria Research Problem Generator — foundation experiment

## Scope of this phase

This experiment implements only:

1. a provenance-aware schema for research sources and structured findings;
2. a deterministic relation detector over explicit, typed fields.

It does **not** generate research questions, infer claims from article prose,
rank novelty, or make historical conclusions. Those are later phases and must
not be silently introduced into this foundation.

## Two acquisition channels

- `internal_memory`: findings already recorded in Grimoria's research memory.
- `external_discovery`: newly discovered publications or institutional sources.

Discovery, retrieval, source verification, extraction, and corroboration are
separate states. Finding a publication does not verify its contents. Extracted
claims retain source IDs, method, scope, limitations, and review status.

## Finding model

Each finding has a stable ID, claim text, finding type, epistemic status,
source IDs, method, scope key, and optional explicit assertion key/polarity.
The relation engine intentionally does not parse natural language. The
assertion key is a curator-supplied normalized proposition identifier.

## Deterministic relation rules

| Rule | Relation | Required evidence |
|---|---|---|
| R-ASSERTION-POLARITY | agreement | Same assertion key, scope and explicit polarity |
| R-ASSERTION-POLARITY | contradiction | Same assertion key and scope, opposite explicit polarity |
| R-SCOPE-DIFF | scope mismatch | Same assertion key, different scope |
| R-METHOD-DIFF | method difference | Different declared methods |
| R-EXPLICIT-DEPENDENCY | dependency | Explicit dependency ID |
| R-MISSING-EVIDENCE | gap | Explicit missing-evidence list |

The rules are conservative. Similar wording alone never creates agreement or
contradiction. Different methods are not automatically treated as conflicting.
An explicit dependency is recorded as declared, not independently proven.

## External literature workflow (design contract)

1. Search for candidate publications and preserve the query, provider, date,
   and result locator.
2. Register bibliographic metadata as a source with channel
   `external_discovery` and status `discovered`.
3. Retrieve accessible metadata/full text and record its URI, access time,
   rights, and SHA-256 when bytes are retained.
4. Review source identity and bibliographic metadata.
5. Extract findings with exact page/section locators and source IDs.
6. Keep extracted findings in `extracted` status until reviewed.
7. Only reviewed structured findings are eligible for downstream research
   synthesis. Access-denied or unavailable material remains an access record,
   not an absent source.

This phase defines the data contract; it does not yet implement automated
scholarly search, full-text acquisition, or claim extraction.

## Validation

Run:

```bash
pytest -q tests/test_grimoria_findings.py tests/test_grimoria_relations.py
```

The tests cover provenance requirements, invalid hashes, deterministic output,
explicit agreement/contradiction, scope mismatch, method differences,
declared dependencies, missing evidence, and duplicate identifiers.

## Limitations

- Relation detection is rule-based and depends on careful human normalization
  of assertion and scope keys.
- It does not assess truth, independence of sources, or historical direction
  of transmission.
- The same underlying publication repeated through two discovery channels
  must be deduplicated by source identity in a later ingestion layer.
- No question generation or novelty claim is implemented in this phase.


## Legacy register adapter

`hv5.grimoria_register_adapter` converts each row of
`data/grimoria/transmission_register.csv` into one source record and one
finding. The original row is retained in finding metadata, including its
legacy status, record type, evidence basis, locator, confidence note and
limitations. New findings start as `unreviewed`; source records start as
`metadata_recorded`. These are deliberately conservative ingestion states,
not upgrades of the legacy evidence.

The adapter does not infer assertion keys or polarity from prose. Therefore
the current register is expected to produce no agreement/contradiction
relations until claims are explicitly normalized and reviewed. This is a
meaningful negative result: the existing CSV does not yet contain enough
structured semantic information for those relation rules.

Run a non-mutating conversion:

```bash
python -m hv5.grimoria_register_adapter_cli \\
  --input data/grimoria/transmission_register.csv \\
  --output /tmp/grimoria-register-adapter-report.json
```

The CI workflow uploads the generated report as a temporary artifact. No
SQLite writes, data migration, or modification of legacy CSV rows occurs.


## Current validation checkpoint (2026-12-26)

The current branch head passed Python CI on Python 3.10, 3.11, 3.12 and 3.13:
206 tests passed and 4 subtests passed. The adapter-specific workflow also
passed and its dry-run reported 24 sources, 24 findings and 0 relations for
the actual legacy register. The zero-relations result is expected because
the register contains no curated shared assertion keys; it is not a failure.
The controlled biology comparator tests are included in that workflow.
No generated report or synthetic fixture is treated as accepted research data.


## Atomized comparative observations: Harley f.16v / Ashmole p.350

The provisional case file `data/grimoria/cases/harley-016v_ashmole-1652-p350.atomic.json`
breaks the previous compound comparison into bounded observations: composition,
inscriptions and textual context, medium/colour, and transmission hypotheses.
Each item points back to existing register records and states its limitations.
The file deliberately assigns no shared assertion keys. The transmission
interpretation remains a hypothesis and the copying direction remains open.
This is a structured transcription of already recorded human observations,
not a new image-analysis result.

## Molecular biology domain profile

`data/grimoria/domains/molecular_biology.v1.json` adds a domain-specific
foundation for nucleic acids, genes, proteins, samples, molecular phenotypes,
methods, evidence levels, and relation preconditions. It requires sample,
method, reference-version, controls, replication, uncertainty, and limitation
provenance. In particular, correlation is not causation, technical replicates
are not biological replicates, and computational predictions are not
experimental validation.

This is a schema and methodology profile only: it does not add biological
findings, automate PubMed ingestion, or claim experimental results.


## Shared ResearchFinding model and domain extensions

The shared Python model in `hv5/grimoria_findings.py` now carries a domain-neutral
provenance and epistemic layer plus three explicit extension fields:

- `domain`: `general`, `manuscript_studies`, or `molecular_biology`;
- `evidence_kind`: source/literature/catalogue claim, database annotation,
  human observation, experimental observation, computational prediction,
  negative result, hypothesis, or method description;
- `evidence_level`: unassessed, reported, single observation, orthogonally
  validated, independently replicated, or systematic synthesis;
- `domain_evidence`: a structured domain-specific payload.

The extension is backward compatible: existing findings default to the general
domain and unassessed evidence. Domain payload validation is in
`hv5/grimoria_domain_evidence.py`. Manuscript observations require witness,
locator and feature type. Molecular experimental results require target,
organism, sample/dataset, assay, condition, replicate metadata and controls;
negative results additionally require a detection limit. Computational
predictions require algorithm and reference versions and remain explicitly
separate from experimental observations.

The current model validates record structure, not biological truth. The first
controlled comparison layer is implemented in `hv5/grimoria_bio_comparator.py`.
It classifies prediction-versus-experiment, scope mismatch, assay differences,
measurement incompatibility, insufficient context, and directional agreement
or contradiction candidates. It requires explicit target, organism, tissue,
condition, assay, normalization, reference version and effect direction.
Candidate relations are not claims of truth, independent replication, or
causation. Missing context causes abstention. Negative results are not
converted into directional comparisons without a dedicated detection-limit
interpretation. The synthetic examples live only in
`tests/test_grimoria_bio_comparator.py`; they are not added to the research
register or treated as scientific evidence.


## Deterministic research-problem candidates

`hv5/grimoria_problem_generator.py` now creates reviewable candidate
questions only from explicit relations emitted by the structured relation
engine (or supplied as validated relation records). Generation requires every
cited source to exist in the source registry and have status `reviewed`; the
candidate records retain whether sources came from `internal_memory` or
`external_discovery`. Each candidate retains the
trigger relation, rule ID, finding IDs, source IDs, rationale, testability,
falsification criteria, alternative explanations and limitations. Novelty is
always marked `unassessed`; epistemic status is `candidate_not_discovery`.
The generator does not read claim prose to invent facts, does not search the
literature, and does not promote candidates to findings. With no explicit
relation or declared evidence gap, it emits no candidate. Synthetic tests are
isolated in `tests/test_grimoria_problem_generator.py` and are not research
evidence.
