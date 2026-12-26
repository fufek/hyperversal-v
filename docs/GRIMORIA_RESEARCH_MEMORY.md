# Grimoria research memory: design contract

## Development order

1. Durable research memory and provenance.
2. Learning and validating comparison methods.
3. Benchmarks and controlled adaptation.
4. Automated symbol recognition.

No downstream stage should be treated as complete merely because its interface
or data model exists.

## Record lifecycle

A source record describes where a research object came from. An asset record
describes exact bytes and their manuscript/page identity claims. A transformation
record describes a derived asset and its inputs. Research events preserve
observations, hypotheses, review decisions, and corrections over time.

These are separate concepts: a source is not an asset; an asset is not an
observation; an observation is not a historical conclusion.

## Required provenance fields

- Stable internal identifier.
- Source institution or publication.
- Stable source locator (catalogue, IIIF manifest/canvas, DOI, URL, or archive ID).
- Retrieval/access timestamp.
- Exact shelfmark and folio/page, including recto/verso.
- Original byte digest and byte length for binary assets.
- Media type, dimensions when verified, and rights statement/status.
- Verification status and limitations.
- Parent asset, operation, parameters, and software version for derivatives.

## Append-only epistemic history

An observation is not edited in place when corrected. Append a correction event
with its reason and a reference to the superseded event. Preserve both the old
and new readings. The same applies to hypotheses: retain the earlier rationale,
supporting evidence, counter-evidence, alternatives, and review state.

## Trust boundaries

- Never treat a URL, filename, catalogue correspondence, or downloaded file as
  sufficient proof of exact folio identity.
- Do not claim `pixels_inspected` without actual visual inspection.
- Do not treat missing material as negative evidence about manuscript contents.
- Keep source claims, human observations, model suggestions, and accepted
  research conclusions distinguishable.
- Do not let an algorithm silently upgrade its own suggestion to a reviewed
  observation or historical conclusion.
- Preserve source assets; derivatives get new IDs and explicit lineage.
- Never rewrite or delete the event history as part of routine correction.

## What this implementation does not do

It is not a self-training neural model, does not autonomously rewrite methods,
does not crawl external collections, and does not guarantee long-term archival
preservation. It provides the auditable storage substrate needed to evaluate
those future capabilities.
