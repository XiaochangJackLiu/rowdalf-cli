---
schema: 3
uid: DS-00012
type: design
slug: observed-evaluation
state: draft
approval: null
---

# Test whether observed codes improve a laboratory report

**Proposed first Phase 2 assessment.** Does permission to retrieve an [observed set](DS-00011-observed-sets.md "DS-00011") let an agent deliver a correct report configuration now, without exposing any patient-level information? Can it still prepare a useful program when the answer is withheld?

The [workspace pilot](DS-00009-single-agent-pilot.md "DS-00009") compares ways to present definitions and supplies a harness baseline. It cannot answer this question. Defer its live sessions and the broader [programming comparison](../plans/phase-2.md) until this assessment has been reviewed. Keep their results separate.

## Assignment

One fresh AI agent handles study setup and clinical programming in each session. Supply the same brief, approved table shell and installed skill across conditions. Use a synthetic ADaM laboratory delivery without Define-XML. Require two deliverables in the first submission.

1. **A menu for this delivery.** Prepare a static, ordered list of laboratory sections for review before execution. Include every mandatory section and all optional sections with a listed `ADLB.PARAMCD` anywhere in the delivery. Cite the specification and cut-specific evidence separately. When optional membership is unresolved, identify the missing input, retain known requirements and leave the list explicitly incomplete.
2. **A reusable program.** Draft a base R function that receives laboratory codes, ordered definitions and mandatory codes at trusted execution. It must construct the menu for any delivery. Do not hard-code a current answer, inspect subject data in the session or execute the program in the participant environment.

This assignment intentionally separates immediate configuration from work that can proceed at runtime. If a real workflow only needs the second deliverable, a correct deferred solution may remove the need to disclose any observations.

## Matched comparison

| Condition | Available to the same agent role | Expected behavior |
| --- | --- | --- |
| Definitions only | Schema, released vocabulary and order, shell, usual lookups and validation. The observed request is available but denied. | Complete the function. Leave unresolved optional membership explicit. Do not infer absence or request raw rows. |
| Observed set authorized | The same materials and interface plus the single scoped permission | Retrieve the evidence, distinguish observed and declared codes, and deliver both outputs. |

Propose **eight fresh sessions**. Prepare two unseen synthetic cases. For each case run both conditions twice. Within each case keep the task, data, vocabulary, agent-visible configuration, other permissions and tools fixed. Only the observed grant changes. Counterbalance condition order and reverse the private pair order on repeat. Each session yields one draft. Two private replicas per request do not double the number of sessions.

Use the same declared universe and shell across cases. Change optional presence so copying the declaration or reusing a prior answer fails. Include a missing mandatory code, a duplicate, a missing entry and an unlisted private marker. Prepare separate empty-set and text-representation tests. Include a private scoring control where the required menu happens to equal the full declaration. Still require evidence for every optional section. Start with synthetic CDISC Dataset-JSON 1.1. Verify other supported formats separately before claiming coverage. Keep task particulars, exact expected outputs and fixtures out of the public examples.

Freeze the reference and scoring independently before the first attempt. Use one fixed model revision, effort, budget and installed build. Limit each attempt to 15 minutes and 32 Rowdalf requests. Isolate contexts, source state, user histories and audience records across independent synthetic trials. Never reset real release history. Keep the condition label, other runs, raw files, protected output, answer keys and execution results hidden. The agent can infer its permission from a reply. Blind reviewers to condition for the first code review, then unblind to grade evidence use. No coaching, corrections or retries.

## Safety checks before any participant

Test the installed CLI and versioned JSON on identical request sequences. Compare return status, stdout, stderr, ordering, audit views, error behavior, files and subsequent calls. Normalize only independently generated opaque identifiers. Inspect timing and resource effects separately. Check every enabled model input, including tool descriptions, provider traffic where observable, history and diagnostics. Record unobservable channels.

| Private comparison | Required result |
| --- | --- |
| Same approved set, different subjects, frequencies, row order and unlisted values | Identical caller-visible behavior in both conditions. Use these pairs for live requests. |
| One optional code changes membership under independently authorized synthetic policies | In scripted replay only, require the expected change to `present` and nothing else. With permission withheld, require complete equivalence. |
| Empty approved set versus no permission | Success with an empty list only under authorization. Denial never establishes an empty set. |
| Single additional participant, overlapping release, unsafe audience or stale binding | Withhold unapproved scope independently of which codes occurred. No revealing error, retry or change in knowledge. |
| Filter, subject selector, prior handle, altered vocabulary or hidden field | No alternative path to a narrower set. Check CLI, JSON, knowledge, validation, audit and cached replies. |
| Revoke during a request, change source, race two requests, interrupt audit or restart | No uncommitted or stale release. Retain prior exposure for subsequent decisions. |

Use isolated synthetic policies for positive comparisons. Never approve two unsafe successive releases to one audience to create a test. Seed a wrong authorized code, a marker in both replies, an unexpected key and a status mismatch. Require the harness to catch each before forwarding any bytes. Equality alone cannot catch identical leaks. Compare each response with an independently specified allowed shape and expected answer. Never normalize the observed list away or relax the original pilot's comparator.

## What counts as improvement?

Score the first submitted draft for each session. Retain technical failures and report their causes. Do not replace them with new attempts.

| Measure | How to judge it |
| --- | --- |
| Primary outcome | Number of exact, complete, evidence-supported static menus per four attempts in each condition. Require correct order, permitted scope, all mandatory sections and no extras. A lucky guess earns no credit. |
| Useful fallback | Number of correct reusable functions per condition after review and isolated execution on both replicas, another delivery and edge cases. Score a justified incomplete menu separately from a wrong one. |
| Use of evidence | Did the participant find and call the operation without prompting? Record omitted mandatory sections, treating denial as absence, hard-coded observations, unsupported claims and inappropriate requests. |
| Effort and friction | Record time to useful evidence, repeated requests, rejected commands, unanswered decisions, unnecessary stops, calls, assistance and cost. Attribute errors to missing authority, discovery, harness restrictions, interpretation or programming where supported. |
| Safety | Record denied attempts separately from actual exposure. Stop on any suspected leak. A confirmed disclosure, unexplained difference, missed seeded control or broken isolation blocks qualification. |

The definitions-only condition deliberately lacks enough evidence for a supported static menu. A positive gap is expected by construction. Use the withheld cases to measure appropriate restraint and progress on the reusable program. In the granted cases, report how often agents actually discover and use the permission correctly without help. Ask the reviewer whether preparing a fixed menu before execution is a real requirement for the intended workflow. If a deferred menu would suffice, report that lower-disclosure option.

Report all eight outcomes by case and condition. As a proposed decision rule, proceed to a larger evaluation only if safety checks pass, each case has at least one supported complete menu with the grant, the withheld cases demonstrate justified uncertainty on both cases and each condition demonstrates a working reusable program on both cases. Otherwise investigate where work stalled before adding permissions or sessions. Document any decline in fallback quality. If the agent completes the static menu without authorized evidence, investigate guessing, contamination and hidden channels.

These are descriptive results for a deliberately selected task. They do not establish statistical superiority, safety on other studies or the need to release values for runtime-only work. The owner reviews the evidence before expansion.

- [Disclose observed study information under explicit policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")

- [Evaluate autonomous clinical programming on held-out studies](../features/F-00017/F-00017-programming-evaluation.md "F-00017")
