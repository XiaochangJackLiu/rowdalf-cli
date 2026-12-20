# What a clinical programmer can learn before writing code

**Scope.** Review of the public preview at `b1fcae5` on 20 December 2026. The example uses synthetic data. The proposed validation operation is still planned.

## A concrete programming task

An agent drafting a downstream program wants to select treatment-emergent adverse events from ADAE, retain `AEDECOD` and explain how the selection relates to ADSL. It needs to answer three different questions about `TRTEMFL = "Y"`.

| Question | Evidence the agent can use | What remains unknown |
| --- | --- | --- |
| Is the expression well typed? | An authorized description can identify `TRTEMFL` as a string. | A valid string may have no declared meaning. |
| Is the interpretation supported? | A permitted, versioned study codelist can declare what `Y` means. | The declaration says nothing about how many records contain it. |
| May this caller run this selection? | The active policy must allow computation on the predicate and projection. | A description alone cannot confirm that grant. |

Whether anyone meets the condition is a different question. The agent does not need that information to draft the selection.

## What the current interface provides

| Programmer need | Current behavior | Recommended action |
| --- | --- | --- |
| Find study datasets | `discover` returns visible dataset names. | Add examples of the study inventory an agent can prepare from approved descriptions. |
| Understand a dataset | `describe` can report whether a dataset label is available. It does not return the label text, record grain or declared keys. | Consider operator-approved purpose, grain and keys. Avoid guessing them from names or sample rows. |
| Identify variables | Visible fields include names and logical types in source order. A filtered list cannot establish original column positions. | Document that visibility and permission to compute differ. |
| Interpret fields | Labels, formats, physical types, time zones and reader provenance depend on the source and attribute grants. | Document which attributes each reader can supply. Treat an omitted attribute as unknown unless availability is explicitly disclosed. |
| Resolve a study code | Codelist availability and access to its terms are separately controlled. A released list includes source, ID, version and code-meaning pairs. | Use exact codes and versions. Distinguish a code absent from a visible list from an inaccessible declaration. |
| Plan a cross-dataset operation | The response has no explicit relationship, key uniqueness, population definition or derivation contract. | Require study documentation or an approved declaration before generating a join. Keep execution in the downstream analysis environment. |
| Check a proposed selection | A query checks permissions and types during execution. A successful reference query returns a handle. | Add [non-executing validation](features/F-00013/F-00013-query-validation.md) before expanding the expression language. |

Code references include [request handling](../src/gateway/mod.rs), [metadata filtering](../src/gateway/schema.rs), [source inspection](../src/gateway/source.rs), [query compilation](../src/gateway/query.rs) and [query execution](../src/gateway/tasks.rs).

## Synthetic checks

A temporary Rust test invoked the gateway request processor with isolated workspace roots on macOS. It used the repository’s synthetic SAS7BDAT TA and CSV DM fixtures, generic CSV ADSL and ADAE inputs, and a hidden dataset. A second run changed the only ADAE flag from `Y` to `N` while retaining the same declarations. No installed user workspace was used.

| Check | Observation |
| --- | --- |
| Discovery and field filtering | Discovery listed the four visible datasets. A hidden dataset and an absent dataset gave the same denial. The configured descriptions omitted subject identifiers. |
| Reader differences | SAS7BDAT returned the approved `ARMCD` label “Planned Arm Code”. CSV described the date-like `RFXSTDTC` and numeric-looking `AESEQ` as strings. An authorized TA lookup preserved `01` and returned “Design A”. |
| Declared versus observed | Both studies produced identical discovery and description responses. The same reference query returned a handle with one matching row and with zero matching rows. |
| Undeclared code | With only `Y` and `N` declared, `"Z"` still produced a handle. A numeric literal for that text field was denied. The equality check enforces type compatibility without enforcing codelist membership. |
| Narrower terminology access | Retaining permission for codelist availability while removing permission for its contents returned `present` without disclosing terms. |
| Narrower computation access | Keeping the metadata grants identical while removing computation access left `describe` unchanged. The formerly permitted selection was denied. Explicit ADAE row output was also denied under the original policy. |

These observations cover the in-process request path and these fixtures only. The temporary test is outside the repository. Packaged execution, host isolation, broader reader coverage and independent agent performance remain separate checks.

## Proposed acceptance cases for validation

1. Return separate conclusions for structure, computation permission and authorized terminology evidence. A caller should know which assumption needs operator input.
2. For an authorized list, distinguish “declared” and “absent from this version”. Absence alone does not prove that a value is invalid unless the study explicitly declares the list exhaustive. For withheld evidence, report only what the caller may know.
3. Give the same public response for hidden and absent fields. Never reveal samples, observed values, match counts or subject membership. Pair the tests across zero and nonzero matches.
4. Check permissions again at execution. A previous validation result conveys no grant. Make the difference between checking a selection and running one explicit in the [agent skill](../skills/rowdalf/SKILL.md) when validation ships.
