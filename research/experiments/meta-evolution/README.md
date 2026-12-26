# Meta-Evolution: collaborative project creation (experimental)

## Research question

Can two independently evaluated research projects exchange findings and propose a
third project whose independently measured quality exceeds both parents?

## Protocol

1. Projects A and B begin with immutable IDs, objectives, findings and baseline scores.
2. Each project sends an exchange packet to the other. The packets preserve sender,
   recipient, objective and findings; neither project overwrites the other's record.
3. A trusted synthesizer proposes project C and must identify both parents in order.
4. A separate validator scores C. C is accepted only if its score is strictly greater
   than the stronger parent score plus the configured minimum improvement.
5. An accepted C can participate in a later round with another project (for example,
   C + D -> E). Every round records both parent IDs, and the same acceptance rule applies.

## Safety and research boundaries

- This implementation manipulates project metadata and findings only.
- It does not execute generated code, create GitHub repositories, push commits,
  grant credentials, or autonomously modify project files.
- Synthesizer and validator callbacks are trusted application code and must be
  independently reviewed before integration.
- A score improvement is meaningful only if the validator, data split and evaluation
  protocol are appropriate and not leaked from the search process.
- Two different project IDs do not establish scientific independence. Shared data,
  code, assumptions, evaluators or authorship must be recorded separately.
- Rejected candidates remain useful negative results and should be retained in reports.

## Initial tests

The test suite checks reciprocal exchange, parent lineage, acceptance/rejection,
non-finite scores, malformed ancestry and same-project rejection. These are software
invariant tests, not evidence that collaboration improves real research outcomes.

## Next empirical phase

Compare at least three conditions on the same preregistered benchmark suite:

- isolated projects (A and B do not exchange findings);
- exchange-only (A and B exchange findings but do not synthesize C);
- collaborative synthesis (A + B propose C).

Use held-out evaluation data, fixed budgets and multiple seeds. Report score,
variance, compute cost, duplicated findings, failed hypotheses and lineage. Do not
select only successful runs.
