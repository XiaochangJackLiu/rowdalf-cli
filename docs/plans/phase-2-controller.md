# How the private query installation works

**Private engineering checks on synthetic fixtures.** The [release decision](../decisions/D-00003-controlled-observations.md) still requires separate deployment authority and independent preflight. The ordinary installed CLI, release installer and public skill remain on version 1. Neither a TOML edit nor a command-line flag can enable this exercise on the published binary.

## What gets installed

The [ADLB tutorial](phase-2-tutorial.md) exercises the same installation on two public practice cuts. It shows what a model could receive after a successful decision. This rehearsal has no model recipient.

Run the [rehearsal](../../tests/qualification/README.md) in a private directory. The [installer](../../tests/qualification/install.py) builds a separate executable with two disposable public verification keys and the digests of the generated example files. A comparison build pins a third key for supervised sessions and restricts it to four freshly generated synthetic ADLB members. The two later deliveries belong only to the trusted program check. The manifest identifies the source commit, checkout state, inputs, binary and skill. A new installation has new keys and therefore a different executable digest. Keep the supervisor, signing material, reference answers, operational journal and protected decision history away from participants. A copy of this worker alone cannot serve queries.

```mermaid
sequenceDiagram
    participant S as Test supervisor
    participant W as Installed worker
    participant H as Protected audience history
    participant A as Separate checkpoint
    S->>W: Signed enrollment or persisted submission
    W->>H: Lock and verify chain against checkpoint
    W->>W: Check source, authority, ancestry and typed plan
    W->>H: Record refusal or reserve eligible work
    H->>A: Confirm each history advance
    opt Eligible query with authority to compute
        W->>W: Scan and check complete candidate
        W->>S: Request protected combined-release finding
    end
    W->>W: Recheck authority and prepare operational audit
    W->>H: Commit outcome, evidence and any approval use
    H->>A: Confirm the final head
    W->>S: Recheck recipient and hand off exact bytes
```

The diagram summarizes the successful query path. A refusal before reservation has its own terminal record. Every worker invocation uses a fresh challenge on a private local socket. The supervisor checks the binary and workspace. The worker checks the signed response and its binding to this exchange. It has no public fallback, administrative route or standard output channel. The [driver](../../tests/qualification/driver.py) treats unexpected output as a failed check.

## What the worker trusts

- **Managed installation.** [Enrollment](../../src/gateway/v2/installed.rs) pins one account, managed workspace, authenticated principal, collection, dataset, schema, immutable cut, study family, audience, authority and expiry. It checks the existing three configuration files and the [managed source](../../src/gateway/managed/protected.rs). The organization query section can narrow the installation. An agent request cannot set these fields. A different UID, alias or cut never selects a fresh history.
- **Clinical evidence.** The trusted assertion covers the allowed transcript class, role declarations, exposure and linkage checks, support guarantees, absence, review availability and prior releases. The test supervisor supplies these facts explicitly. It does not discover them from a standard, a variable name or a sample of data. An explicit empty inventory is valid only for a new isolated synthetic exercise. The separate ADAE control can bind an earlier complete term release. It cannot reconstruct unknown external disclosures.
- **Recipient.** A transport submission has a fresh ID, exact request digest, conversation, recipient and deadline. The original connection must still exist. The authenticated conversation owns its handles. Reusing a submission ID cannot perform work again or retrieve an old response. Deliberately asking the same question with a new ID requires a new decision.
- **Separation.** The supervisor and reviewer have different keys. The rehearsal runs both under the test account. It cannot certify an independent reviewer, authenticate a real SCE user, prevent a privileged controller from resetting both history and checkpoint, or control other copies of a study. Keep those deployments closed until the independent authority establishes the full audience, earlier disclosures and isolation.

### Who can start a synthetic session

For [Stage 1](../design/DS-00012-observed-evaluation.md#two-assessments), trust the operator to run the agreed procedure. An independent reviewer checks the exact installation, completed controls, policy, cases, recipient, permitted outcomes, schedule, limits and expiry. The reviewer retains a separate record of the expected history head and confirms each proposed transition. A missing or ambiguous confirmation stops the comparison. A reviewer who knows the assignments cannot grade the anonymized outcomes blind.

The [controller](../../tests/qualification/slots.py) records one durable claim per position before launch. The [worker](../../src/gateway/v2/installed.rs) accepts only the assigned attempt and recipient under the separate supervisor key. It rejects rehearsal signatures, review exceptions and fault injection on that channel. On macOS the [comparison worker profile](../../tests/qualification/worker.sb) permits writes only to its own state and audit directories. Keep the participant in a separate sandbox. Neither can read the signing material, change the controller's checkpoint or authorize a new attempt.

The [protocol tests](../../tests/qualification/check_protocol.py) and [installed channel tests](../../tests/qualification/check_session.py) simulate the reviewer. Their successful records cannot start a participant. The actual recipient controller must independently verify the reviewed setup and the current transition. The threat model excludes a malicious operator with administrative control of the machine. Testing that broader boundary belongs to Stage 2.

## How each decision is made

The [planner](../../src/gateway/v2/engine.rs) checks the same normalized steps for validation and execution. The [policy resolver](../../src/gateway/v2/policy.rs) requires one grant for the whole operation. It rechecks inherited fields and predicates. A reference retains a protected recipe, the source, owner, expiry and earlier restrictions. The worker can recompute a parent only against the same authorized source. A list of declared codes supports validation. Only a separately authorized scan establishes what occurred.

The [risk calculation](../design/DS-00015-disclosure-risk-matrix.md) is implemented [once](../../src/gateway/v2/risk.rs). The [decision receipt](../../src/gateway/v2/receipt.rs) keeps the applicable checks, evidence, stage, floors, findings, scan start, completeness and result decision private. The [catalog](../design/DS-00014-query-result-risks.md) describes what can go wrong. A check identifier records an applicable question. It does not establish that every possible inference in that class can be detected.

### What remains true if disclosure assessment changes

The [private worker](../../src/gateway/v2/installed.rs) is the supervised process that runs a query. It checks the source, authority, attempt and recipient. Inside that process, the policy resolver combines the query and candidate evidence with a private finding from the supervisor. The risk calculation selects the action. The [controller](../../src/gateway/v2/controller.rs) records the decision and enforces it at handoff.

Consider a permitted request for one test's visits. Even if the complete answer passes every clinical check, changing the recipient or replacing the source must stop delivery. Conversely, a valid recipient and an approved computation give no right to receive a result that exposes a patient. Missing required evidence must keep that result withheld, including during review.

Keep the [worker tests](../../src/gateway/v2/installed/tests.rs) and [review and scan checks](../../src/gateway/v2/tests/native/dispatch.rs) when changing how evidence is produced. Validation and preflight rejection require no clinical scan. A post-scan refusal must protect the whole result. Resuming a held delivery cannot scan again. Keep suspension, audit confidentiality and the uniform public denial independent of the detector's internal representation. Test any new disclosure assessment against an independent clinical reference before claiming wider protection.

## Engine and disclosure contract review

This review compares [DS-00013](../design/DS-00013-query-engine.md#protocol-and-references) with [DS-00011](../design/DS-00011-observed-sets.md#check-both-the-request-and-the-answer) at [4101963](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/4101963dd178b0fce38d33db8d339b7803da3549cc665f982b7d940ede59cb06). The draft engine describes what a plan can express. The active disclosure contract, [risk calculation](../design/DS-00015-disclosure-risk-matrix.md#inputs-and-precedence) and [ADLB exception](../decisions/D-00003-controlled-observations.md) limit what can be computed and delivered.

| Boundary | Resolution in the synthetic installation | Evidence |
| --- | --- | --- |
| Authority and precedence | Both interfaces reach the same typed plan. The signed binding and current managed access apply first. A single grant must cover the expanded operation within source restrictions. A known prohibition blocks even with missing evidence. Neither a role nor an approved computation grants delivery. | [Policy binding](../../src/gateway/v2/policy.rs), [role intersections](../../tests/qualification/roles.py) and [decision cases](../../src/gateway/v2/tests/native/rules.rs) |
| Parent references | The default is an opaque reference. Resolve owner, expiry, source and every parent before planning. Keep earlier predicates and the last distinct key. Only retained fields remain usable. A v1 subject computation needs its existing explicit grant. All v2 modes prohibit direct and inherited targeting. No cross-version imports or upgrade from a reference to values. | [Compatibility](../../tests/qualification/legacy.py), [31 parent positions](../../tests/qualification/ancestors.py) and [distinct ancestry](../../src/gateway/v2/tests/native.rs) |
| Validation | The worker may decode the source to verify its identity and schema. It checks eligible structure and declared terminology without applying a predicate to patient records or issuing a handle. A validation result never confirms a match. The pilot also denies validation of an ineligible values route. | [Validation controls](../../tests/qualification/controls.py) and [paired requests](../../tests/qualification/check_paired.py) |
| Complete answers | The executor can bind several equalities. ADLB values admit only distinct parameter pairs or ordered visits for one parameter on the bound cut. Check required support before collapsing tuples. Assess the whole relationship, prior releases and absence. A permitted empty result retains its columns. No partial answer, implicit count or join. | [Native execution](../../src/gateway/v2/engine.rs), [installed comparisons](../../tests/qualification/compare.py) and the [separate ADAE control](../../tests/qualification/events.py) |
| Failures and recovery | Malformed syntax and unsupported operations have safe diagnostics. Only a visible, authorized type may receive a type correction. Missing and hidden fields look alike. A hold and a denial look alike. Failed scans and resource limits never mean zero matches. Commit before handoff and treat any committed answer as seen. | [Response mapping](../../src/gateway/v2/wire.rs), [limits](../../tests/qualification/limits.py) and [failure controls](../../tests/qualification/controls.py) |

The two contracts are compatible for this limited engineering exercise. DS-00013 remains a draft. The review grants no deployment authority. The [independent preflight](phase-2.md#review-gate) still needs evidence for the actual audience, host limits, review service and observable channels.

## Which risks the installation can check

Use the [catalog](../design/DS-00014-query-result-risks.md) for definitions and [DS-00015](../design/DS-00015-disclosure-risk-matrix.md) for the calculation. The following examples map the controls to the synthetic scope. A prerequisite the controller cannot verify closes the affected route. Rows marked **outside** have no enabled positive operation to qualify.

| Query | Permitted control | Refusal, missing evidence or limit |
| --- | --- | --- |
| Q01 · Read boundary | One named source or authorized reference | [Boundary checks](../../tests/qualification/check_paired.py) cover writes, external paths and multiple statements. There is no arbitrary SQL backend. |
| Q02 · Capability and type | Typed text code, exact numeric literal and ascending selected keys | [Grammar and binding](../../src/gateway/v2/tests/native.rs) distinguish an unsupported plan, a safe type diagnostic and a hidden or absent field. |
| Q03 · Record content | An authorized distinct parameter pair or opaque reference | No v2 row output, identifier list or measurement. The [compatibility test](../../tests/qualification/legacy.py) also denies row output in the granted v1 subject example. |
| Q04 · Targeting | Filter by an allowed parameter even when the agent supplies the code | A subject predicate blocks any protected mode. [Ancestry controls](../../tests/qualification/ancestors.py) inject it at every possible parent depth. Legacy references cannot cross versions. |
| Q05 · Field use | A declared and eligible flag may filter a protected computation | [Role tests](../../tests/qualification/roles.py) withhold projection, hidden sort dependencies, untrusted or conflicting bindings and narrower source restrictions. |
| Q06 · Combined scope | A single grant covers all steps, including any inherited filter | The same tests reject requests that combine two grants through a shared field. A new projection cannot revive a dropped dependency or erase a restriction. |
| Q07 · Linkage | **Outside.** Only a single member is enabled | [Eight join diagnostics](phase-2-backend.md) exercise future key and cardinality requirements. Every join remains unsupported. |
| Q08 · Requested evidence | Separately granted validation, reference and values routes | [The paired comparison](../../tests/qualification/paired.py) changes only the values grant in C. A declared or validated literal never confirms occurrence. |
| Q09 · Trust and freshness | The enrolled source and current authorized parent | [Failure controls](../../tests/qualification/controls.py) and [handoff checks](../../tests/qualification/fence.py) cover a replaced member, stale policy, missing continuity and revoked role. |
| Q10 · Combined questions | The entire reconstructible routine schedule has explicit coverage | [Protected pairs](../../tests/qualification/sequences.py) close the predictable sentinel, support and absence classes before either replica can reveal its status. |

| Result | Permitted control | Refusal, missing evidence or limit |
| --- | --- | --- |
| R01 · Content | A trusted declaration covers the complete label domain | [ADLB pairs](../../tests/query_oracle/README.md) withhold both variants when a label could contain unverified text. No semantic text detector is assumed. |
| R02 · Support | The [ADAE exercise](../../tests/query_oracle/ADAE.md) tests five and six verified contributors per term | Neither four contributors nor repeated events from one person pass. One unsupported term withholds the complete answer. Missing keys do not count as zero. |
| R03 · Combinations | A separate grant and review apply to the treatment subgroup | Recompute joint support after both predicates. A pooled result cannot attest to a subgroup. Arbitrary identifying combinations are outside this grant. |
| R04 · Shared sensitive facts | **Outside.** Event rows supply no population denominator | The controller has no general test of whether all people in a group share an attribute. The specific earlier-cut inference belongs to R06. |
| R05 · Absence and missingness | A complete empty visit set may be disclosed under an absence grant | [The tutorial](phase-2-tutorial.md) distinguishes an unused declared code from a denial. Unverified positions and disallowed absence do not yield an empty success. |
| R06 · Earlier answers | A fresh, isolated practice history or a trusted inventory | In the [earlier-cut control](../../tests/query_oracle/ADAE_ASSESSMENTS.md#clinical-conventions), earlier events cannot change. Only five known additions could contribute the new term. A minimum of five would identify all five as contributors. [Withhold it](../../src/gateway/v2/policy/events.rs) even though support passes. Unknown history, new aliases and changed cuts cannot start over. |
| R07 · Observable effects | [Paired checks](../../tests/qualification/check_paired.py) compare status, bytes, handle scope, lineage and subsequent state | Equal wrong replies also fail the independent comparison. Timing is measured separately. Independent host and provider-channel assessment remains open. |
| R08 · Unreliable evidence | A complete scan under a verified key and current authority | [Private assessments](../../tests/query_oracle/ADAE_ASSESSMENTS.md) and the [scan flag](../../tests/query_oracle/adae.py) distinguish no scan, an incomplete scan due to a missing key, insufficient support and authorized absence. A missing reference expectation stops evaluation. |
| R09 · Completeness | Exact complete tuple set, including the installed 10,000-pair control | [Boundary checks](../../tests/qualification/limits.py) reject the entire over-limit answer. No partial suppression, truncation or retry payload. |
| R10 · Release state | Confirmed history, current connected recipient and single-use review | [Continuity tests](../../tests/qualification/continuity.py) and [failure controls](../../tests/qualification/controls.py) check intervening success and refusal, lost acknowledgements, failed audit, concurrent review, revocation and stale restore. |

## Resource limits and private evidence

The [worker](../../src/gateway/v2/installed/process.rs) lowers its limit and checks existing use before loading history, then checks it against the managed policy before native decoding. On Linux it sets both [address-space limits](https://man7.org/linux/man-pages/man2/getrlimit.2.html), checks the mapped size and tests a refused allocation in a signed interruption control. The [supervisor](../../tests/qualification/watchdog.py) enforces the shorter worker deadline separately, including a stall inside native code or handoff.

On macOS the private worker [charges Rust allocations](../../src/gateway/v2/installed/process/heap.rs) against six eighths of the signed budget, including both buffers during a resize. It applies a separate [SQLite heap limit](https://www.sqlite.org/c3ref/hard_heap_limit64.html) of one eighth and checks peak resident memory against the entire budget. At 128 MiB the two ceilings are 96 and 16 MiB. The unassigned fraction cannot guarantee room for stacks, mappings, allocator overhead or other native libraries. Process-wide containment remains open for deployment.

When the signed interruption control encounters both allocation refusals, the worker completes a fixed audited denial. An infallible allocation can instead terminate the process. The [fatal-exit control](../../tests/qualification/limits.py) requires an outstanding reservation, no handoff and a durable block on retry and reconnect. No allocation failure may yield a partial result.

For Mac SAS7BDAT files up to 8 MiB the [reader](../../src/gateway/source/sas.rs) takes a bounded copy from the already-open file. It verifies identity, length, change time and the original digest before native parsing. This avoids a [concurrent descriptor failure](phase-2-checks.md#concurrent-sas-enrollment-on-macos). Source and working-memory policy still apply. The ordinary Linux path and larger legacy Mac inputs use verified descriptors. A failed copy ends the attempt.

The [installed comparison](../../tests/qualification/events.py) verifies a held candidate against independently derived terms even when review ends in a decline. It checks the exact digest during reconsideration, the absence of a second scan, which approval was consumed, the binding, the terminal status, the failure reason and the response digest. The [ADLB key](../../tests/query_oracle/PILOT_ASSESSMENTS.md) separately checks the complete-scan summary for each of the 88 fixed requests. Neither set of public examples supplies a held-out key.

Use the [protected evidence procedure](../../tests/qualification/README.md#keep-a-private-record) for verification. Keep the result of an aborted run. A newly authenticated worker that cannot initialize reports only a fixed stage name to the supervisor. A missing stage, unresolved dispatch or changed authority stops the rehearsal. Preserve the failing installation and private diagnostics under operator control for investigation when using a persistent environment. Never retry a failed enrollment as if it had succeeded.

## What happens on failure

1. The controller serializes decisions for one audience. It commits a reservation before private execution. The operational journal records a prepared event with digests and a broad category. The protected ledger contains the authoritative outcome, including refusals and the exact potential release. Protect both stores.
2. A review hold has the same visible reply as a denial. A live recipient must acknowledge the hold before a continuation is possible. A signed review binds one stage, submission and exact history head. A later decision, changed request, disconnected recipient or expired grant closes that continuation. Computation approval is spent with the execution reservation. Delivery approval is spent with the final commit.
3. An unexplained outstanding dispatch blocks further work. Only the [test supervisor](../../tests/qualification/controls.py) reconciles a known, deliberately injected interruption after verifying the source, configuration, ledger chain and checkpoint. Reconcile stranded reservations before later decisions. A committed response counts as seen even if output fails. Never replay its payload. On a mismatch, preserve both copies and the journal for independent reconciliation. Never initialize a new workspace to clear the problem.
4. A detected replacement or revocation can suspend the installation. A durable local marker covers loss of the supervisor acknowledgement. Restoring the file does not restore authority. This rehearsal has no automatic reset or live cut migration. A new cut needs its own authority and a verified account of all earlier releases.

For exact checks and remaining blockers see the [qualification record](phase-2-checks.md) and [blind evaluation design](../design/DS-00012-observed-evaluation.md).
