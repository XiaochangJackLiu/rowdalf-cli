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

# Produce a fixed treatment-emergent adverse event table by arm

The agent requests one operator-approved table from synthetic ADSL and ADAE. The trusted component computes it on request under the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004"). The agent may inspect the approved definition and format the result. It cannot supply code, joins, groups, measures, row filters or an arbitrary cohort handle to this operation.

## Proposed synthetic definition

The following field choices are conventions for this fixture. An operator must review the study mapping and table definition together before use.

| Item | Rule for the first fixture |
| --- | --- |
| Population | Take one ADSL record per study and subject. Include records with `SAFFL = Y`. Group by actual treatment `TRT01A`. |
| Denominator N | Count distinct safety subjects in each arm, including people without an event. Derive arm and denominator from ADSL. |
| Numerator n | Link ADAE to ADSL by `STUDYID` and `USUBJID` inside the trusted component. Count each safety subject with at least one `TRTEMFL = Y` event once per arm. Use the supplied flag. |
| Display | One row, “Any treatment-emergent adverse event”, with approved arm headings, N and n (%) where releasable. Round 100 × n / N to one decimal using a documented rule. |
| Invalid inputs | Reject duplicate subject keys, orphan events, missing required flags, ambiguous treatment assignments and unexpected categories. Exclude known non-safety subjects. Never divide by zero. |

## Acceptance

- Pin the definition version, group order, source revisions and policy. Reject unapproved changes. Validate flags and keys before computing. Do not return subject identifiers in diagnostics.
- Check a synthetic two-arm reference. For 120 safety subjects with 30 affected, expect 30 (25.0%). For 100 with 18 affected, expect 18 (18.0%). Add another qualifying event for an already counted subject. Both percentages must stay unchanged. In a separately approved test snapshot, add a first qualifying event for a previously unaffected Arm B subject. Expect 19 (19.0%) for Arm B. This checks that the trusted component actually recomputes the result.
- Include subjects with no events, only nonqualifying events and events outside the safety population. Test a missing input, an empty arm, invalid linkage, rounding and small groups. Independently compute the expected table outside the agent’s reach.
- Review the full proposed output before delivery. Hold the whole result for operator review if a cell or a combination of values raises a disclosure concern. Release no partial table during review. Check complementary counts, denominators, percentages and previously released tables together. A withheld cell must never appear as zero. Use an operator-defined test policy and document residual inference risk.
- Confirm a correct permitted result, an unauthorized request and a held result through the [isolated interface](../F-00005/F-00005-shell-isolation.md "F-00005"). Verify that the [regression suite](../F-00006/F-00006-disclosure-regression.md "F-00006") covers all three outcomes. Record the decision and versions without storing patient values in agent-visible logs.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")
