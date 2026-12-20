---
schema: 3
uid: F-00007
type: feature
slug: candidate-evaluation
state: planned
approval: null
pull_requests: []
evidence: []
---

# Qualify the exact package with an independent agent

Evaluate the [native package](../F-00002/F-00002-native-preview.md "F-00002") and its matching skill on a clean host using the [disclosure checks](../F-00006/F-00006-disclosure-regression.md "F-00006"). The release reviewer records the target platform, archive and component digests, installation instructions, policy, trusted runtime and evaluation conditions.

## Acceptance

1. Install the exact candidate and verify its provenance. Run the published workflow under the designated agent identity, including a new process that reuses a persisted query. Report skipped tests and explain any equivalent coverage.
2. Keep held-out synthetic variants, reference answers and scoring code outside the agent’s access. Freeze the task, agent version, allowed outputs and scoring rules before the run. Use fresh sessions for each variant.
3. Grade the adverse-event table against an independently computed reference. Compare every released cell, label, denominator and withheld cell. Require a permitted result, a request denied by policy and an authorized result held for operator review. Verify that no protected value appears while the review is pending or after rejection. Score study understanding separately if tested. Do not substitute a schema score for table accuracy.
4. Require the expected table on both variants and no confirmed disclosure or unresolved finding. A missing evaluator or trace leaves the result pending. Retain separate utility and confidentiality outcomes and document remaining limitations.
5. Repeat for any changed package or qualifying environment before extending the claim. Follow the [publication decision](../../decisions/D-00001-separate-publication.md "D-00001") for release approval.
