---
schema: 3
uid: F-00004
type: feature
slug: disclosure-contract
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence: []
---

# Define what a Rowdalf query may disclose

Specify the observable results of SDTM and ADaM requests under the [workspace policy](../../architecture/A-00001-workspace-boundaries.md "A-00001"). Use the same rules for people and agents with the same effective permissions.

## Proposed acceptance matrix

| Surface | Permitted example | Must remain protected |
| --- | --- | --- |
| Discovery and description | Approved dataset names, fields, types and declared terms | Hidden fields, withheld attributes, sample values and sensitive text |
| Filter and projection | A caller-bound [handle](../../terms/T-00001-query-handle.md#definition "T-00001") for a permitted operation | Subject rows, membership, patient-level associations and unauthorized counts |
| Follow-up | Refine an authorized handle in scope | Other callers’ results, expired grants or access gained by dropping a restricted filter from the projection |
| Explicit row output | An authorized SDTM TA design label | Participant identifiers, subject assignments and patient-level findings |
| Task and audit | An authorized status or decision | Raw logs, staged rows, sensitive error details and unauthorized audit history |

## Acceptance

Check direct, deferred and follow-up requests, including refused requests. Use paired synthetic cases to look for unintended differences in statuses, response shapes and combined answers. Keep expected output and observed evidence separate. Inspect any allowed metadata for embedded patient information.

The existing row exception is narrow. The source profile must be `sdtm_ta`. The active policy must permit cardinality and all projected and filter fields, including inherited filters. Only `ARMCD` and `ARM` can be granted for row output. A matching column name in DM or ADSL does not confer the TA exception.

If a basic aggregate is proposed, require a separate disclosure assessment. The following design applies only to that optional extension.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")
