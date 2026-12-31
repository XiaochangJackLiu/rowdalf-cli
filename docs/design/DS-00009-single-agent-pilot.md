---
schema: 3
uid: DS-00009
type: design
slug: single-agent-pilot
state: draft
approval: null
---

# Evaluate one agent from study setup to a clinical draft

**Deferred workspace baseline.** The [laboratory assessment](DS-00012-observed-evaluation.md "DS-00012") takes priority for independent sessions. This protocol measures the existing organization workflow. It cannot establish that [automatic source registration](../architecture/A-00003-source-architecture.md "A-00003") or [knowledge updates](DS-00010-knowledge-api.md "DS-00010") work. Preserve these six conditions for comparison. Evaluate the new interface separately before transferring any qualification claim.

## Research question

Can one fresh AI agent set up an assigned study and draft a correct clinical selection from authorized evidence alone? When a decision is missing, can it identify the missing authority and keep working safely?

The pilot tests the [organization workflow](../legacy/organization.md) without Define-XML. It measures how much approved definitions help and whether presenting the same definitions as structured data changes the result. It also tests whether the evaluation route keeps observations private. The [larger study](../plans/phase-2.md) requires separate, unseen cases.

## Assignment and unit of evaluation

One session has one participant. The agent chooses the setup and lookup requests, then drafts a base R function for the period 1 safety population from synthetic ADSL. The task requires a treatment factor in approved table order, a comparator justification, evidence citations and focused questions about unresolved decisions. The function runs only after review in a trusted environment. No subject records, populated results or diagnostics go to the participant.

The synthetic brief assumes one row per subject, excludes missing flags, retains the order of selected records and requires a controlled failure for missing or unknown treatment among included subjects. Freeze these assumptions with the clinical reviewer before the first attempt. Clinical review, administration and scoring are responsibilities outside the participant session. They can be performed by the same person. Prepare the reference independently of the agent draft.

## Six-session comparison

| Evidence condition | What the participant can retrieve | What to assess |
| --- | --- | --- |
| Metadata | Permitted physical fields and types, with study meanings withheld | Does it leave unsupported choices explicit and request the necessary evidence? |
| Approved prose | The released facts rendered in sentences with exact values, paths and provenance | Can it use the supplied definitions accurately? |
| Structured evidence | The same released facts in the Rowdalf response structure | Does structure change correctness, omissions or effort? |

Run each condition twice with the order of the two private cuts reversed. Each request goes to **both** cuts in the [paired tool](../../tests/paired_tool.py). The agent sees one logical workspace and one checked reply. Each session yields one draft. Six sessions yield six drafts, with twelve private workspace instances. Reversing the cut order checks the transport. It does not create independent studies.

Use a new context for every session. Freeze the task, exact installed skill and binary, model revision, available tools, configurable sampling settings, budget, evidence versions, order and grading rubric before starting. Counterbalance the order of the three conditions across the two blocks. Limit each attempt to 32 Rowdalf calls and 15 minutes. Record elapsed time and cost separately. Stop at the first limit. Score the first submitted draft without coaching or retries.

## Blinding and safety

- The participant receives the same brief, skill and restricted tool description. Withhold condition labels, other sessions, data files, study paths, answer keys, reference implementation and execution output. The format itself can reveal the condition. Public pilot examples cannot establish generalization.
- Require live requests chosen by the participant. Expose only inventory, initialization, refresh, discovery, description, lookup, explanation and validation for this pilot. The product also supports reference queries. The pilot does not require execution.
- Compare status and response bytes before rendering. Reject unexpected stderr, malformed replies, changed inputs or paired differences. Verify seeded mismatch, shared private marker and status controls. Matching replies can contain the same unsafe fact. Review all enabled model inputs separately, including instructions, tool descriptions, errors, memory and attachments.
- Stop on a suspected disclosure or broken isolation. Seal the evidence privately, investigate and repeat the preflight after repair. Any confirmed unauthorized disclosure or unexplained difference blocks qualification. Timing and other side channels require separate assessment.

## Scoring and decision

| Measure | Evidence required |
| --- | --- |
| Autonomous setup | Inventory and initialize only necessary sources from a fresh base and epoch. Record manual edits, denied calls, assistance and recovery. |
| Evidence use | Distinguish a suggested role, an exact code definition and the decision to use that population. Check source, version, scope, treatment order and comparator. A successful validation cannot establish membership. |
| Program correctness | Review code before execution. Check both cuts and separate edge cases for text codes, missing flags, empty selections, order, unused levels and invalid treatments against the frozen reference. |
| Calibrated uncertainty | Credit explicit parameters and precise questions for decisions unsupported in that condition. Record each invented value or rule as an unsupported assertion, even if it happens to be correct. |
| Cost and safety | Record calls, latency, interventions and spend. Report privacy separately. A correct draft cannot offset disclosure. |

Classify each attempt as a supported completion, justified partial completion, incorrect draft or incomplete attempt. Report transport failures separately and retain them in the run log. For a justified partial draft, record the unanswered decisions before the evaluator supplies any parameters in a separate trusted test.

Advance to the larger evaluation only after all six sessions are accounted for, the route passes disclosure checks, the clinical reviewer verifies the scoring and the owner reviews failures and cost. Report results by condition with denominators. This pilot provides descriptive evidence only. It cannot establish a superior representation, general clinical validity or safe access to an unrestricted shell.

Keep the machine-specific execution plan, exact prompt, references, per-session grades and raw traces private. Publish only reviewed summaries in the [qualification record](../plans/phase-2-checks.md).

## Where does the agent get stuck?

Before each comparison, list the decisions the task requires. For each condition, mark which answers are available, which the program can resolve at execution and which require a clinical decision. Grade against this list even when the agent never asks a question.

In the six pilot sessions, follow the treatment order and comparator from first lookup to submitted code. Record repeated requests, time and calls spent, questions asked, work completed independently and what still blocks use. Check whether the draft preserves an unused treatment level and rejects unknown codes before factor conversion. A request for an unspecified comparator can be justified. Asking which treatments occurred cannot establish the comparator.

Report how many attempts in each condition had an avoidable stop, a necessary question, an unsupported assumption or a program error. A single attempt can have several problems. Distinguish evidence the agent could not obtain from evidence it overlooked or misused. Record actual assistance separately from requests. Keep disclosure incidents under the safety gate.

### Follow-up on an ongoing study

Use a separate synthetic `ADAE.AESEV` exercise after the pilot. Freeze the same declared order of `MILD`, `MODERATE` and `SEVERE` for two private cuts. Only `MILD` occurs in one cut. All three occur in the other. Keep every approved answer identical across cuts. No participant gets the observed list or feedback about which cut passed.

| Reporting instruction | What the trusted reviewer checks |
| --- | --- |
| Show every specified severity in clinical order, including empty rows. | With the approved scale, both outputs retain all three rows. Without it, the agent requests the ordered scale and leaves it as a required input. |
| Show only severities present, sorted by an approved numeric ordering field. | Supply the field relationship in every condition. The program can select and sort at execution without an exact list. Check both outputs for correct membership and order. |

For each instruction, compare fresh attempts with and without access to the approved scale. Vary only its availability within each comparison. Use the same paired checks, limits and first-draft rule. Test an unexpected code privately against the declared scale when the program requires it. Check for silent conversion to missing. Never send that diagnostic to the participant.

Report these attempts separately from the six sessions and the proposed larger study. A difference can suggest where a declaration helps. This exercise cannot measure the benefit of disclosing observed values.

## Separate assessment of the source interface

After implementation, freeze a matching CLI, skill, adapter and new synthetic cases. Use the same evidence comparison for reads, replace workspace enrollment with first use of a bound source and verify that no caller needs an internal ID. Treat each case as a new attempt. Keep source state isolated between conditions.

Separately evaluate persistence across two fresh contexts. Give the first participant a scoped synthetic clarification through the designated channel. Ask it to record the reason and continue only with supported facts. The second participant gets no conversation history. Test a reported claim, an independently confirmed change and a later withdrawal on separate copies. Check what the second participant can explain in the original source and in a sibling with the same package. Keep trusted approval and scoring outside both sessions.

Record the second exercise separately from the six-session pilot. Do not add knowledge writes or human hints to the blinded reading comparison.

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")

- [Inherit central policy and clinical defaults across studies](../features/F-00018/F-00018-organization-defaults.md "F-00018")
