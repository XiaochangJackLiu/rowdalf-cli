---
schema: 3
uid: F-00013
type: feature
slug: query-validation
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence: []
---

# Validate a proposed query without running it

A clinical programmer asks an agent to draft an R, Python or SAS program. The agent needs to know whether a proposed selection is consistent with the study definition and its permissions. It does not need to know whether any participant matches.

## Proposed first scope

Validate one named dataset, one equality predicate and a list of projected fields using the same types and compute rules as an ordinary reference query. Start with the existing query shape. Defer new operators, joins, counts and script execution. The proposed operation name is `validate`. Its wire format is open for review.

Use the [permitted study inventory](../F-00009/F-00009-study-metadata.md "F-00009") and [declared terminology](../F-00011/F-00011-declared-terminology.md "F-00011"). Check permission to disclose a fact separately from permission to compute with a field. Follow the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004") for diagnostics.

## Worked example

An approved synthetic ADAE dictionary declares `TRTEMFL` as text and maps `Y` to a treatment-emergent event. The agent proposes filtering on `TRTEMFL = "Y"` and retaining `AEDECOD` for further computation.

| Situation | What the agent may learn |
| --- | --- |
| Both fields are visible and authorized, and the mapping is declared | The selection is permitted and the code agrees with the approved declaration. |
| The same declaration exists but no record uses `Y` | Exactly the same validation outcome. |
| The agent supplies a number for an approved text field | The literal has the wrong type, if the caller may see the field type. |
| The codelist is missing or withheld | The meaning is unverified. Do not discover it by examining rows. |
| A field is hidden or absent | The request cannot be validated. Do not distinguish the two cases or suggest hidden names. |

## Acceptance

- Report structural validity, permission and terminology evidence only to the extent authorized. Never imply that a syntactically valid value is observed or that a declaration establishes clinical correctness.
- Do not evaluate predicates against patient records, count matches, launch a worker, create a task or issue a query handle. Record the decision without echoing sensitive literals in diagnostics.
- Test paired studies with identical authorized metadata and different observations, including zero matches. Compare caller-visible output, errors and audit views. Confirm that validation cannot reveal whether an individual is present.
- Check stale revisions, invalid types and policy changes. Validation grants no future authority. An actual query must independently check the current source, caller and policy.
- Have a fresh agent prepare a downstream code example from permitted facts alone and flag any unsupported assumptions. Evaluate the draft independently with synthetic fixtures outside the agent’s access.

## Implementation question

The [reader](../../../src/gateway/source.rs) can read source bytes for integrity and schema inspection. Avoiding predicate execution does not guarantee zero file reads. Decide whether the first version needs a versioned schema snapshot or can inspect the registered source. Specify freshness and failure behavior before claiming either property.
