# Phase 2 qualification record

**Private installed checks in progress. No independent participant sessions.** See [PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7), the [plan](phase-2.md) and the [workspace walkthrough](../legacy/organization.md). These development builds leave the published preview unchanged.

## What the evidence covers

### Synthetic query inputs

At [e1afced](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/e1afcedf2fdf802a50e052ff1d337a2ea50f844270b8e545a78262bafa2765e1), `cargo test --locked --lib query_inputs` on Apple Silicon macOS checked all ten [synthetic ADLB and ADAE files](../../tests/fixtures/query/README.md). The readers agreed on the reference values and row order for RDS, SAS7BDAT, XPT v5 and v8, and CDISC Dataset-JSON 1.1. The independent [review vectors](../../tests/query_oracle/README.md) include 88 pilot decisions, 14 engine cases, eight join diagnostics and nine policy cases. The five checks in `python3 -B tests/query_oracle/check_oracle.py` verified the reference and caught all eight seeded discrepancies. These checks establish the worked examples only. Keep the unseen fixtures and reference separate.

### Query and policy checks

The [native comparison](phase-2-backend.md) measured four Rust adapters across five representations on Ubuntu and Apple Silicon. It records the selected execution path, limitations and independent Python join checks. Joins remain disabled.

At [4a14875](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/4a1487524eff70eb2bd54348ff9dc2bcc90d4fbc9cb2107f3fee2033be352919), `cargo test --offline --locked --workspace` passed 75 tests locally on Apple Silicon with three optional suites ignored. The [engine controls](../../src/gateway/v2/tests/native.rs) check 14 independent examples and all eight join refusals, including error class and scan counts. The [policy probes](../../src/gateway/v2/tests/native/rules.rs) parse the design TOML, exercise source restrictions and check nine independent dimension and routing examples. The [matrix examples](../../tests/disclosure_matrix.rs) use the [same decision code](../../src/gateway/v2/risk.rs). These arithmetic tests alone cannot establish end-to-end authority or delivery.

PR Review identified three ways a correct-looking answer could be unsafe. The typed plan now retains its original member and limits. The resolver binds the complete request, including validation and reference identity. A values route cannot use the reference-only decision. Tests also check whole-answer withholding for a single unsupported term, higher findings after a scan and a protected relationship known before execution.

### Installed controller on Apple Silicon

The [hosted rehearsal at 43f8bcd](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52942225018) passed on Ubuntu 24.04 and macOS 15. The shorter hosted run generates variations only in Dataset-JSON and checks the five fixed example representations. The [controller walkthrough](phase-2-controller.md) distinguishes the private installation from the published preview.

For the extended run I used a clean local checkout of [ec6c6a3](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/ec6c6a37a92735672c003c99808974dda3f877d110a633370c0b2f33d75941d8) and the [full release-mode procedure](../../tests/qualification/README.md) with all five representations. The pinned policy was `adlb-synthetic-1` with separate negative, clinical role, review and adverse-event variants. The installed worker digest was `86213475374e4f0901722218b177ac61857e83496a5b4168ace9d9f047aff34e`. The installation copied the existing workspace skill `084524b3db769d04ea83b0a547cde59d66664967f14e95140aa928197021e88a`. This run did not exercise a participant skill or any model.

| Check | Passed on that installation |
| --- | --- |
| [Handoff and state](../../tests/qualification/controls.py) | 18 tests including concurrent single-use approvals for both stages, missing checkpoint, member replacement, revocation, failed handoff and interruption. The terminology test separated an unused declared code from an observed undeclared one. |
| [ADLB](../../tests/qualification/compare.py) | 88 public cases × two interfaces × five representations. All 880 status, exact wire and decision comparisons matched. |
| [Subsequent questions](../../tests/qualification/sequences.py) | 52 histories and 494 calls per representation, 2,470 calls overall. All eight seeded corruptions were detected, including a common leak on both sides. |
| [ADAE](../../tests/qualification/events.py) | 37 cases, 54 steps per interface and representation, 540 steps overall. The [independent support reference](../../tests/query_oracle/ADAE.md) includes repeated events, incomplete keys, arm filters, changed cuts, empty replies and unsupported terms. This exercise cannot release ADAE to a participant. |
| [Role activation and references](../../tests/qualification/roles.py) | Nine scenarios and 228 calls per representation, 1,140 overall. The private domain test changed one final cell. Neither the conforming nor the failing source enabled the role. |

The following medians in milliseconds time 88 calls per column and representation, from dispatch through process exit. They include signing, process startup and durable writes. The inputs mix approved and refused queries. The pipeline adapter ran before the timer. These are measurements of the test controller. They cannot establish syntax efficiency, constant-time execution or the absence of a timing channel.

| Representation | SQL | Pipeline |
| --- | ---: | ---: |
| Dataset-JSON | 95.8 | 100.1 |
| RDS | 104.8 | 102.3 |
| SAS7BDAT | 97.3 | 98.3 |
| XPT v5 | 99.1 | 100.1 |
| XPT v8 | 100.8 | 96.6 |

**Problems found during integration.** Missing XPT numbers and R missing reals could change a predicate or obscure a missing key. [The reader fix](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/3b953e426f5b8d7a2bbb02f19c4a812aabc63fef3e617b0c31d6105bfa7ccaa5) tests missing values in all five representations. PR Review found that a failed hold handoff could leave a resumable approval and a restored configuration could hide a witnessed revocation. A hold now requires confirmed receipt and a detected change can suspend the installation durably. Type hints also require prior clinical role checks.

PR Review separately wrote the [open-ended reference](../../tests/query_oracle/REFERENCE.md) from the approved contracts. Its original [independent revision](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/ed3e985883da7526feffae4104b9bfd09ae9272c8a4a9a265a6d76747e495181) passed 18 self-checks including 4,024 projection and ordering comparisons. Those checks alone do not establish installed agreement.

### Earlier workspace baseline

The [hosted run for f08cb20](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52750180161) passed documentation history, Ubuntu 24.04 and macOS 15. It exercised the workspace implementation. The three TOML examples in the workspace walkthrough matched the synthetic provisioner and passed the local two-study check. The current CLI still requires a workspace and contains clinical naming rules.

### What remains before qualification

| Pending evidence | Required comparison |
| --- | --- |
| Clinical query behavior | Let an agent choose an unfamiliar query. Check the complete answer, private plan and future reference state independently. Separate an evaluator gap from a product failure. |
| Disclosure and recovery | Complete the installed [preflight](../design/DS-00012-observed-evaluation.md#safety-before-live-sessions), including restricted parents, cross-cut races and trusted recovery. Exercise each reviewer stage without participant access. |
| Deployment | Verify the exact audience, inventory, authority, recipient, host isolation, installed materials and every model-bound channel. Obtain separate deployment authorization. |
| Independent use | Freeze the utility criterion, unseen cases and scoring. Review the first downstream program independently and execute it privately against a changed delivery. |

The [scope review](phase-2.md#design-review) keeps migration, package resolution and knowledge edits separate. Test each on the build that introduces it.

## Milestone evidence map

The [first milestone](../milestones/M-00001-controlled-queries.md) has three outstanding Features. Earlier demonstrations do not cover the proposed [pilot controls](phase-2-design-review.md). Keep the following evidence separate.

| Scope | Evidence still required | Insufficient on its own |
| --- | --- | --- |
| [F-00023 clinical queries](../features/F-00023/F-00023-observed-disclosure.md) | Installed plan and policy comparisons, authorized discovery and follow-up on one cut, negative and recovery cases, cross-format evidence | SQL examples or isolated matrix tests |
| [F-00012 tutorial](../features/F-00012/F-00012-study-tutorial.md) | Reproduce the four-dataset workspace tutorial and a separate governed ADLB exercise with a changed cut | Existing reference-only demonstration |
| [F-00017 agent assessment](../features/F-00017/F-00017-programming-evaluation.md) | Fresh participants, independent reference and assessment, separate SQL feasibility, incremental utility and disclosure conclusions. Require a separate controlled exercise for missing refusal recovery evidence. | Scripted rehearsals, parser benchmarks or a worked tutorial |
| [F-00014 onboarding](../features/F-00014/F-00014-study-onboarding.md), outside this milestone | Independent second operator reproduces setup and records undocumented help | Implementer rehearsal or AI participant setup |
| [F-00018 organization defaults](../features/F-00018/F-00018-organization-defaults.md), outside this milestone | A fresh participant performs setup and clinical programming in the same session | A provisioned query exercise without setup |

Preserve existing workspace behavior in regression checks. Keep the second-operator and combined setup assessments open under their own Features. Do not add them to the scored ADLB comparison.

## PR review regressions

The [review fix and extended regression](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/5320c76b01ae5eb164ca557ee8533595a7f80d2f4b0610d75491a67091671c9b) passed 60 tests locally on macOS with three specialized suites ignored. Formatting and strict Clippy passed. Fifteen tests exercise the synthetic risk examples only.

- **Policy rollback.** The two new regressions failed before the fix. A rejected older epoch used to return before opening the journal. A healthy journal now records a prepared and completed denial without dispatch. The newer authority survives both failed activation and an unavailable journal, including across workspaces. A broken journal stops ordinary delivery.
- **Version boundary.** The managed RDS regression permits an explicit v1 subject computation and its refinement only as opaque references. It rejects rows, relabeling a v1 request as version 2, an unrecognized grandparent recipe and reuse after revocation. That v1 regression predates the separate v2 planner. Keep both directions of handle import and inherited subject targeting in the installed controls.
- **Design approval recorded.** The [approval receipts](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/3924a645cfc5734d4d29a72e1e77dcced64b52428fdbe28272f795d03c201f54) cover the [two ADLB questions](../decisions/D-00003-controlled-observations.md) and the corresponding disclosure and risk designs. No deployment or qualification follows from those receipts.
- **Pilot gate.** The engineering checks above contribute evidence to the [independent preflight](../design/DS-00012-observed-evaluation.md#safety-before-live-sessions). Only a complete preflight and independent deployment authorization can open the participant route.

## Central policy and one agent

The [organization candidate](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/b007609c78e7590e49b11aaa5c040bc9972f6c849d19c39afb2d6c040975745e) passed the following local checks on Apple Silicon.

| Check | Result |
| --- | --- |
| Native release | 38 library and four integration tests passed. Formatting and strict Clippy passed. The ordinary suite skips three external-input tests. See the separate runs below. |
| [Organization tests](../../src/gateway/tests/managed/organization.rs) | Six tests covered native formats, reuse across studies, restricted refresh, policy withdrawal, rollback, malformed rules and separate permissions for a company-specific flag. |
| [Installed CLI and skill](../../.github/scripts/check_organization.py) | A shared policy enabled setup in two studies. A study override withheld the inherited code and treatment order. Direct project submission and a denied query failed as expected. |
| [Pilot preflight](../../tests/paired_tool.py) | Six scripted sessions of 14 calls passed across metadata, prose and structured evidence in both cut orders. Seeded failures were detected. Zero independent AI sessions have run. |
| [macOS probe](../../tests/mac_pilot.py) | Six tool requests passed. Both the caller and its child were denied read and append opens for each of 15 protected files, including the two central files. This covers only these processes and operations. |

The local executable SHA-256 was `1fb4c8e1eadc36b9f43759948dac153593ffa0c2c1ebd556a471e168f7ce63a9`. The matching skill SHA-256 was `084524b3db769d04ea83b0a547cde59d66664967f14e95140aa928197021e88a`. The macOS build remains experimental and unnotarized.

### Additional verification at [7c01517](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/7c01517a4f0c5e181536a2102457f8fe1a76b3ad4f627b969e3028bba440d41c)

All three additional suites passed separately. The CDISC check used ten pinned files. The Pharmaverse check covered 67 SDTM and 31 ADaM workspaces converted to RDS with webR 0.6.1. A trusted replay verified matching and empty selections, denied direct rows and denied both earlier handles after policy withdrawal. A separate scripted check exercised the JSON transport with 72 requests in six fresh processes, including stale-base recovery, withheld definitions and equivalent prose and structured evidence.

The [hosted run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52744315419) passed Ubuntu 24.04 and documentation history. GitHub cancelled the macOS job before assigning a runner. The local Apple Silicon rehearsal covered the installed CLI, skill and synthetic studies. Check the current PR for hosted results.

## Earlier managed assignment results

The following measurements and hashes refer to [817af92](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa).

| Check | Evidence | Limit |
| --- | --- | --- |
| Native builds | [Initial hosted run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50812903804) passed Ubuntu 24.04, macOS 15 and record history on the initial implementation. [Candidate run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50814114216) passed Ubuntu and record history with the updated skill and tests. Check the latest PR revision for final hosted results. | The workflow discards its packages. No release or signing claim. |
| Local Apple Silicon | 36 ordinary tests passed in release mode, including 11 [managed regressions](../../src/gateway/tests/managed.rs). Formatting and strict Clippy passed. | Three additional tests need external inputs. All three were exercised separately. |
| Clinical compatibility | The [pinned checks](../metadata-assessment.md#reproduce-the-clinical-checks) passed offline with cached Pharmaverse archives and CDISC file pairs. The trusted Phase 1 replay passed positive and empty RDS, Dataset-JSON with null and empty text, direct row denials and three post-revocation refusals. | Reader fidelity and manual reference replay. No real study authorization. |
| Installed CLI | The [scripted study check](../../.github/scripts/check_managed.py) exercised two pairs of synthetic studies. Each trace had 33 responses. Both comparisons matched after normalizing opaque handles. The runs took 0.44 to 0.75 seconds locally. | The first pair releases definitions. The second withholds them. Runs compare stdout, stderr and status. Timing is outside the equality claim. |
| Disclosure preflight | [Six scripted routes](../../tests/paired_tool.py) exercised metadata, prose and structured evidence in both cut orders. Each submitted 13 requests. Paired output and seeded mismatch, common marker and status controls passed. | Zero independent participant sessions in these counts. No inference cost or participant productivity measured. |
| macOS caller | The [sandbox probe](../../tests/mac_pilot.py) passed six live requests through the paired tool. A Bash process and its child read the installed skill. Each was denied read and append opens on 15 protected files covering configuration, audit, executable, registries, assignments and input files. | Covers only those processes, files and operations. Other tools, networked agents, IDEs, retrieval, memory, screenshots, metadata and side channels remain unqualified. |
| Operator rehearsal | The installed walkthrough passed for both assigned workspaces. Previewing a narrower candidate left the existing policy intact. Publication revoked an older handle and the new validation returned denied computation. | Rehearsed by the implementer. The current protocol assigns setup to the AI participant. |
| Downstream R | The tutorial selection passed a separate base R 4.6.0 check through webR 0.6.1. It preserved exact text codes, excluded missing flags, applied the declared treatment order, returned an empty selection when appropriate and rejected an unknown treatment. | This was a test of the documented function. No independent program or TLF was scored. |

Local package checks used the locked native build, a clean account, a fresh extraction and the same skill as the branch. The Apple Silicon executable had an ad hoc signature. Apple notarization remains open.

| Local artifact | SHA-256 |
| --- | --- |
| Temporary archive | `5b8ec08f5231081f3bc6784dc2f255439ce2e7e31754a2ec9468c9e92ff34230` |
| Executable | `86774ceb5801a5dda3155217eacc554245c23c1bc7fe9d3c3d82d7c01f9b9521` |
| Installed skill | `0493adcb89a611599a3c17d12eccfdb50b0ba7717c69e693ade415467b7ab261` |

### Format coverage

| Format | Managed activation, describe, reference and private review | Additional evidence |
| --- | --- | --- |
| RDS | ADSL | Paired installed ADAE, renamed field, Pharmaverse compatibility |
| SAS7BDAT | DM | Installed discovery and description |
| XPT v5 | DM | Installed TA structure with row delivery disabled |
| XPT v8 | DM | Existing manual native checks |
| CDISC Dataset-JSON 1.1 | ADAE | Paired ADSL, eight flag transitions, stale binding, private visit conflict, installed semantic lookup |

The paired checks vary synthetic observations. They do not cover every format and operation combination. No CSV input is used for the managed clinical fixtures.

## Pitfalls found and fixed

| Failure mode | Implementation and regression |
| --- | --- |
| A study could use a restored older policy after another study saw a newer one. | The account registry pins the latest combined security and clinical release. A two-workspace test checks rollback and same-version changes. This depends on protecting the registry itself. |
| A company-specific label could unintentionally authorize access, or a study override could retain a prior code. | Visibility, clinical release and computation are checked independently. An authorized override replaces the entire clinical rule. Tests check missing codes and denied computation. |
| Sequential registration could expose defaults or leave part of a proposal active. | [Managed activation](../../src/gateway/managed/mod.rs) commits all selected records and the activation snapshot together after audit preparation. A failed second member, interrupted log, simultaneous proposals and changed authority before delivery are tested. |
| A failed replacement or switching to manual mode could leave earlier access usable. | A separate increasing policy epoch survives a failed proposal. The registry rejects manual reuse and stale epochs. Reapplying the verified assignment at a new epoch replaces old grants. |
| A source replacement could retain its name or restore earlier bytes. | [Binding checks](../../src/gateway/managed/files.rs) compare path, file identity, change timestamp, content, member and schema. Ambiguous native files and redirected or multiply linked inputs are refused. An unchanged grant cannot authorize a changed schema. |
| Reusing a withdrawn code list version could silently change earlier conclusions. | Record each released domain digest by dataset, field and version. The reviewer sees conflicts before publication. Reusing a version for changed terms fails the entire transaction. |
| Private conflicts or hidden endpoints could influence lookup. | [Semantic lookup](../../src/gateway/managed/facts.rs) uses visible fields and approved definitions only. An inconsistent visit mapping changes the private review while the released suggestion stays identical. Both endpoints and all keys must be authorized for links. |
| Stopping a scan early could make partial statistics appear definitive. | [Private profiling](../../src/gateway/managed/profile.rs) discards incomplete summaries. Explicit assignments support a separate review candidate. Test proposed organization releases on a separate account. The public interface cannot request a private report. |
| Deferred execution could add polling and staging channels. | Managed access allows synchronous references and refinements only. Existing manual workspaces retain their separate controls. |

## Reproduce the checks

From a full checkout run the following. Use native process permissions for the worker lifetime tests. The optional clinical suites and persisted-query procedure are described in the [Phase 1 report](phase-1-checks.md).

```sh
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
docbokki check
docbokki check-merge origin/main
```

On a **fresh disposable account per command**, set `INSTALL` to an extracted candidate directory containing the verified CLI and skill. The scripts create an exclusive account directory and leave it for private inspection. Use Python 3.11 or later. Store manifests in a protected operator directory. Never run the test fixture provisioner on a study account.

```sh
python3 tests/paired_tool.py "$INSTALL" --rehearse --manifest "$PRIVATE/preflight.jsonl"
```

For the additional macOS check, use a second clean account.

```sh
python3 tests/mac_pilot.py "$INSTALL"
```

## Independent review handoff

**Required blind evaluation pending.** Follow the [exploratory assessment](../design/DS-00012-observed-evaluation.md). The proposed design shares a granted SQL condition between the interface and disclosure comparisons. Record matched first submissions, usage, repairs, independent scores and any loss of blinding. Results from single-query token counts and synthetic engine tests cannot qualify the interface.

Two cases share individual code lists and differ in the relationships among fields. Freeze independent expected answers for the permitted queries. Check equivalent private replicas against both each other and the independent reference. Compare results across cases only where the authorized answer should change.

The [workspace pilot](../design/DS-00009-single-agent-pilot.md) and [paired tool](../../tests/paired_tool.py) remain baseline checks. The existing tool blocks `query`. The installed candidate still needs restricted SQL and authorized distinct results. The comparison needs a matched pipeline adapter and a revised harness that accepts dynamic queries. A guard rejection cannot demonstrate Rowdalf enforcement.

Maintain the execution plan outside version control. Record the exact harness and model, settings, file locations, source hashes, session order, permissions, preflight evidence and stopping rules. Keep observer materials, local paths, answers and transcripts off the participant route. An unrestricted shell on the study host remains unqualified.

No independent AI sessions or held-out programming tasks have been scored. Keep the PR in draft pending evidence and owner review.
