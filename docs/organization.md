# One organization policy across studies

Phase 2 development build for macOS and Linux. A central team provisions the policy and clinical vocabulary once per service account. A single agent sets up each study and uses it to draft clinical programs. Humans review clinical assumptions, policy exceptions and outcomes. The agent never writes configuration.

## Rehearse a study

On a fresh disposable account with a verified development CLI and [matching skill](../skills/rowdalf/SKILL.md), run this from the repository root as an ordinary user.

```sh
cargo build --locked --release --bin rowdalf
export PATH="$PWD/target/release:$PATH"
python3 examples/organization.py --create
```

The [synthetic setup](../examples/organization.py) refuses an existing account directory. It provisions two studies, a single security policy and a single clinical catalog. The fixture uses RDS, Dataset-JSON, SAS7BDAT and XPT without Define-XML. The public preview predates these commands. The demonstration shares an account and is suitable for synthetic data only.

Give the agent the assigned workspace and the restricted data interface. It starts by requesting the inventory. Use the returned base and epoch for initialization. The numbers below assume a fresh example.

```sh
rowdalf --workspace assigned inventory
rowdalf --workspace assigned initialize 0 1 ADSL ADAE
rowdalf --workspace assigned lookup safety_population_flag
rowdalf --workspace assigned explain ADSL TRT01A
rowdalf --workspace assigned validate ADSL SAFFL '"01"' SAFFL TRT01A
rowdalf --workspace assigned refresh 1 1 ADSL ADAE
```

The agent can cite a naming convention for the candidate flag, a separate approved code definition and an explicit order for the treatment groups. It still needs the analysis specification for population applicability. No observed categories or counts are disclosed. A successful reference query cannot establish membership.

Repeat with workspace `ongoing` in a fresh context. That study withdraws the default interpretations. The flag has a suggested role and missing evidence for the affirmative code. The treatment reference and ordering are unavailable. Ask for the applicable specification, keep the draft parameterized and continue unrelated work. Never reuse a meaning from another workspace.

## Configure once

Use a dedicated account with protected configuration, a trusted launcher and one workspace identity per caller. The launcher must limit the agent to the assigned workspace and the data interface. The CLI cannot protect files accessible through an unrestricted shell. See the [deployment requirements](features/F-00005/F-00005-shell-isolation.md).

| File below `~/.rowdalf` | Controlled by | Purpose |
| --- | --- | --- |
| `config.toml` | Deployment team | Set `organization = true` at the top level. Assign each allowed workspace its UID. Omit broad administrative grants. |
| `organization.toml` | Security team | Set the release epoch, permitted collections and file formats, field visibility, compute permissions, disclosure and exception limits. |
| `clinical.toml` | Clinical standards team | Supply reviewed defaults and optional study exceptions at the same epoch. An empty vocabulary still needs an epoch. |
| `workspaces/<workspace>/collections/<collection>/` | Trusted study environment | Supply unique native members with approved logical names. Keep the directory and files outside agent access. |

The files are account-local. Distribution to separate accounts and independent authorization of editors belong to the deployment. An organization can distribute the same reviewed pair to many accounts. The rollback check is local to each account. Do not enable organization mode on an account that needs manual administration. The CLI rejects switching back after a central release has been recorded. Keep [legacy managed setup](managed-study.md) in separate accounts.

### Security policy example

```toml
epoch = 1
template = "clinical-v1"
formats = ["dataset_json", "rds", "sas7bdat", "xpt_v5", "xpt_v8"]
standard_fields = true
refresh = true
extra = ["ADSL.SAFETYFL"]
hide = ["ADSL.USUBJID"]
compute = ["ADSL.SAFFL", "ADSL.SAFETYFL", "ADAE.TRTEMFL"]
release = ["ADSL.SAFFL", "ADSL.SAFETYFL", "ADAE.TRTEMFL"]
overridable = ["ADSL.SAFETYFL"]

[collections]
analysis = ["ADSL", "ADAE"]
tabulation = ["DM", "TA"]
```

Use uppercase logical dataset names and exact field names. A native filename may differ in case. Duplicate members, path components, unsafe file permissions, redirected files and unsupported formats cannot be selected.

- `standard_fields` enables a [bounded naming vocabulary](../src/gateway/managed/organization.rs) for common SDTM and ADaM fields. The rules cover a subset of CDISC names. Supply reviewed terminology separately. Set it to false to require explicit `extra` entries.
- `extra` adds metadata eligibility for named fields. Unknown fields stay hidden. `hide` takes precedence over every other grant. Raw labels, observed values and private profiles stay outside the data interface.
- `compute` authorizes supported predicates and projections on visible fields. `release` separately enables role suggestions and the reviewed semantic material for each visible field. Neither grants row output. Review the full set of definitions, including combinations across earlier releases, before publication.
- `overridable` permits replacement only within `release`. Without an explicit grant the organization definition is locked. A study can always narrow access.
- `release_links` and `release_targets` are optional lists of workspace IDs. They permit reviewed study links and planned targets respectively. Links require visible endpoints and compatible visible keys. Targets cannot be queried as physical data.
- Optional `expires` is a Unix timestamp. Optional `limits` sets the same private profiling budgets as [managed setup](managed-study.md#operator-policy-and-recovery). Missing budgets skip the private scan. The organization review interface inspects the published pair. Stage proposed edits on a separate test account before publishing.

### Clinical catalog example

```toml
epoch = 1

[defaults."ADSL.SAFETYFL".convention]
role = "safety_population_flag"
source = "Company naming guide"
version = "2"

[defaults."ADSL.SAFETYFL".domain]
id = "safety"
source = "Approved company flag definition"
version = "1"
terms = [{ code = "Y", meaning = "Included" }, { code = "N", meaning = "Excluded" }]

[studies.ongoing]
deny_compute = ["ADSL.SAFETYFL"]
hide = ["ADAE.USUBJID"]

[studies.ongoing.overrides."ADSL.SAFETYFL".convention]
role = "safety_population_flag"
source = "Ongoing study naming guide"
version = "1"
```

This example models a company-specific field. It does not require its presence. Conventions produce suggestions. A domain supplies exact reviewed code meanings. An optional `declaration` carries sourced attributes such as a role, reference or order. An order and reference require the matching domain version. A study override replaces the whole rule, so this example leaves the affirmative code unresolved in the ongoing study. An empty replacement falls back to enabled built-in naming rules only.

## Human intervention by exception

| Situation | Response |
| --- | --- |
| Eligible source, compatible refresh or repeat request | The agent uses `inventory`, `initialize` or `refresh` with a fresh base and epoch. An identical activation is a no-op. |
| Clinical meaning missing | Ask the study team or consult an approved specification. Keep the choice explicit until the evidence is available. |
| Unexpected dataset, incompatible schema, changed label, locked rule or new disclosure | A human reviews the intended scope and publishes a new protected release if appropriate. The agent cannot grant the change itself. |
| Patient rows, raw profiles or arbitrary execution | Unavailable through the agent interface regardless of configuration. |

Changing either central file requires a new, matching, increasing epoch in both. A missing file, mismatched pair or altered definition under the same epoch blocks access. The next valid central release invalidates earlier activations account-wide. Reinitialize selected sources in each workspace at the fresh epoch. Corrected terminology also needs a new domain version. Never recover by restoring older policy files or databases.

The [evaluation plan](plans/phase-2.md) uses the same fresh agent for setup and programming. A trusted environment independently checks its draft. The study team reviews assumptions and results.
