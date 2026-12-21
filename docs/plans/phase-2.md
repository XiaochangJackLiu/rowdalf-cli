# Phase 2 · Repeatable adoption

**Planned** · `phase/2-repeatable-adoption` → `main`

Start from updated `main` after the owner merges [Phase 1](phase-1.md). Open one draft PR using the [phase workflow](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase). Use the Phase 1 evaluation results to select work.

## Implementation order

1. **Reproduce onboarding.** Write the [study tutorial](../features/F-00012/F-00012-study-tutorial.md) using a clean account, native clinical inputs and an explicit policy. Have a second operator configure it and a fresh agent draft a selection. Record each step that required undocumented help and fix the guide.
2. **Prioritize query gaps.** Collect failed programming tasks. For each proposed operator, specify type handling, missing values, permission checks and validation behavior. Implement only the selected operators. Compare validation and execution on positive cases, denials and paired studies. Keep joins and statistical analyses downstream.
3. **Evaluate same-host deployment.** Follow the [isolation plan](../features/F-00005/F-00005-shell-isolation.md). Test that an agent can query while direct study reads, policy changes and raw audit access remain unavailable. Record the exact host and deployment assumptions. Limit claims to tested configurations.
4. **Decide on aggregation.** Document the need or defer [basic counts](../features/F-00010/F-00010-teae-by-arm.md). If included, test repeated and complementary requests and the [operator review path](../design/DS-00003-summary-review.md) before permitting output.

## Review gate

- [ ] An independent operator and agent reproduce the workflow without hidden instructions or access to protected records.
- [ ] Every added operation passes the Phase 1 disclosure suite. The prior workflow remains usable.
- [ ] The PR identifies tested deployment boundaries, explicit deferrals, rollback steps and the aggregation decision.

Use the [roadmap](../roadmap.md) to check scope. Leave the merge to the owner.
