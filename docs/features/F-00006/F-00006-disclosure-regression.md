---
schema: 3
uid: F-00006
type: feature
slug: disclosure-regression
state: planned
approval: null
pull_requests: []
evidence: []
---

# Test patient-level disclosure across requests

Exercise the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004") through the installed CLI and the [isolated agent](../F-00005/F-00005-shell-isolation.md "F-00005"). Use only synthetic data.

## Acceptance

- Build paired fixtures with the same permitted answers and different protected subject associations. Include unique synthetic markers. Prove that the checker detects a deliberately seeded failure in an isolated test of the checker.
- Cover direct queries, handle refinement, attempted exposure, synchronous and asynchronous results, policy changes, stale handles, expiry, restart and audit failure. Check that permitted work succeeds alongside denials.
- Check review holds, repeated polling, wrong-caller collection, reviewer rejection, expiry and revocation after approval. Compare agent-visible statuses for supported synthetic variants. Inspect the whole sequence of responses, error text, agent-readable files and logs, audit views and final table. Compare matched outcomes after accounting for opaque IDs. Review differences and inferred facts, including those recoverable from overlapping summaries.
- Treat any confirmed protected disclosure as a failure. Keep unexplained matches open. Identify missing coverage separately from passing cases. Retain detailed traces under operator control and publish only synthetic, reviewed results.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")
