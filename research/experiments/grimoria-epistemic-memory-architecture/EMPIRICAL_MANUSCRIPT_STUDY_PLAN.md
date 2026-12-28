# Empirical manuscript study — research plan before any Grimoria modelling

**Status:** proposed research protocol; planning document only.  
**Purpose:** establish what the manuscript/source corpus actually contains, where its texts came from, and how images relate to text before any manuscript data is represented in Grimoria.  
**Not authorised by this plan:** schema design, code, migration, existing-memory integration, automated problem generation, or claims that any source has already been examined.

## 1. Governing rule

The empirical study precedes modelling. No conceptual category from the epistemic-memory study may be used to force uncertain manuscript evidence into a predetermined structure. The first task is to inspect and document the available sources and their limitations.

The study must preserve the difference between:
- a physical manuscript or fragment;
- a digital surrogate or catalogue record;
- a particular image file and its capture;
- a page, folio, surface or other physical location;
- a text witness, transcription, edition or catalogue description;
- an observed mark and an interpretation of that mark;
- a proposed relationship and a relationship demonstrated by evidence.

Unknown, unavailable, inaccessible and not yet examined are different states. A failed search is not proof of non-existence.

## 2. Research questions

### RQ1 — What material is actually available?
- Which physical objects, fragments, reproductions, catalogues, editions, scans, photographs, transcriptions and research notes are available?
- What is the source and custody/provenance of each item?
- Which items are originals, surrogates, derivatives, copies or descriptions?
- What is missing, inaccessible, restricted or of uncertain identity?

### RQ2 — What texts are present, and where did they come from?
- What text units can be observed on the manuscript?
- Which are continuous text, headings, marginalia, captions, labels, additions, corrections, ownership notes or later interventions?
- Which transcriptions/editions represent those units, and what are their stated sources and editorial methods?
- Are textual parallels direct copying, common ancestry, quotation, adaptation, independent recurrence or unresolved similarity?
- What evidence supports each proposed source relationship?

### RQ3 — What do the images depict and how were they produced?
- Which images depict which physical objects, pages, surfaces or details?
- What are the original files, capture events and known derivatives?
- Which transformations were applied, by whom or by what documented process, and with what parameters?
- Are image labels and catalogue associations independently corroborated?

### RQ4 — How are images related to text?
- Which image region corresponds to which physical location and text location?
- Is the relationship direct spatial adjacency, illustration, diagrammatic correspondence, annotation, reference, decoration, or unknown?
- What evidence supports the alignment?
- Does the relation survive comparison across image versions, crops, rotations and other derivatives?

## 3. Study phases and gates

### Phase 0 — access, scope and preservation

**Activities**
1. Obtain or identify the exact materials the study is permitted to inspect.
2. Record access restrictions, copyright/licence conditions, repository terms and any handling constraints.
3. Preserve supplied files as received; do not overwrite originals.
4. Calculate file hashes for integrity tracking, while explicitly not treating hashes as proof of historical authenticity.
5. Record acquisition date, acquisition route, source URL or repository identifier when available, and any uncertainty in that metadata.
6. Establish a read-only working copy and a documented derivative area.

**Outputs**
- access and scope statement;
- initial source manifest;
- file-integrity inventory;
- list of missing permissions/materials and unresolved access questions.

**Gate 0:** no substantive manuscript claim until the inspected source and its access/provenance limitations are identified.

### Phase 1 — source and object inventory

**Activities**
1. List each physical object, fragment, digital surrogate, catalogue record, edition, transcription, photograph, scan, research note and external reference separately.
2. Record the identifier used by its holding institution and any local study identifier without assuming they identify the same entity.
3. Record title/label as supplied, repository/holding location, shelfmark or catalogue identifier, format, extent, language/script when directly observable, and source of each metadata field.
4. Record whether the item is directly inspected, indirectly described, partially accessible or unavailable.
5. Identify possible duplicate records and candidate same-object relationships as hypotheses, not merges.
6. Preserve conflicting catalogue descriptions rather than selecting one prematurely.

**Outputs**
- source/object inventory;
- discrepancy register;
- candidate identity links with supporting and opposing evidence;
- coverage statement describing what the inventory does and does not include.

**Gate 1:** no claim that the corpus is complete unless the search scope, repositories, catalogues, date of search and known access gaps are documented.

### Phase 2 — physical and digital location map

**Activities**
1. Establish the location vocabulary actually needed by the material: object, component, leaf/folio, page, side, column, line, margin, image region or another observed unit.
2. Record the source of each location label: repository numbering, printed foliation, later pencil numbering, digital viewer index or study-created label.
3. Record mismatches between physical sequence and digital viewer sequence.
4. Document missing, repeated, misbound, detached or uncertain locations without silently normalising them.
5. For digital surrogates, record image-to-page associations and the evidence supporting each association.

**Outputs**
- location concordance;
- unresolved sequence/identity list;
- map between repository identifiers, physical locations and digital viewer positions.

**Gate 2:** no image/text alignment is treated as established merely because a viewer page number resembles a folio label.

### Phase 3 — text inventory and transmission study

**Activities**
1. Identify text-bearing regions directly from available images or physical inspection, recording visibility and legibility limitations.
2. Separate observed marks from readings, expansions, language identification, interpretation and editorial supplementation.
3. Record each transcription/edition as a separate witness to the text, with edition/version, editor, publication details, stated source, method and apparatus when available.
4. Compare transcriptions against the image or physical source where access permits; preserve alternative readings and illegible spans.
5. Identify candidate textual parallels and trace their cited sources rather than assuming a direct source relationship.
6. Distinguish shared wording from demonstrated copying; inspect shared errors, sequence, omissions, distinctive variants, citations and chronology where available.
7. Record source-dependence hypotheses with evidence both for and against them.
8. Keep the date of a text, the date of a surviving copy, and dates of later additions or annotations separate.

**Outputs**
- text-unit inventory tied to observed locations;
- transcription/edition register;
- variant and uncertainty dossier;
- source-transmission hypotheses and evidence table;
- list of claims that cannot be assessed without additional witnesses or access.

**Gate 3:** no source attribution or copying relationship is treated as established solely because two texts are similar or one publication cites another.

### Phase 4 — image inventory and transformation provenance

**Activities**
1. Inventory every available image file separately, including repository downloads, viewer captures, publication plates, detail photographs and user-supplied files.
2. Preserve original bytes and record file format, dimensions, colour mode, metadata when available, checksum and acquisition route.
3. Distinguish capture from derivative operations: crop, resize, rotation, deskew, stitch, colour correction, contrast enhancement, sharpening, denoising, multispectral registration and compression.
4. For every known derivative, record its parent file, operation, parameters, software/version and operator/process where known.
5. Record whether the transformation history is documented, inferred or unknown.
6. Compare file metadata and visible features cautiously; neither metadata nor a filename alone establishes the depicted physical page.
7. Identify capture sessions and whether images are separate captures of the same page or derivatives from one master.
8. Record missing channels, failed downloads, low-resolution regions, occlusion, glare, blur and other limitations.

**Outputs**
- image/file manifest;
- derivative and capture-session register;
- image-to-object/page association table with evidence and uncertainty;
- image-quality and access limitations report.

**Gate 4:** no visual feature is transferred between image representations without an evidenced relationship between the representations and the depicted location.

### Phase 5 — image/text relation study

**Activities**
1. Start with directly observable spatial correspondences, not assumed semantic relations.
2. Record the image region and text location separately before proposing a relationship.
3. Distinguish adjacency, illustration, diagram, annotation, reference, decoration, shared subject matter and uncertain association.
4. Record the evidence for alignment: physical layout, distinctive anchors, page sequence, capture geometry, repeated motifs, textual references or other observed cues.
5. Compare the proposed alignment across original and derivative images.
6. Preserve competing alignments where page identity, rotation, crop or sequence is uncertain.
7. Ask whether the relation is local to one page or supported across multiple witnesses.
8. Do not infer that an image explains a nearby text merely from proximity.

**Outputs**
- image-region/text-location correspondence dossier;
- alignment evidence and uncertainty register;
- alternative relation hypotheses;
- list of unresolved correspondences requiring higher-quality images or physical inspection.

**Gate 5:** no image/text relation is called established without explicit evidence connecting the identified image representation, depicted location and text witness/location.

### Phase 6 — synthesis, independent review and closure

**Activities**
1. Produce a claim-by-claim evidence report separating observations, transcriptions, interpretations, source assertions and inferences.
2. For each major conclusion, state its referent, event/property, temporal scope, source basis, assumptions, alternatives and limitations.
3. Identify shared provenance so that copied statements or shared image sources are not counted as independent evidence.
4. Include negative results and inaccessible material; distinguish “not found in the searched scope” from “does not exist”.
5. Have a second reviewer challenge object identity, text-source lineage, image provenance and image/text alignments.
6. Record disagreements and unresolved alternatives without forcing consensus.
7. Freeze a dated research snapshot with source versions and reproducibility instructions.

**Outputs**
- empirical study report;
- source and location inventory;
- text-origin/transmission report;
- image provenance/transformation report;
- image/text relation report;
- uncertainty and access-gap register;
- independent review and response log.

**Gate 6:** only after independent review may the team decide whether the empirical findings are stable enough to inform later conceptual modelling. Passing this gate is not automatic approval to design or implement a schema.

## 4. Evidence recording discipline

For every material statement in the study, record in readable prose:
- exactly what is being asserted;
- which object, record, page, image, text witness or event it concerns;
- what was directly observed and by whom/through which representation;
- which source supports it and where in that source;
- whether the support is direct, derivative, quoted, inferred or disputed;
- what assumptions are required;
- what alternative explanation remains plausible;
- what would weaken or falsify the statement;
- what is still unknown.

Do not assign a single confidence score to a bundle of claims with different evidence. Do not treat tool output as direct human observation. Preserve the tool, version, input, output and limitations for any automated processing used during the study.

## 5. Roles and review

At minimum, separate these functions even if one person initially performs more than one:
- source custodian/acquisition recorder;
- manuscript or codicological observer;
- textual/transmission researcher;
- image provenance and processing reviewer;
- image/text alignment reviewer;
- independent adversarial reviewer.

A person may contribute to several roles, but the report must disclose role overlap. A reviewer should be able to reproduce the path from a claim to the exact source representation without relying on undocumented personal memory.

## 6. Practical constraints and staged execution

The plan does not require a paid server, local AI model or heavy compute. Begin with a read-only inventory and human inspection. Use small scripts only when they materially improve integrity checks, file inventories or repeatable comparisons; record their versions and outputs. Expensive OCR, computer vision, large models or broad scraping are not prerequisites and should not be introduced before the source inventory shows a concrete need.

If the available computer cannot process a large image set, work on verified subsets and record the selection rule. Do not silently downsample or transform source images used as evidence.

## 7. Explicit non-goals

This study plan does not:
- design a Grimoria data schema;
- define a universal argument calculus or numerical dependence weights;
- migrate or modify ResearchMemory or AnnotationHistory;
- integrate existing memory;
- generate research problems automatically;
- make claims about any manuscript not yet inspected;
- resolve source disputes by model judgement alone;
- authorise changes to the main branch.

## 8. Start conditions

Before Phase 0 begins, the research lead must identify:
1. the specific manuscript or corpus under study;
2. the exact source materials available for inspection;
3. permissions and access constraints;
4. the intended scope (whole object, selected folios, selected text or image set);
5. the people available for direct manuscript, textual and image review.

If these are not known, the next task is to obtain and document them, not to fabricate an inventory.

## 9. Final boundary

The empirical study is the prerequisite for any later manuscript-specific modelling. The conceptual study's synthetic examples provide questions to ask, not answers about the manuscript. The manuscript's actual contents, text origins, image provenance and image/text relationships must be established from the evidence itself.
