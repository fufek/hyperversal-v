# Go-to-Market Plan

## Principle

Validate willingness to pay before building a large commercial platform. The first goal is not to maximize features; it is to prove that a specific user has a costly, recurring experiment-management problem.

## First 30-day validation sprint

### Week 1 — Evidence and demo
- Stabilize one end-to-end optimization experiment.
- Produce a sample report and reproducibility manifest.
- Publish a short product page with screenshots or a recorded demo.
- Prepare a public example repository.

### Week 2 — Customer discovery
Contact 10 potential users: research labs, optimization practitioners, university groups and small R&D teams.

Ask:
1. How do you currently run and compare experiments?
2. How do you reproduce a result from three months ago?
3. What metadata do you record?
4. What fails most often?
5. What tools or services do you already pay for?
6. Would a pilot solve a real problem, and who approves the purchase?

Do not lead with the grand vision. Show the working workflow.

### Week 3 — Design partners
Recruit 2–3 pilot users. Agree on one measurable workflow each. Use written pilot terms that define scope, support, data ownership and feedback.

### Week 4 — Pricing signal
Present three package hypotheses and ask users to choose based on actual needs. Treat stated interest as weak evidence until a user commits time, data or budget.

## Pricing hypotheses (not established prices)

| Package | Intended buyer | Pricing approach |
|---|---|---|
| Community | Individuals, students, open-source contributors | Free |
| Pro | Independent researchers and small teams | Per-seat or per-workspace subscription |
| Enterprise | Organizations requiring private deployment and controls | Annual contract |
| Managed compute | Teams needing hosted workers | Usage-based, with explicit quotas |

Exact prices should follow interviews, competitor research, infrastructure cost modelling and pilot feedback.

## Sales assets required

- Product landing page
- 2-minute demo
- Quick-start guide
- Example experiment report
- Security and data-handling statement
- Pilot agreement template
- Pricing page only after cost and demand validation

## Risks

- The market may prefer existing notebooks and experiment trackers.
- Supporting arbitrary workloads can make scope and costs explode.
- Hosted compute creates security, privacy and infrastructure obligations.
- Research users may like the idea but lack budget.
- Open-source adoption does not automatically create paying customers.

## Go / no-go gate

Do not build a costly hosted platform until at least three external design partners have completed a pilot and at least one has shown credible willingness to pay.
