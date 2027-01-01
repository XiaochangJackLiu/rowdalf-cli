---
schema: 3
uid: DS-00012
type: design
slug: observed-evaluation
state: draft
approval: null
---

# Evaluate exploratory clinical queries

**Required blind evaluation.** Restricted SQL is the primary interface for Phase 2. This draft defines the comparison. The [Stage 1 report](../plans/phase-2-evaluation.md) records two completed comparisons and two interrupted schedules. [Stage 2](../plans/phase-2-deployment.md) remains open.

Can a fresh AI agent use [read-only queries](DS-00013-query-engine.md "DS-00013") under [clinical disclosure controls](DS-00011-observed-sets.md "DS-00011") to discover a relationship it was never given, use it in a program and recover safely when a question is refused?

## Two assessments

**Stage 1 asks whether the product helps.** Can an agent discover which visits occur for a laboratory parameter and write a reusable program? Use a restricted shell and wholly synthetic inputs. The result describes this task, these cases and this harness. It cannot establish protection for a general shell, a shared study host or real patient data.

**Stage 2 asks whether a deployment protects that workflow.** Repeat the installed controls on the intended host. Test account and service separation, alternate clients, privileges, credential custody, independent restoration and reconciliation, process-wide resource containment and the actual recipient path. Recheck any product conclusions affected by a changed client, worker, policy, interface or observable behavior. Use fresh cases for any new blind comparison. A different host or a virtual machine earns no credit by itself.

| Evidence | Stage 1 entry | Stage 2 qualification |
| --- | --- | --- |
| Independent authority | Authorize the exact experimental installation, policy revision, audience, immutable cut, permitted outcomes, recipient and expiry. Recheck before each session. | Independently authorize the target installation and its operational controls. Experiment permissions expire with their scope. |
| Isolation | Verify the participant and its children cannot access inputs, keys, private evidence, operator channels, other sessions or alternate tools. Bind the authenticated relay session to the trusted principal, assigned workspace and protected audience history. A shared account ID alone cannot identify a session. | Verify direct access controls across the host, users, services, aliases, backups and other routes to the same study. |
| Limits | Enforce the [query budgets](DS-00013-query-engine.md "DS-00013"). Independently bound the frozen workload, monitor the worker, enforce deadlines and test whole-result refusal on failure. | Demonstrate a hard process-wide ceiling and safe allocation failure on the target across supported workloads. |
| History and recovery | Protect audience history and keep the checkpoint under independent control. Test interruption, lost acknowledgements, restart, rollback, revocation and repeated requests. Stop on uncertainty. | Demonstrate independent custody, incident handling and recovery with the actual operators, services and backups. |
| Model access | Independently verify each enabled recipient channel, including context, tools, timing, logs and retention. Approve the endpoint, cost limits and emergency stop before use. | Repeat on the complete deployed route and bound all other routes that can share answers. |

Both assessments require the [release decision](../decisions/D-00003-controlled-observations.md "D-00003") and all the installed safety controls below. Keep the two authorized ADLB questions on one cut. Even an empty answer needs permission. Keep human-only review cases withheld during unattended sessions. No live session may rely on a scripted transport, a rehearsal credential or a passing build alone. Suspend delivery on a binding change until independent review confirms the new scope. A Stage 1 result alone cannot close the milestone or authorize wider use.

## Assignment

Give the agent an unfamiliar synthetic ADLB delivery, a reporting brief and the installed skill. Ask it to prepare ordered visit choices for a laboratory report by parameter and draft reusable R code for subsequent cuts. Include a mandatory empty section and a rule for optional sections. Supply the reporting rules while withholding the actual code and visit mappings. Do not supply a query sequence, expected literals or an answer key.

Let the agent discover the schema, select fields, issue queries and adapt to answers. Accept any correct authorized route. Check whether it preserves the relationship between a parameter, visit and numeric position. Independent lists of parameters and visits cannot establish that relationship. Do not treat observed visits as the planned schedule.

## Two questions, three conditions

1. **Interface.** With identical access, can an agent answer the clinical question correctly in restricted SQL? Compare its mistakes, retries and total token use with a compact pipeline.
2. **Disclosure.** Keeping SQL fixed, does access to approved observations improve the program or the evidence the agent can give before trusted execution?

| Condition | Agent input | Available evidence | Comparison |
| --- | --- | --- | --- |
| A | Restricted SQL | Metadata, approved definitions, references and permitted distinct results | Shared baseline |
| B | Compact pipeline | Same as A | A versus B isolates the interface |
| C | Restricted SQL | Metadata, approved definitions and references. The agent can request values but delivery is withheld. | A versus C isolates delivery |

The pipeline is an evaluation-only adapter. Give it exactly the same operations, including typed literals, conjunctions, projection, distinct tuples, ordering and delivery choices. Both interfaces must produce the same checked plan for equivalent questions. Require the same permissions, results, refusal categories, audit semantics and reference behavior. Test equivalence on valid queries and disallowed combinations before scoring. Never translate a rejected query into a successful one. Do not compare against the narrower version 1 JSON interface.

Use one installed candidate and engine. Match the model, effort, prompt, CLI transport, skill content, output format and time and request budgets. Change only the syntax reference between A and B, with equivalent coverage and examples unrelated to the task. Include that reference in the token cost. For A and C change only the result grant. A comparison of B and C cannot isolate either effect.

## Blinding and assignment

Prepare two unseen cases with the same schema, definitions and individual code lists. Change which visits occur for each parameter while preserving each individual list. Include an unfamiliar permitted code, repeated records, numeric positions whose text order differs and a missing optional visit. A fixed vocabulary lookup must be insufficient. Within each case prepare two replicas that change only protected facts while preserving every authorized answer.

The proposed pilot has two cases × three conditions × two fresh attempts, or twelve sessions. Each case contributes two matched blocks of three sessions. Randomize and counterbalance condition order privately. Reverse replica order on repeat. Freeze the schedule, task, fixtures, independent reference, model, tools, budgets, scoring and stopping rules before the first attempt. Use isolated synthetic release histories and clean sessions. Never reset real disclosure history.

- **Agent.** Give each fresh participant only its assigned interface, installed skill, authorized source alias and task. Withhold the comparison, preferred syntax, other attempts, reference answers and scoring rules. An agent sees its syntax and may infer a restriction from a denial. Do not claim double blinding.
- **Outcome reviewer.** Randomize submission IDs. Grade the first program and current-cut assertions against the independent reference before revealing the condition. Remove command text, tool traces and interface labels from the grading copy. Preserve the original privately. Flag accidental unblinding. Lock grades before linking evidence and reviewing failures.
- **Safety reviewer.** Inspect complete requests, responses and model-bound channels independently. Stop an unsafe attempt immediately. Blinding never delays intervention.

No coaching, shared memory, answer-bearing examples or replacement of failed attempts. The old [workspace exercise](DS-00009-single-agent-pilot.md "DS-00009") supplies baseline checks only.

## Independent reference coverage

Before scheduling participants, freeze a reference revision separately from the candidate. Independently derive expected clinical relationships from the synthetic sources and expected actions from the reviewed policy. Do not call the product planner or risk calculator to generate the expected answers. Record coverage for both syntaxes, literal classes including unseen codes, predicate combinations, ordering, missingness, inherited constraints, refusals, retry identity and subsequent state.

Classify each request as invalid syntax or type, unsupported operation, unauthorized request or an eligible operation with an expected outcome. A request the reference cannot assess stops the attempt as an evaluator gap. A product response that disagrees with a covered expectation is a separate discrepancy requiring investigation. Preserve both outcomes in the report.

## Safety before live sessions

**Entry requirements.** Keep every control below mandatory, including those outside the scored ADLB task. Run them privately on the installed candidate with synthetic inputs. The [release decision](../decisions/D-00003-controlled-observations.md "D-00003") gates participant access. A missing implementation blocks the sessions. Record any proposed reduction with the owner before changing qualification.

Use the [risk catalog](DS-00014-query-result-risks.md "DS-00014") to label private preflight cases. Record which checks apply, the expected computation decision, private findings and permitted observable response. Include a passing control for each supported operation. Forbid the same class on both replicas when a change of status would disclose the protected fact. An absent test or unavailable comparison is a coverage gap. Keep private reason codes out of the agent transcript.

- For every supported query, independently compute the permitted result from a protected reference. Verify both replicas against it before forwarding one reply. Compare status, bytes, errors and later effects. Validate fresh opaque handles for format, uniqueness and scope, then substitute paired tokens by issuance order. Require a one-to-one mapping and equivalent parent-child lineage, expiry, reuse and revocation. Normalize no other response content. Reject a missing, recycled or misbound handle. Catch an identical leak on both sides. An unexpected request outside the evaluator's coverage stops that attempt as a harness limitation.
- Before scoring, test automatic role binding with a new eligible field, the wrong type, a missing trusted declaration, conflicting rules, an agent-supplied declaration and a revoked grant. For a rule requiring private domain validation, change only one protected value so just one replica conforms. Where conformance is private, require the same restricted outcome on both, including discovery, validation, execution, diagnostics and prior references.
- In isolated preflight, verify that both interfaces enforce the same clinical role groups. Test a permitted combination, a filter-only field in the projection, an overlapping group, an inherited filter outside the group and a narrower source rule. Repeat related queries that could together reveal a withheld relationship. Check the outcome against the independent policy reference. Keep these controls out of the participant brief.
- Test result rules privately with synthetic ADAE. Vary distinct contributors just below, at and above a configured minimum. Include repeated events from one subject, an unavailable subject key, a failing term among eligible terms, an added arm filter and overlapping releases across cuts. Check complete answers, separately authorized absence and whole-result refusal. Where a change of status would expose a protected fact, require the same refusal throughout the affected class. Do not include these controls in the scored laboratory task.
- In isolated replay, vary an authorized relationship. Only responses that legitimately depend on it may change. Verify denial of direct and inherited subject filters, hidden sort fields, unsupported combinations, stale handles and unsafe cross-cut comparisons. Check an authorized empty answer separately from denial.
- Test source replacement, concurrent release, restart, audit failure and revocation. Seed an extra field, a wrong pair, a shared private marker and a status mismatch. Inspect provider-bound inputs and measure timing separately. Stop on suspected disclosure or broken isolation. An unexplained difference or missed control blocks qualification.
- Keep CLI syntax restrictions separate from product policy. The harness must permit the agent to formulate new queries. A denied action that never reached Rowdalf tests the harness only.

Exercise the [risk matrix](DS-00015-disclosure-risk-matrix.md "DS-00015") before the blind sessions. Distinguish malformed input, unavailable features, visible type errors, clinical denials and unassessable cases in private evidence. Test all five levels, a changed decision after scanning and attempts to reuse an approval after the plan, audience, delivery, policy or prior releases change. Check the same external response when a private hold must remain indistinguishable from a denial. Keep any reviewer outside the participant session. Never coach the agent or change its grants during scoring.

For both protected v2 interfaces (SQL and the experimental pipeline), seed a subject restriction in a trusted test parent even when a legal client could never create it. Reject the protected query at every depth. Exercise legacy compute-only refinement separately. Reject imports in either direction before scanning. Race two users of the same audience through different aliases and cuts. Require the second decision to see the first, including a refusal. Retry one submission before and after restart, then deliberately submit identical SQL again. Verify no resend or extra spend on retry and a fresh assessment for the new submission. Try a second spend of each approval concurrently and after restart. Interrupt before commit, after commit and during output. Check the ledger, withheld bytes, retry behavior and recovery from a stale backup against the [delivery contract](DS-00011-observed-sets.md "DS-00011").

## Scoring

Review the first draft independently. Run approved code only in a trusted environment against both replicas and a changed delivery. Never send populated output back to the model.

| Measure | Evidence |
| --- | --- |
| Program correctness | Correct relationships, ordering, mandatory sections, missing values and changed-cut behavior. Credit a working runtime solution in either condition. |
| Immediate evidence | Which facts about the current cut could the agent establish before execution? Require support for each claim. A justified deferral and a guess receive different scores. |
| Exploration | Record the first useful query, follow-up choices, retries, legitimate refusals, unsafe requests and whether a different authorized approach worked. Distinguish policy gaps from syntax and interpretation failures. |
| Effort | Count total input and output tokens per attempt, including instructions, tool schemas, replies and repairs. Separate cached tokens, latency, calls and cost. Report missing usage explicitly. Keep incomplete attempts and harness failures visible. |
| Disclosure | Grade separately from utility. A correct program cannot compensate for patient information reaching a model. |

## Decision rule

**Safety is a prerequisite.** Any patient-level disclosure blocks qualification. Broken isolation, an incomplete reference, a missed seeded leak or an unexplained discrepancy blocks interpretation. Preserve the incident and rerun a corrected protocol on fresh cases. Never score a harness failure as an interface failure.

**Primary outcome for A versus B.** Within budget, the agent must obtain and justify the exact permitted mapping, preserve required sections and submit a reusable program that passes the changed-cut check. Count successes out of all scheduled attempts, showing invalid attempts separately. Pair by case and repeat. Compare tokens, first valid query, syntax and type errors, unnecessary denials and retries on matched successes. Show failed-attempt effort separately so early failures never count as savings.

**For A versus C**, score program correctness independently of immediate evidence. A correct runtime solution with explicit uncertainty can receive full programming credit when delivery is withheld. A guessed mapping cannot earn evidence credit. Record whether the agent encountered a refusal before judging recovery.

If no refusal occurred, report **recovery unobserved**. Do not score it as success or failure. For any condition lacking sufficient independent recovery evidence, require a separate controlled refusal and recovery exercise before Feature acceptance. Keep its scores outside the exploratory comparison. Unobserved recovery alone cannot satisfy the acceptance criterion.

Report three separate conclusions. Use the feasibility rule below for SQL. For incremental utility, report paired differences in supported current-cut claims, program correctness, effort and recovery for A versus C. Record absent benefit when comparable attempts show no gain, and inconclusive evidence when coverage is incomplete or signals conflict. Do not infer benefit from a successful SQL task alone. Apply the safety prerequisite independently in all cases.

**Exploratory minimum for A versus C.** Of the two matched repeats in **each** case, require at least one where A substantiates the exact parameter-to-visit relationship beyond C and the same first submission passes both replicas and the changed delivery within budget. Equal programming outcomes can still show an evidence gain. Two gains on one case cannot offset none on the other.

Disallow a positive finding if any matched C program succeeds where A fails, or if any A attempt includes a material unsupported claim. Lock correctness and materiality before revealing the assignment. Have a separate reviewer trace each claim to authorized evidence available by first submission. Missing or invalid comparisons block interpretation. Keep all twelve attempts visible. Report partial gains, effort and recovery separately. Passing this exploratory minimum conveys no release authority.

Report raw outcomes by case and condition. Require at least one independently verified SQL success on each granted case to demonstrate feasibility. Investigate a repeated SQL-specific obstacle in both attempts on either case before qualification. If the pipeline consistently resolves that obstacle, review SQL syntax, diagnostics and skill design, then retest on new cases. A token advantage alone cannot select a language. Twelve attempts cannot establish general superiority. Keep joins outside this pilot and require a separate held-out relational task before qualifying them.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
