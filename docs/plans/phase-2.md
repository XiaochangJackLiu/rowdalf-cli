# Phase 2 · Autonomous Study Understanding

**Planning draft · No implementation or evaluation results yet** · `phase/2-repeatable-adoption` → `main`

[Phase 1](phase-1.md) merged in [PR #6](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6). Keep one [phase branch and draft PR](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase) from the start of implementation through owner review. The [product brief](../product.md) defines the intended experience and privacy boundary.

## First demonstration

A programmer assigns a study without Define-XML. A fresh agent sets it up without manual configuration edits, finds an eligible population flag, verifies the approved treatment order and drafts a downstream selection. In a second workspace the code meaning is withheld. The agent identifies the missing evidence and requests clarification without exposing a hidden declaration or guessing from rows.

The [Phase 1 exercise](phase-1-checks.md#blind-programming-assessment) used two prepared responses and one R draft. This time the agent must choose its own requests through a restricted route to the installed CLI. Verify the entire route on synthetic material before connecting any model.

## Implementation order

1. **Establish authority first.** Specify the initial grant and [activation boundary](../decisions/D-00002-agent-managed-setup.md). Test that agent-controlled settings cannot broaden the trusted source roots, read policy credentials, enable administrative operations or publish observations. Keep raw profiles and the review interface inaccessible to the caller. Record host assumptions.
2. **Automate [study setup](../features/F-00014/F-00014-study-onboarding.md).** Start with an agent-managed `rowdalf.toml` project file and directory discovery inside approved locations. Treat discovery as a proposal. Show the operator the effective change before any new authority is granted. Route readable commands and existing JSON requests through the same authorization and response path.
3. **Build the [semantic view](../features/F-00016/F-00016-study-semantics.md).** A local deterministic profiler inspects structure, patterns, cardinality, missingness and candidate mappings. Reuse approved clinical vocabulary and organization rules where available. Test role lookup, versioned declarations, reference levels, ordering and unresolved evidence. Never use observed rarity, a column name or an agent suggestion as permission to disclose.
4. **Handle the next data cut.** Compare schemas and bindings privately, invalidate stale facts and recheck grants before delivery. Exercise a renamed flag, changed label, revised code meaning, unchanged header with different patients and a failed activation. Recover using a verified source and reviewed policy through a new revision. Old handles stay invalid.
5. **Teach and evaluate.** Extend the [study tutorial](../features/F-00012/F-00012-study-tutorial.md) and run the [independent assessment](../features/F-00017/F-00017-programming-evaluation.md). Complete the first demonstration before expanding the vocabulary or adding query operators. Document missing coverage.

## Proposed disclosure test cases

These examples describe review questions. They grant nothing by themselves. Vary only protected observations between paired inputs and compare caller-visible behavior for the same requests.

| Fields | Useful evidence when explicitly approved | Keep private |
| --- | --- | --- |
| `SAFFL`, `TRTEMFL` | Exact declared codes, source, version and scope | Observed flags, frequencies and which exclusions affected a person |
| `TRT01A`, `AESEV` | Reviewed treatment references and severity order | Actual assignments, present or missing categories |
| `AVISIT`, `PARAMCD` | Visit ordering field, approved parameter dictionary and code relationships | Realized visits, parameters available for a subject and private mapping conflicts |
| `AEDECOD`, `AETERM` | Approved distinction between coded and verbatim fields | Occurring terms, raw text and observed rankings |
| `COUNTRY`, `SITEID`, `AGE` | Permitted type, role or prespecified grouping | Participating locations inferred from subjects, observed ages, ranges and combinations |
| `USUBJID` | Approved linkage role and authorized endpoints | Identifier values, matched subjects and observed uniqueness |

Check that a user cannot learn a hidden link through search, a diagnostic, a suggestion or a count of candidates. Where existence must stay confidential, withhold both metadata and computation. Phase 1 permits a separate computation grant that can itself reveal existence.

## Blind evaluation proposal

Start with a disposable pilot to test the harness, cost and scoring. The proposed pilot has six sessions on a separate assignment. The full design has four assignments × two paired data variants × three evidence conditions × two fresh runs, or **48 agent sessions**. These figures are planning estimates. Freeze the scale, model settings, approved inputs, expected facts, clinical rules, task budget and scoring criteria before the held-out run.

| Assignment | Hidden test of correctness |
| --- | --- |
| Write ADSL and ADAE programs from SDTM | Distinguish available inputs from planned targets. Check partial dates, missing exposure and unresolved derivations. |
| Produce an adverse-event table and figure | Check actual versus planned treatment, repeated events, subjects without events, nested totals, ties and formatting. |
| Draft a patient listing and interactive app | Check approved fields, keys, filter behavior, order and exports in a trusted harness. Keep populated listings, screenshots and reactive state outside the agent workspace. |
| Revise a program after a new cut | Replace or withdraw a declaration. Check stale bindings, prior handles and the need to obtain new evidence. |

Use synthetic RDS, SAS7BDAT, XPT v5 and v8 and CDISC Dataset-JSON 1.1. Publish a matrix of actual coverage. Compare baseline metadata, baseline plus approved prose and baseline plus equivalent structured facts. Keep the last two conditions identical in information and permissions. Compare with independent programmers given the same tasks. Start with one R implementation per comparison. A second reporting stack can test portability separately.

For example, a safety table may require all eligible ADSL subjects in the denominator and distinct subjects with qualifying ADAE records in each row. In a trusted test, compare both a `tern` or `junco` layout and a `cards` workflow against the same independent reference if both are used. Bind the same event filter, population, treatment, coded term and ordering rules. [Pharmaverse examples](https://pharmaverse.github.io/examples/tlg/adverse_events.html) illustrate possible implementations. The study specification determines the answer.

## Review gate

- [ ] A second operator and a fresh agent reproduce the documented workflow with the exact installed skill and no routine hand edits. Record any assistance and authorized exceptions.
- [ ] Phase 1 regressions and paired disclosure checks pass. Inspect every enabled model input, including tool results, errors, memory and visual channels. Report timing and polling behavior separately. Any confirmed patient-level disclosure or unresolved difference blocks qualification.
- [ ] Report correct completions, unsupported assertions, justified deferrals, missing evidence and operator effort separately. A trusted evaluator checks program output. Do not combine utility and privacy in a single score.
- [ ] Document platform and [shell isolation](../features/F-00005/F-00005-shell-isolation.md) evidence separately. A restricted tool test alone cannot qualify a shell deployment. Record rollback results and the limits of each claim.
- [ ] Review the complete diff, required checks, decision status and deferrals with the owner. Leave the final merge to the owner.

## Decisions still open

| Question | Proposed starting point | Evidence needed |
| --- | --- | --- |
| Who supplies initial authority? | A deployment owner assigns source locations and a protected policy before the agent starts. | Demonstrate isolation of policy and private state from agent writes and reads of protected material. |
| How are defaults inherited? | Start with built-in rules, organization standards, study declarations and field exceptions. An override cannot silently widen the controlling policy. | Test conflicting rules and unknown fields. Show the reviewer which rule determined effective access. |
| Which definitions can transfer automatically? | Start with reviewed, versioned definitions bound to the same scope. Withhold ambiguous or changed mappings. | Test false matches, study overrides, stale definitions and revocation. |
| How should a human resolve a gap? | Request one decision and record its reviewed scope and provenance. | Confirm a second operator can correct or withdraw the decision without revealing private evidence. |
| How much structure helps? | Compare approved prose with structured facts before adding more concepts. | Measure correct completion, deferral and upkeep in the pilot. |

Defer [aggregation](../features/F-00010/F-00010-teae-by-arm.md), new operators without demonstrated need, interpretation of entire statistical analysis plans, and execution of arbitrary programs. The future access and execution gateway is a separate project.
