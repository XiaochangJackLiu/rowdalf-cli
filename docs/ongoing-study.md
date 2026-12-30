# Query an ongoing study before Define-XML is available

> **Current workspace example.** This guide documents the existing workspace CLI. See the [proposed source workflow](data-sources.md) for automatic registration and reusable clinical definitions.

An agent needs to draft a selection for a downstream adverse-event program. The study has delivered ADAE, but its final metadata package is still in preparation. The agent can check the permitted fields immediately. It can explain a study code once the operator supplies an approved definition.

## Start with the current data cut

The operator selects a stable copy of the study files, verifies the dataset bindings and reviews the fields that may be disclosed. Keep source paths and patient files outside the agent’s access. See the [workspace and account requirements](architecture/A-00002-shell-agent-boundary.md).

Start with the native source. Check field names, reported types and approved labels for the current cut. A name such as `RFXSTDTC` alone cannot establish a date representation. The Pharmaverse DM RDS stores that field as text. The CDISC DM Dataset-JSON example declares a date. These are separate study examples.

The following examples use the [pinned Pharmaverse RDS inputs](metadata-assessment.md#clinical-reader-checks). An actual study can use different names and definitions.

| File | Fields to check when authorized | What requires further study evidence |
| --- | --- | --- |
| SDTM DM | `ARMCD`, `RFXSTDTC` | Whether the planned arm is appropriate for a particular analysis |
| SDTM AE | `AESEV`, `AEDECOD` | How treatment emergence is determined. This AE dataset has no `TRTEMFL`. |
| ADaM ADSL | `SAFFL`, `TRT01A` | Safety population criteria, treatment period and approved linkage to ADAE |
| ADaM ADAE | `TRTEMFL`, `AEDECOD` | The meaning of the flag codes and the rule that derived them |

## Configure a minimal ADAE example

For a fresh workspace, follow the [operator setup and recovery exercise](operator-setup.md). These fragments assume the operator already has a workspace and administrative grants. Use the actual operator-controlled path in `workspace.toml`.

```toml
[sources.ADAE]
path = "/absolute/path/to/adae.rds"
format = "rds"
profile = "generic"
```

To bind another source, change the path and specify the corresponding format. Choose one binding for each dataset. Test profile suitability independently of file format.

| Input | TOML `format` | Check before activation |
| --- | --- | --- |
| Tabular RDS | `"rds"` | One data frame saved with `saveRDS()`. An R workspace archive requires a separate export. |
| SAS data file | `"sas7bdat"` | Verify the member, labels and any required format catalog. |
| SAS transport | `"xpt_v5"` or `"xpt_v8"` | Match the actual transport version and verify the first member. |
| CDISC Dataset-JSON | `"dataset_json"` | Use the [local development reader](#dataset-json-scope) with an uncompressed document. |

In `policies/ADAE.toml`, allow the two fields for description and computation. Leave row and cardinality disclosure disabled. For a metadata-only exercise, use `compute = []`.

```toml
visible = true
metadata = ["TRTEMFL", "AEDECOD"]
compute = ["TRTEMFL", "AEDECOD"]
expose = []
expose_cardinality = false

[attributes]
TRTEMFL = ["provenance", "label_availability", "codelist_availability"]
```

Register the source, then activate the policy. Each administrative operation requires a reason and the current dataset revision as its base. For a new dataset the bases are 0 and 1 respectively. Verify the active revision and test the effective grants through the data interface.

With the CLI on the path and the workspace assigned, the agent can send these requests separately.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' |
  rowdalf --workspace "$ROWDALF_WORKSPACE"
printf '%s\n' '{"version":1,"command":{"op":"describe","dataset":"ADAE"}}' |
  rowdalf --workspace "$ROWDALF_WORKSPACE"
```

For this configuration the agent can report “ADAE exposes two text fields, `TRTEMFL` and `AEDECOD`. I can draft the selection with the flag value left as a parameter. I need an approved definition to interpret `Y`.”

| Authorized response | How to proceed |
| --- | --- |
| `codelist_availability` is `not_present` | No codelist was registered for this field. Look for an approved study specification. |
| Availability is `present` and terms are omitted | The list exists. Leave the meaning unverified. |
| Availability and terms are both omitted | The caller cannot tell whether a list exists. |
| A versioned mapping is visible | Use the exact declared code and cite the source, ID and version. A declaration provides no evidence about occurrence. |

A field missing from a filtered description could be hidden or absent. A successful query can return a handle even when nothing matches. Do not probe the data for possible codes. Use the [validation operation](features/F-00013/F-00013-query-validation.md) in the development build to assess a proposed selection.

## Validate the selection

With the initial policy above and no terminology declaration, send

```sh
printf '%s\n' '{"version":1,"command":{"op":"validate","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}' |
  rowdalf --workspace "$ROWDALF_WORKSPACE"
```

The expected response is

```json
{"version":1,"result":{"kind":"validation","structure":"valid","compute":"permitted","terminology":"unverified"}}
```

Exit 0 means Rowdalf assessed the request. A valid shape and sufficient permissions still leave the meaning of `Y` unresolved. Leave the code as a parameter until the operator supplies a reviewed mapping. After releasing the declaration below, run the same assessment again and expect `declared`. A code outside the released list yields `absent_from_version`. A policy that retains both metadata grants and removes computation changes `compute` to `denied`.

Rowdalf checks the current source against the registration, inspects its schema and verifies the source again before delivery. Some readers decode the entire file. Validation never compares the predicate to patient values or creates a handle. A hidden or missing field and a changed file produce the same denial. The caller must refresh the description when the study changes. A later query independently checks all permissions.

## Dataset-JSON scope

The [development reader](../src/gateway/source/dataset_json.rs) is opt-in and unavailable in the published `v0.1.0-rc.1` binaries. For an operator-supplied [CDISC Dataset-JSON 1.1](https://github.com/cdisc-org/DataExchange-DatasetJson/tree/c144515c19c56a4f75d8d492f05884d70199fff0) document, the alternative binding is

```toml
[sources.ADAE]
path = "/absolute/path/to/adae.json"
format = "dataset_json"
profile = "generic"
```

- Use a single object with `datasetJSONVersion` set to `1.1` or `1.1.0`, column descriptors and an array of positional rows. Rowdalf checks the record count, row widths and value types. Metadata references remain inert. No external dictionary is fetched.
- Query strings, integers, booleans and supported floating-point numbers with matching literal types. JSON null is missing. An empty string remains text. A blank SAS character field is missing.
- Date, time and datetime columns are available for description only. The reader preserves the declared logical type. It does not convert text to numeric SAS dates using `targetDataType`. Labels, provenance and display formats require their own grants.
- Decimal and URI types, generic JSON records, NDJSON and compressed documents are unsupported. The reader loads the document in memory, including during inspection. It checks the supported table structure and leaves full standards validation, date interpretation and clinical meaning to the operator.

## Add a reviewed definition when available

A working study specification can support a declaration before Define-XML exists. Review its applicability to the current cut and its suitability for disclosure. The following **synthetic** mapping illustrates the mechanism. It makes no claim about the Pharmaverse study.

Append the declaration to `workspace.toml`.

```toml
[sources.ADAE.codelists.TRTEMFL]
source = "Study protocol"
id = "FLAGS"
version = "1"
terms = [{ code = "Y", meaning = "Treatment-emergent" }]
```

To release the terms, append the matching version grant to `policies/ADAE.toml`.

```toml
[codelists]
TRTEMFL = "1"
```

Register the revised binding and activate the reviewed policy. The agent can now cite the meaning of `Y` in FLAGS version 1. The derivation rule, whether the list is exhaustive and how to link ADSL still require their own evidence.

If Define-XML arrives later, the operator can compare it with the cut and approved specification. Resolve conflicts before relying on a disputed definition. The preview reads the TOML declaration and has no automatic Define-XML import.

## When the study delivers a new cut

1. Review the new file, its header and the applicable definitions. Replacing registered bytes can invalidate `describe`, `validate` and `query` even with an identical header. Discovery alone cannot confirm freshness.
2. Register the verified source at the current revision. Re-registration clears the dataset policy. Recheck field names, code versions and disclosure grants before activating the policy against the new revision.
3. Verify the permitted description again. Use fresh queries and confirm that a handle from the previous revision cannot be reused.

The [ongoing-study tests](../src/gateway/tests/metadata.rs) exercise this sequence with synthetic ADSL and compare ADAE descriptions across different observations and grants. The operator remains responsible for review. The CLI checks source consistency and authorization.
