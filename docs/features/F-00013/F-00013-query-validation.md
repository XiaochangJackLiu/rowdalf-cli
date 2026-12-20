---
schema: 3
uid: F-00013
type: feature
slug: query-validation
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: d57c900dd206e19d3aea21f8a6ad9f4b5644baf61c1c7741e5421000cab8187b
  path: src/gateway/query.rs
- stage: delivery
  commit: d57c900dd206e19d3aea21f8a6ad9f4b5644baf61c1c7741e5421000cab8187b
  path: skills/rowdalf/SKILL.md
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Validate a proposed query without running it

A clinical programmer asks an agent to draft an R, Python or SAS program. The agent needs to know whether a proposed selection is consistent with the study definition and its permissions. It does not need to know whether any participant matches.

## Phase 1 scope

Validate one named dataset, one equality predicate and a list of projected fields using the same types and compute rules as an ordinary reference query. Start with the existing query shape. Defer new operators, joins, counts and script execution. The `validate` operation uses live source inspection and reports structure, computation permission and terminology independently.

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

## Validation protocol

Use a version 1 request on the data interface. Require exactly one named dataset, one equality predicate and a nonempty projection of distinct names. Reject result handles, row output, async options and extra command keys as invalid requests.

```json
{"version":1,"command":{"op":"validate","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}
```

For a visible, authorized selection and the declared code in the example, return exit 0 with this result.

```json
{"version":1,"result":{"kind":"validation","structure":"valid","compute":"permitted","terminology":"declared"}}
```

| Signal | Values and interpretation |
| --- | --- |
| `structure` | `valid`, `literal_type_mismatch` or `unsupported_type`. Check supported predicate and projected types before comparing the literal type. |
| `compute` | `permitted` or `denied` for the whole selection under the active policy. A denied selection can still be well typed. |
| `terminology` | `declared` or `absent_from_version` only for a compatible text code and a list whose exact version is released. Otherwise return `unverified`, including for a missing or withheld list. Match exact codes without case folding or conversion. |

Exit 0 means the assessment succeeded. Check the three fields separately before using it. The data interface can already supply an authorized definition and its version via `describe`. The validator omits the literal and mapping text. A missing declaration leaves meaning unresolved. An absent code alone does not establish that a list is exhaustive.

If the dataset or any field is absent or outside metadata access, return exit 3 and `{"version":1,"error":"denied"}` before producing diagnostics, even if computation is allowed. Use the same response if the registered source cannot be verified. Validate request syntax independently of file contents. No response grants execution authority.

## Live source inspection

Reuse the [current reader](../../../src/gateway/source.rs) to inspect the registered binding against its fingerprint and column list. Hold the current revision through assessment and recheck source integrity before delivery. This can read or decode the entire source, including the rows of RDS or Dataset-JSON. Never call the query executor, evaluate a predicate against observations or create a result. Record the operation and decision without input literals. A successful assessment is auditable as a permitted metadata call even when the reported computation is denied. When the projection is unsupported, terminology can still report the status of a compatible text predicate.

An alternative is to persist an authorized schema snapshot at registration. It could avoid touching the source during validation, but the result would apply only to the registered cut until an operator refreshed it. This requires a storage and invalidation design. Phase 1 uses live inspection so a stale cut cannot silently pass validation.

## Verification notes

### Delivery 1

The development CLI checks live schema, computation permission and authorized terminology. Validation and execution share type checks. The validator creates no query result.

### Delivery 2

The skill checks each validation outcome and keeps unverified codes parameterized. Its R example passed synthetic checks for missing flags, exact case, retained missing terms and zero matches.

### Acceptance 3

The paired checks passed for live validation, matching and empty selections, unsupported comparisons, denied computation, stale files and withheld codes. The submitted R function matched both private references and five additional cases. See the [qualification report](../../plans/phase-1-checks.md).
