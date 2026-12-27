# Text–image relation model

**Schema:** `grimoria.text_image_relations.v1`  
**Status:** experimental model and synthetic tests; not an inventory of any manuscript.

## Node types

- `text_unit`: a bounded transcription or textual locus, identified by manuscript, folio and anchor.
- `image_region`: a bounded image/diagram/illustration region, identified by manuscript, folio and anchor.

The model does not require that a node already has a transcription or an acquired image. It requires stable references to the records that will eventually hold them.

## Relation types

| Relation | Direction | Minimum basis | What it means — and does not mean |
|---|---|---|---|
| `adjacent_to` | either | `page_layout` | Text and image occupy neighbouring regions on the same folio. Does not imply function. |
| `refers_to` | text → image | `explicit_textual_reference` | The text explicitly points to the image/diagram. |
| `illustrates` | image → text | `explicit_caption` or human-reviewed `independent_content_correspondence` | A supported claim that the image explains or depicts the text. Proximity or motif similarity alone is insufficient. |
| `shared_motif` | image → text (canonical storage; comparison may cross witnesses) | `human_coded_motif` plus a motif key | Both units have a curator-coded motif. This does not claim that the image illustrates the text or that either derives from the other. |
| `uncertain` | either | an explicit uncertainty basis and note | The relation is unresolved; an optional candidate type records what is being considered without promoting it to fact. `ambiguous_caption` is a distinct uncertainty basis when a caption is legible but its scope or referent is unclear. |

## Epistemic and provenance rules

Every relation carries evidence record IDs, a rationale, review status and limitations. Any relation may also retain `unresolved_questions`, so an observed motif can be recorded while its source provenance remains open. Illustration, reference and adjacency endpoints must belong to the same manuscript; adjacency additionally requires the same folio. A `shared_motif` relation may compare units across different manuscript witnesses. The registry does not calculate relations, interpret prose, inspect pixels, or promote proposed relations.

The strongest distinction is between:
- **layout observation** — `adjacent_to`;
- **explicit textual pointer** — `refers_to`;
- **interpretive functional claim** — `illustrates`;
- **curated motif comparison** — `shared_motif`;
- **unresolved status** — `uncertain`.

An image beside a paragraph is not thereby an illustration. A shared motif is not proof of an explanatory link, common source, or copying direction. If motif correspondence is observed but its origin is unknown, record `shared_motif` and preserve the source question in `unresolved_questions`; do not downgrade the observation itself to an entirely uncertain relation.

## Synthetic benchmark

`data/grimoria/benchmarks/text_image_relation_fixtures.json` contains deliberately synthetic examples, including three adversarial boundary cases: ambiguous textual reference, shared motif with unknown source provenance, and ambiguous caption scope. It is labelled test data and must not enter the manuscript evidence register.

Tests in `tests/test_grimoria_text_image_relations.py` exercise directionality, evidence-basis constraints, endpoint identity, folio constraints, uncertain states, unresolved provenance questions, ambiguous references/captions and duplicate IDs.

## Current Sloane 1171 status

No image or transcription of Sloane MS 1171 f. 6r or f. 14v has been acquired for this study. No text–image relation is asserted for those folios. This model is preparatory infrastructure only.
