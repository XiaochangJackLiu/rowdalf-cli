# Set up a study and draft a clinical selection

> **Explicit workspace assignment.** This guide documents the existing workspace CLI. See the [proposed source workflow](data-sources.md) for automatic registration and reusable clinical definitions.

For centrally managed deployments, start with the [three-file workspace walkthrough](legacy/organization.md). This page covers the earlier per-workspace assignment mode on a separate account.

Use a matching Phase 2 CLI and [skill](../skills/rowdalf/SKILL.md). The published preview predates managed workspaces. The example uses synthetic data and requires no R or SAS installation. Separate the operator and the agent as described below before using a model. Never give a model the operator terminal or this repository's test inputs.

The [hosted walkthrough](../.github/scripts/check_walkthrough.py) checks the commands, project file and refinement request below on a disposable account. It also checks that a reference cannot cross workspaces or survive withdrawal of a grant.

## Operator setup

Use a clean disposable Unix account on macOS or Linux. From the repository root run the following as the operator.

```sh
cargo build --locked --release --bin rowdalf
python3 examples/managed.py --create
export PATH="$PWD/target/release:$PATH"
```

The [bootstrap](../examples/managed.py) refuses an existing account configuration. It creates two assigned workspaces, each with XPT v5 TA, SAS7BDAT DM, RDS ADAE and Dataset-JSON 1.1 ADSL. Only one workspace has released code definitions. No Define-XML is needed. The fixture is deliberately small. It demonstrates evidence handling and cannot establish clinical validity.

All four managed members use the [generic profile](../src/gateway/source.rs). This includes TA. The separate [manual demo](../README.md) grants access to one trial-design label. That permission does not carry into either managed workspace.

For a real deployment, a trusted launcher selects the account, absolute binary and workspace independently. It supplies only the data interface to the assigned agent. Reject arbitrary arguments, environment overrides, shell execution, file access and admin calls. Keep source directories, credentials, review reports, logs, history and the executable under separate control. Run a different trusted session per caller. Rowdalf binds handles to the account and workspace. Two agents sharing both identities are the same principal. Verify [deployment isolation](features/F-00005/F-00005-shell-isolation.md) before connecting an agent on a study host.

## Agent workflow

Suppose the assignment asks for the treatment order and a draft safety selection. Ask for inventory. The short commands below are for an operator rehearsal or a restricted launcher. The [installed skill](../skills/rowdalf/SKILL.md#set-up-an-assigned-managed-study) explains how to identify the setup mode.

```sh
rowdalf --workspace assigned inventory
```

The response supplies base 0, policy epoch 1, template `clinical-v1` and two approved collections. Have the agent generate this `rowdalf.toml` in its own project. Select both groups here to explore all four datasets. For a pure ADaM assignment select only analysis.

```toml
version = 1
workspace = "assigned"
template = "clinical-v1"

[[sources]]
collection = "analysis"
datasets = ["ADSL", "ADAE"]

[[sources]]
collection = "tabulation"
datasets = ["TA", "DM"]
```

```sh
rowdalf --workspace assigned apply 0 1 < rowdalf.toml
rowdalf --workspace assigned apply 1 1 < rowdalf.toml
rowdalf --workspace assigned discover
rowdalf --workspace assigned describe ADAE
rowdalf --workspace assigned lookup safety_population_flag
rowdalf --workspace assigned explain ADSL SAFFL
rowdalf --workspace assigned explain ADSL TRT01A
rowdalf --workspace assigned explain ADAE USUBJID
rowdalf --workspace assigned explain ADLB PARAMCD
```

Both applications return revision 1. A stale base returns exit 3, even for an otherwise identical request. Editing the project alone has no effect. Activation adds the selected sources within the current epoch. Omitting an active source cannot revoke it. Only the policy owner can withdraw authority.

| Evidence | What to use |
| --- | --- |
| Physical | The registered ADSL exposes a text field named `SAFFL`. A planned ADLB field is a specification target only. |
| Suggested | The enabled naming rule suggests a safety flag. Ask whether the SAP calls for this field and which denominator applies. |
| Declared | Analysis specification 4 maps the text code `01` to inclusion. Table shell 3 puts Control before Active and specifies the period-one reference. Term array position never implies display order. |
| Relationship | The study expects a many-to-one link from ADAE to ADSL on the released key. Check actual uniqueness in trusted execution. |

Validate and, only when asked, execute by reference. The literal argument is JSON, including its double quotes for a string. Use stdin JSON for sensitive request text to keep it out of process listings.

```sh
rowdalf --workspace assigned validate ADSL SAFFL '"01"' SAFFL TRT01A
rowdalf --workspace assigned validate ADAE TRTEMFL '"Y"' TRTEMFL AEDECOD
rowdalf --workspace assigned query ADAE TRTEMFL '"Y"' TRTEMFL AEDECOD
```

Both validations should report valid structure, permitted computation and declared terminology. To refine in another process use the returned opaque handle in place of HANDLE. New grants and each inherited filter are checked on use.

```sh
printf '%s\n' '{"version":1,"command":{"op":"query","result_ref":"HANDLE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}' |
  rowdalf --workspace assigned
```

A fresh handle says nothing about the number of events. Requesting `"output":"rows"` is denied, as are deferred work, polling and audit access in managed mode. The [manual demo](../README.md) exercises a separately approved TA design-label exception. See the [operator exercise](operator-setup.md) for the manual revision and audit workflow.

If the workspace in `rowdalf.toml` differs from the assigned name, application is denied. Run inventory for the assigned workspace again. Correct the name, choose only the collections in that inventory and apply with its current base and epoch. Check discovery before retrying the selection. A handle from a different workspace always remains unusable.

A downstream program can leave its inputs explicit until the study team confirms applicability.

```r
safety_selection <- function(adsl, code, arm_order) {
  stopifnot(is.character(code), length(code) == 1L, !is.na(code),
            length(arm_order) > 0L, !anyDuplicated(arm_order))
  x <- adsl[!is.na(adsl$SAFFL) & adsl$SAFFL == code, , drop = FALSE]
  stopifnot(all(is.na(x$TRT01A) | x$TRT01A %in% arm_order))
  x$TRT01A <- factor(x$TRT01A, levels = arm_order)
  x
}
```

Keep populated objects and diagnostics inside trusted R, Python or SAS execution. A reporting program can sort terms by incidence there. A model never needs the realized ranks. For a second exercise give a fresh agent only workspace `ongoing`. Generate a project for that workspace from its inventory. The role is suggested, and the affirmative code, order and reference remain unresolved. Ask for the applicable declarations. Never copy codes across studies.

## Operator policy and recovery

Set `managed = true` and the trusted UID on a fresh workspace in the account configuration. Leave register, policy, receipt, review and account audit administration off. Provision an owner-controlled `assignment.toml` and flat `collections/<name>` directories beneath the workspace. The bootstrap illustrates the complete format. Use one immutable template revision per assignment. The policy owner compiles organization limits, study decisions and field restrictions into the single effective allowlist. A name supplied by the agent cannot import a policy. Reconcile free text, earlier releases and possible combinations before publishing any assignment. This review is a human responsibility.

| Assignment element | Meaning |
| --- | --- |
| `workspace`, `template`, `epoch`, optional `expires` | Exact identity, approved template, increasing positive policy version and optional Unix expiry in seconds |
| `datasets.ID` | Collection, format, exact visible field types, optional compute and suggest subsets, and optional compatible refresh. No default field grants. |
| `domains.FIELD` | One complete reviewed list of exact text codes and meanings with ID, source and immutable version for the field |
| `facts.FIELD` | Source, version and scope. Optional roles, reviewed label, grain, derivation reference and visible companion. Order, reference and groups require the exact released domain version. |
| `planned.ID` and `links` | Separately approved target fields and expected links. A link requires both visible endpoints and compatible released keys. |
| `limits` | Private profiling budgets for input bytes, rows, distinct keys and milliseconds. Omission skips profiling. |

Use one case-insensitive file stem per dataset. Supported formats are `rds`, `sas7bdat`, `xpt_v5`, `xpt_v8` and `dataset_json`. Set `catalog=true` only for a matching SAS catalog named exactly `ID.sas7bcat`. Protect every directory and source from agent writes. Duplicate formats, symbolic links, multiply linked files, unexpected member names and mismatched granted types require correction. A changed label or structure blocks automatic refresh. A compatible new file requires `refresh=true` or a new approved epoch.

1. **Preview privately.** Disconnect agent access. Stage a protected `candidate.toml` with a higher epoch. Enable `review=true` only in the isolated operator session. Send `{"version":1,"command":{"op":"review","dataset":"ADSL"}}` to `rowdalf --workspace assigned admin`. Compare previous and proposed grants, version conflicts, definitions, schema changes and private profile. Repeat for every affected dataset. Never send these reports to an agent. Counts are discarded on incomplete scans. The time budget is cooperative and byte limits apply to encoded inputs. Use host resource limits for decoding large files.
2. **Publish.** Disable review and replace the protected assignment atomically with the reviewed candidate. For example, narrow `compute` to an empty array while keeping metadata. Reconnect only the data route. The agent obtains a fresh inventory and applies its authorized groups at the new epoch. Validation can now report denied computation. Earlier handles cannot be reused. On a new epoch only reapplied groups become visible.
3. **Recover.** A failed proposal rolls back as a group. An unchanged current policy and unaffected sources remain usable. An observed newer policy blocks the previous one even after failure. Repair missing files or audit access privately. For changes to approved material issue a higher epoch, use a new list version for corrected meanings, then reapply with the current base. Never restore old databases or rewind policy files. Keep the audit trail.
4. **Clean up.** Retire the disposable account and its test state per local retention rules. Preserve all unrelated workspaces. The bootstrap never overwrites existing account state.
