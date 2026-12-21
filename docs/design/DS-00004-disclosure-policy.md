---
schema: 3
uid: DS-00004
type: design
slug: disclosure-policy
state: active
approval:
  commit: 2824638ef263f75480488eb988ed6f985d434f33f8f3bcb07f665c8bdc0675ca
  blob: b4aa11bcc2fb7b2b43dcc1c4bba8282ceae0a0619ceac2de190be5f99add4a9a
---

# Decide which study facts may reach an agent

**Design goal.** Answer questions about definitions without answering questions about participants. For two valid, current cuts with identical approved structure, definitions, permissions and request history, changing only patient observations must leave the authorized answers unchanged. This includes availability, order and reasons for omission.

This proposal extends the [existing disclosure contract](../features/F-00004/F-00004-disclosure-contract.md "F-00004"). It applies to a human acting under the same caller grants as an agent. Private review takes place through a separate trusted interface.

## Decide one fact at a time

A field name, its meaning, its label, a list of allowed codes, the order of that list and a control designation are different facts. Permission to see one conveys no permission to see the others.

| Request | Eligible under explicit grants | Always private in the agent workflow |
| --- | --- | --- |
| Discover or describe | Registered names and types. Review text, labels and aliases separately. | Raw paths, unreviewed free text, patient examples and private field inventory |
| Search by role | Approved bindings and optionally permitted suggestions based entirely on visible inputs | Scores, suggestions or ranking based on hidden fields or observed data |
| Explain a domain | A reviewed list at an approved version, exact code representation, declared order or reference | Observed levels, frequency, missingness, newly occurring categories and actual membership |
| Explain a link | Approved relationship, endpoint names and expected cardinality | Matched pairs, duplicates, unmatched subjects and measured cardinality |
| Validate a selection | Existing structure, computation and authorized terminology signals | Predicate results and number of matches |
| Execute or refine | A caller-bound reference under current computation grants | Patient rows, aggregates, populated analysis objects and execution diagnostics |

Retain the existing separately authorized trial-design exception for `sdtm_ta`. Only `ARMCD` and `ARM` qualify, with cardinality and every relevant filter and projection explicitly granted. Never infer this profile from a name, a semantic role or a small domain.

## Decision procedure

1. Resolve the authenticated caller, assigned workspace, requested operation and active revisions in trusted state. Reject invalid syntax independently of study content. Check permission to name the target before returning field-specific diagnostics.
2. Require an active grant for the exact fact, its scope and its evidence class. An explicit prohibition wins. Unknown fields, unsupported attributes and unapproved versions have no release path. An approved field classification may restrict an existing grant but cannot create one.
3. Require a current source binding for physical facts. For definitions of planned targets, require a current approved specification and an explicit planned status. A planned definition cannot satisfy a physical dataset request.
4. Check every dependency. Release a relationship only when the link, datasets and all named keys are visible. Treat an ordered domain as one reviewed unit. Withhold it if any required member is hidden. Release a reference role only with its exact approved value. Validate all references across revisions. Suppress text that could name a hidden dependency unless reviewed for this audience.
5. Build a fresh response from permitted fields only. Filter before searching, counting, sorting or paginating. Use stable ordering based solely on released facts. Never serialize a private profile and then redact it. Use this same result for readable commands, JSON, suggestions and caller-visible audit views.
6. Recheck grants, evidence versions, source integrity and all dependent revisions immediately before release. Require the existing audit preparation step to succeed. Discard stale results. Return only a fixed error if required infrastructure is unavailable. Never send a raw exception to a model.

## Absence and refusal

| Situation | Caller sees |
| --- | --- |
| Hidden or nonexistent target on a direct lookup | Same ordinary denial, exit 3 |
| No authorized matches in a search | Empty list, no hidden total, suggestions or reason |
| Field is visible but an optional attribute is withheld or unsupported | Omit that attribute in both cases. Only an independent availability grant can establish whether a declaration exists. |
| Compatible text literal, exact list version released | Existing `validate` returns `declared` or `absent_from_version`. These concern the list alone. |
| No released list | `unverified` for an otherwise assessable predicate. Never check the rows for a substitute answer. |
| Private profiling generated an exception | No flag, notification or change in ordering visible to the agent |

Phase 1 permits computation independently of metadata. A successful reference query can disclose that a field exists. For automatic setup, require visibility for every computation grant. Reject a proposal that could reveal a confidential field. Keep existing manual workspaces on their explicit grants until reviewed for migration.

## Check combinations

A new property can identify a withheld fact when combined with an earlier answer. For example, a control role plus a complete ordered list and a rule that the last arm is control can reveal the control value even if a direct lookup is denied. Treat these as one set of dependencies. If the reference is private, withhold the revealing rule or the affected combination across every interface. Validate the proposed catalog against earlier releases to the same audience before activation. Escalate uncertain combinations for private review. Revocation stops future disclosures but cannot retract facts already delivered.

## Example and acceptance checks

Consider an approved severity definition containing `MILD`, `MODERATE` and `SEVERE`. Return the whole authorized definition in its declared order even when a level is unused. A query for an observed list is outside scope. If the approved definition is withdrawn, omit it in both studies and stop confirming code membership. The same rule applies if an R factor happened to contain exactly those levels.

Replay normal and denied requests on paired native fixtures. Vary one protected fact at a time, including a singleton event, an unseen level, a private mapping conflict and a marker embedded in a raw label. Include repeat calls, restart, cached replies, expired grants and audit failures. Compare all model-bound bytes, errors, status, artifacts and effects across calls, normalizing only fresh opaque identifiers. Measure timing, memory and polling separately. Investigate any unexplained difference before qualification. Test detection with a seeded failure in the isolated harness.

## Related features

- [Set up a study without hand-editing configuration](../features/F-00014/F-00014-study-onboarding.md "F-00014")

- [Explain dataset roles, value domains and relationships](../features/F-00016/F-00016-study-semantics.md "F-00016")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
