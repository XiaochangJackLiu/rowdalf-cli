---
schema: 3
uid: DS-00015
type: design
slug: disclosure-risk-matrix
state: active
approval:
  commit: c0b82ee85b0f69fb085550489e5c289ce52ac456e160c50898139f367639dac1
  blob: 1113ca7606b32108800bb0b49e7c0f256ac304997be318b7ca6e974074058e3b
---

# Clinical disclosure risk matrix and human review

**Draft for owner review.** Can Rowdalf run this question, and can the agent receive this particular answer? Use two decisions. A human can authorize a reviewable action within policy. No one can approve patient-level information into a model.

This is the single normative calculation for the proposed workflow. The catalog supplies cases and the guides illustrate configurations. This proposal applies to the protected agent interface described in the [query specification](DS-00013-query-engine.md "DS-00013"). The [risk catalog](DS-00014-query-result-risks.md "DS-00014") defines Q01–Q10 and R01–R10. The [source register](../disclosure-references.md) maps guidance to those checks. The levels below are Rowdalf's own proposed routing rules. They do not estimate a probability or prove anonymity. The current binary has no five-level review workflow.

**Configuration decision.** The organization sets risk classifications and approval requirements within mandatory limits. A source may only tighten them. See [How an organization defines disclosure risk](../defining-risk.md) for the tested example, calibration questions and calculations. A higher grade creates no new authority.

## Decision matrix

Risk means the potential for the requested operation or proposed response to expose identity, participation, a clinical attribute or an inference about a participant. Consider what the audience already knows. A known cohort and several previous answers can matter more than the number of rows.

| Level | Query example | Result example | Default action if every mandatory check passes |
| --- | --- | --- | --- |
| 0 · No new patient risk | Read a previously authorized definition independent of records | The same approved definition, with no new fact about its occurrence | Proceed within the grant. Never assign 0 to an observed result, including an empty one. |
| 1 · Minimal | Request reviewed ADLB visit pairs within one permitted group | Authorized visit pairs under a verified content and response contract | Proceed automatically. Check the entire answer and history before delivery. |
| 2 · Medium | Request observed preferred terms for treatment-emergent events | Terms pass all required checks, including any participant minimum | Require an explicit standing authorization for this stage and context or a human decision. |
| 3 · High | Request the same sensitive terms within a permitted treatment subgroup | A clinically sensitive combination still eligible after all checks | Pause for an independent, scoped human decision. Never auto-release on a standing medium grant. |
| 4 · Definitely prohibited | Target a subject directly or through an inherited predicate | The answer reveals a participant's identity, membership or private clinical fact | Block. No override, including by a reviewer. |

Examples assume trusted role bindings and an otherwise authorized operation. A valid grant is required even at level 0. A rare event alone does not establish level 4. Policy may restrict an otherwise lawful question without asserting that the question exposes a patient.

## First separate errors from disclosure

Use the first applicable row. Do not execute a query to diagnose syntax or type errors. Preserve [version 1 error categories](../../src/gateway/mod.rs) for existing clients. The more specific repair messages below are proposed for restricted SQL.

| Stage | Example | Decision and caller behavior |
| --- | --- | --- |
| Parsing | `SELEC DISTINCT AEDECOD FROM ADAE` | Invalid syntax. Return a safe location or expected token. No risk grade or review. |
| Allowed language | A write, script or external data source | Q01. Refuse the operation at the boundary, level 4. A syntactically valid statement can still be prohibited. |
| Capability | A well-formed join before support ships | Q02. Unsupported operation. Give a syntax-independent capability message. No privacy grade. |
| Binding | A hidden or nonexistent column | Identical ordinary denial for both. No diagnostic that confirms existence or type. |
| Typing | Numeric `1` compared with an authorized, visible text field | Q02. Invalid type. If the type is releasable, explain the expected type without echoing input or probing values. Never silently cast. |
| Clinical disclosure | A well-typed subject predicate or an unapproved role combination | Q04 always blocks. Q06 without authority is denied. Only an authorized reviewable scope may be held. Never identify the hidden dependency. |
| Operational integrity | Audit storage unavailable, interrupted scan or stale source | Stop. Use a safe unavailable response for independent infrastructure errors. Mask data-dependent failures when a distinction would reveal protected information. No human bypass. |

An SQL correction cannot grant authority. A blocked request is not a syntax failure. Clinical uncertainty about what a flag means is a separate knowledge question. It makes a decision unassessable only if that meaning is required by the rule.

## Inputs and precedence

Resolve one immutable policy snapshot for each decision. Keep the trusted inputs out of agent control.

| Input | Required attributes |
| --- | --- |
| Authority | Authenticated caller and audience, source and cut, global policy revision, narrower source rules, expiry and revocation state |
| Typed plan | Operation, output mode, bound fields and roles, literal types and constraints, predicates, ordering, parent restrictions and links across datasets |
| Matching rule | Allowed uses, covered combinations, risk floor for each stage, required evidence, automatic ceiling, human review scope and permitted observable outcomes |
| Private result | Complete proposed reply, verified content, subject support per tuple where required, missingness, cohort coverage and integrity findings |
| Release context | Prior answers and refusals for the audience across identities, aliases and cuts, approved assumptions about auxiliary information, pending concurrent releases and audit readiness |

Require one effective authorization covering the entire request. Intersect applicable restrictions. A source can raise a floor, lower an automatic ceiling or forbid an operation. It cannot relax central policy. An agent suggestion cannot create a grant. An ambiguous binding, a missing required rule or a policy conflict never defaults to minimal risk.

## Calculation rules

For a request that has passed technical checks, require a complete authorization before considering automatic execution. Evaluate all applicable restrictions. The following expressions use the resolved clinical roles and context, including protected parent references.

```text
Q = max(mandatory query floor, roles, group computation floor, context, inherited floor)
R = max(Q, group delivery floor, result findings, combined disclosure findings)
automatic ceiling for a stage = min(2, central ceiling, applicable source ceilings)
minimum contributors = max(applicable mandatory minima)
review allowed = central permission AND all applicable source permissions
```

An omitted optional restriction inherits the central setting. A missing required input stops the decision. The contributor formula applies only where a rule calls for it. Risk levels, evidence and permissions are separate. No grade can reverse a mandatory failure. Before scanning for visible results, deny the request if even the lowest possible R has no permitted delivery route.

For a subject minimum, let `S(t)` be the set of verified subject keys contributing to tuple `t` after **all** predicates and approved joins, including inherited filters. The check is `size(S(t)) >= k` for every returned tuple. All subjects contributing to a tuple count once, even across repeated visits or events. An empty result needs R05. No minimum is a Rowdalf default or a guarantee. No subject set or count from this check enters the answer.

Apply the [audience and persistence contract](DS-00011-observed-sets.md "DS-00011") to every stage. A local account journal alone cannot establish the release context.

## Computing the two decisions

1. **Check the request.** Parse, bind and type-check without testing record membership. Expand handle ancestry. Resolve Q01–Q10 against the full plan before optimization. If a proposed delivery cannot be authorized regardless of the rows, stop before scanning. An independently authorized reference query remains a separate request.
2. **Assign a query level.** Use the highest applicable floor in the table below and the effective policy. Apply the routing rules. A query approval allows the exact computation only. Log its scope before execution.
3. **Assess the answer privately.** On a complete candidate run every required R01–R10 check. Compute contributors after all filters and links, before dropping duplicate tuples. Compare with the prior release state. Include the observability of an empty answer, denial or review delay. Do not release a preview.
4. **Assign a result level.** Start at the query level. Apply the result rule and any higher findings. Route again. Execution approval never counts as delivery approval.
5. **Commit or stop.** During final delivery, serialize competing decisions, recheck authority, input versions, release history and the exact approved response. Commit protected release evidence before sending. On a change, invalidate the decision and reassess. Treat interrupted delivery as potentially seen.

### Proposed floors for the first pilot

Apply all matching rows. Use the maximum, never a sum or an average. These are proposed classifications for the synthetic pilot. Roles and applicable scenarios come from trusted policy. An unclassified case has no automatic path.

| Matched fact | Floor | Examples and catalog checks |
| --- | ---: | --- |
| Approved public definition, independent of participant observations | 0 | Same text and availability for protected variants |
| Protected computation or authorized observed dimension | 1 | Reference or a reviewed parameter-to-visit mapping |
| Sensitive clinical outcome or a combination explicitly designated as quasi-identifying | 2 | Preferred term, sex by age band, Q05–Q06 and R02–R03 |
| Sensitive outcome with an additional subgroup restriction, a reviewed high-risk context or a future permitted cross-dataset linkage | 3 | Treatment-specific event terms, small known population or Q07. Do not count a study's baseline event definition as an extra subgroup. |
| Prohibited use or established participant disclosure | 4 | Q01, Q03–Q04, proven exposure under Q10 or R01–R07. Applies to a prohibited response even if no name appears. |

### Hard stops precede review

Use separate fields for technical validity, risk level, evidence and action. Record applicable catalog IDs privately. An unassessable decision has no final grade. Preserve any known floor internally. For a valid plan, apply the following precedence.

| First matching condition | Query | Result |
| --- | --- | --- |
| Mandatory prohibition or confirmed participant disclosure | Block | Block |
| Explicit policy denial, missing authorization, a failed mandatory test or an unsafe response channel | Deny | Withhold |
| Required evidence unknown, stale, contradictory or incomplete | Stop pending verified evidence | Withhold pending verified evidence |
| Level 0 or 1 within the automatic ceiling, or level 2 explicitly preauthorized within that ceiling | Execute | Release only after final checks |
| Otherwise, exact stage and scope eligible for review | Hold for computation approval | Hold for release approval |
| Otherwise | Deny | Withhold |

A failure such as support below a mandatory minimum stops disclosure even if its numerical floor is only 2. A missing key is an evidence failure. Neither becomes a reviewable high-risk result by default. When a role combination lacks authority, any request to change policy follows a separate process. A high level is eligible for review only when the policy permits it.

## Human approval by exception

Keep the request in a protected operator channel. Show the reviewer the intended use, stage, applicable rules, evidence and earlier related releases within their authority. The agent cannot choose the reviewer or see a private queue, hidden reason, severity, review timing or case identifier.

Bind one approval to the stage, normalized plan including literal values, audience, output mode, source and policy revisions, release history revision and expiry. Delivery approval also binds the complete candidate response. Record reviewer authority, decision and justification privately. Consume approval once under the same transaction as the authorized action. Reject changes, replay, expiry, revocation and self-approval. Denial or timeout releases nothing.

Before activating review, assess whether the difference between immediate success, refusal and later approval would reveal a protected fact. If so, withhold the affected class uniformly. A reviewer may request evidence or a narrower new query. A reviewer cannot waive a hard stop, grant a new role through an approval or convert a partial answer into an exact one.

## Reporting the decision

Keep a protected record with the stage, policy version, normalized scope identifier, applicable catalog IDs, evidence status, highest floor, final grade if assessable, action and any approval reference. Do not retain raw subject records or request literals in ordinary logs.

For the proposed SQL interface, use an invalid-request category for safe parsing and type diagnostics, a separate unsupported-operation reason for unavailable language features and an ordinary denial for clinical restrictions. Return the same denial for a hidden field, a forbidden combination and a private hold whenever distinguishing them could disclose information. Only a preauthorized review channel may expose a pending status independent of protected data. Never return the internal risk grade as a repair hint.

## Executable examples

Run `cargo test --locked --test disclosure_matrix` to exercise the [Rust decision examples](../../tests/disclosure_matrix.rs) and [configuration checks](../../tests/disclosure_matrix/configuration.rs). They map synthetic preflight findings to repair or denial, combine trusted floors, check distinct contributors and empty answers, and exercise review scope. Approval tokens in these tests are stand-ins. The examples assume the parser, role resolver, history checks and protected reviewer supplied trusted inputs. They do not implement a SQL parser, resolve clinical policy, authenticate reviewers, detect every inference or enforce release in the CLI.

## Worked decision

```sql
SELECT DISTINCT AEDECOD
FROM ADAE
WHERE TRTEMFL = 'Y'
```

Suppose a synthetic rule permits this role group, sets a minimum of five distinct participants per term and preauthorizes level 2 computation only. In this example there is no additional high-risk range above the minimum. The [organization example](../defining-risk.md) shows the effect of adding one. Assume the observable response policy was independently checked. Five is an example, not a product default.

| Condition | Decision |
| --- | --- |
| Original typed request | Level 2. Execute privately under the computation grant. |
| Eight contributors for one term and six for another, all other evidence clear | Level 2 result. Hold for delivery approval because there is no standing release grant. |
| Six events for the second term all belong to one person | R02 fails. Withhold. No reviewer can waive the minimum. |
| Subject key cannot be verified | R08 unknown. Withhold pending evidence. |
| An earlier cut allows attribution of the new term to a known participant | R06 establishes disclosure. Level 4. Block. |
| Add an authorized treatment subgroup | Level 3. Require computation review before scanning and a separate result decision. Without authorization for the combination, deny instead. |
| Add a subject identifier predicate | Q04. Level 4. Block before scanning. |

**Limits.** The same trusted inputs and policy yield the same decision, including a deterministic referral. The reviewer supplies a new signed-off decision. Rowdalf cannot determine every fact an outside recipient might know. Bound the supported cases, test protected variants and withhold cases outside that evidence. Partial suppression remains open.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
