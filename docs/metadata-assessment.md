# What a clinical programmer can learn before writing code

**Scope.** Initial review of the public preview at `b1fcae5` on 20 December 2026. The clinical reader checks below use `241cca2`. The [development build](ongoing-study.md#validate-the-selection) now provides validation.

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
| Check a proposed selection | The development build checks types, grants and authorized codes without executing a query. | Use [validation](features/F-00013/F-00013-query-validation.md) and keep execution as a separate action. |

Code references include [request handling](../src/gateway/mod.rs), [metadata filtering](../src/gateway/schema.rs), [source inspection](../src/gateway/source.rs), [query compilation](../src/gateway/query.rs) and [query execution](../src/gateway/tasks.rs).

## Initial synthetic checks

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

The [permanent tests](../src/gateway/tests/metadata.rs) use synthetic RDS files in temporary Unix workspaces without Define-XML. They run in the ordinary test suite. To run them alone, use `cargo test --locked --lib ongoing_study`.

- Synthetic ADAE has two permitted text fields. Varying the only record between a matching and a nonmatching flag left descriptions identical. Tests covered a missing declaration, a visible availability indicator with terms withheld, and a released list. Removing computation on either the predicate or the projection prevented the query without changing the description.
- Replacing synthetic ADSL with the same header and different records blocked description, query and policy activation until registration was refreshed. Re-registration cleared the policy. After activation a new query succeeded and refinement of a previously valid handle was denied. Renaming the flag on another cut prevented activation of the old policy. A revised metadata-only grant revealed the new field and still denied queries.

See the [operator walkthrough](ongoing-study.md) for the TOML and the agent’s interpretation of each case.

## Clinical reader checks

Tested the in-process gateway at `241cca2` on Apple Silicon macOS. The public clinical fixtures use four formats. The earlier CSV experiment at `299594d` is historical compatibility evidence. CSV exports can omit variable attributes, types and even columns. For example, the pinned Pharmaverse ADAE R object has 107 columns and its CSV has 101.

| Input | Coverage | Observation |
| --- | --- | --- |
| [pharmaversesdtm R objects](https://github.com/pharmaverse/pharmaversesdtm/tree/0357d9c44f22d2665db2c746fc7aa13b01be736b/data) saved as RDS | 67 files, 1,229 fields | All descriptions matched the 1,160 permitted names and types in source order. |
| [pharmaverseadam R objects](https://github.com/pharmaverse/pharmaverseadam/tree/c7d3881173b01504286cf6784622420401ddaa41/data) saved as RDS | 31 files, 2,377 fields | All descriptions matched the 2,323 permitted names and types in source order. |
| [CDISC XPT v5 and Dataset-JSON pairs](https://github.com/cdisc-org/DataExchange-DatasetJson/tree/c144515c19c56a4f75d8d492f05884d70199fff0/examples) | DM, AE, TA, ADSL and ADAE in both formats | The two selected text fields in each pair matched on names, labels and types. Each reader passed a positive filter and projection check. |
| [Synthetic fixtures](../tests/fixtures/manifest.json) | SAS7BDAT and XPT v5/v8 DM and TA, Dataset-JSON TA and ADAE, RDS ADaM examples | An approved TA lookup retained `01` and returned `Design A`. DM subject rows were denied. RDS and JSON tests exercise separate metadata and computation grants. |

The [R export](../tests/pharmaverse.R) loads only verified package data from `data/*.rda`, saves each original object as RDS and checks equality after reading it back. It generates a reference list of names and types independently of the Rust reader. Totals include package variants and supporting tables. The fixture policy excludes `USUBJID` and `SUBJID` and allows other fields for testing. Use a narrower reviewed allowlist for real data. The RDS suite tests descriptions across all 98 files and exercises queries on DM, AE, ADSL and ADAE.

Two ADaM inputs, ADAB and ADPC, initially failed registration. The reader now recognizes [R hms](https://hms.tidyverse.org/reference/hms.html) vectors stored as doubles with classes `hms` and `difftime` and units `secs`. They appear as time metadata. The synthetic tests reject a different unit and deny time comparisons.

The [paired checks](../src/gateway/tests/metadata.rs) test the data interface separately from a trusted comparison of the underlying readers. With row grants disabled, each query returned a handle and both direct and handle-based row requests were denied. Within the test process, the selected values matched the fixture reference with one explicit representation difference. In AE, empty JSON strings correspond to blank SAS character fields, which the SAS reader treats as missing. The test never prints selected rows.

The development [Dataset-JSON reader](ongoing-study.md#dataset-json-scope) was checked with five public and two local synthetic documents. All seven passed a separate check using Python jsonschema 4.25.1 against the [pinned CDISC schema](https://github.com/cdisc-org/DataExchange-DatasetJson/blob/c144515c19c56a4f75d8d492f05884d70199fff0/schema/dataset.schema.json). Malformed widths, inconsistent counts, duplicate fields, unsupported types, mismatched profiles and incorrect scalar types were tested separately.

### Reproduce the clinical checks

The standard test suite needs no external dataset downloads or R installation. From a Unix checkout, run `cargo test --locked --workspace`. The two optional Python runners use temporary directories, verify pinned content hashes and invoke Cargo offline. Cache Rust dependencies with `cargo fetch --locked` first if necessary.

```sh
# Fetch pinned public fixtures. The first command needs base R on PATH.
python3 tests/pharmaverse.py --download
python3 tests/cdisc.py --download

# Or supply local copies of the same inputs.
python3 tests/pharmaverse.py --archives /path/to/archives
python3 tests/cdisc.py --cache /path/to/cdisc
```

The [Pharmaverse runner](../tests/pharmaverse.py) expects `pharmaversesdtm.tar.gz` and `pharmaverseadam.tar.gz` from the pinned revisions. It calls `Rscript --vanilla`. This local run used R 4.6.0 via webR 0.6.1 with a temporary adapter for that command. The [CDISC runner](../tests/cdisc.py) expects lower-case `.json` and `.xpt` pairs named `dm`, `ae`, `ta`, `adsl` and `adae` together in the cache directory.

The public fixtures are regression cases. Follow-up [installed-package checks](plans/phase-1-checks.md) cover synthetic studies on both platforms. The [blind programming assessment](plans/phase-1-checks.md#blind-programming-assessment) covered two additional synthetic studies. Broader SAS7BDAT and XPT v8 coverage, large-file memory use and host isolation remain open.

## Acceptance cases for validation

1. Return separate conclusions for structure, computation permission and authorized terminology evidence. A caller should know which assumption needs operator input.
2. For an authorized list, distinguish “declared” and “absent from this version”. Absence alone does not prove that a value is invalid unless the study explicitly declares the list exhaustive. For withheld evidence, report only what the caller may know.
3. Give the same public response for hidden and absent fields. Never reveal samples, observed values, match counts or subject membership. Pair the tests across zero and nonzero matches.
4. Check permissions again at execution. A previous validation result conveys no grant. Make the difference between checking a selection and running one explicit in the [agent skill](../skills/rowdalf/SKILL.md) when drafting downstream code.
