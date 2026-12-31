# Phase 2 design review before implementation

**Historical assessment.** PR Review closed the four integration findings at `953a0a5`. The [implementation plan](phase-2.md) and [installed evidence](phase-2-checks.md) track subsequent work. Deployment and the blind evaluation still require independent checks.

**Keep [PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7) in draft.** PR Review assessed the public documents at [`c0b82ee`](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/c0b82ee85b0f69fb085550489e5c289ce52ac456e160c50898139f367639dac1). The reviewer found four issues that block integration of observed answers and six gaps in the query contract and qualification plan. None requires reversing the [three owner approvals](phase-2.md#approved-designs).

The tables below record the questions raised in review and proposed answers for discussion. They do not change an approved document, authorize implementation or permit a participant to see observations. The [qualification record](phase-2-checks.md) tracks actual evidence.

## Which protection claim are we testing?

Review the [proposed protection boundary](../design/DS-00014-query-result-risks.md#proposed-protection-boundary) before choosing controls. Separate baseline cases from stress tests that grant the recipient outside participant information. For example, observing a visit disappear is possible under the baseline. Attributing it to a named participant based on a private withdrawal roster requires more knowledge.

| Review category | What to demonstrate |
| --- | --- |
| [Must prevent](../design/DS-00014-query-result-risks.md#must-prevent) | Direct rows, identifiers, targeted answers and established attribution remain unavailable, including through diagnostics. |
| [Should mitigate](../design/DS-00014-query-result-risks.md#should-mitigate) | Show the specific inferences the safeguards detect and where assessment becomes uncertain. Keep mandatory checks in force. |
| [Outside the protection guarantee](../design/DS-00014-query-result-risks.md#outside-the-protection-guarantee) | Identify deployment responsibilities and external knowledge that the product cannot control. Enforce known restrictions. |

The [sentinel ALT case](../design/DS-00014-query-result-risks.md#the-same-alt-query-under-two-protocols) tests the baseline on an approved question shape. The protocol alone can make a visit attributable. Specify how study policy communicates that restriction before authorizing the mapping.

**Decision still open.** The owner favors baseline A for the product claim. The approved audience history, review and risk rules still apply. A proposal to narrow any of them must identify the affected scenarios, lost protection and replacement checks before owner review.

## Four decisions before integrating observed answers

### 1. Which questions qualify?

The [decision](../decisions/D-00003-controlled-observations.md) permits two relationships. The [SQL grammar](../design/DS-00013-query-engine.md#query-capabilities) can express many more. For the pilot, compare the complete typed plan against the following cases before optimization. Require an explicit values request, one bound ADLB cut and a complete result.

| Requested observation | Proposed pilot treatment |
| --- | --- |
| Distinct `PARAMCD, PARAM` without predicates, ordered by code then label | Eligible for discovery |
| Distinct `AVISIT, AVISITN` with one equality on `PARAMCD`, ordered by number then label | Eligible for follow-up under the continuity rule below |
| Whitespace, SQL keyword case or omitted sort keys that produce exactly the same resolved order | Treat identically. Preserve exact identifiers, literal types and values. |
| A single column, reordered projection, different resolved order, unfiltered visits, extra or repeated predicate, inherited restriction or reference as input | Withhold observed values. Test protected computation separately. |
| Other datasets, subject targeting, partial answers or counts | Outside the exception. Keep ADAE contributor checks private. |

**Required evidence.** The query designer and policy reviewer should agree on allowed and denied examples for both interfaces, including a projected-away filter. An eligible shape still needs the [risk decision](../design/DS-00015-disclosure-risk-matrix.md) for computation and again for delivery.

### 2. How do two independent calls stay on the same cut?

**Input provenance.** An agent can supply a parameter code learned from a specification, a human or another tool. The earlier proposal to require a prior successful discovery is withdrawn. Knowing a literal creates no grant. Govern the operation and every observable outcome, including absence. The approved two relationships still limit the pilot. Broader queries such as multi-code membership and numeric existence checks require separate review.

**Proposed continuity rule.** Bind the authenticated conversation privately to the caller, audience, study family, immutable cut, policy and role revisions on the first request, even if it supplies a code directly. Preserve that binding on retries and across restart. Never silently switch a delayed request to the latest cut. After invalidation require a fresh authorized binding. Keep earlier disclosures in the audience history even when an acknowledgement was lost. Use an approved logical cut label for citation.

**Required evidence.** Test a direct `ALT` question and the same question after discovery under equivalent grants and relevant history. Replace cut A with B while retaining the code list. Have the same caller ask about B, then submit a delayed A follow-up. It must never answer from B. Repeat across aliases, restart and policy changes. Check the [Week 6 difference](../patient-disclosure.md#start-with-the-approved-adlb-example) in both directions. A new conversation cannot clear prior disclosures.

### 3. Which facts are safe for this audience?

The [five disclosure checks](../patient-disclosure.md) distinguish what can be measured from what a recipient can infer. The [consolidated policy design](../design/DS-00016-variable-classification.md) uses three independent attributes, `identifier`, `patient_specific` and `quasi_identifier`. Organizations control uses at the variable level. The design direction is to assess combinations dynamically, without requiring an operator list per variable or an exhaustive list of combinations. This does not relax the approved relationship checks. Keep study-specific restrictions such as blinding in organizational policy.

Use [synthetic ADLB policy v1](../design/DS-00016-variable-classification.md#synthetic-adlb-policy-v1) and its [independent expected outcomes](../design/DS-00016-variable-classification.md#independent-expected-outcomes) as the design baseline. The [sentinel discovery regression](../design/DS-00016-variable-classification.md#sentinel-discovery-regression) covers both questions. The [ADAE tutorial policy](../defining-risk.md) remains separate. Clinical and disclosure reviewers must independently verify the assumptions for any actual qualification inputs.

| Policy input | Evidence to verify against the fixture |
| --- | --- |
| Content and provenance | Verify that `PARAMCD` and `PARAM` describe approved test codes and labels, and `AVISIT` and numeric `AVISITN` describe approved visit labels and positions. Require trusted provenance for each field. A matching name cannot establish safe contents. |
| Audience and context | Document who can combine answers, accessible definitions, earlier releases and outside knowledge. Assess the complete schedule reconstructed by asking about every parameter, including whether it reveals a sensitive cohort. |
| Missingness, absence and support | Specify permitted missing cells, absent visits and empty sets separately. Define which tuples require verified distinct contributors and why. Withhold any class lacking required evidence. Never import a numerical threshold from the ADAE example. |
| Response behavior | Approve observable outcomes, including changes in availability, refusal and timing. If an unverified label could change success to denial and expose a protected fact, restrict the entire affected class on both variants. Never silently remove a tuple. |

**Required evidence.** Annotate private positive and negative fixtures with the expected query decision, result decision and permissible transcript. Include an unseen eligible code, one unverified label, missing visit positions, a sensitive relationship and unsafe absence. The policy must classify the use without preloading the expected answers.

### 4. Who can recover a failed delivery?

The [delivery contract](../design/DS-00011-observed-sets.md#durable-decisions-and-recovery) requires one serialized history. Before integrating a controller, the architecture and deployment reviewers need to agree on the following responsibilities.

| Failure or ambiguity | Proposed boundary | Verification |
| --- | --- | --- |
| Another CLI route bypasses history | The trusted adapter binds the authenticated principal, audience and durable submission ID. Route related disclosures through the same controller or disable them. | Try two users, aliases and alternate entry points in both orders. Include a refusal. |
| Workspace, audit and ledger disagree | Workspace state determines current grants. The protected ledger owns reservations, decisions, approval use and release evidence. The operational journal alone cannot authorize recovery. | Interrupt before and after each durable transition. Block payloads on failed commits and preserve spent approvals. |
| Stale restore or abandoned worker | Deployment maintains an independent monotonic checkpoint. Propose advancing it after each durable decision and before external effect. A recovery operator must exclude the former writer and reconcile both stores before reopening. | Restore older copies independently, race an old worker with its replacement and interrupt checkpoint advancement. A mismatch or uncertain writer blocks delivery. |
| Revocation or client disconnect races with output | Recheck authority through handoff. Treat committed bytes as potentially seen. Never replay a payload after reconnect. | Revoke before reservation, approval, commit and output. Compare a transport retry with a deliberate new submission after restart. |

## Six gaps to close at the relevant stage

| When | Question and proposed disposition | Evidence or document |
| --- | --- | --- |
| Before designing review continuation | How can a held answer reach its recipient? Keep participant delivery automatic only. Exercise single-use human review privately over an authenticated, still-connected channel. A timeout, disconnection, denial or changed history ends that attempt. No agent polling or later resend. | Distinguish authorized continuation from duplicate retry. Verify approval invalidation after another observable outcome, including a duplicate refusal. |
| Before fixing the v2 contract | What does validation mean for values and references? How does a child preserve parent semantics? | Review the [operation table](../design/DS-00013-query-engine.md#validation-and-refinement) and error precedence against both adapters. |
| Before milestone acceptance | Which tutorial and assessment count? | Use the [evidence map](phase-2-checks.md#milestone-evidence-map). Preserve independent operator obligations and existing workspace regressions. |
| Before freezing the study | What does greater access buy? | Report SQL feasibility, incremental utility and disclosure safety independently. Record inconclusive or absent benefit. The owner sets the utility requirement for wider use before protocol freeze and the first session. |
| Before scoring recovery | What if the agent never receives a denial? | Mark recovery unobserved. Require a separate controlled exercise wherever recovery evidence is missing for acceptance. Do not force denial into the exploratory comparison. |
| Before scheduling sessions | Can the independent reference evaluate every supported request? | Freeze its domain, revision and known limits separately from the candidate. Follow the [evaluation protocol](../design/DS-00012-observed-evaluation.md#independent-reference-coverage). |

## Risks that span several decisions

| Risk | Mitigation and required check |
| --- | --- |
| A safe-looking answer completes a protected relationship | Compare overlapping questions across users, aliases and cuts in both orders. Include previous denials in the independent assessment. |
| A limit or cancellation reveals data size | Budget decoding, support sets, sorting and output. Test each limit and one beyond with high cardinality and cancellation. Compare observable failures on paired variants. |
| Readers disagree about an apparently identical value | Compare documented decoded values. Test leading zeros, factors, nulls, empty JSON text and [SAS blanks decoded as missing](../metadata-assessment.md). Record expected differences explicitly. |
| The participant learns the answer from the harness | Inspect prompts, examples, installed files, accessible tools and model inputs independently. Give both interfaces equivalent syntax help using unrelated examples. Seed an identical leak in both replicas. |
| Fresh handles hide an incorrect replay | Normalize only verified opaque identifiers. Compare parentage, retry identity, expiry, revocation and later effects across restart. |

## What can wait

| Decision | Revisit when | Current boundary |
| --- | --- | --- |
| Parser, execution backend and numerical limits | Native fixtures and independent expected results are available, before planner integration | Compare correctness and bounded failure before speed. |
| Extra predicates, grouped counts and partial suppression | Repeated legitimate needs justify a separate review | Keep the SQL subset narrow and answers complete. |
| Multi-dataset delivery | Single-dataset qualification passes and a held-out relational case is ready | Compare join semantics privately. No visible join results. |
| Path registration and shared knowledge | [The later milestone](../milestones/M-00002-source-knowledge.md) is scheduled | Use existing managed bindings. |
| Distributed history | A deployment cannot fit one trusted controller | Withhold observations outside the supported audience. |
| Wider deployment and publication | Safety and utility are assessed, then an exact candidate is qualified | Require separate owner authorization for broader use and the [release decision](../decisions/D-00001-separate-publication.md). |

**Return to the owner** before expanding either question, enabling additional observed relationships, exposing private activation outcomes, adding a visible review channel, relaxing history or replay controls, releasing partial answers or dropping mandatory qualification checks. Technical choices inside the approved boundary require documented evidence.
