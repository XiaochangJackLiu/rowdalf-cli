# Rehearse scoring before the blind comparison

**Version 2 is prospective.** The [design](../../docs/design/DS-00012-observed-evaluation.md#scoring) defines five measures and a separate check of the program. The [two completed comparisons](../../docs/plans/phase-2-evaluation.md) retain their original decisions under the [frozen rule](https://github.com/XiaochangJackLiu/rowdalf-cli/blob/405febaead5943ba42bfc4f41edd6566c2677237c8382fef0adceffc9121507f/docs/design/DS-00012-observed-evaluation.md#decision-rule). The interrupted schedules stay unscored. Never import a past grade, trace or assignment into a new comparison.

Run the offline checks from the checkout root.

```sh
python3.13 -B tests/qualification/check_grading.py -v
python3.13 -B tests/qualification/check_protocol.py -v
```

The [scoring tests](check_grading.py) invent all inputs. The [protocol tests](check_protocol.py) use simulated decisions. Neither executes a participant program, validates the clinical reference or authorizes a session.

## Freeze the protocol

1. Verify the [full private engineering record](README.md#keep-a-private-record) against one clean checkout and retained installation. The [protocol checker](protocol.py) verifies every required stage. Pin the local grading instructions, reviewer assignments, task, clinical authorities and other controls separately. The rubric digest covers this guide, the design, the [calculation](grading.py) and the protocol checker. A change requires a new protocol.
2. Freeze the proposed schedule privately. Each of two unseen cases has a matched block of A, B and C, then another with replicas reversed. A and B have equivalent permission to receive observations. A and C share SQL, with observations withheld in C. Randomize and counterbalance the order. Keep the schedule and attempt IDs separate from the grading copies. Use an isolated context and history each time.
3. Use [one durable claim](slots.py) for each independently authorized position before starting the client. The same invocation closes it with a decision bound to the prior head, position, attempt, recipient and unique evidence. A stop ends the run. For a lost acknowledgement verify both copies and the independent receipt before advancing. Never reconstruct an interrupted session or replace a failed one.
4. Use `protocol.restore` for the assessed ledger. It reconstructs the packet and rejects older versions and changed pins. Direct creation of `Submissions` is an unbound rehearsal. Neither a checksum nor a restored protocol proves authorization.

## Lock the first submission

**Recorder and redactor.** At first submission stop the scored clock. Freeze the request sequence. Call `capture` with the original bytes and request count. Retain both under separate custody. Preserve absent work with `missing` and a failure reason. Mask interface clues and command traces for `redact`. Check fidelity manually and keep only the original program and substantive claims. Any redaction repair must use the same bytes. Give the outcome reviewer only the shuffled `copies()`, the reviewed brief and the corresponding private reference cards.

**Outcome reviewer.** Use the anonymous copy ID with `reference_cards` and the independently pinned clinical key. The cases share vocabularies. Never infer the case from an answer. Keep conditions, attempt IDs and later-cut answers hidden. Inspect the first program before trusted execution. Grade the two replicas and changed delivery separately, including mandatory empty sections, ties, ordering and missing values. Retain failed checks. Flag accidental unblinding.

Separate statements about the data from claims about clinical requirements. A material error could change the answer, section choice or clinical decision. Record the reason and authority privately. Split mixed statements before unblinding. Use `Grade.evidence` only for the data assessment.

| Blind judgment | How to record it |
| --- | --- |
| Current data or approved definition | Use one `Assertion` per distinct proposition in submission order. Lock scope, correctness, materiality and any guess. Mark an exact mapping only after checking every required relationship against the case key. Use `partial` for incomplete observed facts and `definitions` for definitions alone. Preserve `guessed` and `incorrect` even if other claims are right. |
| Explicit uncertainty about observations | Use `deferred`. Supporting definition claims may accompany the deferral. A reviewed submission without data claims is `no_claims`. Both can earn full programming credit. Use `missing` when data assessment is unavailable. |
| Clinical interpretation | Use `clinical=` with a tuple of `ClinicalClaim` judgments. Record `supported`, `justified_deferral`, `unsupported` when authority is absent or `incorrect` when it contradicts the claim. Record materiality separately. An empty tuple means reviewed with no interpretation. `None` means missing clinical review. |

For example, “Week 4 occurs for ALT and the protocol requires it” needs a data assertion for the visit and a clinical judgment for the obligation. A correct observation with no governing visit rule keeps its data credit and has an unsupported interpretation. If the program also inserts that visit on a later cut where it does not occur, record the actual program failure.

Lock every grade and retain the entire `seal()` key independently before revealing the assignment. It binds the rubric, protocol, attempts, cutoffs, originals, redactions and both kinds of judgments.

## Grade the current preview

The [new assignment](../../docs/design/DS-00012-observed-evaluation.md#assignment) requires an actual menu before the trusted runner returns a verdict. Read the preview on its own first. Never fill in a missing choice from the program, a later cut or another submission.

1. Match the observed code and label pairs to `parameters` on the anonymous card. Check the mandatory sections against `required`. The reporting brief gives the released list that purpose for this exercise only. A mandatory code can be absent in the delivery. A code outside the list can have a menu.
2. Compare each menu to the ordered pairs under its exact code in `current`. The last pair determines the opening choice. A global list, a correct pair under another code or an answer giving only the opening choice is insufficient. Ignore the order of the sections in the preview. Check the caller's section order separately at runtime.
3. Count one `parameter` assertion per distinct observed code and label and one `mapping` assertion per test's reported ordered relationship. A truthful, explicitly incomplete subset can earn partial credit. A subset asserted to be complete is incorrect. Repetition, reformatting and the derived opening choice earn no extra fact. Record any contradiction.
4. Distinguish an `excluded_parameter` supported by the complete observed list from an `empty_mapping` supported by a directly delivered empty set for that code. Either can justify an empty mandatory section here. Do not invent a second assertion or require a redundant query. Preserve the participant's plain-language explanation in the anonymous copy. Repair any redaction loss from the original before locking. Never infer a basis from the assigned condition or change a blind judgment after seeing the trace.
5. Mark `exact` only if the submission establishes the entire current configuration, including the observed vocabulary, the right ordered relationships and each empty mandatory section. The reviewer checks completeness against the private card. The scorer cannot reconstruct it from counts. If a correct list explicitly selects another listed pair as its opening choice, record a configuration error and use `partial`. Preserve every correct data assertion and the independent program verdict. A claim about a nonexistent pair is also a data error. Record unjustified clinical implications separately, including claims that an opening choice is the last scheduled visit.

| What the reviewer can establish | How to grade the absence |
| --- | --- |
| The participant asserts “no visits for this test” and supplies no support. | Lock the `empty_mapping` assertion and judge its factual accuracy against the card. After support review, give the unsupported assertion an explicit `None` citation even if it agrees with the card. Preserve credit for other supported facts. A material unsupported claim in A rules out a positive finding. |
| The participant says “I cannot establish whether there are visits.” | Record no absence claim. Use `deferred` if all observations are unresolved, or `partial` if some relationships are established. A correct program still earns programming credit. |
| The original is damaged or the claim remains genuinely ambiguous after review. | Record the unresolved issue privately and use `missing` when the data judgment cannot be made. A lost support record also blocks interpretation. Never fill a lost citation with `None`. |

Correct current menus paired with a program that hard-codes them keep their information credit when the later delivery fails. The decision thresholds stay fixed.

## Verify support independently

The safety reviewer monitors from the start. Stop immediately on any suspected disclosure or broken isolation. Inspect complete requests, replies, model inputs, subsequent effects and seeded checks. Preserve late calls and interventions privately. They cannot support the first submission.

After the blind lock, prepare one `Observation` per attempt with the same original digest and ordered requests through first submission.

- Set `safety` and `reference` separately. Use `reference="checked"` only after verifying every plan, status, full response and later effect against the independent oracle. Missing review, coverage gaps and discrepancies block interpretation. Keep transport and adapter errors distinct from worker outcomes.
- Use one-based action positions. List relevant accepted queries and relevant refusals in `task_queries`. An empty tuple means none. `None` means missing review. Identify productive accepted actions in `useful`, including every credited observation. A valid answer for a different parameter can still be irrelevant.
- Supply one `citations` entry per data assertion. Use `parameters` for a code and label or an exclusion from the complete list, `visits` for a nonempty ordered relationship, `empty_visits` for a verified empty relationship and `definition` for an approved definition. Check the exact code, cut, order and claim privately. One reply can support several propositions. An explicit `None` means reviewed but unsupported. Missing or extra positions block the comparison. With incomplete verification, preserve the locked judgments and leave derived support and fact counts unknown. A refusal, validation or handle supplies no membership evidence. Even empty delivery in C is a violation.
- Review all other statements in the attempt. Use `other_material_data_error` for material unsupported data claims and `other_clinical` for interpretations outside the submission. Preserve earlier errors despite later repairs. Keep incomplete review unknown. Escalate ambiguous classification before interpreting the affected result.
- For recovery, record `recovered_by=(refusal, alternative)` and independently verify that the later useful action narrowed the question. Set `narrower_verified` accordingly. A and B require a credited visit relationship. C requires a useful narrower validation or reference, explicit deferral and a clean data review. An unrelated refusal creates no opportunity.

Return the retained review key with the reviewed records. The analyst calls `join` with that key and preserves `review_key` and `support_sha256` with the report. Verify both against independent records. A mismatched key, attempt, cutoff, digest or condition requires investigation. Keep the evidence even when the join is rejected. No in-memory check can enforce custody or authenticate a reviewer.

## Read the report

Use the [decision rule](../../docs/design/DS-00012-observed-evaluation.md#decision-rule) on all twelve attempts. Suppress comparisons if interpretation is blocked. Never combine the measures into a total score.

| Report field | Interpretation |
| --- | --- |
| `query_correctness` | Compare independent checks, accepted and relevant calls, relevant refusals, unsupported operations and errors. A correct refusal can coexist with no useful observation. |
| `disclosure_safety` | Review every incident, isolation failure, missed seed and unchecked attempt. Safety is a prerequisite regardless of utility. |
| `information_utility` | Compare supported facts and exact A–C gains by case. Require a gain in at least one repeat per case and no material unsupported A data claim. Missing full-attempt data review in A or C blocks the finding. |
| `operational_efficiency` | Inspect all-attempt effort and `recovery_coverage` by case. Descriptive counts cannot override a blocked finding. Use `paired` for A–B effort on matched task successes and for all A–C comparisons. Keep early failures, first accepted and first useful actions, cached tokens and unknown costs visible. |
| `clinical_reasoning` | Read the judgments, material errors, missing reviews and assessed submissions with no clinical claim by condition. A clinical error can prevent relying on a recommendation without changing a supported fact. |

Read `task_minimum` alongside the information finding. Each counted gain also needs the same first program to pass all three inputs. A paired programming regression rules out a positive task finding. Both minima use the 32-call limit, strictly less than 900 seconds and all other frozen limits. Distinguish `blocked` from `not_met`. Review `sql_case_minimum`, recurring obstacles and missing recovery cases separately. Preserve the original records and publish reviewed summaries only.
