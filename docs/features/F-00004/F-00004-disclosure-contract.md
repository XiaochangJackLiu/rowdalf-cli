---
schema: 3
uid: F-00004
type: feature
slug: disclosure-contract
state: planned
approval: null
pull_requests: []
evidence: []
---

# Define what a shell agent may learn

Give an operator an explicit contract for the [protected shell workflow](../../architecture/A-00002-shell-agent-boundary.md "A-00002"). Use synthetic ADSL subject records and ADAE event records. Classify what the agent can observe before building a new output path.

## Proposed allow and deny matrix

These are expected outcomes for the first protected profile. The operator may grant fewer capabilities.

| Who and what | Allowed example | Required refusal |
| --- | --- | --- |
| Agent shell | Read an ordinary project file and run a child process | Read source files, staged results, private state, operator credentials or raw audit logs |
| Agent discovery | List an approved dataset and describe approved fields | Return hidden names, unapproved labels or samples of observed values |
| Agent query | Obtain and refine a caller-bound handle over approved fields | Return patient rows or reveal cohort size, even for a one-person or empty cohort |
| Agent summary | Ask for the approved table on its assigned snapshot | Change a group, measure, population or filter, or attach a query handle |
| Agent result collection | Collect an authorized result while its grant is current | Retrieve another caller’s result or collect after revocation or expiry |
| Operator | Register a source, approve a definition and inspect a decision with the appropriate grants | Perform those actions via the agent interface or outside the operator’s assigned workspace |

An authorized calculation with a disclosure concern is held for operator review. The operator alone sees the reason. The agent cannot obtain a partial result or resolve its own hold.

For the same operation and input shape, check that empty and nonempty protected cohorts do not produce different observable statuses or diagnostics. A refusal itself can give away a fact. Compare pairs of requests and the full sequence, including published totals and previous snapshots.

## Acceptance

- Validate the matrix against the chosen runtime. Cover discovery, metadata, query, follow-up, summary, row delivery, task collection, audit and administration.
- Allow only approved metadata, opaque [query handles](../../terms/T-00001-query-handle.md#definition "T-00001") and reviewed summaries in the protected workflow. Deny patient rows, identifiers, subject-to-arm links and raw event listings. Document how this differs from the general CLI’s optional row grants.
- Define who can approve a table, which output cells may be released and which facts remain protected when several answers are combined. Include empty groups, small groups, totals, percentages, errors and retained results.
- Review one permitted and one refused example for each output class. Mark untested assumptions and assign a check to every claimed protection. A policy description alone cannot qualify a deployment.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")
