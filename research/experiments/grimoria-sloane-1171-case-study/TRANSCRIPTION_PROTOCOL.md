# Transcription and folio-observation protocol — Sloane MS 1171

**Status:** protocol only; no Sloane 1171 transcription has yet been made.  
**Applies to:** each authenticated folio image or authorised physical consultation record.  
**Priority targets:** f. 6r and f. 14v; the protocol is intended for the complete 122-folio inventory.

## 1. Evidence layers must remain separate

For every folio, keep these records distinct:

1. **Image/access record:** institution, shelfmark, folio side, image/manifest URL or physical consultation reference, retrieval date, rights statement, dimensions, file hash where the image file is retained.
2. **Diplomatic transcription:** what is visible on the manuscript, without silently correcting spelling, grammar, word order or readings.
3. **Independent second pass:** a fresh transcription made without copying the first pass or the critical edition.
4. **Editorial comparison:** readings from Timmermann or another edition, cited to exact page/line/apparatus location.
5. **Adjudication:** decisions after comparing the independent passes and editorial readings; preserve unresolved alternatives.
6. **Interpretation:** identification of the text, source, function, or transmission relationship. These are claims, not transcription.

An edition is a comparator, never a substitute for the manuscript witness. Never paste an edited reading into the diplomatic transcription.

## 2. Image and folio identity checks

Before transcription, verify:

- institution and full shelfmark;
- folio number and recto/verso side;
- whether the image shows the complete leaf, including margins and gutter;
- image sequence and canvas label against the institution's manifest or catalogue;
- whether the image is a derivative, reference scan, microfilm scan, or photograph;
- whether the image is colour or monochrome and whether image processing/cropping has occurred.

If any identity element is unresolved, mark the image record as identity_unverified and do not treat its content as a confirmed folio observation.

## 3. First-pass diplomatic transcription

- Preserve original spelling, word division, punctuation, capitalization, abbreviations, lineation and visible corrections.
- Preserve line breaks and paragraph/verse boundaries. Assign stable line IDs; do not silently join verse lines.
- Do not modernise u/v, i/j, long-s, thorn, yogh, or other letter forms. Record a character-level rendering policy where Unicode cannot represent the visible form reliably.
- Do not expand abbreviations in the diplomatic layer. If an expansion is useful, store it in a separate expansion field and identify the editorial convention.
- Do not silently supply missing words, normalize variant spellings, or repair apparent scribal errors.
- Distinguish what is visible from what is inferred. A likely word is not a certain reading.

### Uncertainty notation for working transcripts

Use explicit, machine-searchable markers and explain each instance in a note:

- {unclear: ...} — visible characters/word, but reading uncertain;
- {illegible: ...} — text cannot be read; state approximate extent if possible;
- {gap: ...} — physical loss or missing text; do not invent the lost reading;
- {supplied: ...} — editorially supplied text, never presented as visible;
- {del: ...} — visible deletion;
- {add: ...} — visible interlinear or marginal addition, with position recorded;
- {abbr: ...} — abbreviation preserved in the diplomatic layer, with expansion stored separately.

These are Grimoria working conventions, not claims about the scribe's own notation. If the literal manuscript contains braces or similar marks, describe that separately to avoid ambiguity.

## 4. Independent transcription and adjudication

For high-value comparison loci (initially f. 6r and f. 14v):

1. Pass A transcribes from the institutional image without consulting the edition.
2. Pass B independently transcribes from the same image, without copying Pass A.
3. Compare A and B at character/word/line level.
4. Only then consult Timmermann's edited text and apparatus.
5. Record each disagreement, the image region consulted, the selected reading (if any), rationale, reviewer and residual uncertainty.
6. Retain both original passes. Adjudication appends a decision; it does not overwrite the original records.

If only one human transcriber is available, make a second pass after an interval and record that it is a self-review, not an independent transcriber.

## 5. Collation against Timmermann

For each locus, record at minimum:

- manuscript witness and exact folio/line;
- Grimoria diplomatic reading;
- independent second-pass reading;
- Timmermann's edited reading;
- apparatus reading attributed to each witness;
- type of difference (orthographic, lexical, omission, addition, transposition, lineation, abbreviation, uncertain);
- confidence and unresolved alternatives.

Do not infer B1/B2 for Sloane 1171 f. 6r or f. 14v merely because TCD MS 389 is labelled B1. The witness list places the Sloane folios in Version B but does not assign them a subtype there. A shared reading does not, by itself, prove direct copying or direction of transmission.

## 6. Images and text units

Describe each image independently before linking it to text. Record its position, medium/colour only when visible, layout, labels, diagram elements, and uncertainty. Use typed links such as adjacent_to, captioned_by, referenced_by, illustrates_claim, or relation_uncertain.

Physical proximity is not proof that an image illustrates the adjacent text. Shared motifs are not proof of copying.

## 7. Review and version history

Every transcription and observation must include:

- stable record ID and version;
- creator/transcriber and date;
- source/image record ID;
- exact folio side and line/region locator;
- method and transcription policy version;
- review status and reviewer;
- uncertainty and limitations;
- supersedes/derived-from references where applicable.

Corrections must append a correction/adjudication event with the previous reading, new reading, reason and evidence. Do not erase the earlier reading.

## 8. Current state

As of 2026-12-27:

- institutional image requests for Sloane 1171 f. 6r and f. 14v, and TCD MS 389 ff. 101r–103v, have been sent;
- no images have been acquired or authenticated in this case study;
- no transcription or direct collation has been performed;
- no fees have been incurred;
- no direct TCD MS 389 → Sloane 1171 copying relationship is established.

This protocol defines how future evidence will be handled. It does not add manuscript-content observations.
