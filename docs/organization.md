# Organization configuration

**Proposed configuration.** The [Phase 2 review](plans/phase-2.md#design-review) prioritizes query behavior. Package and update examples describe later options. This guide describes the configuration model for the planned path-based CLI. For the current development build, use the [three-file workspace walkthrough](legacy/organization.md). The TOML below illustrates the new design and cannot be loaded by the current build.

Rowdalf has **two configuration scopes**. Global settings apply to every directory the current user queries. Source settings supplement those defaults for one directory. For example, two ADaM cuts can share a treatment order while only the interim cut uses a legacy inclusion code.

| Scope | Where it lives | What it controls |
| --- | --- | --- |
| Global per user | `~/.rowdalf/config.toml` | Operational settings and the maximum permissions for visibility, computation and disclosure |
| Global per user | `~/.rowdalf/clinical.toml` | Clinical defaults and references to optional knowledge packages |
| One [data source](terms/T-00002-data-source.md#definition) | Private state under `~/.rowdalf/`, selected by directory path | Applicable packages, local clarifications, permitted refinements and narrower restrictions |

The package library provides reusable content at either scope. There is no project configuration to find or maintain in the study tree. Clinical directories can stay read-only.

The workspace pilot uses the [proposed trusted workspace binding](design/DS-00011-observed-sets.md#authority-on-an-existing-workspace). A per-user configuration cannot establish what several users or related cuts have already disclosed. Withhold observations unless all related routes share a protected decision history. The [risk calculation](design/DS-00015-disclosure-risk-matrix.md) governs the examples in this guide.

## Who controls what

These are virtual roles. Each describes a responsibility. One authorized person can hold several roles, or an organization can divide them among teams.

- **The statistical computing environment (SCE)** authenticates the user, controls filesystem access and protects configuration, study files and private state. The deployment must isolate an agent that could otherwise read files through a shell.
- **Policy maintainers** distribute the global settings for each user. **Clinical maintainers** review conventions, terminology and source-specific exceptions. Both global files may be read-only to the user.
- **Rowdalf** checks the effective identity, validates configuration, enforces disclosure limits and records decisions. It rejects operations when required authority is missing. It cannot grant access that the SCE denies.
- **The agent** uses governed commands to query data, inspect permitted definitions and submit updates. It cannot edit global files, approve its own claims or expand disclosure permissions.

## First use of a source

Suppose a programmer works in `ABC123/programs/` and asks for `../interim/adam/adsl.sas7bdat`. Rowdalf resolves the file to its containing directory. On first authorized use it records the canonical absolute directory path and an internal UUID in the user's private registry. An equivalent absolute path resolves to the same source.

The UUID gives Rowdalf a short, fixed-length identifier even when the full path would be too long to encode as a filename. Every ordinary source operation accepts a path. The user never needs to type a UUID, declare a workspace, supply a `uid` or update a global list. If a path contains sensitive information, a trusted adapter can expose a safe alias instead.

Registration records use. Rowdalf rechecks the caller's access and current policy on every request. A sibling or nested directory is a separate source. A new file revision in the same directory triggers freshness checks. A different directory at an old path must establish its identity before any prior knowledge can apply.

## Global policy

The proposed `~/.rowdalf/config.toml` combines operating settings and disclosure policy. It replaces the separate `organization.toml` and workspace assignments in the [existing configuration](legacy/organization.md). This synthetic example allows a narrow ADSL workflow.

```toml
schema_version = 1

[policy]
formats = ["sas7bdat", "rds", "xpt_v5", "xpt_v8", "dataset_json"]
visible = ["ADSL.SAFFL", "ADSL.TRT01A"]
compute = ["ADSL.SAFFL", "ADSL.TRT01A"]
release = ["ADSL.SAFFL", "ADSL.TRT01A"]
overridable = ["ADSL.SAFFL"]
```

| Setting | Effect in this example |
| --- | --- |
| `visible` | An agent can discover approved physical metadata for the two fields when they exist. |
| `compute` | An agent can request permitted predicates and projections on those visible fields. Results stay behind references. |
| `release` | An agent can receive separately authorized clinical definitions for either field. This grant covers definitions only. |
| `overridable` | An authorized source rule can refine the safety flag. The source cannot replace a locked global treatment definition. |

A narrower restriction wins. A clinical definition cannot grant visibility or computation. Mandatory audit and the prohibition on patient-level model output have no configuration switch.

### Who authorizes an observed result?

The central policy owner authorizes [query actions and result delivery](design/DS-00011-observed-sets.md#who-can-authorize-the-answer). The example above grants no observed delivery. For a laboratory dataset the policy might permit filtering by a parameter code and returning distinct visit labels with their order. The agent chooses the parameter at query time. Authorizing that relationship does not authorize a subject filter, a list of outcomes or arbitrary combinations of fields.

The global policy defines [groups of clinical roles](design/DS-00011-observed-sets.md#combining-clinical-roles) that may be used together. In a proposed ADSL example the same safety flag can filter either treatment or demographics. Returning treatment together with age band requires a separate grant. Sharing the flag does not connect the groups.

| Change | Who can make it? |
| --- | --- |
| Choose another permitted parameter or sort key within a group | The agent can proceed autonomously. |
| Further restrict a group's use at one source | An authorized source rule can narrow the global policy. |
| Combine roles outside the effective groups | The policy owner must authorize the combination. The agent may request review without changing its own permissions. |

Routine queries within policy run autonomously. Clinical definitions, package updates and source-specific knowledge cannot expand permissions. The exact policy syntax is open.

### How should the organization classify a query?

Follow [How an organization defines disclosure risk](defining-risk.md) to assign role and group levels, set separate approval limits and test the effect of a source restriction. Apply the highest relevant risk level and the lowest applicable automatic limit. A missing grant, failed condition or unresolved check cannot be offset by a low rating.

### When does a human decide?

Under the proposed [risk matrix](design/DS-00015-disclosure-risk-matrix.md#decision-matrix), set independent automatic limits and review permissions for computation and delivery. For example, a central rule could automatically permit a medium-risk event query while requiring a person to review the exact term list. A source can tighten either limit. A review applies once to its scope and stage. New grants require a separate policy decision.

### How do result rules vary by query?

The central policy owner chooses [result rules by clinical role and query context](design/DS-00011-observed-sets.md#result-rules-by-clinical-role-and-query-context). For example, an organization might authorize complete visit mappings for approved laboratory parameters while requiring additional checks for adverse event terms. Neither policy grants access to patient rows.

The [worked global and source policies](defining-risk.md#worked-configuration) use an ADAE example. The minimum applies to each term among treatment-emergent events. This example does not cover an additional treatment filter. A source may raise the minimum or prohibit delivery. Even when every term passes, Rowdalf must assess the answer together with earlier releases. A withheld answer never means that no adverse events occurred.

Partial suppression remains an open decision under the [risk catalog](design/DS-00014-query-result-risks.md).

### Can a newly delivered field qualify automatically?

Yes, under a [centrally authorized rule](design/DS-00011-observed-sets.md#conditional-automatic-role-assignment). The following is a separate illustration of a future global policy in `~/.rowdalf/config.toml`. It assumes the source and dataset are already authorized. The current CLI does not accept this syntax.

```toml
[[policy.role_rules]]
id = "adlb-analysis-flag"
dataset = "ADLB"
field_pattern = "^ANL[0-9]{2}FL$"
type = "string"
role = "analysis_flag"
operations = ["filter_equal"]
required_contract = "lab-flags-v1"
```

Suppose the organization defines `lab-flags-v1` as a trusted declaration permitting the text `Y` or a missing value. The rule requires a matching declaration for the field in this delivery. Define-XML is optional. A trusted study specification can supply the declaration.

| New delivery | Proposed outcome |
| --- | --- |
| `ANL03FL` has the required type, binding and contract, and all applicable controls pass | Activate the preauthorized equality filter automatically within its permitted groups. |
| `ANL03FL` is numeric, has conflicting roles or lacks the required contract | Leave that permission inactive. Preserve separately authorized metadata. |
| A source policy prohibits using `ANL03FL` | Honor the restriction even when the global rule matches. |
| The agent supplies its own declaration | Treat it as a proposal. It cannot satisfy a trusted prerequisite by itself. |

A declaration specifies what values are allowed. Checking whether every record conforms is a separate private operation. If the rule also requires that check, the organization must account for what successful activation would reveal. Where revealing conformance is prohibited, neither outcome can enable this grant. The agent never receives the private profile.

## Global clinical knowledge

The proposed `~/.rowdalf/clinical.toml` selects locally installed packages at exact versions. The package names below are fictional.

```toml
include = ["standards/adam@1.0", "organization/clinical@2.0"]
```

The organization package can itself include the same standards package and add a naming convention.

```toml
include = ["standards/adam@1.0"]

[variables."ADSL.SAFFL"]
role = "safety_population_flag"
status = "suggested"
```

Rowdalf resolves the shared dependency once. This rule suggests a role. It says nothing about which code means inclusion or whether the flag implements a particular analysis population.

Users or teams maintain CDISC conventions, terminology and other clinical rules independently of the executable. Rowdalf supplies the readers, rule evaluation and safeguards. With valid policy and no packages selected, generic inspection and permitted queries still work. A missing or invalid dependency blocks the definitions that rely on it. Reject cycles and changes to the contents of an existing version.

## Source knowledge and inheritance

Assume `study/abc123@1.0` supplies the approved treatment order for both cuts. Associate it independently with `../interim/adam` and `../final/adam`. Each association has this portable TOML representation.

```toml
include = ["study/abc123@1.0"]
```

### How includes and inheritance fit together

Arrows show where knowledge flows. **Include** selects an exact package version. **Inherit** applies the user's global defaults to each source automatically. A local clarification applies only to its own source.

```mermaid
flowchart TD
    STD["standards/adam@1.0"] -->|included by| ORG["organization/clinical@2.0"]
    STD -->|included by| GLOBAL["Global clinical.toml"]
    ORG -->|included by| GLOBAL
    GLOBAL -->|inherited by| INT["Interim ADaM"]
    GLOBAL -->|inherited by| FIN["Final ADaM"]
    STUDY["study/abc123@1.0"] -->|included by| INT
    STUDY -->|included by| FIN
    LOCAL["Verified interim clarification"] -->|applies only to| INT
    POLICY["Global config.toml"] -. limits release .-> INT
    POLICY -. limits release .-> FIN
```

Follow the shared study package to see why both cuts get the treatment order. Follow the interim clarification to see why the final cut never inherits the interim inclusion code. The standards package reaches the global defaults by two paths and resolves once. The dotted arrows show policy checks. A permission supplies no clinical meaning.

### How Rowdalf resolves a source

The [worked example](data-sources.md#associate-knowledge-by-path) shows how an agent makes these associations by path. Rowdalf keeps the mutable history in private account state. Importing a portable definition follows the same checks as a structured update.

1. Apply global permissions and any narrower source restrictions.
2. Resolve global clinical defaults and the packages selected for this source. Retain provenance for each attribute.
3. Allow a supplemental definition where policy permits it. Require an explicitly authorized replacement for a conflicting default. File order cannot settle a disagreement. A changed code domain requires revalidation of its ordering, groups and reference.
4. Check disclosure again for each attribute and for the combined reply. Leave unsupported meanings unresolved.

Two sources can pin the same package and upgrade independently. To share a local clarification, export a reviewed snapshot and explicitly select the new version at the destination. Never follow another source's live configuration. Reuse excludes access grants, paths, profiles, observations and private notes. A pinned version remains subject to withdrawal.

## When does a conflict need a human?

**Proposed rule.** A conflict exists when two applicable definitions make incompatible claims about the same fact in the same context. Compare the dataset, variable, attribute and overlapping scope, including the analysis period and applicable data cut. An inclusion code and a suggested role answer different questions. Different codes for disjoint periods can both be correct.

First check what the standard actually requires. Example treatment arms in a `TRT01A` template are placeholders. Leave them out of inherited knowledge. A study can supply its own arms without an override. For a binding list, check whether the standard permits a study subset. [Separate standard rules, study declarations and observations](design/DS-00010-knowledge-api.md#which-values-can-be-inherited) before asking a human to resolve a conflict.

Consider the affirmative code for `ADSL.SAFFL` in one period. Each row is a separate example. Assume the policy permits source refinements.

| Inherited claim | Source contribution | Proposed outcome |
| --- | --- | --- |
| No claim | No claim | Unresolved. Ask for evidence only if the task needs it. |
| `"Y"` | Attribute omitted | Inherit `"Y"` with its original provenance. |
| No claim | Verified `"01"` | Fill the gap for this source, subject to disclosure policy. |
| `"Y"` | Also `"Y"` | Keep one meaning and both origins. Record stronger evidence even if the value stays the same. |
| `"Y"` | Also applicable `"01"` | Conflict. Hold the disputed meaning and ask an authorized human which definition applies. |
| `"Y"` | Empty string, whitespace only or JSON `null` in the code field | Invalid input. Reject the edit and explain how to omit the attribute or explicitly withdraw the meaning. |
| `"Y"` | Authorized instruction to stop using the inherited code here | Block the inherited code for this source. Keep the reason and do not fall back to `"Y"`. |

**A blank cell in a specification is ambiguous.** If it means “no local definition,” omit the attribute. If the study explicitly says the global rule does not apply, record a scoped exclusion with a reason. If the intent is unclear, ask about the blank before relying on the inherited meaning for that task. A missing patient value never changes clinical knowledge.

For a genuine conflict, ask a focused question such as “Which safety inclusion code applies to the interim cut in period 1, and which specification supports that choice?” Record the answer, scope, supporting evidence and reason. Keep the other source and unrelated facts usable. A human clinical decision cannot override a disclosure prohibition. See the [resolution procedure](design/DS-00010-knowledge-api.md#deciding-a-clinical-conflict).

## Human clarifications and audit

Suppose a programmer confirms that `"01"` is the affirmative safety code for the interim extract because it uses a legacy convention. The agent submits a [knowledge update](data-sources.md#record-a-clarification) for the interim directory with that reason and the expected base revision.

An agent-reported confirmation is saved as a proposal. When an independent trusted channel verifies the exact change and policy permits automatic application, the definition can become effective immediately. A report alone cannot displace an approved definition. When two verified claims conflict, an authorized human must resolve the disagreement. Disclosure remains a separate decision.

| Question in a later session | Interim ADaM | Final ADaM |
| --- | --- | --- |
| What role does `SAFFL` suggest? | Safety population flag from the global convention | Same suggestion |
| What treatment order should the program use? | Order from the shared study package | Same order |
| Which safety code means inclusion after verification and authorized release? | The text code `"01"` | Unresolved unless separately established |
| Does the flag implement this analysis population? | Check the applicable analysis specification | Check the applicable analysis specification |

Every change requires a reason, including an evidence-only revision, correction or withdrawal. **Knowledge history** preserves what changed, why and on what evidence. **Audit history** records the authenticated caller, operation, policy and decision, including denied attempts. A private event ID connects them. Keep patient details and raw correspondence out of reasons. Apply current disclosure checks to history, diffs and receipts.

## Implementation and migration

Keep existing workspace configuration intact until a versioned migration is available. The [source architecture](architecture/A-00003-source-architecture.md) describes private storage and identity checks. The [knowledge API](design/DS-00010-knowledge-api.md) specifies update and review behavior. The [Phase 2 plan](plans/phase-2.md#implementation-order) qualifies queries on existing bindings. The [later source milestone](milestones/M-00002-source-knowledge.md) tracks registration and knowledge reuse.
