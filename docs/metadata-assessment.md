# What a clinical programmer can learn before writing code

**Scope.** Initial review of the public preview at `b1fcae5` on 20 December 2026. Follow-up regression tests are in `299594d`. The proposed validation operation is still planned.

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

## Ongoing study regression tests

The [permanent tests](../src/gateway/tests/metadata.rs) use temporary Unix workspaces without Define-XML. They run in the ordinary test suite. To run them alone, use `cargo test --locked --lib ongoing_study`.

- Synthetic ADAE has two permitted text fields. Varying the only record between a matching and a nonmatching flag left descriptions identical. Tests covered a missing declaration, a visible availability indicator with terms withheld, and a released list. Removing computation on either the predicate or the projection prevented the query without changing the description.
- Replacing synthetic ADSL with the same header and different records blocked description, query and policy activation until registration was refreshed. Re-registration cleared the policy. After activation a new query succeeded and refinement of a previously valid handle was denied. Renaming the flag on another cut prevented activation of the old policy. A revised metadata-only grant revealed the new field and still denied queries.

See the [operator walkthrough](ongoing-study.md) for the TOML and the agent’s interpretation of each case.

## Pharmaverse CSV checks

On Apple Silicon macOS, the in-process request handler was tested against the CSV files directly under `inst/extdata/` in two pinned public repositories. Field totals count header positions before filtering. The packages include variants and lookup files.

| Fixture revision | Files | Fields | Descriptions matching policy | Queries returning handles |
| --- | ---: | ---: | ---: | ---: |
| [pharmaversesdtm at 0357d9c](https://github.com/pharmaverse/pharmaversesdtm/tree/0357d9c44f22d2665db2c746fc7aa13b01be736b/inst/extdata) | 67 | 1,229 | 67 | 66 |
| [pharmaverseadam at c7d3881](https://github.com/pharmaverse/pharmaverseadam/tree/c7d3881173b01504286cf6784622420401ddaa41/inst/extdata) | 22 | 1,793 | 22 | 22 |

Each file ran in its own workspace. The test used the SDTM DM profile for `dm.csv` and generic bindings elsewhere. A Python CSV reader supplied the expected field order. The fixture policy allowed header fields except `USUBJID` and `SUBJID`. This broad test grant is unsuitable as a default for a real study. Descriptions returned the allowed names and string types without entering the query executor. Integrity checks still read source bytes.

For DM, AE, ADSL and ADAE, the test filtered on the first field and projected the second in the [example pairs](ongoing-study.md#start-with-the-current-data-cut). Other cases used the first permitted field for both. The literal `Y` exercises text comparison regardless of its clinical meaning or occurrence. Every direct row request and every attempted exposure of a returned handle was denied. The test checks the public response shape. It cannot establish the correctness of hidden match sets.

**One encoding issue remains.** The header of [SDTM ts.csv](https://github.com/pharmaverse/pharmaversesdtm/blob/0357d9c44f22d2665db2c746fc7aa13b01be736b/inst/extdata/ts.csv) was readable. Its body contained invalid UTF-8. The reference query returned a generic denial. This is an expected negative case in the test and an unresolved reader compatibility issue. Verify the source encoding before converting a copy. Never silently substitute characters.

### Reproduce the CSV checks

From a Unix checkout with Python 3, curl and the locked Rust dependencies cached, run one of the following. Use `cargo fetch --locked` first if the dependency cache is empty.

```sh
# Fetch the two pinned public archives in a temporary directory.
python3 tests/pharmaverse.py --download

# Or supply cached pharmaversesdtm.tar.gz and pharmaverseadam.tar.gz.
python3 tests/pharmaverse.py --archives /path/to/archives
```

The [runner](../tests/pharmaverse.py) verifies a pinned manifest of CSV names and content hashes before starting the ignored Rust test offline. An empty archive was rejected. Ordinary tests make no Pharmaverse downloads. The runner keeps the data outside the checkout under the system temporary directory.

These are public regression fixtures. Keep independent evaluation cases separate. The run covers CSV only. It leaves R package data files, other readers, installed binaries, Ubuntu and host isolation for separate checks.

## Proposed acceptance cases for validation

1. Return separate conclusions for structure, computation permission and authorized terminology evidence. A caller should know which assumption needs operator input.
2. For an authorized list, distinguish “declared” and “absent from this version”. Absence alone does not prove that a value is invalid unless the study explicitly declares the list exhaustive. For withheld evidence, report only what the caller may know.
3. Give the same public response for hidden and absent fields. Never reveal samples, observed values, match counts or subject membership. Pair the tests across zero and nonzero matches.
4. Check permissions again at execution. A previous validation result conveys no grant. Make the difference between checking a selection and running one explicit in the [agent skill](../skills/rowdalf/SKILL.md) when validation ships.
