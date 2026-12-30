---
schema: 3
uid: DS-00007
type: design
slug: organization-policy
state: draft
approval: null
---

# Apply central rules before autonomous study setup

**Current development implementation.** This design describes the three-file workspace setup in the organization walkthrough. The [source architecture](../architecture/A-00003-source-architecture.md "A-00003") describes the planned two-scope replacement. Continue using the workspace commands with the existing binary.

Use the [independent authority decision](../decisions/D-00002-agent-managed-setup.md "D-00002") for an entire account. The [proposal design](DS-00006-configuration-authority.md "DS-00006") remains available for legacy explicit workspaces. Organization mode replaces project TOML with a selection of logical datasets sent through the data API.

## Trust and precedence

1. The binary enforces mandatory audit, identity, disclosure and reference-only delivery. Agent input cannot change these constraints.
2. A bounded built-in SDTM and ADaM naming vocabulary can recognize candidate fields. The organization must enable it. Recognition alone never grants terminology, computation or a clinical decision.
3. The central security team supplies protected collections, formats, metadata rules, per-field computation and semantic permissions and the set of replaceable definitions. The clinical standards team supplies a separate versioned catalog. Match exact dataset and field names. Apply conventions only to compatible types. The organization reviews the combined release before publishing it.
4. A study may hide additional fields or deny computation. A clinical exception may replace a whole unlocked rule. Never deep-merge attributes from a superseded domain. Global prohibitions win. Missing evidence leaves a clinical question open.

## Operational workflow

One agent discovers the authorized inventory, initializes a selected group, queries the approved evidence and drafts the program. The same interface refreshes previously initialized sources. No paths, grants, terminology, arbitrary code or project text may enter these operations. Keep administration separately controlled. Use the [organization walkthrough](../legacy/organization.md) for examples.

Resolve a unique native member and inspect its physical schema. Intersect field eligibility with active restrictions before publication. Bind the resulting permissions and definitions to the same transaction as the source registrations. Invalidate earlier handles on replacement. Keep private reviews separate from authorization.

## Versioning and failure

Publish the security and knowledge files with the same increasing epoch. Pin the combined release in the account database and the effective authorization in each workspace. A workspace that first sees a newer policy prevents other workspaces from using a restored older copy. A torn update denies service until the files agree. Use another epoch for recovery. Any new central epoch requires each workspace to initialize its authorized datasets again. This account-wide invalidation favors reliable withdrawal over selective refresh.

The CLI cannot prevent a process with unrestricted file permissions from changing the protected inputs. Real deployments must isolate the data tool and provision trusted files independently. Keep a single evaluation participant in each session. Human review concerns clinical correctness and policy exceptions.

- [Inherit central policy and clinical defaults across studies](../features/F-00018/F-00018-organization-defaults.md "F-00018")

- [Set up a study without hand-editing configuration](../features/F-00014/F-00014-study-onboarding.md "F-00014")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
