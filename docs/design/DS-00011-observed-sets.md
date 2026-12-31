---
schema: 3
uid: DS-00011
type: design
slug: observed-sets
state: active
approval:
  commit: c0b82ee85b0f69fb085550489e5c289ce52ac456e160c50898139f367639dac1
  blob: 698b0a6fb957007a92b8a0474959a3b1c0a38f3016c62519a5e5e0209a208694
---

# Authorize clinical query actions and results

**Proposed behavior.** An agent chooses fields, filters and order from the authorized schema. A policy owner controls which operations and combinations can produce model-visible results. The agent should be able to discover a new code, then ask a new question using it. No new operation is available in the current build.

Review the [query and result risk catalog](DS-00014-query-result-risks.md "DS-00014") before choosing how to handle unsafe answers. It separates forbidden requests, unsafe observations and insufficient evidence.

## One query interface

The [Query Engine Specification](DS-00013-query-engine.md "DS-00013") defines the available actions, types, logical order, examples and failure cases. Apply policy to the same complete plan for every supported spelling. A role or definition can guide interpretation. It cannot grant a new operation.

For the laboratory example, first consider the parameter code and label together. Then assess the visit mapping under the chosen parameter filter. These are different disclosures. A caller permitted to see parameter codes may lack permission to see a label, a parameter-specific visit mapping or the absence of a visit.

## Authority on an existing workspace

This is the proposed successor to [the disclosure policy](DS-00004-disclosure-policy.md "DS-00004") only within the [ADLB exception](../decisions/D-00003-controlled-observations.md "D-00003"). All other examples describe checks or future uses. The installed CLI has no such binding.

For the first pilot, extend the trusted organization policy with a versioned query section. Bind it to the organization epoch and digest, clinical catalog digest, active workspace revision, approved collection and dataset identity, schema and immutable cut, permitted roles and operations, audience and release rules. Match the SCE-authenticated principal and assigned workspace against this binding. Intersect current grants and narrower source rules. Neither a caller argument, a proposed project, a version 1 compute grant nor a manually assigned workspace can opt in. Missing, conflicting, replaced or rolled-back bindings disable the route. Recheck at execution and delivery under the same authority fence as activation.

**Who can combine answers?** For the pilot, admit one isolated audience under one trusted local controller. The deployment maps all principals and aliases that may share answers to the same protected history, including users of a common agent or transcript. Bind each approved dataset and all related cuts, copies and aliases to a stable study family. Retain that family as a comparison attribute in a single audience history, never as an excuse to skip related releases. Neither a UID, a workspace name, an output channel nor a fresh source UUID creates a new audience. Inventory earlier related disclosures, including definitions and refusals, before enrollment. Restrict alternate routes to that controller or block the affected class.

If identities cannot be authenticated, prior knowledge cannot be bounded, or another host or account can disclose related facts outside that history, withhold observations. Independent per-user logs do not meet the requirement. No distributed coordination is assumed.

## Who can authorize the answer?

Use global rules with source restrictions. Authorize the operations on fields individually **and** the relationship they disclose together. A deployment can assign clinical roles through trusted configuration. An ambiguous role cannot create authority. A source owner can narrow access. Templates, definitions and agent proposals cannot grant it.

| Policy question | Illustrative decision for a synthetic source |
| --- | --- |
| Which data may be read? | Only the current approved delivery of ADLB, for the authenticated audience. |
| What may the agent do? | Select eligible coded dimensions, use a parameter code as an equality filter, request distinct tuples and order by selected fields. |
| Which relationships may reach the model? | Permit parameter codes with reviewed parameter labels, and authorized visit labels with their numbers by parameter. Permit narrower projections only when their meaning is also authorized. |
| What must stay private? | Subject identifiers, clinical results, verbatim text, subject filters, and subsets or combinations outside those rules. Deny unknown combinations. |

The policy can cover a class of questions without naming each parameter, visit, literal or query string. The agent may choose any eligible parameter. A code list can constrain a field when needed. A trusted source contract must establish that its contents are suitable for the requested use. A column name, a small result or a code-like string alone cannot establish that. Withhold unverified labels even when their paired codes are permitted.

## Conditional automatic role assignment

**Selected model.** The central policy owner can preauthorize operations for a role and the exact conditions for binding a field to it. Trusted Rowdalf code may activate that grant automatically when every condition passes. A naming convention in a clinical package can suggest the same role but carries no authority. The agent can request a refresh without deciding whether a rule passed.

1. Resolve the authenticated scope, current source revision, central rule version and narrower source restrictions. Match the approved dataset, field name or bounded pattern, native type and any required trusted declarations. Require one unambiguous binding and an explicit operation grant. On missing evidence, conflict, incomplete validation or denial, leave the affected operation restricted. Never pool permissions from competing roles.
2. If the rule requires a private content check, validate the complete bound input locally, including the missing-value convention. Never infer an allowed domain from the values present. An empty or all-missing field cannot establish its role. Keep samples, failures and review reasons private.
3. Assess what the agent could learn from activation itself. If a private value could change a permission, a successful query could confirm that all values passed the check. Only allow that distinction under a reviewed disclosure rule covering the implication and its combination with earlier answers. Otherwise withhold the affected grant on both passing and failing inputs. Do not vary schema suggestions, diagnostics or review status with a private check. A generic refusal alone cannot hide the difference between success and refusal.
4. Record the rule, scope and dependent revisions in protected audit state. Recheck them before use and delivery. Invalidate affected bindings and references on replacement, revocation or a policy change. Re-evaluate eligible fields automatically. Preserve independent grants.

For example, a central rule could authorize equality filtering on a qualifying `ADLB.ANL03FL`. It would not establish which analysis the flag selects, permit returning the flag or authorize a new combination with visits. The agent still needs the study specification for the intended analysis.

The existing [semantic inference](DS-00005-semantic-inference.md "DS-00005") and [activation](DS-00006-configuration-authority.md "DS-00006") rules keep private profile findings out of agent-visible decisions. Automatic bindings based on approved schema evidence can preserve that separation. Any observation-dependent activation needs explicit revision of the applicable controls before it can be enabled.

## Combining clinical roles

**Selected model.** The organization defines groups of clinical roles that an agent may combine autonomously. It specifies the scope and allowed operations for each role in each group. Combining roles outside an authorized group requires additional authorization from the policy owner. The agent can choose new questions and literals without registering SQL templates.

**Proposed matching rule.** For observed delivery, one effective group must cover the full request. A separately authorized combination can provide that coverage. Check all fields and their uses together, including filters omitted from the output, inherited restrictions, ordering, and eventually both sides of a join. A shared role does not merge two groups. A permission to filter by a field does not permit returning its values. Explicit restrictions win.

Only trusted role bindings count. Where a role is missing or ambiguous, withhold any result that depends on that binding. Retain separately authorized metadata and reference operations. A source can narrow a group. New clinical knowledge, an agent proposal or a local alias cannot enlarge one.

### Example with overlapping ADSL groups

In this synthetic policy, both groups permit distinct tuples and ascending order by projected fields. The field names illustrate trusted bindings for this delivery.

| Group | Roles eligible for projection | Allowed filter |
| --- | --- | --- |
| Safety treatment | Actual treatment (`TRT01A`) | Safety flag (`SAFFL`) |
| Safety demographics | Sex (`SEX`) and age band (`AGEGR1`) | Safety flag (`SAFFL`) |

The following request passes the group check. Rowdalf must still assess whether it can release the answer.

```sql
SELECT DISTINCT SEX, AGEGR1
FROM ADSL
WHERE SAFFL = 'Y'
```

Adding `TRT01A` requires additional authorization. The same is true if treatment appears only in a filter, including one inherited from a prior query. Both groups use the safety flag, but neither permits treatment and demographics together. Selecting `SAFFL` itself also fails because both groups restrict it to filtering.

Apply the same reasoning across requests. If the agent can enumerate every parameter and ask for visits one parameter at a time, it can reconstruct the parameter-to-visit mapping. Assess that whole relationship when authorizing the group. If separate answers would reveal a prohibited combination, withhold the affected disclosure even when each request fits a group on its own.

## Result rules by clinical role and query context

**Selected model.** The organization configures result handling by clinical role and query context. Mandatory patient protection, audit and revocation apply to every rule. A source may tighten restrictions. An agent cannot select a more permissive rule, reduce a minimum or change the audience. A compute grant alone never authorizes an observed answer.

Match the complete plan to the trusted scope, including the source and cut, audience, projected roles, filters and their values, order, inherited conditions and any linkage. Apply every applicable restriction. If no rule covers the combination, or a required check is unresolved, withhold the answer. Do not combine separate grants to satisfy a more specific request.

| Example question | Illustrative result rule |
| --- | --- |
| Which visits occur for a laboratory parameter? | Permit complete visit pairs under the approved parameter filter when presence, absence and the reconstructed schedule are all authorized. |
| Which treatment labels appear in the safety population? | A grant for planned arms from the protocol does not authorize this observation. Require a grant for the actual treatment and population relationship. |
| Which preferred terms occur among treatment-emergent events? | A rule may require a minimum number of distinct subjects per returned term. An added treatment filter changes the scope and needs its own coverage. |

### Rare adverse events

```sql
SELECT DISTINCT AEDECOD
FROM ADAE
WHERE TRTEMFL = 'Y'
```

Suppose a synthetic policy requires at least five distinct participants per term. Five matching records from one participant contribute one. Count contributors privately for each complete projected tuple after all filters, before eliminating duplicates. Use a verified subject key in the approved scope, with explicit internal permission to use it. Missing or unreliable keys, incomplete scans and unavailable history cannot pass the check. The agent receives no subject identifiers, counts or failing terms from this check. Five is an example for testing. There is no universal product threshold.

**Open decision on suppression.** The exact `DISTINCT` answer fails the release check if any required tuple fails. Never present the remaining terms as exhaustive. Whether a separate, explicitly incomplete answer can ever be released depends on the risks in the catalog, including what an omission or completeness flag would disclose. A declaration or protected reference is a different request.

- An empty answer confirms that no records matched. Return it only if absence is independently authorized. A withheld answer makes no such claim.
- Before enabling a rule, consider the observable difference between success, empty success and refusal. If that difference could reveal a protected fact, withhold the whole class of questions across the affected cases, including apparently safe ones. A generic error alone cannot protect that difference.
- Evaluate a follow-up restricted to an arm alongside previous answers, related filters and earlier cuts. Passing each minimum independently is insufficient. If the combined disclosure cannot be justified, withhold it. Do not suggest which filter to remove based on private findings.

## Review by exception

Use the [risk matrix](DS-00015-disclosure-risk-matrix.md "DS-00015") to apply the same policy and clinical attributes at two stages. An independent human can approve only a reviewable computation or a specific release within the effective grant. Never let approval waive a failed rule, replace unavailable evidence or authorize direct patient disclosure. A query approval has no effect on delivery authority.

## Check both the request and the answer

1. **Before execution**, bind caller, source revision and policy. Validate names, types, actions, filters, ordering, outputs and their combination. Expand inherited predicates from handles. Reject a subject filter even if the final projection omits the identifier. Keep validation independent of whether records match.
2. **During execution**, use the native reader locally with bounded resources. Compute only the authorized plan. Do not sample, truncate or silently drop unapproved values to produce an apparently complete answer.
3. **Before delivery**, evaluate the full result and its implications under the effective policy. Presence, absence, cardinality, relationships, implied filters and differences from prior answers can all disclose information. Consider earlier releases to the same audience across aliases, users, restarts and cuts. When the risk cannot be bounded, deny the affected class of queries. A data-dependent refusal can also reveal a fact. Never rely on `DISTINCT` or a minimum count alone.
4. **At delivery**, recheck freshness, revocation and required history. Coordinate competing releases and commit audit evidence before output. Return only authorized tuples with their fields and permitted scope. An empty success reveals absence and requires authorization. Denial reveals no match status, partial answer or hidden reason. Treat interrupted delivery as possible disclosure.

The [authority decision](../decisions/D-00002-agent-managed-setup.md "D-00002") and [active disclosure policy](DS-00004-disclosure-policy.md "DS-00004") currently withhold observations. Review changes to both before enabling visible query results. Keep existing knowledge, validation and reference behavior separate. A query result cannot become an approved clinical definition.

## Durable decisions and recovery

Use a protected local transactional ledger shared by every process for the admitted audience. The existing workspace journal remains an operational audit trail. It cannot by itself serialize release decisions.

**Submission identity.** Before first dispatch the trusted adapter persists a fresh random submission ID with the authenticated principal, audience and exact request digest. This is protected transport state outside the agent JSON. Keep the ID stable through transport retries and restart. The controller enforces uniqueness in the ledger. A duplicate cannot execute, spend an approval or receive a cached payload. Reject ID reuse with a changed binding. If continuity is uncertain, stop automatic retries. Retain spent IDs through recovery. A deliberate new submission, even of identical SQL, gets a new ID and a full assessment against prior outcomes. Record duplicate refusals without revealing the earlier decision. An authorized review continuation opens a new reservation linked to the held submission under the same ID, after rechecking its history revision.

1. **Reserve.** Serialize writers for that audience. Durably record the operation, protected scope, authority snapshot and history revision before private work. Include the normalized plan and full handle lineage in protected evidence. Serialize new work behind in-flight reservations. A committed hold ends the in-flight reservation and allows other decisions. Never store raw clinical rows or literals in ordinary audit logs.
2. **Decide.** Use the [risk calculation](DS-00015-disclosure-risk-matrix.md "DS-00015"). For each observable outcome, including denial, empty success and a hold presented as denial, record exactly what the caller could learn. Keep protected comparison evidence for subsequent assessments. Commit a hold before waiting for a reviewer. Bind the approval to the resulting history revision. Another observable outcome invalidates that approval.
3. **Authorize once.** Authenticate an independent reviewer through a protected channel. Bind a unique authorization to one stage and the complete decision scope. Atomically consume computation approval with a durable execution reservation before the scan. Consume delivery approval only with the final release commit. A duplicate, stale or expired token cannot start or resume the action. A lost computation needs a fresh decision.
4. **Finalize.** Under the writer lock, revalidate the reservation, history, authority, source snapshot and exact response. Reassess on change and discard obsolete approvals. Atomically persist the outcome, audit evidence, authorization use and next history revision before sending any response bytes. Keep the authority fence through handoff. A failed commit permits no payload. Where an independent infrastructure failure can be reported safely, use a uniform unavailable response and suspend further delivery until reconciled.
5. **Recover.** Treat a committed answer as seen even on failed output or lost acknowledgement. Never resend it on retry. Reconcile a stranded reservation as interrupted before further decisions. Preserve spent approvals. Verify continuity against an independently protected deployment checkpoint before reopening after recovery. Missing history, an uncertain restore or a stale checkpoint blocks release until independently reconciled. Reinitializing a workspace or rotating policy must never clear history.

## Review cases

- A new permitted parameter appears without a package change. The first query may disclose it. A follow-up for that parameter may disclose the authorized visit mapping. Neither result establishes the correct analysis population.
- A subject restriction inherited through a handle, a hidden sort key or an unauthorized pair must fail even when the individual projected fields are visible.
- A single added participant could explain a change between two deliveries. Withhold the comparison if policy cannot safely authorize both answers. Never signal which participant or code prompted the restriction.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
