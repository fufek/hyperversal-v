# Grimoria epistemic vocabulary — working glossary

**Status:** conceptual terminology study. This is not a database schema, API contract or implementation specification.  
**Purpose:** define non-interchangeable meanings for the central terms used in the epistemic memory study.  
**Examples:** all examples are synthetic and make no claim about any real manuscript.

## 1. Source artefact

A **source artefact** is a material or digital object that can be inspected, cited or used as evidence: for example, a manuscript witness, scan, photograph, catalogue entry, edition, article, dataset or archived web page.

A source artefact has provenance and a history of versions or states. A digital image derived from a physical page is not identical to the physical page; it is a representation of it. A catalogue record is a source for what the catalogue asserts, not automatically a reliable source for the underlying historical fact.

**Do not confuse with:** source statement, observation, claim or evidence assessment.

## 2. Source statement

A **source statement** is content that a source artefact presents as text, image, metadata, notation or another communicative assertion. It is the source's content, not Grimoria's endorsement of that content.

Examples:
- a catalogue sentence assigning a date;
- a handwritten marginal note;
- a printed caption;
- a diagram label;
- a publication's attribution of an object.

A source statement may be transcribed, translated, paraphrased or interpreted. Each such act must retain its relationship to the source location and the method used.

**Do not confuse with:** the truth of what the source says. Recording “the catalogue dates the item to 1480” does not establish that the item dates to 1480.

## 3. Source location

A **source location** identifies where relevant content occurs in a particular source artefact or derivative: a folio, page, line, paragraph, image region, text span, timestamp or byte range.

A location is meaningful only relative to the version and coordinate/reference system being examined. “Page 12” is ambiguous if several editions or pagination systems exist.

**Do not confuse with:** the identity of the source artefact or the content found there.

## 4. Observation

An **observation** is a recorded result of examining a source or source location using a stated method. It should distinguish what was directly perceived or mechanically extracted from what was inferred.

Examples:
- “the scan shows a damaged initial with two visible vertical strokes”;
- an OCR engine outputs a particular character sequence;
- a reviewer records that a line is illegible;
- a search procedure returns no match within a documented coverage area.

An observation should identify its examiner or tool, input/source version, method, scope, time and limitations. Tool output is an observation of what the tool produced; it is not automatically a correct observation of the underlying object.

**Do not confuse with:** interpretation, claim, conclusion or endorsement.

## 5. Claim (proposition)

A **claim** is a proposition that can be assessed, challenged, qualified or rejected. It expresses something about an identified subject, event, relation or state under a stated scope.

A claim needs enough semantic content to determine what would make it supported or contradicted: referent, predicate, relevant time/place/context, qualifiers, modality and precision where applicable.

Examples:
- “the text's composition occurred within interval X”;
- “this witness was copied after event Y”;
- “the damaged word is reading A”;
- “source B reproduces this attribution passage from source A”.

A claim may be attributed to a source, proposed as a hypothesis, or maintained as Grimoria's current assessment. Those are different roles.

**Do not confuse with:** a source statement, observation or fact. A claim's existence in the system does not make it true.

## 6. Evidence item

An **evidence item** is an observation, source statement or other trace considered relevant to assessing a particular claim. Its evidential role is contextual: the same item may support one claim, challenge another, or be irrelevant to a third.

Evidence is not a synonym for “proof”. Its reliability, relevance, independence, scope and limitations must be assessed rather than presumed.

**Do not confuse with:** an argument. An evidence item may be one premise in an argument, but usually does not explain the whole inference by itself.

## 7. Argument

An **argument** is an explicit, assessable line of reasoning that connects evidence and premises to a conclusion. It states the premises used, assumptions, inference method, scope, relevant qualifications and possible objections or defeaters.

Arguments may be:
- supportive;
- rebutting (arguing for an incompatible conclusion);
- undercutting (challenging whether a piece of evidence supports the premise it was used for);
- qualifying (limiting the scope or strength of a conclusion).

An argument can be invalid even if its premises are true. A conclusion can have several independent or partially dependent arguments.

**Do not confuse with:** a list of citations or a bare “supports” edge.

## 8. Assessment

An **assessment** is an attributed judgement about a claim, evidence item or argument at a particular time and under a stated scope and rubric.

It should identify:
- what is being assessed;
- who or what made the assessment;
- which evidence and arguments were considered;
- the criteria or method used;
- the scope and date;
- reasons, uncertainty and unresolved objections.

An assessment may describe a claim as supported, contested, underdetermined or rejected within a defined scope. A different assessor or later evidence may produce another assessment.

**Do not confuse with:** workflow state. “Awaiting review” describes work status; “underdetermined” describes an epistemic assessment.

## 9. Dispute

A **dispute** is a structured record of materially incompatible claims, readings, source interpretations or arguments, including the points of agreement, the exact disagreement, evidence on each side and unresolved questions.

A dispute need not imply that one side is wrong. It may persist because sources conflict, scope is unresolved, evidence is insufficient or terms are ambiguous.

**Do not confuse with:** a simple difference in wording or values. Contradiction requires comparison of meaning, referent and scope.

## 10. Correction

A **correction** is a documented change to an earlier observation, source identification, transcription, claim, argument or assessment, made because a specific error, limitation or new piece of evidence has been identified.

A correction must preserve the earlier record and state:
- what is being corrected;
- the type and reason for correction;
- the evidence or review motivating it;
- what changes and what does not;
- which dependent arguments or claims require reassessment.

Correction does not itself determine the truth of every downstream conclusion.

**Do not confuse with:** destructive overwrite, silent edit or automatic rejection of all dependent claims.

## 11. Adjudication / resolution

An **adjudication** is a recorded process in which an authorised reviewer or defined review procedure evaluates a dispute or competing assessments and records a reasoned outcome, including any remaining uncertainty.

A **resolution** is the resulting state of the particular dispute or question. It may select one reading, narrow the question, conclude that evidence is insufficient, or leave multiple interpretations open.

Resolution is always scoped. Resolving a transcription dispute does not necessarily resolve authorship, dating or interpretation.

**Do not confuse with:** universal truth or deletion of the losing interpretation. Earlier alternatives and the reasons for the outcome remain part of the research history.

## 12. Workflow state versus epistemic assessment

These are separate dimensions:

- **Workflow state:** unreviewed, queued, under review, awaiting adjudication, completed.
- **Epistemic assessment:** supported, contested, underdetermined, rejected, withdrawn, superseded — always relative to a stated scope and assessment.

A claim can be “under review” and provisionally supported at the same time. A dispute can be “awaiting adjudication” while the competing claims are both underdetermined.

## 13. Source dependence and independence

**Source dependence** is a justified relationship in which one source statement, observation or argument derives from, copies, translates, paraphrases or otherwise relies on another source or shared antecedent.

**Independence** is not a permanent property of two whole publications. It is an assessment relative to a specific claim and evidential content. A publication may independently measure an object while copying another publication's attribution.

Absence of a known citation is not proof of independence. Unknown lineage must remain unknown, not be silently classified as independent.

## 14. Unknown, not examined, not found and absent

These expressions must remain distinct:

- **Unknown:** the current evidence does not establish the answer.
- **Not examined:** no relevant examination has been performed.
- **Not found:** a specified search or examination was performed over a specified scope and did not locate the target.
- **Absent:** a stronger claim that the target is not present within a defined object or scope; it requires evidence appropriate to that stronger conclusion.

A failed retrieval is not a “not found” result. An incomplete search cannot justify a global absence claim.

## 15. Working rules

1. Preserve the difference between what a source says and what Grimoria concludes.
2. Preserve the difference between a tool's output and an examiner's observation.
3. Preserve the difference between evidence and the argument that uses it.
4. Scope every claim before comparing it with another claim.
5. Treat independence as a claim-relative assessment, not a source-wide label.
6. Treat uncertainty as attributable and reasoned, not as an unexplained number.
7. Record corrections as new history and reassess affected arguments explicitly.
8. Keep unresolved alternatives visible after adjudication.
9. Never turn missing, inaccessible or unexamined material into negative evidence.
10. Do not map manuscript content into this vocabulary until the manuscript source study establishes what the material actually contains.

## 16. Open terminology questions

The following are deliberately unresolved:
- whether “claim” and “proposition” should be synonyms or whether “claim” should denote a proposition asserted by an agent;
- how to represent identity uncertainty when the subject itself is not securely identified;
- how to compare temporal intervals, approximate dates and competing calendar systems;
- when an observation should be split into several observations versus treated as one shared observation;
- how to describe partial support and defeaters without inventing numerical weights;
- what qualifies as an independent adjudicator for different kinds of research questions.

These questions must be settled with worked examples, not by choosing database fields prematurely.
