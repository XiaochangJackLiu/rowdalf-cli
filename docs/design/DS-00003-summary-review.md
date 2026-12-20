---
schema: 3
uid: DS-00003
type: design
slug: summary-review
state: draft
approval: null
---

# Hold sensitive summaries for operator review

An operator can approve a table definition in advance. A particular calculation can still reveal a protected fact. Keep that result in the trusted environment until an authorized operator reviews it.

## Proposed outcomes

| Situation | What Rowdalf does | What the agent can see |
| --- | --- | --- |
| Unauthorized request or altered definition | Deny before computation | A refusal with no patient information |
| Approved computation passes all release checks | Record the decision and release the approved result | Permitted table cells and approved context |
| A small group, combination of facts or earlier release raises concern | Hold the entire result for an operator | No table values or explanation of the trigger |
| Missing policy, invalid source, unavailable audit or failed review storage | Stop delivery and alert the operator | No values and no claim that a review was queued |

## Review and collection

1. Bind the review to the authenticated caller, workspace, definition, source revisions, policy, proposed output and prior release history. Keep the calculation, reasons and any protected evidence outside the agent account.
2. Give the agent an opaque request reference and a neutral pending status. Use the same pending response for ordinary processing and review. Never include a group name, cell value, threshold, subject identifier or count of flagged cells in that response.
3. A separately authorized reviewer can reject the result or clear a concern within the approved policy. Record the decision and reason. An operator cannot use review to waive a mandatory prohibition. A changed table or policy requires a new calculation.
4. Before collection, check the caller, authorization, versions, intervening releases, decision and audit availability again. A revoked grant, stale input, changed risk or expired review cannot release the old result. Dispose of expired material under an operator-defined retention rule.
5. Check concurrent requests together before release so two individually acceptable tables cannot bypass the combined-output rule. Link each decision to its request in the protected audit trail.

## Questions to test

A neutral message can still reveal information if only a small group causes a long wait. Compare the observable status sequence and time to completion for matched requests. If the difference discloses a protected fact, test a common review schedule for every table in that class or disable the class. Do not claim that a generic message eliminates inference.

Exercise an ordinary release, reviewer clearance, rejection, unattended expiry, a restart, duplicate requests, stale approval, a second caller and a failed audit write. Confirm that the agent cannot approve its own result, fetch held cells or learn why a particular group triggered review.

- [Produce a fixed treatment-emergent adverse event table by arm](../features/F-00010/F-00010-teae-by-arm.md "F-00010")

- [Test patient-level disclosure across requests](../features/F-00006/F-00006-disclosure-regression.md "F-00006")

- [Define what a shell agent may learn](../features/F-00004/F-00004-disclosure-contract.md "F-00004")
