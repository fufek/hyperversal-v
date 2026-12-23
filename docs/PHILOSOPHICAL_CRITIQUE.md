# Philosophical adversarial review

HYPERVERSAL applies several philosophical traditions as structured critique lenses over
a valid dialectical case. The lenses produce questions, possible failure modes, and
targets for human investigation. They do not issue truth verdicts.

## Included lenses

- **Freud-inspired** motivated-reasoning audit: asks about selective attention,
  disavowed assumptions, and asymmetric evidential standards. It is not clinical,
  cannot diagnose anyone, and cannot infer private unconscious motives.
- **Kantian** critical audit: asks what the method can legitimately establish and
  where its epistemic boundaries lie.
- **Nietzschean** genealogical audit: asks how values, interests, history, and framing
  shape the proposition. Genealogy alone does not refute a claim and truth is not
  reduced to power.
- **Socratic** elenchus: tests definitions, consistency, and counterexamples.
- **Popperian** audit: demands risky predictions, predeclared falsifiers, and tests
  that could genuinely fail.
- **Humean** audit: probes induction, causal inference, sample scope, and alternatives.

These are deliberately bounded operational interpretations, not impersonations of
historical philosophers or claims to reproduce their complete bodies of work.

## CLI

```bash
hv5-philosophical-critique path/to/case.json
hv5-philosophical-critique path/to/case.json \
  --lens freudian --lens kantian --lens nietzschean \
  --output research/dialectics/philosophical-review.json
```

By default all six lenses are applied. Each result labels its questions as questions,
not findings. Human reviewers must support any suspected bias, invalid inference, or
hidden assumption with evidence and a discriminating test. Disagreements between
lenses remain visible; the tool does not average them into an artificial consensus.

No lens replaces empirical validation, domain expertise, independent replication,
or formal proof.

## Autonomous framework self-test

Run the deterministic contract test:

```bash
hv5-philosophical-critique --self-test
hv5-philosophical-critique --self-test \
  --output research/dialectics/philosophical-self-test.json
```

The self-test checks eight software-contract assertions: required question coverage for
each of the six lenses, the Freudian-inspired non-diagnostic safeguard, and the rule
that question coverage cannot produce an automated truth verdict. It is also run in
Python CI.

**Interpretation:** a passing result means the prompts meet these implementation
contracts. It does not show that the historical philosophers were right, that the
lenses capture their full philosophies, or that applying the questions improves
reasoning. Measuring practical efficacy requires a separate preregistered study with
blinded human raters, adversarial benchmark cases, a control condition, and
inter-rater agreement.
