---
schema: 3
uid: DS-00011
type: design
slug: observed-sets
state: draft
approval: null
---

# Release an authorized set of observed codes

**Proposed Phase 2 extension.** Let an agent ask which approved codes occur in one delivery without seeing records. The [current disclosure policy](DS-00004-disclosure-policy.md "DS-00004") excludes observed lists. Its rules continue to govern existing operations. This proposal needs review before enabling a new operation. The examples are illustrative and unsupported by current builds.

## One question about a delivery

A programmer needs a laboratory report menu. The specification lists four tests. Two appear in this delivery. The menu must also retain one mandatory section even if empty. The agent needs three distinct pieces of evidence.

| Question | Authority | Example answer |
| --- | --- | --- |
| Which tests are defined and in what order? | Released version of the study specification | `ALT`, `AST`, `BILI`, `ALP` |
| Which of those codes occur anywhere in this delivery? | Explicit permission to observe this set | `ALT`, `AST` |
| Which sections must appear? | Approved table shell | Always include `BILI`. Include other listed tests when present. |

The agent can draft the ordered menu `ALT`, `AST`, `BILI`. It cannot conclude that a particular subject had a test, that any result is nonmissing or that the analysis population has data for each section. A shell that depends on eligibility after filtering needs trusted downstream evaluation.

## Who can authorize the answer?

Use the [source architecture](../architecture/A-00003-source-architecture.md "A-00003"). A trusted policy owner may authorize the **complete presence or absence of every code in a fixed vocabulary** for a defined audience and delivery. No agent edits and no per-query confirmation are needed within an active grant. Clinical packages can supply a vocabulary. They cannot authorize its observed membership.

Illustrative entry in the user's centrally maintained `~/.rowdalf/config.toml`, in addition to the normal visibility, computation and definition permissions.

```toml
[[observed_set]]
audience = "lab-programming"
source = "/studies/synthetic/interim/adam"
delivery = "interim-1"
field = "ADLB.PARAMCD"
vocabulary = "lab-report@1"
```

- The deployment authenticates the caller and binds the audience. The trusted activation process binds the source and delivery to one verified, immutable dataset revision. Bind the vocabulary to its reviewed contents and order. Never let a caller choose the audience, revision, universe or delivery by changing request arguments. File names and labels alone establish no authority.
- Require visibility of the field, computation on the field and disclosure of the exact vocabulary. Require the additional observed grant even with all three. A narrower source policy or explicit prohibition wins. Reject ambiguous or conflicting grants. Never union two lists to create a broader one. Reuse, inheritance, source registration and agent knowledge edits cannot create a grant.
- Assess all possible outputs, including the empty list, absences implied by omissions, sensitive codes, small cohorts and prior or overlapping releases. If adding one subject could reveal that person's test through a comparison, do not authorize the comparison. Do not use the current patients' values or a frequency threshold to decide whether to show the operation, suppress one member or trigger a visible refusal.
- For the first implementation, restrict approval to one delivery and one fixed vocabulary for the same audience and study field. Reject additional scopes until their combined effect has been reviewed. Require a trusted record of previous releases across aliases, sessions and users sharing that audience. When the deployment cannot establish that history or bound the audience, withhold this capability. Revocation cannot retract an answer already seen.

This review is a condition of activation. It cannot establish that an arbitrary study is safe by inspecting a variable name. A field that is routine in one study could identify an intervention in another. No clinical field is globally safe by default.

## Query and response

```sh
rowdalf observe ../interim/adam ADLB.PARAMCD
```

```json
{
  "version": 1,
  "command": {"op": "observe", "source": "../interim/adam", "variable": "ADLB.PARAMCD"}
}
```

```json
{
  "version": 1,
  "result": {
    "kind": "observed_set",
    "variable": "ADLB.PARAMCD",
    "scope": "whole_dataset",
    "delivery": "interim-1",
    "vocabulary": "lab-report@1",
    "present": ["ALT", "AST"]
  }
}
```

Expose only reviewed, audience-safe labels for the delivery and vocabulary. A successful `present: []` means no approved code occurs. Denial communicates no presence or absence. A code outside the vocabulary has no observable effect. Never describe the list as every value in the file.

## Decision and failure behavior

1. Route the CLI and JSON through one operation. Accept exactly one source and one field. Reject extra selectors before access, including filters, handles, individual code probes, groupings, joins and requested sort orders. No automatic fallback from `lookup`, `explain` or `validate`.
2. Resolve policy and current bindings before scanning. A missing grant, unknown field, revoked permission, unresolved history or stale binding returns the same ordinary denial, exit 3. Malformed syntax uses the existing invalid request path, exit 2, independent of the data.
3. Read the complete authorized field locally. Start with supported text columns. Use exact decoded text matching and the approved vocabulary order. Preserve leading zeros and case. Ignore missing entries, duplicates and unlisted text. Ignore unused factor levels and labels. Emit canonical strings from the approved list only. Keep observed frequencies, patient links, private exceptions and all unreviewed text off model paths.
4. Never emit partial results. Verify complete scans on valid, bounded inputs before activation. If reads fail or limits are exceeded, withhold the result, record details privately and investigate any input-dependent difference. Do not qualify a route where private changes alter errors, availability or polling behavior.
5. Recheck identity, source, grant, vocabulary, release history and policy under the delivery lock. Serialize conflicting approvals. Record the authorized scope and decision durably before release. On interrupted delivery assume possible exposure. No stale cache, prior handle, alias, history or audit view can restore revoked access. Never import the result into clinical knowledge.

## Review before implementation

Agree on the whole-dataset scope, who vouches for the audience and prior releases, and how a delivery is pinned. Test the [current disclosure contract](DS-00004-disclosure-policy.md "DS-00004") on every unchanged route. Run the independent evaluation only on a build with this operation and a matching skill. A successful programming task cannot override a privacy failure.

- [Disclose observed study information under explicit policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
