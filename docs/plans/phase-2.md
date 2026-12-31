# Phase 2 · Read-only clinical queries

**Scope review · 31 December 2026** · [Draft PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7) · `phase/2-repeatable-adoption` → `main`

An agent should be able to ask a new question about SDTM or ADaM, inspect a permitted result and use it to choose the next query. Policy governs the operations and what may reach a model. No patient-level information may enter a model. The [Query Engine Specification](../design/DS-00013-query-engine.md#query-capabilities) lists operations and their status. The [disclosure design](../design/DS-00011-observed-sets.md) governs computation and delivery. Restricted SQL is the primary agent interface.

**Recommendation.** Make the first milestone a sequence of real queries on a single clinical dataset. Discover parameter codes, use one returned code to find distinct visit and visit-number pairs, then order the pairs by visit number. The policy author need not know the codes or visits in advance. Keep previously approved definitions useful when available. The engine must also work without Define-XML or a knowledge package.

## What is already built?

| Existing implementation | Reuse and gap |
| --- | --- |
| [Request model](../../src/gateway/data.rs) and [readable commands](../../src/gateway/readable.rs) | Both reach the data protocol. A query requires one equality and a projection. Unfiltered distinct queries, ordered results and grouping are missing. |
| [Typed plan and handle ancestry](../../src/gateway/query.rs) | Reuse type checks, exact text, projection limits, caller binding and reauthorization of earlier filters. Preserve all dependencies when adding operators. |
| [Execution](../../src/gateway/tasks.rs) and [managed dispatch](../../src/gateway/managed/mod.rs) | Managed queries execute locally and return synchronous references. They cannot deliver distinct tuples today. The [manual row exception](../../src/gateway/source.rs) is restricted to authorized trial-design fields. Do not widen it to ship patient rows. |
| [Organization setup](../legacy/organization.md), [semantic facts](../../src/gateway/managed/facts.rs) and [audit](../../src/gateway/audit.rs) | Reuse the working configuration, schema, grants and audit path in regression tests. Today's computation and definition grants do not authorize observed output. |
| [Existing evaluator](../../tests/paired_tool.py) | Its allowlist excludes `query`. Its equal-reply check catches differences but can miss identical leaks. The old rehearsal cannot qualify this feature. |

## Design review

The product direction is settled. The milestone boundaries below are recommendations for owner review. Existing evidence and earlier approvals retain their original scope.

| Design area | Keep | Simplify, replace or defer |
| --- | --- | --- |
| [Workspace boundary](../architecture/A-00001-workspace-boundaries.md), [manual CLI](../architecture/A-00002-shell-agent-boundary.md), [handles](../terms/T-00001-query-handle.md) | Separate discovery, computation and disclosure. Preserve reference queries, compatibility and audit. | Keep workspaces as a supported input. Avoid another workspace enrollment system. Postpone new async delivery paths. |
| [Source architecture](../architecture/A-00003-source-architecture.md), [source identity](../features/F-00019/F-00019-source-registration.md), [data source](../terms/T-00002-data-source.md) | A directory identifies a source. Recheck identity, access, revision and freshness. Preserve the path-first direction and private UUIDs. | Exercise the first query through current bindings. Add path resolution to the same engine. A complete storage migration is independent of proving query behavior. |
| [Authority decision](../decisions/D-00002-agent-managed-setup.md), [activation](../design/DS-00006-configuration-authority.md), [central defaults](../design/DS-00007-organization-policy.md) | Global per-user policy sets a ceiling. Source rules may narrow it. Routine use is autonomous. Agents cannot expand grants. | Keep explicit proposals and three-file workspaces for compatibility. Avoid requiring project TOML, a second registration step or approval of each query. |
| [Disclosure policy](../design/DS-00004-disclosure-policy.md) and [observed information](../features/F-00023/F-00023-observed-disclosure.md) | Protect patient facts, deny by default, evaluate the complete request, account for combined releases and audit before delivery. | Replace the proposed `observe` endpoint, mandatory list of possible answers and one grant per exact question with [action-based policy](../design/DS-00011-observed-sets.md). Keep fixed lists and templates optional. |
| [Semantic inference](../design/DS-00005-semantic-inference.md) and [study meanings](../features/F-00016/F-00016-study-semantics.md) | Optional field roles, exact types, provenance and distinct declared versus observed evidence. Allow [conditional automatic role assignment](../design/DS-00011-observed-sets.md#conditional-automatic-role-assignment) under trusted, centrally approved rules. | No compulsory ontology, row profiling or inferred permissions. A definition lookup cannot answer a question about actual records. |
| [Knowledge API](../design/DS-00010-knowledge-api.md), [packages](../features/F-00020/F-00020-knowledge-packages.md) and [updates](../features/F-00021/F-00021-knowledge-updates.md) | Retain existing read-only explanations and source-specific clinical knowledge. Preserve the reasons and authority requirements for future updates. | Defer package distribution, nested includes, cross-source reuse, agent writes, conflict adjudication and persistence experiments. None is needed for a first flexible query. |
| [Summary review](../design/DS-00003-summary-review.md) and [basic aggregation](../features/F-00010/F-00010-teae-by-arm.md) | Grouping and counts are legitimate query operations. Retain tests for small groups, repeated queries and complementary results. | Stage grouped counts after distinct tuples. Defer a separate review queue. Withhold unsafe results. Do not embed a particular clinical table in the engine. |
| [Workspace pilot](../design/DS-00009-single-agent-pilot.md), [laboratory comparison](../design/DS-00012-observed-evaluation.md) and [agent assessment](../features/F-00017/F-00017-programming-evaluation.md) | One fresh AI participant, matched synthetic inputs, independent scoring, paired safety checks and measurement of friction. | Replace the predetermined menu lookup with an exploratory task. Retain the six scripted routes as a baseline. Defer the prose comparison, cross-session and 48-session studies. |
| [Tutorial](../features/F-00012/F-00012-study-tutorial.md) and [shell isolation](../features/F-00005/F-00005-shell-isolation.md) | Test the actual installed skill and CLI, including refusal and recovery. Verify host isolation before claiming protection for shell agents. | The sandbox and local harness are deployment and evaluation tools. They are not runtime dependencies of Rowdalf. |

### Outside the product boundary

- Writes to clinical datasets, unrestricted SQL execution, arbitrary functions, filesystem access through expressions and running user programs. Read-only queries may still require internal audit, registration and handle state.
- Operating-system access administration, protecting the agent's entire shell, credential management and the separate execution gateway.
- Clinical adjudication, automatic reconstruction of a missing SAP, complex statistics, dataset derivations and production of tables, listings, figures or apps. The agent may draft downstream code. A trusted environment runs it.
- Disclosure of patient-level facts by any route, including a unique combination, an identifying subset, free text or the difference between two answers.

Support for [multi-dataset queries](../design/DS-00013-query-engine.md#multi-dataset-queries) is required. Compare [DataFusion, Polars and DuckDB](../design/DS-00013-query-engine.md#execution-engine-comparison) in Phase 2. Test a one-to-many ADSL to ADAE join, missing keys, duplicate subjects, invalidated inputs and disclosure of relationships. Keep joins disabled in the first single-dataset milestone. The proposed SQL envelope and limits still need freezing. Additional predicates and basic aggregates remain open. Native builds, archive promotion and publication remain in their existing release process.

## Approved designs

The [accepted authority decision](../decisions/D-00002-agent-managed-setup.md) and [active disclosure policy](../design/DS-00004-disclosure-policy.md) still withhold observations. The [proposed exception](../decisions/D-00003-controlled-observations.md) is limited to ADLB parameter pairs and visit pairs by parameter. Keep every model-facing route closed to observations until the owner accepts that decision and activates the reviewed [delivery contract](../design/DS-00011-observed-sets.md) and [risk calculation](../design/DS-00015-disclosure-risk-matrix.md). Deployment authorization and installed preflight remain separate requirements.

Retain the approved [inference](../design/DS-00005-semantic-inference.md) and [activation](../design/DS-00006-configuration-authority.md) safeguards. Allow independent schema evidence for binding. Keep any additional permission that depends on private conformance unavailable on both passing and failing variants. Do not change these safeguards through a pilot setting.

## Implementation order

Track the [milestone](../milestones/M-00001-controlled-queries.md) in one draft PR. Each step needs evidence before its dependent step can pass. Private synthetic work may proceed while approval is pending.

1. **Fix the scope and expected answers.** Record the authority decisions above. Prepare matched synthetic ADLB and ADAE fixtures with an independent answer key, including a new code, missing values, repeated events, disallowed relationships, absence, changed cuts and revocation. Keep the key and protected variants outside every participant environment.
2. **Freeze the query contract.** Test the [proposed SQL envelope and reference boundary](../design/DS-00013-query-engine.md#protocol-and-references), typed equality, ordering, limits and failure semantics against the fixtures. Compare candidate engines with native inputs, resource measurements and the future join cases. Record the parser, backend and bounds before integrating. Keep the pipeline comparator in the experiment.
3. **Extend the existing planner and bind policy.** Give validation and execution one typed plan. Reauthorize ancestry and reject subject targeting in v2. Preserve v1 reference behavior and prohibit cross-version imports. Bind managed policy and role activation to trusted revisions. Implement audience-wide history, refusal recording, independent review and single-use approvals before delivery. Use one production implementation of the [risk calculation](../design/DS-00015-disclosure-risk-matrix.md). Replace the test model with production calls when available. Keep the independent oracle separate.
4. **Prove delivery and recovery privately.** Evaluate the complete candidate, including private contributor support for synthetic ADAE. Test overlapping releases, authority changes, audit failure and crashes around approval consumption and output. Require whole-result refusal where necessary. Do not enable joins, grouped counts, partial suppression, knowledge writes or a general review queue.
5. **Qualify the installation.** Ship the candidate into the isolated test environment with matching help, skill and tutorial. Compare the installed SQL and experimental adapters with each other and the independent oracle across RDS, SAS7BDAT, XPT v5/v8 and CDISC Dataset-JSON 1.1. Pass every [preflight control](../design/DS-00012-observed-evaluation.md#safety-before-live-sessions), including role activation, ADAE thresholds, review replay and seeded leaks. Verify the host boundary and all model-bound channels. Missing evidence blocks the pilot.
6. **Run the blind comparison and report.** Verify the approval receipts and deployment binding before any participant receives observations. Freeze the candidate, protocol and scoring, then run the comparison below. Report both contrasts and unresolved limits to the owner. Keep the final merge and any broader authorization separate.

## Required blind evaluation

Use the [matched comparison](../design/DS-00012-observed-evaluation.md#two-questions-three-conditions) before Phase 2 qualification. The proposed twelve sessions use two unseen laboratory cases. Compare restricted SQL to a compact pipeline with equal permissions. Compare SQL with and without authorized results separately. The pipeline exists for this experiment only. Prove equivalent plans and output controls first.

Keep cases, answer keys and the comparison out of the participant environment. Score anonymized first submissions before revealing assignments. Review safety independently. Record correct completion, supported claims, total tokens, retries, errors and limits. A parser benchmark or scripted rehearsal cannot satisfy this requirement.

## Review gate

- [ ] Record the exact owner approvals, deployment scope and mandatory preflight evidence before exposing observations.
- [ ] Review the [risk matrix](../design/DS-00015-disclosure-risk-matrix.md) and [evidence behind it](../disclosure-references.md). Verify the [organization calculation](../defining-risk.md#calculation-in-order), automatic limits, referral rules and private approval process. Test separate query and response decisions on the installed build.
- [ ] Review the [query and result risk catalog](../design/DS-00014-query-result-risks.md). Agree on protected facts, required evidence and unknown cases before deciding whether partial suppression is appropriate.
- [ ] Review the [engine contract](../design/DS-00013-query-engine.md), [disclosure controls](../design/DS-00011-observed-sets.md) and changes to prior decisions before enabling release.
- [ ] Demonstrate a new value and a filtered relationship without preloading the answer. Verify identical behavior for equivalent interfaces and deny attempts to isolate subjects.
- [ ] Pass existing setup, policy, metadata, definition, handle and native-reader checks. Recheck data, audit and permissions under replacement, restart and concurrent requests.
- [ ] Demonstrate that only authorized facts affect the response. Test denied and repeated queries, same-leak controls, errors, timing and secondary channels. Any confirmed patient disclosure blocks qualification.
- [ ] Complete the [blind evaluation](../design/DS-00012-observed-evaluation.md#decision-rule), report each comparison separately and resolve safety or repeated SQL failures.
- [ ] Record the exact candidate, skill, disclosure checks, fresh-agent outcomes and unresolved limits in the [qualification record](phase-2-checks.md). Keep [one phase PR](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase) and leave the final merge to the owner.
