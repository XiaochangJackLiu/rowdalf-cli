---
schema: 3
uid: F-00010
type: feature
slug: teae-by-arm
state: planned
approval: null
pull_requests: []
evidence: []
---

# Evaluate basic aggregation for downstream analysis

Optional follow-up after the reader and query contract is qualified. First establish that a limited operation such as a count or a grouped count is useful and can be disclosed safely. No aggregate operation is promised by this record.

## Scope

If pursued, keep groups and measures operator-approved and compute the requested aggregate on demand inside the trusted environment. Do not accept arbitrary analysis code, patient listings or unreviewed combinations of filters. Counts can disclose protected facts even without identifiers.

The treatment-emergent adverse event example is a downstream integration exercise. A separately authorized R, Python or SAS program links synthetic ADSL and ADAE, implements population rules, counts each affected subject once, calculates percentages and renders the table. It needs its own authorized input path. A Rowdalf query handle cannot be opened as patient data by a script.

## Acceptance for the evaluation

- Compare a narrow aggregate with the alternative of keeping all calculations downstream. Document the supported question, inputs, allowable groups and denied requests. Deferral is a valid outcome.
- Check small groups, empty results, repeated requests, complementary counts and earlier releases. Hold a potentially disclosive result for operator review before releasing any part of it.
- Verify that no statistics engine, study-specific report definition or arbitrary script runner is required in Rowdalf.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")
