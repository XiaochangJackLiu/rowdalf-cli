---
schema: 3
uid: DS-00010
type: design
slug: knowledge-api
state: draft
approval: null
---

# Resolve, share and update clinical knowledge through the agent API

**Deferred proposal.** The [scope review](../plans/phase-2.md) keeps definition lookup available while separating package management and knowledge writes from the first query milestone. Use the [source architecture](../architecture/A-00003-source-architecture.md "A-00003") for identity and policy. This interface is separate from querying patient datasets. A knowledge update changes the interpretation available to future sessions. It cannot modify the study data or expand authorization.

## Operations

The CLI and versioned JSON share a dispatcher, authorization, response filtering and audit path. A source argument accepts a directory path. A trusted adapter may bind a safe alias. A source UUID is never required. Names below are proposals. Keep [clinical inference](DS-00005-semantic-inference.md "DS-00005") and [disclosure controls](DS-00004-disclosure-policy.md "DS-00004") independent.

| Operation | Scope and outcome |
| --- | --- |
| `knowledge.list`, `knowledge.search` | List permitted packages or search released definitions by field or concept within the requested scope. No enumeration of other source paths. |
| `knowledge.explain`, `knowledge.missing` | Explain the effective attributes with evidence kind, review state, version and scope. Identify unresolved questions without revealing withheld candidates. |
| `knowledge.validate` | Check a proposed definition, dependencies and applicability without committing it or evaluating a patient predicate. |
| `knowledge.propose`, `knowledge.update` | Record a candidate or a reasoned change. Only independent preauthorization can make the change effective automatically. |
| `knowledge.withdraw` | Withdraw an eligible proposal. Withdrawing an effective definition requires appropriate authority and invalidates dependent uses. |
| `knowledge.include`, `knowledge.remove` | Attach or detach a permitted pinned package in this source. Preview the resulting changes, including any newly exposed inherited defaults. |
| `knowledge.reuse`, `knowledge.export` | Prepare a reviewed snapshot, then associate it with an authorized destination. Check both scopes. Restrict portable export to the appropriate trusted route. |
| `knowledge.history`, `knowledge.diff` | Return only currently authorized changes or differences. Exclude hidden revisions and confidential explanations. |
| `knowledge.install` | Trusted installation of validated package contents. Installation alone does not select the package, approve evidence or disclose new facts. |

Agent-facing commands cannot approve themselves, change global policy, read a private profile or install arbitrary code. Operator tools may locate or edit authorized configuration by path. Keep physical configuration paths and editors off the model route.

## Reuse and conflict resolution

1. Resolve approved, locally installed package names at exact immutable versions. Record the resolved dependency set, content fingerprints and provenance. Resolve nested includes once per version. Refuse cycles, missing dependencies, ambiguous versions, changed content under a pinned version, executable payloads and arbitrary file or network references.
2. Resolve global defaults first. Apply supplemental source knowledge only within its permitted scope. Include order never decides an ambiguous clinical fact. Identical definitions may retain multiple sources. Incompatible applicable claims about the same fact require an authorized human decision.
3. Preserve provenance by attribute. A source may refine a code while retaining a separately supported role. Replace an interdependent code domain as a unit. Revalidate every order, group and reference against its declared domain version. Withhold unresolved dependents instead of carrying over stale meanings.
4. Pin shared packages independently in each source. Reuse exports a versioned snapshot of eligible definitions only. Never follow another directory's live configuration. Exclude all paths, access grants, private evidence, profiles, patient observations and raw change notes. Require explicit adoption of upgrades. Recheck revocation independently of version pins.
5. Recheck disclosure separately for each attribute and the combined response. A narrower limit wins. Unresolved clinical meaning need not block unrelated, independently authorized physical metadata.

## Which values can be inherited?

Include binding constraints from a standard only where they apply. Leave illustrative values out of the package. For example, sample `TRT01A` labels in a template supply no treatment names for a study. A study can narrow a binding list when the standard permits a subset. An incompatible study declaration needs human review.

A cut containing only `MILD` satisfies a declared severity scale of `MILD`, `MODERATE` and `SEVERE`. Keep the declaration intact. A value outside that scale calls for private data quality review. Neither case changes the knowledge returned to the agent. Trusted reviewers may investigate a possible correction, but any change needs independent support and the normal write and disclosure checks.

## Deciding a clinical conflict

The [organization guide](../organization.md) illustrates inheritance and proposed blank handling. Evaluate each fact independently before checking related attributes together. A fact has a dataset, variable, attribute and applicable context. Resolve applicability for the selected source, study, cut, analysis period and relevant domain version. Compare claims only where their contexts overlap. An unknown scope needs clarification before use.

```mermaid
flowchart TD
    A["One fact in one context"] --> B{"Authorized exclusion applies?"}
    B -->|Yes| C["Withhold without fallback"]
    B -->|No| D{"Applicable verified claims?"}
    D -->|None| E["Leave unresolved"]
    D -->|One or more| F{"Can all claims hold together?"}
    F -->|Yes| G["Combine evidence and check disclosure"]
    F -->|No| H["Hold disputed fact for human review"]
    H --> I["Record scoped decision and reason"]
    I --> J["Revalidate dependencies and disclosure"]
```

- **Validate before comparing.** Omission contributes no assertion. An omitted attribute in a partial update leaves the stored attribute untouched. A missing attribute in a newly attached package contributes nothing. A blank required code, whitespace-only string or JSON `null` is invalid. Reject the attempted change atomically. Do not infer intent from blank spreadsheet cells. An intentional blank category would need its own explicit, reviewed representation. Patient-level missingness never supplies a definition.
- **Compare the intended meaning.** Preserve declared types and exact text. `"01"` and `"1"` differ. Two definitions of the same code with incompatible meanings conflict even if the literal matches. Compare ordered lists in sequence. Complementary attributes can coexist only if their constraints agree. A reference outside the applicable domain fails validation. Duplicate inclusion of the same pinned definition adds no authority.
- **Separate candidates from effective facts.** An unverified suggestion or pending edit cannot displace an approved definition. Hold a conflicting proposal for review and retain the still-valid approved answer. If two independently applicable verified rules disagree, withhold the disputed attribute and anything that depends on it. Continue using unrelated approved facts. Never break a tie by file order, source specificity or recency alone.
- **Distinguish withdrawal from omission.** An authorized exclusion explicitly blocks inheritance for its stated fact and scope. Record it as a revision with a reason. Withdrawing an effective definition must not silently reactivate a predecessor. Restoring inheritance requires an explicit, authorized change. Never merge missing members of a replacement domain from an older domain.
- **Resolve by human decision.** Only an authorized human may adjudicate an unresolved clinical conflict. Show the competing claims and provenance through the trusted review route. The reviewer selects or corrects a definition, narrows its scope, or explicitly excludes it. Record the decision against the exact source, fact, versions, base revision and scope with evidence, actor and nonblank reason. Reuse that decision only while those inputs remain valid. Recheck dependent facts, permissions and disclosure before release. A stale base, an invalid package or a policy denial follows its own error path. No clinical reviewer can grant new disclosure authority.

If conflicting evidence is private, the model sees only the permitted unresolved result. Do not expose hidden candidate values, counts, existence or private review notes in a question. Ask for the missing decision through a safe channel.

## Evidence and authority

| Evidence kind | What the agent can establish | When a change can take effect |
| --- | --- | --- |
| `approved_package` | A specific released definition and its origin | Version, scope and trust are independently verified and policy authorizes use |
| `approved_document` | A specification reference with version and location | A trusted route verifies approval, exact claim and applicability. A citation alone is a claim. |
| `human_confirmation` | A user supplied an explicit clinical clarification, as reported by the agent or confirmed through a trusted route | Persist the update with its reason. Use it as confirmed only when its origin and authority are established independently. |
| `agent_inference` | A hypothesis with supporting rationale | Keep it as a suggestion pending separate evidence |
| `dataset_observation` | Private evidence for trusted local review | Never accept as a model-supplied declaration or disclose as clinical knowledge |

Derive the authenticated principal from the environment. Store reported origin separately. A payload claiming `human_confirmation` cannot authenticate a speaker. With no independent attestation, preserve the report as a pending proposal for that source. A trusted confirmation must bind the actor, source, exact change and base revision. Reuse of an earlier confirmation for a different source or change fails. The technical mechanism for that binding remains open.

## Write transaction

Every mutation, including a package association, evidence correction, withdrawal and rollback, needs a nonblank reason. Use a source, knowledge key, expected base, change, evidence kind, reference where applicable and request identifier. Reject undeclared fields, approval flags and changes to unrelated scopes. The server assigns time, actor, event ID and revision. Keep raw correspondence, patient details and unrestricted pasted text out of reasons.

- **Check.** Resolve caller and source, check policy and compare the expected base with current state under the write lock. Give an agent a scoped version token for the visible item. Private changes must not leak through sequence gaps, global revision numbers or distinguishable conflict errors.
- **Record.** Append the prior and proposed values, human-readable reason, evidence and its verification status, scope, previous revision, new revision, effective policy and package versions, timestamp, actor and event ID. Record a new revision when evidence improves even if the value stays the same.
- **Decide.** Suggestions can become proposals. A proposal can become approved, rejected or withdrawn. An approved revision can be superseded or withdrawn. Keep the last still-authorized value active while a proposed replacement is pending. If its authority has expired, withhold it immediately. A rejected proposal never becomes effective.
- **Publish.** Commit the revision and durable audit intent atomically. Recover interrupted writes before serving affected knowledge. Check current read and release permissions before returning a receipt. Repeating an identical request ID in the same caller and source scope produces no duplicate change. Reject different content under that ID. Recheck permissions even on a retry.
- **Correct.** Preserve prior revisions. Restore an earlier interpretation only by appending a new authorized change with a reason. Revalidate related definitions and invalidate stale handles and cached explanations. A withdrawal cannot silently restore another version.

## History and audit

Knowledge history answers why an interpretation changed. The audit journal answers who requested an operation, under which policy, and what decision was made. Link them by a private event identifier. Record a denied attempt in the audit journal without creating an effective knowledge revision. Keep values and reasons in protected history. Use minimal decision metadata in the journal. Neither is a general-purpose model transcript.

Apply current disclosure checks to searches, empty results, provenance, reasons, references, history, diffs, receipts, errors and combinations across calls. Never return raw free text solely because the caller originally provided it. Avoid exposing paths, internal IDs, suppressed counts or whether a protected value occurred. Compare the complete caller-visible behavior on paired inputs.

- [Reuse versioned clinical knowledge across sources](../features/F-00020/F-00020-knowledge-packages.md "F-00020")

- [Query and update clinical knowledge with reasons](../features/F-00021/F-00021-knowledge-updates.md "F-00021")
