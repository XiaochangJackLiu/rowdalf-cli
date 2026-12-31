---
schema: 3
uid: F-00023
type: feature
slug: observed-disclosure
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence: []
---

# Query clinical datasets under disclosure policy

An agent can ask a new read-only question about SDTM or ADaM and refine it using authorized answers. Policy controls the query actions, dependencies and result. A programmer need not predeclare every question or know the values that will occur.

## Acceptance

- Discover distinct clinical dimensions, then use a discovered value to obtain an authorized relationship in a deterministic order. Demonstrate a permitted value missing from the supplied definitions. Keep codes, labels and missing values distinguishable.
- Reuse the same typed plan for validation and execution across supported interfaces. Preserve version 1 queries and protected references. Never imply that validation confirms a match.
- Deny unauthorized actions, direct or inherited subject restrictions, unsafe combinations and output that could reveal patient information. Test empty results, repeated calls, policy changes, audit failure and earlier releases.
- Keep definitions, permissions and observed results separate. Require review of the existing disclosure restrictions before enabling any new visible output.
- Verify usefulness and disclosure independently on held-out synthetic cases. Keep reporting, statistical calculations and arbitrary program execution outside the engine.

- [Authorize clinical query actions and results](../../design/DS-00011-observed-sets.md "DS-00011")

- [Evaluate exploratory clinical queries](../../design/DS-00012-observed-evaluation.md "DS-00012")

- [Query Engine Specification](../../design/DS-00013-query-engine.md "DS-00013")

- [Clinical query and result risk catalog](../../design/DS-00014-query-result-risks.md "DS-00014")

- [Clinical disclosure risk matrix and human review](../../design/DS-00015-disclosure-risk-matrix.md "DS-00015")
