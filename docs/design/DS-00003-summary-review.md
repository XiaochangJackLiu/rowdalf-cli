---
schema: 3
uid: DS-00003
type: design
slug: summary-review
state: draft
approval: null
---

# Hold sensitive summaries for operator review

This draft applies only if Rowdalf introduces limited aggregates. The current CLI has no summary or review operation. Complex statistics, clinical table generation and execution of R, Python or SAS programs belong downstream.

## Proposed behavior

Declare permitted operations, dimensions and disclosure rules in operator-controlled configuration. Keep individual review decisions and audit history in protected runtime state. Rewriting a policy file must never approve a pending result.

- Deny unauthorized requests before computation. Compute an approved aggregate on demand. Check the complete output against the active rules and prior releases.
- Hold the whole result inside the trusted environment when a small group or a combination of facts raises concern. The agent sees no cells or reason for the flag.
- Allow an authorized operator to reject the result or clear it within policy. Bind the decision to the caller, workspace, inputs, definition, result and policy versions. Review cannot override a mandatory prohibition.
- Check for changed permissions, concurrent releases and stale approvals before delivery. Reject expired decisions. Withhold output if required audit or review state is unavailable.

## Verification if adopted

Check rejection, clearance, unattended expiry, restart, repeated requests and revocation. Compare caller-visible statuses and delays for paired synthetic fixtures. A different wait time might reveal that a particular group is small. If that risk cannot be controlled, keep the operation disabled.

- [Evaluate basic aggregation for downstream analysis](../features/F-00010/F-00010-teae-by-arm.md "F-00010")
- [Test patient-level disclosure across queries](../features/F-00006/F-00006-disclosure-regression.md "F-00006")
- [Define what a Rowdalf query may disclose](../features/F-00004/F-00004-disclosure-contract.md "F-00004")
