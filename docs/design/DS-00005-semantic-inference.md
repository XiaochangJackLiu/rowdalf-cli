---
schema: 3
uid: DS-00005
type: design
slug: semantic-inference
state: active
approval:
  commit: 7a8f349c9bc09b4233a893e09b04d756fc456679f3514154c7741b787bdf8a27
  blob: 5e97549427d647fd116f58a0f61a00a7e5d89b1615bd98dbad5785c52f5b9588
---

# Infer clinical roles without disclosing observations

**Design goal.** Help the programmer decide what a field might mean, what the study actually declares and what still requires a question. Deterministic local code does the profiling. No model receives the private profile, including a model asked to classify, summarize or redact it.

## Keep two independent paths

| Path | Inputs and work | Destination |
| --- | --- | --- |
| Private profiling | Read the registered native cut and catalog. Inspect schema, factor attributes and formats. Optionally test patterns, uniqueness, distinct levels, ordering pairs and missingness within resource limits. | Protected operator review only |
| Authorized interpretation | Match explicitly releasable schema facts to approved vocabulary rules and versioned study definitions. Resolve dependencies using the [disclosure policy](DS-00004-disclosure-policy.md "DS-00004"). | Agent-visible definitions and suggestions |

Private evidence can direct a human review. It cannot promote, suppress, reorder or change a public suggestion, even through a confidence score or a review flag. Recomputing the public view with private profiling disabled must produce the same facts. If a reviewer discovers a problem, the reviewer can explicitly withdraw or revise an approved declaration. Keep the reason private.

Use the existing RDS, SAS7BDAT, XPT v5/v8 and Dataset-JSON readers. Preserve native types and exact strings. Bind a profile to the workspace, source registration, catalog and profiler version. Stream statistics where supported. Set operator-controlled limits on bytes, rows, distinct keys and elapsed time. Discard incomplete counts and mark partial checks privately. Where a reader needs full decoding, skip optional profiling if its resource limit cannot be enforced. Keep raw samples out of logs. Retain only necessary review evidence in protected state and discard obsolete profiles on replacement or revocation.

## Candidate generation and human review

1. Load the approved rule versions for the study standard and dataset. Match the dataset, exact field names or bounded naming patterns, required companion names and compatible logical types. A name match with the wrong type requires review. No dictionary is required to read the physical schema.
2. Privately check candidate pairs. For example, a proposed visit order needs each nonmissing visit label to map to one numeric position in the declared scope. Flag missing pairs, multiple positions for one label and ties requiring a convention. Test candidate keys for duplicates privately. A clean profile never proves the intended relationship.
3. Group exceptions by rule and scope for the authorized reviewer. Record why each rule matched, conflicts and incomplete checks. The reviewer can reject a candidate, request study evidence or create a new declaration based on an approved source. Record scope, approver, source revision and any superseded assertion. Never approve the private report as a public object.
4. For a reusable definition, verify the approved binding, types, scope and evidence revision on every refresh. Invalidate its dependent references if any required input changes. An unrelated change in observed values cannot itself change the released definition.

## Represent small, auditable facts

Use a typed record per assertion. The fields below describe the internal design. File locations, source fingerprints and private evidence identifiers never enter the agent response.

| Field | Meaning |
| --- | --- |
| Subject and scope | Workspace, logical dataset, optional variable, study period and applicable specification or cut |
| Property and value | Name, type, expected grain, role, domain, ordering rule, key, link or derivation reference |
| Evidence | Registered schema, approved convention rule, study declaration or reviewed clarification, with source and revision |
| Dependencies | Required fields, definition versions and relationship endpoints |
| Status | Physical, suggested, declared or unresolved. Track planned versus registered datasets separately. |
| Sensitivity | Policy-controlled restrictions, independent of the clinical role |

A domain can carry exact codes, labels, an ordered sequence, grouping and a reference role. Require unique codes and an explicit order when order matters. Preserve leading zeros, punctuation, case, whitespace and missing-value conventions. Distinguish empty text, null and a declared missing code. Never silently coerce numeric and text domains. A control designation needs an explicit scope such as period and comparison. A code meaning alone cannot specify how to derive a flag.

## Resolve a question

1. Resolve a logical dataset and field under their approved names. For a physical request, use the registered name and type. For a planned target, use only the separately approved target definition. Report a type mismatch for review privately. Never assert a planned target exists.
2. Select declarations matching the exact scope and revision. Apply explicit supersession recorded by the reviewer. Study-specific definitions can refine organization defaults only within their declared scope. If conflicting applicable definitions remain, withhold the disputed meaning and leave the question unresolved. Never choose by recency alone. Hidden declarations must not change the result of public lookup. Resolve conflicts in the authorized catalog before publishing it.
3. If no meaning is established, an enabled rule may suggest a role from already released facts. Match exact identifiers or explicitly bounded patterns. Do not convert a resemblance into a code, a join, a uniqueness claim or a permission. If several roles fit, leave the choice open. Never guess using observed distributions.
4. Publish only permitted facts. A suggestion must remain visibly distinct from a declaration. If evidence cannot be released, omit the dependent claim where its interpretation requires that evidence. Preserve independent facts. Ask for the smallest missing study decision, without naming hidden material.

## Example rule set for the first study

| Visible evidence | Permitted suggestion when enabled | What requires separate confirmation |
| --- | --- | --- |
| `ADSL.SAFFL` | Candidate safety flag | Affirmative code, derivation and applicability to the SAP population |
| `ADAE.TRTEMFL` | Candidate treatment-emergent flag | Event window, imputation, worsening and the exact code |
| `TRT01A` and `TRT01AN` | Candidate period-one treatment and numeric companion | Which field defines the analysis group, control value and display order |
| `AVISIT` with `AVISITN` | Candidate visit ordering dependency | Approved pairing and handling of unscheduled visits or ties |
| `PARAMCD` and `PARAM` | Candidate parameter code and description | Authorized parameter dictionary, units and version |
| `USUBJID` in two datasets | Candidate key role on each visible field | A specific link, all required keys and expected cardinality |

For example, an authorized question about a flag could receive this illustrative fact. The representation is a design sketch, separate from the existing version 1 validation response.

```json
{
  "dataset": "ADSL",
  "field": "SAFFL",
  "role": "safety_population_flag",
  "status": "suggested",
  "evidence": {"kind": "convention", "rule": "adsl-saffl", "version": "1"}
}
```

The agent can now ask which code the study uses. If approved specification revision 4 declares `01`, cite that version and preserve the string. If the specification changes to `1`, retire the prior declaration and dependent references until a compatible replacement is authorized. The profiler must never decide between those codes from patient records.

## Verification

For each supported reader, compare to an independent schema reference. Exercise absent and partial metadata, incompatible types, an unused factor level, two codes sharing a meaning, duplicate codes, conflicting period definitions and missing dependency grants. Use paired cuts with the same visible inputs but different private evidence. Check determinism across file order, locale, restarts and exhausted profiling budgets. Track false suggestions and unresolved decisions separately. A correct guess presented as confirmed fails the test.

## Related features

- [Explain dataset roles, value domains and relationships](../features/F-00016/F-00016-study-semantics.md "F-00016")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
