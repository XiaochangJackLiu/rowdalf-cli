# Configure workspaces with three TOML files

> **Current Phase 2 organization mode.** The three files below configure the current development build. The [new organization guide](../organization.md) combines operational and security policy in one global file, keeps clinical defaults separate and replaces workspace enrollment with automatic registration. Keep the two formats separate.

Phase 2 development build for macOS and Linux. A trusted administrator provisions the policy and clinical vocabulary once per service account. A single agent sets up each study and uses it to draft clinical programs. Humans review clinical assumptions, policy exceptions and outcomes. The agent never writes configuration.

## Rehearse a study

On a fresh disposable account with a verified development CLI and [matching skill](../../skills/rowdalf/SKILL.md), run this from the repository root as an ordinary user.

```sh
cargo build --locked --release --bin rowdalf
export PATH="$PWD/target/release:$PATH"
python3 examples/organization.py --create
```

The [synthetic setup](../../examples/organization.py) refuses an existing account directory. It provisions two studies, a single security policy and a single clinical catalog. The fixture uses RDS, Dataset-JSON, SAS7BDAT and XPT without Define-XML. The public preview predates these commands. The demonstration shares an account and is suitable for synthetic data only.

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

Use a dedicated account with protected configuration, a trusted launcher and one workspace identity per caller. The launcher must limit the agent to the assigned workspace and the data interface. The CLI cannot protect files accessible through an unrestricted shell. See the [deployment requirements](../features/F-00005/F-00005-shell-isolation.md).

### How the three files work together

All three files live side by side in the service account’s `~/.rowdalf/`. **Controlled by** names a virtual role, meaning responsibility for a decision. One authorized person can fill all three roles in a small deployment. A larger organization might distribute the same responsibilities across several teams. Rowdalf does not assign people to these roles. The deployment controls who can edit each file. Keep the agent outside all three roles.

| File | Controlled by (virtual role) | Question it answers |
| --- | --- | --- |
| `config.toml` | Deployment administrator | Which account can use which workspace, and is organization mode enabled? |
| `organization.toml` | Security policy owner | What can any study under this account expose, compute or override? |
| `clinical.toml` | Clinical standards owner | Within those permissions, what do fields mean and which study exceptions apply? |

**Precedence follows authority.** These files have separate schemas. Rowdalf reads them from fixed paths. It never merges them by file order.

1. **Check identity and mode.** The account configuration enables organization mode for every listed workspace. The workspace must exist and the UID must match. A clinical study entry cannot create a workspace.
2. **Apply the policy ceiling.** The organization policy limits eligible sources and formats. A field must exist and be visible before either computation or semantic release can apply. Those two grants are independent. A hidden field stays hidden.
3. **Resolve meaning within that ceiling.** Start with the clinical default for the exact dataset and field. A study may further restrict visibility or computation. Only an explicitly `overridable` field can receive a replacement clinical rule. The replacement discards the entire default for that field. A prohibited override causes rejection.
4. **Let the agent select a subset.** The agent uses inventory and initialization to select permitted datasets. It cannot change the three files or grant itself a new permission. Row delivery and private profiles remain unavailable on this route.

The following examples reproduce [the synthetic walkthrough](../../examples/organization.py). The first file is specific to the local account. The other two form one versioned release. An organization can distribute the same pair to many accounts. Each account checks rollback independently. Keep [legacy managed setup](../managed-study.md) in separate accounts. Once a central release is recorded, Rowdalf rejects switching back.

### 1. `config.toml` assigns workspaces

Replace both example UIDs with the numeric result of `id -u` for the trusted service account. The launcher selects which workspace a caller may use. Sharing a UID alone provides no separation between the two workspaces.

```toml
organization = true

[workspaces.assigned]
uid = 501

[workspaces.ongoing]
uid = 501
```

This file has no release epoch. Both workspace names are available to the policy. The catalog below uses `ongoing` to scope an exception.

### 2. `organization.toml` limits access

```toml
epoch = 1
template = "central-clinical"
standard_fields = true
formats = ["rds", "dataset_json", "sas7bdat", "xpt_v5", "xpt_v8"]
refresh = true
hide = ["ADAE.AESEQ"]
compute = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL", "ADAE.AEDECOD"]
release = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL", "ADAE.AEDECOD"]
overridable = ["ADSL.SAFFL", "ADSL.TRT01A", "ADAE.TRTEMFL"]

[collections]
analysis = ["ADSL", "ADAE"]
tabulation = ["DM", "TA"]

[limits]
bytes = 1048576
rows = 10000
keys = 10000
millis = 5000
```

Use uppercase logical dataset names and exact field names. A native filename may differ in case. Duplicate members, path components, unsafe file permissions, redirected files and unsupported formats cannot be selected.

- `standard_fields` enables a [bounded naming vocabulary](../../src/gateway/managed/organization.rs) for common SDTM and ADaM fields. The rules cover a subset of CDISC names. Supply reviewed terminology separately. Set it to false to require explicit `extra` entries.
- `extra` adds metadata eligibility for named fields. Unknown fields stay hidden. `hide` takes precedence over every other grant. Raw labels, observed values and private profiles stay outside the data interface.
- `compute` authorizes supported predicates and projections on visible fields. `release` separately enables role suggestions and the reviewed semantic material for each visible field. Neither grants row output. Review the full set of definitions, including combinations across earlier releases, before publication.
- `overridable` permits replacement only within `release`. Without an explicit grant the organization definition is locked. A study can always narrow access.
- `release_links` and `release_targets` are optional lists of workspace IDs. They permit reviewed study links and planned targets respectively. Links require visible endpoints and compatible visible keys. Targets cannot be queried as physical data.
- Optional `expires` is a Unix timestamp. Optional `limits` sets the same private profiling budgets as [managed setup](../managed-study.md#operator-policy-and-recovery). Missing budgets skip the private scan. The organization review interface inspects the published pair. Stage proposed edits on a separate test account before publishing.

### 3. `clinical.toml` supplies reviewed meanings

```toml
epoch = 1

[defaults."ADSL.SAFFL".convention]
role = "safety_population_flag"
source = "Clinical naming guide"
version = "2"

[defaults."ADSL.SAFFL".domain]
id = "safety"
source = "Analysis specification"
version = "4"
terms = [{code="01", meaning="Included"}, {code="00", meaning="Excluded"}]

[defaults."ADSL.TRT01A".domain]
id = "actual-treatment"
source = "Treatment specification"
version = "2"
terms = [{code="Active", meaning="Study treatment"}, {code="Control", meaning="Comparator"}]

[defaults."ADSL.TRT01A".declaration]
source = "Table shell"
version = "3"
scope = "period_1"
roles = ["actual_treatment_period_1"]
domain_version = "2"
order = ["Control", "Active"]
reference = "Control"

[defaults."ADAE.TRTEMFL".domain]
id = "emergent"
source = "Analysis specification"
version = "4"
terms = [{code="Y", meaning="Treatment-emergent"}, {code="N", meaning="Other"}]

[studies.ongoing]
deny_compute = ["ADAE.TRTEMFL"]
[studies.ongoing.overrides]
"ADSL.SAFFL" = {}
"ADSL.TRT01A" = {}
"ADAE.TRTEMFL" = {}
```

A convention suggests a role. A domain defines exact reviewed codes. A declaration supplies sourced attributes such as order and reference. These two attributes require the corresponding domain version. Here the shell is version 3 and refers to treatment domain version 2. The shared file epoch is independent of both.

### What the agent can learn

| Request | `assigned` inherits defaults | `ongoing` applies exceptions |
| --- | --- | --- |
| Explain `ADSL.SAFFL` | Suggested role and declared inclusion code `"01"` | Built-in suggestion only. The empty replacement withdraws the domain. |
| Explain `ADSL.TRT01A` | Declared order of Control then Active, with Control as reference | No declared order or reference |
| Filter on `ADAE.TRTEMFL` | Computation permitted by reference | Computation denied even though the policy allows it globally |
| Explain `ADAE.AESEQ` | Hidden by organization policy | Still hidden |

To extend the example with a company-specific field such as `ADSL.SAFETYFL`, add it to `extra` for metadata visibility. Add it to `release` to publish an approved convention or definition and to `compute` only if filtering or projection is permitted. Defining it in the catalog alone grants nothing.

## Human intervention by exception

| Situation | Response |
| --- | --- |
| Eligible source, compatible refresh or repeat request | The agent uses `inventory`, `initialize` or `refresh` with a fresh base and epoch. An identical activation is a no-op. |
| Clinical meaning missing | Ask the study team or consult an approved specification. Keep the choice explicit until the evidence is available. |
| Unexpected dataset, incompatible schema, changed label, locked rule or new disclosure | A human reviews the intended scope and publishes a new protected release if appropriate. The agent cannot grant the change itself. |
| Patient rows, raw profiles or arbitrary execution | Unavailable through the agent interface regardless of configuration. |

Changing either `organization.toml` or `clinical.toml` requires a new, matching, increasing epoch in both. A missing file, mismatched pair or altered definition under the same epoch blocks access. The next valid central release invalidates earlier activations account-wide. Reinitialize selected sources in each workspace at the fresh epoch. Corrected terminology also needs a new domain version. Never recover by restoring older policy files or databases.

The [pilot design](../design/DS-00009-single-agent-pilot.md) uses the same fresh agent for setup and programming. A trusted environment independently checks its draft. The study team reviews assumptions and results.
