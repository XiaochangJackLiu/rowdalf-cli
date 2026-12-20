# Query an ongoing study before Define-XML is available

An agent needs to draft a selection for a downstream adverse-event program. The study has delivered ADAE, but its final metadata package is still in preparation. The agent can check the permitted fields immediately. It can explain a study code once the operator supplies an approved definition.

## Start with the current data cut

The operator selects a stable copy of the study files, verifies the dataset bindings and reviews the fields that may be disclosed. Keep source paths and patient files outside the agent’s access. See the [workspace and account requirements](architecture/A-00002-shell-agent-boundary.md).

For a CSV file, the header supplies field names and the reader reports strings. A name such as `RFXSTDTC` alone cannot establish a date representation. Even an approved field label may leave a population rule or derivation unresolved.

The following examples use the [pinned Pharmaverse CSV headers](metadata-assessment.md#pharmaverse-csv-checks). An actual study can use different names and definitions.

| File | Fields to check when authorized | What requires further study evidence |
| --- | --- | --- |
| SDTM DM | `ARMCD`, `RFXSTDTC` | Whether the planned arm is appropriate for a particular analysis |
| SDTM AE | `AESEV`, `AEDECOD` | How treatment emergence is determined. This AE header has no `TRTEMFL`. |
| ADaM ADSL | `SAFFL`, `TRT01A` | Safety population criteria, treatment period and approved linkage to ADAE |
| ADaM ADAE | `TRTEMFL`, `AEDECOD` | The meaning of the flag codes and the rule that derived them |

## Configure a minimal ADAE example

These fragments assume the operator already has a workspace and administrative grants. Use the actual operator-controlled path in `workspace.toml`.

```toml
[sources.ADAE]
path = "/absolute/path/to/adae.csv"
format = "csv"
profile = "generic"
```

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

A field missing from a filtered description could be hidden or absent. A successful query can return a handle even when nothing matches. Do not probe the data for possible codes. The proposed [validation operation](features/F-00013/F-00013-query-validation.md) is still planned.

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

1. Review the new file, its header and the applicable definitions. Replacing registered bytes can invalidate `describe` and `query` even with an identical header. Discovery alone cannot confirm freshness.
2. Register the verified source at the current revision. Re-registration clears the dataset policy. Recheck field names, code versions and disclosure grants before activating the policy against the new revision.
3. Verify the permitted description again. Use fresh queries and confirm that a handle from the previous revision cannot be reused.

The [ongoing-study tests](../src/gateway/tests/metadata.rs) exercise this sequence with synthetic ADSL and compare ADAE descriptions across different observations and grants. The operator remains responsible for review. The CLI checks source consistency and authorization.
