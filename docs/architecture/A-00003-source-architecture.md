---
schema: 3
uid: A-00003
type: architecture
slug: source-architecture
state: draft
approval: null
---

# Resolve data sources and clinical knowledge for the current user

**Proposed path interface.** The [scope review](../plans/phase-2.md) keeps existing bindings usable while query behavior is being tested. The [workspace architecture](A-00001-workspace-boundaries.md "A-00001") and [query boundary](A-00002-shell-agent-boundary.md "A-00002") describe existing builds. This design changes how the CLI selects and remembers datasets. It preserves the [separation of configuration and disclosure authority](../decisions/D-00002-agent-managed-setup.md "D-00002").

## Two scopes

A [data source](../terms/T-00002-data-source.md#definition "T-00002") is one directory. A single reporting program can read sources inside or outside its working directory. A study can have many sources. There is no project root search, implicit parent inheritance or required workspace enrollment.

| Scope | Contents | Resolution |
| --- | --- | --- |
| Global per OS account | Operational and disclosure policy, default clinical knowledge and package references | Applies to every source for the effective caller. The deployment can provision the same reviewed defaults to many users. |
| Individual source | Supplemental definitions, package references, explicit permitted replacements and narrower restrictions | Applies to exactly one registered directory. It cannot widen the global limits. |

The package library stores reusable definitions. Including a package applies it in one of the two scopes. A policy version, a package version, a source knowledge revision and a physical file revision have different lifetimes.

## Trust boundaries

The statistical computing environment (SCE) authenticates the user and determines filesystem access. It protects configuration, controls distribution and isolates untrusted callers from raw files, credentials and unrestricted execution. A broker must preserve the user's effective access. Its own wider filesystem rights cannot authorize a request.

Rowdalf resolves the effective OS identity and the account home. Retain the principal internally for access checks, handles and audit. Remove hand-entered UID assignments from the new public configuration. Support a centrally provisioned read-only file where the deployment establishes trust. Validate configuration shape, version and consistency. Deny affected operations if required authority is missing or untrustworthy.

The CLI enforces the [disclosure policy](../design/DS-00004-disclosure-policy.md "DS-00004") on its own interfaces. It enforces permissions, validates revisions, records decisions and keeps patient-level information out of every model-facing route. The proposed [query design](../design/DS-00011-observed-sets.md "DS-00011") evaluates permitted actions, field combinations and results. No definition, profile or package confers disclosure authority. The SCE or separate execution gateway runs reviewed programs. Shell isolation remains an independent [deployment assessment](../features/F-00005/F-00005-shell-isolation.md "F-00005").

**Shared disclosure history.** Account storage controls local configuration and source identity. The [delivery contract](../design/DS-00011-observed-sets.md "DS-00011") requires one protected, serialized history for everyone able to combine answers. A new account, alias, cut or source registration never resets that history. A deployment that cannot enforce that boundary must withhold observed answers.

## Request path

1. Resolve the supplied path relative to the caller's working directory or a trusted adapter's fixed base. Accept an absolute path directly. When paths are sensitive, let the adapter bind an approved logical alias without revealing the physical path to the model.
2. Check access under the effective principal and global policy. Resolve a file to its containing directory. Check canonical targets, directory identity and the actual opened member. Deny ambiguous names, unsupported redirections and changes during resolution. Keep denial behavior independent of hidden content.
3. On first authorized use, atomically bind the canonical absolute directory path to a randomly allocated UUID in the account registry. Concurrent aliases of the same authorized directory must converge on one binding. Keep the full path as private data. Only the fixed-length UUID may become a storage component. Never use an escaped path as a filename. Neither a path nor a UUID confers permission.
4. Resolve applicable knowledge and policy. Verify a physical dataset before binding its schema. Expose only permitted attributes and permit computation only within its independent grant. Keep private profiling results outside search, history and diagnostics.
5. Before delivering a result, recheck source identity, dataset revision, effective policy, evidence and caller. Commit required audit evidence durably. Bind references to the caller and relevant revisions. An unavailable audit trail or stale dependency prevents delivery. Recheck on every refinement.

A new cut in the same directory changes the affected dataset revision. Revalidate applicable definitions, invalidate affected caches and reject old references. A moved folder or a different directory at the same path requires fresh identification. Do not silently transfer its predecessor's definitions. An authorized rebind requires explicit evidence of continuity. Removing SCE access takes effect even if the registry still has a row.

## Proposed local storage

```text
~/.rowdalf/
  config.toml                global operating and disclosure policy
  clinical.toml              global clinical defaults and pinned includes
  knowledge/                 locally installed versioned packages
  registry.sqlite            private path to UUID bindings and file revisions
  knowledge.sqlite           source associations, proposals and revision history
  cache/                     private derived state
  audit/                     protected decision journal
```

This layout illustrates a persistence choice. The agent contract uses paths and structured requests. Source TOML serves as a portable import and export representation. Imported content follows the same validation and review as API updates. Keep one authoritative mutable history per source. Never depend on a direct edit of a UUID directory or create configuration in a clinical dataset folder. A combined transactional database can also satisfy this design.

## Stable behavior and changing standards

| In the executable | In versioned, declarative clinical knowledge |
| --- | --- |
| Native decoding, physical schema checks, path identity and freshness | Dataset profiles, variable conventions and expected types |
| Generic rule evaluation, scope resolution, provenance and conflict detection | Roles, companion fields, terminology, order, relationships and derivation references |
| Permission checks, reference queries and separately authorized results, audit and transaction recovery | Reviewable clinical definitions with exact version and applicability |

A supported rule change should work with the same binary. New encodings or new rule semantics can require software changes. With no package selected, authorized generic reading still works under valid policy. Missing required dependencies must never trigger a permissive fallback. A clinical package cannot turn on a grant or turn off a privacy safeguard.

## Transition

Keep manual and organization workspaces explicit during migration. Do not reinterpret an existing `config.toml` as a new source configuration by accident. Validate the target schema and preview each binding privately. Preserve prior evidence and restrictions. Require review for ambiguous mappings, including multiple old policies for the same path. Switch only to a complete, audited revision. Retain earlier audit records, retire old handles and prevent rollback to weaker authority. See the [implementation plan](../plans/phase-2.md).
