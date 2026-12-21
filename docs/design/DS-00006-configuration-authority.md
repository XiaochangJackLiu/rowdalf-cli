---
schema: 3
uid: DS-00006
type: design
slug: configuration-authority
state: active
approval:
  commit: b94083da7e2826da4bea6c6c14399427a1f24567760968bc36d620cabd75a39b
  blob: 8457d328769fa3558ed4bc11a11a2c6cdbda1ebe3622ecb142317e8f7d702f99
---

# Activate agent proposals under independent authority

**Design goal.** A programmer assigns a study once. Routine setup and compatible refreshes require no manual TOML edits. Follow the [authority decision](../decisions/D-00002-agent-managed-setup.md "D-00002"). The agent can propose a configuration and request its application. Only trusted code can resolve files, approve new authority and commit active state under the appropriate grants.

## Establish authority before discovery

The deployment owner provisions an authenticated caller, workspace, allowed operations, logical source collections, eligible bindings and a protected policy revision. A reusable organization template may cover multiple studies. Without an assignment, disclose no directory inventory and ask for workspace setup. Never create an administrator from a project file.

The [current account configuration](../../src/gateway/config.rs) grants registration and policy operations to the caller. Do not give those broad rights to an agent for onboarding. Introduce a narrow request to apply an eligible proposal through a trusted component. It must obtain identity and policy independently of the request and enforce the same check on every entry point. The agent cannot edit trusted policy, source files, catalogs, review state, audit routes or executable code in that component.

A direct CLI under one account cannot establish this separation for an unrestricted shell with access to the same files. Keep manual workspaces available. Use a restricted tool interface for the first synthetic trial. Require separate [deployment evidence](../features/F-00005/F-00005-shell-isolation.md "F-00005") before using the automated path with an untrusted shell on a shared host. No background service is required by this design.

## One project proposal

Illustrative `rowdalf.toml` for an assigned workspace. The account has separately approved the logical collection and template. This file contains no physical paths, patient-derived values or grants.

```toml
version = 1
workspace = "example"
template = "clinical-read-v1"

[[sources]]
collection = "analysis"
datasets = ["ADSL", "ADAE"]
```

The agent may request discovery within a collection. Trusted code enumerates it privately and exposes only authorized logical names. Reject unknown keys, duplicate names, conflicting formats, path components in aliases and references outside the assignment. Bind the exact approved source and catalog to the inspected file identities. Refuse ambiguous bindings, redirected paths and file changes during inspection. Keep sensitive diagnostics in the operator view.

## Resolve policy without privilege escalation

| Input | Effect |
| --- | --- |
| Built-in invariants | Forbid patient-level disclosure, model access to profiles and automatic trial-design exceptions. No override. |
| Deployment and organization policy | Bound the allowed workspace, source collections, actions, field classes and releasable properties. A built-in vocabulary grants nothing. |
| Trusted study assignment | Explicitly select permitted bindings, operations, declaration revisions and facts within those limits. A reviewed template may supply these grants. |
| Trusted field restrictions | Narrow earlier grants. Widening requires a new approval at the controlling layer. |
| Agent proposal | Request an eligible subset. A supplied template name refers to an approved version. It cannot supply policy contents. |

Start with no grants. Require an explicit matching trusted grant and every applicable restriction to pass. An omitted optional restriction inherits the parent limit. An absent required assignment, invalid rule, conflicting scope or explicit denial prevents release. Reject unauthorized proposals before applying any change. Separate clinical precedence from authorization. A newer terminology declaration cannot override a prohibition. A private classification cannot silently alter agent permissions based on observations.

### Example of effective permissions

An organization permits approved metadata and reference queries. The assignment allows metadata for `SAFFL` and `TRT01A`, computation on `SAFFL` only and no raw labels. A study restriction withholds the control designation. The example project selects this template. The agent may describe both fields and request a reference on `SAFFL`. It cannot compute on `TRT01A`, release the control or add a policy section to grant itself either capability. Removing the restriction from an agent proposal has no effect on the trusted rule.

## Apply and recover

1. **Propose.** Bind the normalized request to its caller, workspace and current base revision. Editing the file changes only the proposal. Never echo submitted private text in caller diagnostics.
2. **Check.** Resolve eligible bindings and effective grants privately. Check source integrity, schema compatibility, trusted definitions and dependencies. Prepare a private diff with the authorizing rule for each change. Keep optional [profile findings](DS-00005-semantic-inference.md "DS-00005") out of the activation decision.
3. **Authorize.** Auto-apply only an exact match to preauthorized scope. Unknown files receive no grant. If a reviewer must intervene, bind the decision to the precise change, subject, scope, evidence, policy, base and expiry. Reject replay after any dependency changes. Do not expose a private review queue through status or polling.
4. **Commit.** Recheck authority, source identity, approval and base under the write transaction. Reject a stale base. An unchanged effective configuration is a no-op. Otherwise commit one complete activation for the requested group and its affected links. Record revisions and audit intent durably before exposing new state. Never expose registration defaults between steps. If the current storage cannot provide atomic visibility, stage privately and switch a single active revision pointer. After restart, serve only a complete committed revision with a valid audit trail.
5. **Deliver.** Apply the [disclosure policy](DS-00004-disclosure-policy.md "DS-00004") on every request and before output. If authority, integrity or audit state cannot be verified, withhold affected results. Maintain an operator-only record of the effective decision and dependencies. Keep request literals and patient data out of operational logs.

A rejected proposal leaves a still-valid active configuration intact. Changed files immediately fail freshness checks under the old binding. An independently revoked grant takes effect even if a replacement proposal fails or audit storage is unavailable. Deny use when current authority cannot be read. A rollback creates a new revision from verified sources and still-permitted grants. Never restore a superseded permission or resurrect a handle, pending task or prior approval.

## Walkthrough for review

The numbers below illustrate successive workspace activations. The current [registry](../../src/gateway/store.rs) versions individual datasets. A Phase 2 activation must also track the participating source, policy and definition revisions for cross-dataset facts.

| Step | Trusted decision | Observable result |
| --- | --- | --- |
| Initial setup | The example template allows field metadata and a safety flag definition, plus computation for an approved selection. Activate revision 1. | The agent can cite the approved code and validate its selection. Reapplying identical inputs keeps revision 1. |
| New cut, same schema | Recheck source identity and scope. Only a rule expressly permitting compatible refresh can activate revision 2. | The same definitions remain visible. Revision 1 handles are unusable. No report of changed observations. |
| Meaning changes, same header | Withdraw the old declaration. Activate revision 3 without its mapping. Hold the replacement for review. | A visible text predicate now has unverified terminology. The agent can continue unrelated work. |
| Concurrent edit | A proposal still based on revision 2 arrives. | Reject the stale proposal without restoring the old code. |
| Revocation | Remove computation in trusted policy before any new proposal. | A permitted metadata check can report denied computation. New queries, prior references and pending collection cannot deliver results. |
| Recovery | Approve the revised definition at a fresh base while preserving the computation restriction. | The new definition can be cited. Computation stays denied until separately granted. |

Test each transition with both interfaces and with a restart. Interrupt activation before and after the commit, change a grant between preparation and delivery, and repeat with a missing audit destination. Verify that unaffected workspaces stay usable and that no mixed revision or private reason appears to the caller.

## Related features

- [Set up a study without hand-editing configuration](../features/F-00014/F-00014-study-onboarding.md "F-00014")

- [Explain dataset roles, value domains and relationships](../features/F-00016/F-00016-study-semantics.md "F-00016")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
