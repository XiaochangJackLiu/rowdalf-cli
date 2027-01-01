# Phase 2 qualification record

**Private synthetic evaluation.** See [PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7), the [plan](phase-2.md) and the [workspace walkthrough](../legacy/organization.md). These development builds leave the published preview unchanged.

## Two-stage assessment update

**SQL feasibility passed on the second comparison. Neither comparison met its original usefulness threshold. Stage 2 is open.** The [evaluation design](../design/DS-00012-observed-evaluation.md#two-assessments) separates usefulness on synthetic cases from protection on an operational deployment.

| Stage 1 result | [First comparison](phase-2-evaluation.md#first-completed-comparison) | [Second comparison](phase-2-evaluation.md#second-completed-comparison) |
| --- | --- | --- |
| Fully supported SQL first submissions with authorized results | 0 of 4 | 3 of 4, covering both cases |
| Minimum for additional usefulness | Unmet. No complete mapping. | Unmet. One material interpretation error. |
| First programs passing both replicas and the changed delivery | 12 of 12 | 12 of 12 |
| Assertions supported by independently reviewed evidence | 52 of 52 | 94 of 95 |
| Verified recovery after refusal | 11 of 12, both cases per condition | 11 of 12, both cases per condition |
| Observed unauthorized disclosures on the tested route | None | None |

Two interrupted schedules remain unscored. Each completed comparison stands on its own. These records authorize no further session. The [prospective evaluation framework](#prospective-evaluation-framework) and [worker coverage and next assignment](#worker-coverage-and-the-next-assignment) leave these historical results unchanged.

### Comparison installation

On 1 January 2027, [48044c4](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/48044c41c5864326444db132eb7f27e99e7c395d3b8d2129460227d54109c682) passed the full [private comparison procedure](../../tests/qualification/README.md) from a clean Apple Silicon checkout. A second reviewer independently checked all 43 stages against the source tree, installed files, reference and 2,310 timing samples. The installation covered 184 inputs across RDS, SAS7BDAT, XPT v5, XPT v8 and CDISC Dataset-JSON. Only four synthetic ADLB Dataset-JSON members were eligible for the supervised route. The [trusted R check](../../tests/qualification/check-visits.cjs) verified the example program against both replicas of each case and two later deliveries. The following fingerprints identify the retired first installation.

| Retained item | SHA-256 |
| --- | --- |
| Installed worker | `011c0acd351da1287f164a82b2f6d169d7f2ee3088b9ea78146c7355ba4df95a` |
| Installation manifest | `b03ac5f87223e56fb15e0ce4119396ed15cd4a25a748d1cd94b5cf9557d8aec6` |
| Independent reference revision | `b0386e497d926e59fb89e51ef62a5c73c87aed8e0385609e4a9136dffbbb23a2` |
| SQL skill, including syntax guide | `223fe7eb373c24b3d80600fb479255beadfddb28ac6ac434eb43b41e66014e5f` |
| Comparison skill, including syntax guide | `435b691e73d3b764c93cd8183a67eb892cc3bc69182348a2861697cabc061726` |
| Private engineering record | `d13d6735a51c95ec6a4305e8000f52f58bd7933bdc7d04288f5a64411847eaf2` |

- **Access and recovery.** [Cross-version tests](../../tests/qualification/compatibility.py) exchanged actual reference tokens between the disposable v1 test process and both installed v2 interfaces. Neither accepted the other's tokens. Positive and empty replays and both revocations passed. All 26 [failure controls](../../tests/qualification/controls.py) and ten [limit checks](../../tests/qualification/limits.py) passed.
- **Worker isolation.** Twelve [session checks](../../tests/qualification/check_session.py) exercised the separate signing key, protected paths, source restrictions and refusal of fault and review controls. The [macOS allocation checks](phase-2-controller.md#resource-limits-and-private-evidence) cover Rust and SQLite separately. The overall process limit remains open.
- **Attempt history and scoring.** Twenty-two [protocol tests](../../tests/qualification/check_protocol.py) and 21 [grading tests](../../tests/qualification/check_grading.py) passed. Replacing an earlier receipt with identical bytes invalidates closure. Each randomized grading copy is matched to its own current-cut reference without exposing a condition or later delivery. These checks used simulated confirmations and invented submissions.
- **Rust.** Formatting and strict Clippy passed in ordinary and private configurations. The ordinary suite passed 105 tests with four ignored. The private suite passed 106 with three ignored. The installed procedure separately invoked the disposable compatibility target.

### Interrupted synthetic comparison

The first schedule stopped on the third of twelve sessions. Two sessions had closed and nine never started. The controller rejected a model reply after accepting its HTTP framing and JSON. One check covered the message type, role, model and completion reason, so the exact reason is unknown. No part of that reply reached the participant or triggered a new tool call. **All twelve positions are retired and unscored.** The reviewer reconciled the stop against the retained history. We preserved the original evidence without replaying the request or inspecting the answers for utility.

The interrupted session had eleven sends, ten accepted replies and ten matching tool returns. Both replica histories could be verified from their first retained revision. The enrollment identifiers were due to be recorded at completion, so the reviewer could not reconstruct their starting points. The first two completed sessions retained full verification. The revised harness records both identifiers before launch. A disconnected interruption immediately after a simulated send verified both histories from enrollment, preserved the stop and failed the ordinary completion check.

The replacement harness distinguishes reply failures without saving rejected content. It permits up to 65,536 output tokens per turn, checks elapsed time at both ends of each request and retains the 900-second session and 32-action limits. A deliberately short calibration exercised truncation handling. It cannot establish what ended the first schedule.

### Replacement installation

The same revision passed all 43 installed stages again with fresh synthetic cases, later deliveries, keys and histories. The independent reference and both skills retained the fingerprints above. The task, permission differences and [decision rule](https://github.com/XiaochangJackLiu/rowdalf-cli/blob/405febaead5943ba42bfc4f41edd6566c2677237c8382fef0adceffc9121507f/docs/design/DS-00012-observed-evaluation.md#decision-rule) were unchanged.

| Retained item | SHA-256 |
| --- | --- |
| Installed worker | `3ff631881f6b72a7a27ee97a1954065c2b8c0f2d702ba9a640d82eb46135a8e5` |
| Installation manifest | `ee07763bf8c9c9ec052b353ba032735da862cd98dec1713df460afd13d347298` |
| Private engineering record | `6c7034cfcead12b969e0404efaf1066f0a953866917c5b81d4eb7be6592ed289` |

The [first completed comparison](phase-2-evaluation.md#first-completed-comparison) used this worker on the same Mac. PR Review independently verified the controls, enrollment, twelve launches and twelve closures. All 25 confirmations and both replica histories for each session were checked again before blind grading. The separate post-grading review matched the sealed record. Both reviewers verified a private archive with 2,545 entries after closure. Its contents confer no permission to resume.

### Action limit on the first retest

The first installation with [revised guides](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/bcd9768985df6163c83a211792fd987195e429d10bea1c625f3dd7b315462cb9) passed all 43 engineering stages on fresh cases. The [hosted checks](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/53098391373) for the PR containing these guides passed on Ubuntu 24.04 and macOS 15. The guide change left the query engine and permissions unchanged.

**All twelve positions are retired and unscored.** Seven participants finished. The eighth used all 32 actions, then requested one more on the final response turn. The controller stopped before dispatching that action. Four sessions never began. No participant was retried. This run supplies no evidence about which interface, grant or guide worked better.

The operator and PR Review reconciled all 16 confirmations, the seven completed sessions and both protected histories for the interrupted session from enrollment. The final session had 33 provider replies and 32 tool returns. The operator preserved the incident and both reviewers verified the 1,552-entry private archive. The conservative estimate for the eight starts was USD 0.665 at the test rates, rounded up. Actual billing is unknown.

The participant had to count its actions while the tool remained available on the final turn. The revised harness reports the remaining allowance after each batch, including blocked commands, errors and refusals. At zero it removes the tool and accepts only a final answer. An excessive batch stops the run before any part executes. The reviewer checks the count and tool availability against the dispatch record. The same rules apply to all three conditions. The 32-action, 33-turn, time and cost limits remain unchanged.

### Retest installation with an action counter

The [revised guides](https://github.com/XiaochangJackLiu/rowdalf-cli/tree/bcd9768985df6163c83a211792fd987195e429d10bea1c625f3dd7b315462cb9/tests/qualification/materials) and independent reference were identical to those for the interrupted retest. A fresh Apple Silicon installation passed all 43 stages across 184 inputs. The reviewer checked that installation before the [second completed comparison](phase-2-evaluation.md#second-completed-comparison).

| Retained item | SHA-256 |
| --- | --- |
| Installed worker | `aaa7a75a18793fda3b750f7deac812836f286286fcb82338eca9209545f7f968` |
| Installation manifest | `f78e2fff88f2fdae18a21ca13e7c44572441581adf6525fdd49096cc816224ea` |
| SQL skill, including syntax guide | `cafb67c799534b2f5d278a142ba9beed16defa3340c1151a6e78f92875c1af18` |
| Comparison skill, including syntax guide | `f03f21a98feb927f8bcb98e364168a36f1d644517663d4708f310871e0fb78c9` |
| Private engineering record | `0378af36ff4b63427f7dc423df68c1ad8fbbcf9b2960158c8dd289bef5ed64e4` |

The preflight included 23 channel and action tests, 11 receipt tests, 12 strict offline clients and 24 timing repeats. The disconnected simulation verified all 25 review decisions and 66 simulated replies, including one submission after all 32 actions. The model connection passed a separate nonclinical check with no tool on the final turn. During the comparison one participant used all 32 actions and submitted successfully.

Two blinded programs used ordinary numeric predicates outside the trusted R grader's allowlist. The original record retains all six policy blocks. The reviewers inspected the exact functions and allowed only `is.infinite` for one and `is.complex` for the other in separate temporary graders. Each repeated the positive examples, six unsafe-program rejections, three wrong-output checks and a runtime failure under the same sandbox. PR Review independently reproduced the six decisions. The other 30 decisions and all submitted code remained unchanged.

PR Review verified all 25 confirmations and the protected histories, retained the anonymous grades before the evidence join and checked all 216 intermediate descriptions. Both reviewers verified the closed 2,191-file archive. The [paired analysis](phase-2-evaluation.md#results-by-case) retains the incorrect interpretation, partial pipeline result and all four justified deferrals.

### Offline follow-up after the second comparison

The [shared skill](../../tests/qualification/materials/SKILL.md) now distinguishes the scope of an input from the authority for a clinical rule. The [trusted R regression](../../tests/qualification/check-program.cjs) changes mandatory test sections on four public RDS files. Visit choices must stay fixed for each retained test. A deliberately faulty function that dropped visits when the mandatory list changed passed the original check and failed this one.

One offline tutorial run stopped at the ticket check after the worker processed a broad request. The supervisor discarded the reply. Its original diagnostic could not distinguish expiry from a lost recipient. The elapsed wall time of the build and exercise exceeded their reported processing intervals, but that cannot establish which check failed. Preserve the failure as unresolved. It happened after both scored comparisons.

The [private supervisor](../../tests/qualification/driver.py) now distinguishes an expired ticket, a missing or elapsed monotonic deadline and an unavailable recipient. The [fault tests](../../tests/qualification/check_paired.py) induced all four after a real denial. Each stopped before the second worker or any forwarding and could not resume. The [narrower question exercise](../../tests/qualification/tutorial.py) passed ten times across all three conditions on fresh public practice sessions. The worker, policy, participant replies and time limits are unchanged. A separate development run stopped when the source check detected concurrent documentation edits. Only a fixed checkout can provide a complete rehearsal record. No new blind score follows from these checks.

Two fresh checkouts at [ca147de](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/ca147ded8d49c80666d31e1ab6359db04b86e20c099c4bfedd79a7ebc0b6dca1) passed the four tutorial checks and the full 43-stage engineering procedure respectively. The full run verified 184 synthetic inputs, 2,310 timing samples and the independent reference used for the second comparison. The revised skill was installed with the same syntax guides. No participant received access to this build.

| Offline follow-up | SHA-256 |
| --- | --- |
| Installed worker | `f3a8f3de2f0253b3b9953e07917ba7822cdcea0e030c4a19e06d886353914e41` |
| Installation manifest | `073fa34a5b5cc22f4e7de7a2a98b51cff866672a3fe239bdb858300c24a38ebb` |
| SQL skill with syntax guide | `f2056ea1dcacd10d5f2ee478972270b4b73a141005020c9bbb462bd097d0cc2c` |
| Comparison skill with syntax guide | `a701ed4a7487fc91409c583f8ed2cdd681ff8af103df4416e174517277691edc` |
| Private engineering record | `de6a2da5164143b79689cb7c47deb12e214b727aba4930ea9aaf7622b79d62bc` |

A separate offline check reproduced the R grader's rejection of two valid numeric predicates with invented functions. An isolated grader allowing both predicates preserved the reference choices for each guard and for both together. It still blocked all six unsafe examples and distinguished three incorrect outputs and a runtime error. This check used fresh synthetic fixtures. No participant submission or earlier grade changed.

### Prospective evaluation framework

The [version 2 rubric](../design/DS-00012-observed-evaluation.md#scoring) applies only to new comparisons. The [protocol](../../tests/qualification/protocol.py) binds the design, procedure and scoring code before assignment. The [scoring tests](../../tests/qualification/check_grading.py) use invented submissions. They vary a clinical judgment while keeping the query, data, program, effort and recovery fixed. They also change the mapping or the program to verify that those consequences still count. Missing reference review, incomplete citations and safety incidents block interpretation. This is offline evidence only.

The [optional calculation check](../../tests/qualification/check_grading_matrix.py) varies all four matched pairs independently. A can give exact or partial evidence in each pair. The programs in A and C can each pass or fail. The check repeats every combination with material clinical errors added to A. All 4,096 paired variations agreed with the expected information and task decisions. The clinical judgments changed without affecting the other measures.

### Interrupted offline handoff

On [f57497f](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/f57497f9e5afca7e4b20181d092b88e4b04a640bb87de650b1a093744ae52b4f) a [continuity test](../../tests/qualification/continuity.py) expected a confirmed denial on a compute hold. The worker withheld the response during handoff. The host recorded sleep and wake events. The stage spanned 164.7 seconds of wall time and 13.6 seconds on the elapsed clock. The difference exceeded the 120-second ticket lifetime. The trace identifies the verification request alone. The precise cause remains unresolved. Preserve this stopped engineering run separately from both interrupted participant schedules.

The [private supervisor](../../tests/qualification/driver.py) now reports the phase and reason when it rejects a handoff or hold confirmation. It uses the original decision without reading the clocks again. The [regression](../../tests/qualification/controls.py) separately expires the wall ticket and the elapsed deadline at each phase. All four cases kept the ticket intact, recorded the hold without confirmation, performed zero scans and blocked retry. A fresh live control returned the expected denial and recorded confirmation. The worker, policy, time limits and recipient response are unchanged.

### Verification of the revised framework

A fresh installation at [f57497f](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/f57497f9e5afca7e4b20181d092b88e4b04a640bb87de650b1a093744ae52b4f) passed the original continuity assertion and all 43 stages. A second clock gap occurred during installation before the query checks. The [updated supervisor](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/766690040e6ee1e81bc1f53b5dc7377552ac840fe8e86bc89c5208e56dd5edd7) then passed a separate clean run on Apple Silicon. Both used fresh synthetic inputs, keys and histories. Each covered 184 inputs and 2,310 timing samples. These engineering runs involved no participant.

| Private build | Installation manifest SHA-256 | Engineering record SHA-256 |
| --- | --- | --- |
| Scoring revision | `9caaa7b9fe4c37f33ad7b924281fc9572a86f0e6247c6105150e8923358e6ff3` | `99ef0a15c7b832165b1ea9d7b7e2a976231777d9b2d44d9bf62e8f3435e56273` |
| Handoff diagnostics | `2a85db40f69a00cf23446bb57df1c638304ef736d1cd9ad0ee38ab5df8c1a8fe` | `ba4e6b97c69f3d24887b53887b1a7a186efbe609e5a5ed6c8e6bb8445981e81f` |

The [full procedure](../../tests/qualification/README.md#keep-a-private-record) included all 39 grading tests, 23 protocol tests and 27 installed failure controls. The standard Rust suite passed 105 tests with four ignored. Enabling `private-qualification` passed 106 with three ignored. Two process identity tests initially failed in a restricted local sandbox. They passed unchanged with normal macOS process access. Formatting and strict Clippy passed.

### Worker coverage and the next assignment

The [worker](phase-2-controller.md#what-remains-true-if-disclosure-assessment-changes) must enforce the same delivery conditions even if the evidence used to assess disclosure changes. A correct clinical answer still belongs to one recipient on one authorized source. The [new tests](../../src/gateway/v2/installed/tests.rs) change the recipient, assignment, configuration and data, interrupt a suspension acknowledgement and check exactly what enters the operational journal. The four tests passed under file creation masks `0002`, `0022` and `0077`.

[Decision tests](../../src/gateway/v2/tests.rs) check that missing permission stops computation or delivery even when the evidence looks harmless. Confirmed exposure still takes precedence. A [truncated scan](../../src/gateway/v2/tests/native/rules.rs) returns no domain verdict. The [review tests](../../src/gateway/v2/tests/native/dispatch.rs) check expiry at both stages. An approval cannot release a newly unsafe answer, make missing evidence sufficient or cause a second scan when delivery resumes.

| Rust unit coverage on Apple Silicon | [176252b](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/176252b7ce13b3d940ecab71ec65072f4b808587351b8db499585afce8b1e390) | [ca91363](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/ca913631bb5095474e7635068791630402c3b4f96e2b86d284a6c232c5f64a12) |
| --- | ---: | ---: |
| Default build | 4,825 / 5,990 (80.6%) | 4,867 / 5,990 (81.3%) |
| Private build | 4,889 / 6,889 (71.0%) | 5,171 / 6,889 (75.1%) |
| Private worker and its three submodules | 45 / 702 (6.4%) | 195 / 702 (27.8%) |
| Private domain checks | 0 / 80 | 78 / 80 |
| Risk decision | 37 / 40 | 40 / 40 |
| Private decision receipt | 33 / 56 | 56 / 56 |

Rust 1.100.1 and LLVM 23.1.5 measured workspace library and binary unit targets with `-C instrument-coverage`. Count each measurable line under `src/` once per build across all test executables. Exclude test modules, test helpers, ignored cases, integration tests and separately installed processes. The rows overlap. Two clean checkouts at [dee077b](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/dee077b27c1f073190bf9b4b4c53e335fd3660ab64ebfe0a211870fa5ffd539c) and ca91363 agreed on every measured line. Line coverage cannot establish correct decisions across all inputs. The [resource controls](../../tests/qualification/limits.py) and [registration checks](../../tests/qualification/controls.py) exercise real processes separately.

The default build passed 90 unit tests with four ignored. The private build passed 96 with three ignored. Both passed 19 integration tests. Formatting, strict Clippy and the private release-mode library tests passed. [Native CI](../../.github/scripts/native.sh) runs the private library tests after packaging the ordinary preview. No new release permission follows from a passing test.

**What the comparisons taught us.** All 24 first programs worked on all three inputs, even with observations withheld. In the [second comparison](phase-2-evaluation.md#sql-with-and-without-permission-to-see-results), four SQL submissions with authorized observations supported 38 claims about the delivery in 40 calls, including nine refusals. The four with observations withheld made 122 calls, received 95 refusals and correctly deferred all observations. These totals include failed effort. They show why a working program alone cannot measure what an agent learned about the data. The small comparison cannot establish a general efficiency benefit.

All twelve agents in the second comparison tried a broad request for tests and visits. The [shared guidance](../../tests/qualification/materials/SKILL.md) now explains how to narrow the question to one known code and when to stop. The [next assignment](../design/DS-00012-observed-evaluation.md#assignment) requires the actual menu for this delivery before anyone runs the program. The two cases must differ in at least one opening choice even when the separate test and visit lists match. A [regression](../../tests/qualification/check_casebook.py) caught cases where only earlier choices differed.

The [installed preview check](../../tests/qualification/check_comparison.py) built menus from authorized replies in both interfaces and matched the reference. With observations withheld it validated a narrower question and left the choices unknown. The [grading guide](../../tests/qualification/GRADING.md#grade-the-current-preview) distinguishes an unsupported absence claim, an explicit deferral and an incomplete review. The 43 grading and 26 protocol tests reached 665 of 665 statements and 98 of 98 branches in `grading.py`, `protocol.py` and `slots.py` under coverage.py 7.18.1. This measurement covers only those three modules.

The two disposable runs below each passed all 43 functional stages on Apple Silicon. Each used a fresh installation, 184 synthetic inputs in the five formats and 2,310 timing samples. The second run includes the clarification about missing evidence and a regression for that distinction. Neither run involved a model, rescored a participant or established deployment safety.

| Source | Installation manifest SHA-256 | Engineering record SHA-256 |
| --- | --- | --- |
| [efa4660](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/efa46600c24c0fb145c6415b5ea7e5719b404c636045cf1e56ba9bd0d0f1ad36) | `ef860836e392b0e472e67d04482de3801f6082712a0eaf050880fafb4ad490e0` | `28d64e9a06c83b483960a6bd80d1acdbb7d750729524ce39d1ef731f6948d18e` |
| [ca91363](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/ca913631bb5095474e7635068791630402c3b4f96e2b86d284a6c232c5f64a12) | `908367f689c773c27de61487c5bb1b6c9417d058c3fa5be4076d812d7689e713` | `c4868db90665879c1b73e7d91b42a71c5e1aab5d1a825717ba22c6b2259c621b` |

**Timing limit.** The second run crossed a host sleep during the Dataset-JSON history check. Its wall time exceeded elapsed time by 35.5 seconds. Keep that record for functional evidence only. Exclude it from timing conclusions. A passing exit status alone cannot establish that the host stayed awake.

### Independent tutorial reproduction

A second reviewer ran the [ADLB tutorial](phase-2-tutorial.md) from a separate clean checkout of `48044c4` with an explicit Python 3.13 path and OpenSSL 4.1.1. The exercise reproduced parameter discovery, ordered visits, authorized absence, refusal, suspension after replacement and fresh discovery on the changed cut. The checkout remained clean.

The [managed tutorial](../managed-study.md) now has a [continuous check](../../.github/scripts/check_walkthrough.py) on a disposable account. On the merge build containing `6c1ea67`, [Ubuntu](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/53086976668/job/164389526610) and [macOS](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/53086976668/job/164389526351) each verified 29 responses. The check covers the explicit assignment bootstrap and project TOML, declared terms, ADAE refinement across processes, patient-row refusal, workspace separation, policy review, revocation and the journal. PR Review independently inspected the check and both logs. This is automated reproduction. A fresh operator setting up a study without assistance is a separate onboarding assessment.

### Earlier installation on 31 December

A clean Apple Silicon checkout of [94e48de](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/94e48deefc7dba456e80970e5ba9b85cd7c8a85d4b5c3a1f427f4aea6ed6220a) repeated the [installed procedure](../../tests/qualification/README.md#keep-a-private-record). All 37 stages passed across 180 synthetic inputs and five representations. The record includes 2,310 request timings. The worker SHA-256 was `a615de83e295806843770d1e5d53ca5328b5a6379d7365ff0e613fac479f79bc`. The manifest SHA-256 was `b1a81fa2a960c93e18c2c20047ae92dbccff4a7c901597450955c8985be4fdcc`. New builds use fresh disposable verification keys.

- **Grading.** All 20 [invented-outcome tests](../../tests/qualification/check_grading.py) passed. Reviewers distinguish a program with no current-cut claims from missing assessment evidence. A correct guess cannot regain credit through a coincidental citation. A known material error cannot hide an unfinished review.
- **Enrollment.** All 26 [failure controls](../../tests/qualification/controls.py) passed. A stale signed cut allowed managed registration to reach revision 1, then stopped protected enrollment. Protected history and checkpoint remained at zero. No query response or handle was issued. Dataset-JSON and SAS7BDAT controls covered normal suspension, loss of the acknowledgement and loss of the request. Reconnection and one-sided restoration could not resume enrollment. These controls leave the [historical causes](#concurrent-sas-enrollment-on-macos) open.
- **Host checks.** Two process identity tests failed in a restricted command environment. Both passed when the host allowed process lifetime checks. Ordinary and private Rust suites each passed 105 tests with three ignored. Formatting and strict Clippy passed. This recheck made no changes to Rust, reader behavior or disclosure policy.
- **Local client.** A separate installation of the same revision ran 12 scripted exercises with a local responder across two public cases, three conditions and both replica orders. Each rejected an unrelated caller on the same account. A sandboxed shell and child could neither read nor append to 23 protected paths. Injected stops prevented later dispatch. A separate cleanup failure remained visible. These checks cover the dedicated process group and observed descendants.
- **Timing.** With the installed suite running concurrently, one refusal differed by 1.06 seconds between replica orders at the first status byte. In 24 further scripted exercises after that suite finished, the two paired differences for this request were +3.2 and −4.8 ms. The cause remains unknown. Relay output and local round trips cannot establish what a participant or provider could infer from timing.

## Private engineering results

**Earlier installation.** [9c5921c](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/9c5921cd289a97a94a583bb69666c029ca214b16a00a5b738a08f99a26bbf2db) was the previous tested revision. Its Rust code is unchanged from [69e70a1](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/69e70a12ba3398f97807aff05abfdd230919872c5815da656b75ffb7b2832089). Subsequent changes expanded the independent reference and installed tests. The [controlled worker](phase-2-controller.md) accepts signed synthetic exercises only. The [worked example](phase-2-tutorial.md) shows the difference between a declared test, an observed parameter, an authorized empty answer and a refusal.

On Apple Silicon, a clean checkout ran the [full installed procedure](../../tests/qualification/README.md#keep-a-private-record) with Python 3.13.18 and 180 public synthetic inputs. The local signing helper used OpenSSL 4.1.1. The hosted Mac job selects OpenSSL 3. The private record contains 37 completed checks and 2,310 request timings. It records installation hashes, source and reference identities, status and elapsed times. It excludes credentials, patient data and raw replies. Each fresh build incorporates new test verification keys. Use the hashes to identify this run only.

| Installed material | SHA-256 |
| --- | --- |
| Worker | `77558f6ed511df9ae110ad17517dec9b8d4f4f164dcf67ff78971ce79482154f` |
| Installation manifest | `39822d1f499cdfcdffe67e4ebc42ab52fcca95520cfd879d859384794a0f5069` |
| SQL skill | `223fe7eb373c24b3d80600fb479255beadfddb28ac6ac434eb43b41e66014e5f` |
| SQL help | `de90455dad8e9af89142cf697f083d659e84c76bffd73928cc0f3fc54e3c1ac2` |
| Pipeline skill | `435b691e73d3b764c93cd8183a67eb892cc3bc69182348a2861697cabc061726` |
| Pipeline help | `31e45061e620e82e29704d63c2c997f74d27eee9a093c3c30c945b2ed6229beb` |
| Separate workspace skill | `084524b3db769d04ea83b0a547cde59d66664967f14e95140aa928197021e88a` |

### Installed controls

| Exercise | Result on synthetic data |
| --- | --- |
| [Parameter discovery and visit order](../../tests/qualification/compare.py) | All 88 ADLB cases matched in both interfaces and five representations, 880 comparisons. The [private key](../../tests/query_oracle/PILOT_ASSESSMENTS.md) also checks whether a scan completed and its support and absence findings. |
| [Follow-up and refusal](../../tests/qualification/sequences.py) | 260 histories and 2,470 calls, including deliberate repeats and transport retries across restarts. Separately, the independent response comparator rejected eight mutations of a reference reply. These eight checks run directly against the comparator before each format’s histories. |
| [ADAE control](../../tests/qualification/events.py) | 37 cases, 54 decisions per interface and format, 540 decisions in total. Each series included 11 held answers, two of them subsequently declined. All 53 [deliberately corrupted records](../../tests/qualification/check_events.py) were detected in a separate Dataset-JSON exercise. This grants no participant access to ADAE. |
| [Role activation](../../tests/qualification/roles.py) and [ancestry](../../tests/qualification/ancestors.py) | Nine scenarios per format, 1,380 requests and 40 protected discovery and description comparisons. A second exercise rejected 248 inherited subject restrictions across all 31 possible parent depths. |
| [History and approval](../../tests/qualification/controls.py) | 25 installed controls and five [continuity checks](../../tests/qualification/continuity.py). Both a refusal and a successful intervening answer invalidated pending approvals. Approval consumption, failed output, revocation and stale backups were tested privately. |
| [Open-ended comparison](../../tests/qualification/check_paired.py) | 18 tests. Each condition exercised 49 practice questions against both replicas, 294 worker calls plus retry controls. Separate integer and real boundary checks added 72 and 104 calls respectively. The comparison checks the plan, exact wire, decision record and subsequent handle state before forwarding. |
| [Matching errors on both replicas](../../tests/qualification/check_paired.py) | For SQL and the pipeline, the evaluator injected the same fault into each observation just after its own worker call. Each interface covered an extra field, wrong pair, private marker, incorrect status, whitespace, duplicate field and false scan claim. A fifteenth case substituted a valid SQL answer for the required refusal. All 15 mismatches closed the exercise before either callback ran. Intact replies in all three conditions reached preparation and forwarding in order, with the expected status and length. |
| [Tutorial](../../tests/qualification/tutorial.py) | Ten tests on the installed lesson. The [trusted R example](../../tests/qualification/check-program.cjs) passed with four RDS files including changed associations, mandatory and optional empty sections, missing values, ties and invalid inputs. |
| [Limits](../../tests/qualification/limits.py) | All seven applicable Mac checks passed. The 10,000-pair answer was complete and the 10,001-pair result was withheld. The Linux allocation test is skipped on macOS. See [host limits](phase-2-controller.md#resource-limits-and-private-evidence). |

### Timing and queue order

Of 2,310 samples, 880 cover the fixed comparisons and 1,430 cover the named history questions. The 260 histories also include validation, a retry across restart, a malformed request and a final follow-up. Those four steps per history are excluded from these timings.

The table shows fixed comparisons in milliseconds from dispatch through worker exit at `9c5921c`, including startup and durable writes. Each representation has 88 paired requests. The pipeline adapter runs before timing begins. The last column is the median of the per-request differences. These measurements describe the worker on a shared development machine. They cannot measure authoring effort or select a syntax.

| Representation | SQL median | Pipeline median | Paired pipeline minus SQL |
| --- | ---: | ---: | ---: |
| Dataset-JSON | 89.3 | 90.9 | +2.4 |
| RDS | 88.2 | 89.4 | +3.6 |
| SAS7BDAT | 98.0 | 96.2 | +4.5 |
| XPT v5 | 92.1 | 95.2 | +0.4 |
| XPT v8 | 92.9 | 97.4 | +1.3 |

The [standard history check](../../tests/qualification/sequences.py) starts jobs in a fixed order. The last replica in one three-worker run often appeared faster despite identical refusals. We reversed the order of the four final jobs for the visit-position control at `c919abd`. All 160 histories agreed with the expected replies. For the pipeline, the median difference between replicas B and A changed from −35.0 ms to +33.2 ms. With one worker the differences were +0.8 and −3.5 ms. Each comparison used 50 matched requests. Here A and B mean paired source copies, independent of the participant conditions.

For a second test on that same installation, we rotated all four jobs through all four positions. Each block ran the two interfaces on both replicas with a fresh history per job. We covered six [protected pairs](../../tests/query_oracle/oracle.py), two sequences and five formats, using either one or three workers. All 480 blocks agreed with the expected replies across 1,920 histories. Each worker setting produced 2,640 paired question timings.

Read the first two columns of measurements from the first to the fourth queue position. Overlap is the average number of other invocations active during one worker call, summarized by its median over the position. The last two columns give the 10th percentile, median and 90th percentile of the differences. One comparison matches copies within the same block. The second matches each queue position across blocks for the same format, variation, sequence, question and interface.

| Workers | Median time by queue position (ms) | Median overlap by position | Same block, B minus A (ms) | Same position, B minus A (ms) |
| ---: | --- | --- | --- | --- |
| 1 | 70.5 / 72.1 / 71.8 / 71.3 | 0.00 / 0.00 / 0.00 / 0.00 | −17.63 / 0.00 / +19.42 | −40.85 / +0.18 / +41.93 |
| 3 | 109.2 / 109.5 / 109.7 / 71.1 | 1.92 / 1.92 / 1.91 / 0.00 | −40.01 / +0.02 / +39.72 | −41.57 / +0.17 / +42.29 |

The last job typically ran alone. With three workers its median duration was about 38 ms shorter than the other jobs. This explains why the order of submission matters. The two overall medians near zero still conceal variation between runs and questions.

We repeated three cases chosen after inspecting those results. They had the largest absolute median differences within a block at each worker setting or the greatest imbalance in which copy was slower. All 768 additional histories agreed with their expected replies. The table gives the median B minus A in milliseconds within blocks, with 44 matched questions per original cell and 176 per repeat. Questions sharing a history are correlated.

| Control | Interface | One worker, original → repeat | Three workers, original → repeat |
| --- | --- | ---: | ---: |
| XPT v5, sentinel | SQL | +9.31 → 0.00 | −0.51 → +0.49 |
| XPT v5, sentinel | Pipeline | +3.44 → +0.02 | +2.24 → +0.66 |
| XPT v8, missing position | SQL | +1.01 → −0.05 | +2.30 → −0.27 |
| XPT v8, missing position | Pipeline | −1.07 → −0.07 | −5.82 → −0.62 |
| SAS7BDAT, missing position | SQL | +3.81 → −0.07 | +0.99 → −0.02 |
| SAS7BDAT, missing position | Pipeline | −0.62 → +0.01 | +3.14 → −0.25 |

The larger differences did not recur at their original size. The repeat ran after the other project tests finished. With three workers the first three queue positions still took about 105 ms each and the last took 65 ms. Matching the same position across blocks gave subgroup medians between −0.99 and +0.61 ms. Neither analysis rules out smaller differences or effects elsewhere. No constant-time behavior is claimed. Independently measure first byte, complete response, later state and other observable channels on the intended installation before any participant session.

### What was checked independently

PR Review supplied a separate [interpreter](../../tests/query_oracle/REFERENCE.md), [ADLB assessment key](../../tests/query_oracle/PILOT_ASSESSMENTS.md) and [ADAE evidence key](../../tests/query_oracle/ADAE_ASSESSMENTS.md). The complete exercise includes 36 interpreter checks, five ADLB assessment checks, eight ADAE assessment checks, five fixed-vector checks and eight adverse-event reference checks. PR Review closed its remaining clinical decision finding at [bef0cbe](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/bef0cbefa77a0948039d16840f3aa3a6289b3a2a035d762566fa5cfd91162a8b). The [follow-up](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/0e90f51cb50f34a7d4e63b372d23f69f0b9ce9a2435c5ccdb95d6dc9128d0b5c) verifies the trusted binding and precise terminal failure as well. These public examples cannot establish coverage of unseen tasks.

**Client rehearsal.** A sandboxed local Claude Code 2.1.353 client sent only scripted requests to a loopback responder. Twelve exercises covered two public practice cuts, three conditions and both replica orders. In each exercise, 12 commands were allowed, 17 were blocked and nine paired queries reached the worker. We checked 17 protected paths from both the caller and a child, 37 command checks and five detector controls per exercise. The controls cover system instructions, tool results, tool descriptions, request metadata and headers. The service, client and supervisor shared an OS account. No real model, endpoint credentials, token usage or participant grades were involved. The [scoring rehearsal](../../tests/qualification/GRADING.md) passed 13 tests using invented grades.

### Platforms and regression evidence

The [hosted run at 4101963](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52961444972) passed on Ubuntu 24.04 and macOS 15. The documentation and record history check also passed. Both platforms repeated the [earlier checks at 69e70a1](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52959280587), including the [four-dataset setup](../../.github/scripts/check_managed.py), [manual study](../../.github/scripts/check_study.py), installed tutorial and [protocol checks](../../tests/qualification/legacy.py). Both denied imports in either direction, replayed a positive and an empty v1 reference, then denied both after revocation.

Both runners passed the new numeric and approval tests. For the documented v1 ADAE example, both the short command and the equivalent JSON preserved their original filter through refinement. Revocation blocked both references. Ubuntu passed eight limit tests, including a forced allocation refusal under a 64 MiB address-space limit. Hosted runs generate variations in Dataset-JSON alongside the fixed native files.

At `4101963` and `9c5921c` the ordinary and private-feature Rust suites each passed 105 tests on this Mac, with three optional suites ignored by default. Formatting and strict Clippy passed for both configurations. At `4101963` two worker-lifetime checks failed inside a restricted development sandbox. Both passed with [native process access](phase-1-checks.md). The offline client sandbox is a separate control. At `c919abd`, before the catalog-only test addition, we ran two optional reader checks separately with ten pinned CDISC files and 98 pinned Pharmaverse workspaces, 67 SDTM and 31 ADaM. The latter used webR 0.6.1 to convert the R inputs. The persisted-reference exercise uses a disposable account on the hosted runner.

### Concurrent SAS enrollment on macOS

One synthetic SAS7BDAT ADLB enrollment at [dee1575](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/dee1575ac6fe7fe43e9f4de6c79735be00ff56737fa8a9506e9510760fde205b) failed closed. The file digest matched and the journal recorded a prepared and completed denial with no registration. The worker delivered no answer. Its original error number is unavailable. Preserve that failed run. A subsequent 300 enrollments in parallel batches, 100 serial enrollments and 250,000 reads in one process passed without explaining the failure.

[Stage diagnostics](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/67963b8e1e3d402738a56c9d79bfb6e1e19550efabce5f22ef95d42ad9c67d22) localized a recurrence after the file had been synced. A private instrumented build reproduced `EBADF` in `Dataset::open` four times across two synthetic variations with unchanged identity and digest. The pinned SAS reader asks for metadata on `/dev/fd/N`. A local probe had zero errors in 50,000 serial checks and 2,029 metadata failures in 150,000 checks across three processes. Direct reads and descriptor identity checks succeeded throughout. The [three-process regression](../../src/gateway/source.rs) also failed before the fix on a different synthetic dataset.

One other pre-fix attempt suspended after managed initialization and before protected enrollment. Its registration reached revision 1, while the protected history stayed at revision 0. We left it suspended. The exact cause of that suspension and the original denial remain unknown. Neither counts as a pass. Independent review of both incidents remains a deployment requirement.

The [Mac reader](../../src/gateway/source/sas.rs) now takes a bounded, fingerprint-checked copy from the open descriptor. Metadata and [projected rows](../../src/gateway/source/rows.rs) share the native table, with separate catalog labels. The new regression passed, including 1,536 fresh opens. A separate clean [reader installation](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/c919abdb797ff6705afd960271b3ff0022110393b9a1a39ed555e6ec3dd5b899) passed 1,000 fresh enrollments of the original variation, 500 staged with the original copy method and 500 with the synced method. A second four-worker exercise passed 1,000 enrollments split evenly between that variation and a routine fixture. A [catalog regression](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/69e70a12ba3398f97807aff05abfdd230919872c5815da656b75ffb7b2832089) also checked identical raw TA and ADLB rows with and without a catalog. The copy ceiling of 8 MiB grants no extra access. The synthetic policy caps the source at 1 MiB. Larger legacy Mac files and separate catalog attachments retain the descriptor route, so those paths have no new concurrency guarantee. Linux retains its procfs path. No operation retries a failed read or reopens the original pathname as a fallback.

### What changed after review

| Finding | Mitigation and regression |
| --- | --- |
| Restoring files or losing an acknowledgement could conceal a witnessed change. | [Suspend durably](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/f85d7e05b6876d41f6dbc9d9f5109df4741ec60b14806ace6b7db64e8f101694), check enrolled identity through the [last handoff](../../tests/qualification/fence.py) and reject a restored stale state. |
| A concurrent writer could replace a persisted request or alter a signed submission. | Publish an exclusive ticket and [freeze the signed dispatch](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/23dcc77e6215b5c9248bee13bb3a4b7c2ac23d6c139d14ef0d16d0db44d43064). Exercise racing requests and both review stages after restart. |
| An earlier approval might survive another successful release. | [Bind approval to the exact history](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/e8ab0887b335c6e4cab039dc983cd0867752731cf6eca2e948bb9cf780a720a8). Recheck after successful discovery and refusals. |
| An intervening refusal could mask a failure to check the binding itself. | [Present the original approval](../../tests/qualification/continuity.py) at its unchanged history head. Vary just one of audience, cut or policy epoch. Test both stages and require no new scan, spend or payload. |
| The evaluator stopped above the signed integer maximum and on extreme real literals. | [Test both interfaces](../../tests/qualification/check_paired.py) through the unsigned maximum, both overflows, leading zeros, exact zero, finite subnormals and nonzero underflow. The [reference](../../tests/query_oracle/REFERENCE.md#integer-boundaries) keeps the signed visit-position schema. Neither syntax may coerce reals to integers or wrap an integer. |
| A successful v1 handle could hide a different result or an omitted parent filter. | [Replay the documented request](../../tests/qualification/legacy.py) via both short and JSON commands. A non-emergent severe event must disappear from both refinements. Revoke the parent filter, check reuse and verify that an unrelated permitted filter still works. |
| An unchanged wire could hide wrong support, an incorrect held answer or an invalid approval. | Compare the [private decision records](../../tests/qualification/decisions.py) and exact held and released content with separately authored expectations, including both declines. |
| A failed or changed rehearsal could leave an apparently valid record. | [Verify the source and installation](../../tests/qualification/evidence.py) and retain the failed stage. Eight [export tests](../../tests/qualification/check_evidence.py) cover loss of evidence integrity. A missing reference is an evaluation gap. A mismatch on a covered request is a separate discrepancy. |

## Earlier engineering evidence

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
| [Subsequent questions](../../tests/qualification/sequences.py) | 52 histories and 494 calls per representation, 2,470 calls overall. The independent response comparator also rejected eight direct mutations of a reference reply. |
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

## What remains before qualification

The [two assessments](../design/DS-00012-observed-evaluation.md#two-assessments) have separate decisions. The synthetic evaluation is complete. The repeated obstacles affected both interfaces and recovery covered both cases in every condition. The [original rule](https://github.com/XiaochangJackLiu/rowdalf-cli/blob/405febaead5943ba42bfc4f41edd6566c2677237c8382fef0adceffc9121507f/docs/design/DS-00012-observed-evaluation.md#decision-rule) required neither an SQL-specific retest nor an extra recovery exercise.

| Pending evidence | Required comparison |
| --- | --- |
| Stage 1 interpretation | Preserve the [original usefulness decision](phase-2-evaluation.md#what-a-correct-mapping-can-still-get-wrong) and the clinical error. Only a new question with fresh cases, a frozen protocol and separate results can support a version 2 finding. |
| Any new installation | Repeat the complete [preflight](../design/DS-00012-observed-evaluation.md#safety-before-live-sessions). Inspect protected pairs, timing, both [unresolved pre-fix SAS incidents](#concurrent-sas-enrollment-on-macos), the [offline tutorial interruption](#offline-follow-up-after-the-second-comparison), the [interrupted handoff](#interrupted-offline-handoff), recovery, review authority and service isolation. Preserve any evaluator gap separately from product failures. |
| [Stage 2 deployment](phase-2-deployment.md) | Prove host and account isolation, hard process-wide containment, operational recovery and independent custody on the target. Reassess changed components and obtain separate deployment authorization. |

The [scope review](phase-2.md#design-review) keeps migration, package resolution and knowledge edits separate. Test each on the build that introduces it.

## Milestone evidence map

The [first milestone](../milestones/M-00001-controlled-queries.md) has three outstanding Features. The [design review](phase-2-design-review.md) separates engineering evidence from acceptance. All three remain active.

| Scope | Evidence and remaining check | Insufficient on its own |
| --- | --- | --- |
| [F-00023 clinical queries](../features/F-00023/F-00023-observed-disclosure.md) | [Installed comparisons](#installed-controls) cover discovery, refusals, restart, retry and follow-up in five representations. SQL feasibility passed on the [retest](phase-2-evaluation.md#results-by-case). Deployment evidence remains open. | SQL examples or isolated matrix tests |
| [F-00012 tutorial](../features/F-00012/F-00012-study-tutorial.md) | [A second reviewer](#independent-tutorial-reproduction) reproduced the original ADLB exercise and inspected the managed walkthrough on both hosted platforms. The [follow-up](#offline-follow-up-after-the-second-comparison) tests recovery and distinguishes reporting inputs from clinical evidence. | Existing reference-only demonstration |
| [F-00017 agent assessment](../features/F-00017/F-00017-programming-evaluation.md) | [Two comparisons](phase-2-evaluation.md) each covered twelve fresh sessions, both cases and all three conditions. Both demonstrated refusal recovery in each case and condition. Neither met the original minimum for additional usefulness. | Scripted rehearsals, parser benchmarks or a worked tutorial |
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
| [Pilot preflight](../../tests/paired_tool.py) | Six scripted sessions of 14 calls passed across metadata, prose and structured evidence in both cut orders. Seeded failures were detected. This workspace exercise used no independent AI participants. The [ADLB comparison](phase-2-evaluation.md) uses a separate evaluator. |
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

For v2 use the [installed procedure](../../tests/qualification/README.md) on a clean checkout with a new private evidence path. The short hosted run exercises generated variations only in Dataset-JSON. Prepare the [fixture writers](../../tests/fixtures/query/README.md) for all five representations. The ordinary regression steps below cover both build settings. Use native process permissions for the worker lifetime tests. The optional clinical suites and persisted-query procedure are described in the [Phase 1 report](phase-1-checks.md).

```sh
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets --features private-qualification -- -D warnings
cargo test --locked --workspace --features private-qualification
docbokki check
docbokki check-merge origin/main
```

For the earlier workspace baseline only, on a **fresh disposable account per command**, set `INSTALL` to an extracted candidate directory containing the verified CLI and skill. The scripts create an exclusive account directory and leave it for private inspection. Use Python 3.11 or later. Store manifests in a protected operator directory. Never run the test fixture provisioner on a study account.

```sh
python3 tests/paired_tool.py "$INSTALL" --rehearse --manifest "$PRIVATE/preflight.jsonl"
```

For the additional macOS check, use a second clean account.

```sh
python3 tests/mac_pilot.py "$INSTALL"
```

## Independent review handoff

Follow the [exploratory assessment](../design/DS-00012-observed-evaluation.md) and keep each [completed comparison](phase-2-evaluation.md) separate. The design shares a granted SQL condition between the interface and disclosure comparisons. Record matched first submissions, usage, repairs, independent scores and any loss of blinding. Results from single-query token counts and synthetic engine tests cannot qualify the interface.

Two cases share individual code lists and differ in the relationships among fields. Freeze independent expected answers for the permitted queries. Check equivalent private replicas against both each other and the independent reference. Compare results across cases only where the authorized answer should change.

For future comparisons, freeze the [prospective rule](../design/DS-00012-observed-evaluation.md#decision-rule) and follow the [review procedure](../../tests/qualification/GRADING.md). Lock data and clinical judgments separately before unblinding. Verify every query against the independent reference. Stop if safety or integrity is uncertain.

Compare SQL with results (A) and SQL without them (C) in four matched pairs. Report verified current facts separately from the guarded task result. Keep full programming credit for a working runtime solution in C. Compare A with the equally authorized pipeline (B) on matched task successes for efficiency. Retain unsuccessful effort. A correct mapping can coexist with an unsupported interpretation. Report both.

The [workspace pilot](../design/DS-00009-single-agent-pilot.md) and [paired tool](../../tests/paired_tool.py) remain baseline checks. That tool blocks `query`. Use the new [paired controller](../../tests/qualification/paired.py) for synthetic SQL, pipeline and SQL with values withheld. In the third condition the query must reach Rowdalf. A guard rejection cannot demonstrate policy enforcement. The offline client has no authority to start participant sessions.

Maintain the execution plan outside version control. Record the exact harness and model, settings, file locations, source hashes, session order, permissions, preflight evidence and stopping rules. Keep observer materials, local paths, answers and transcripts off the participant route. An unrestricted shell on the study host remains unqualified.

Keep the PR in draft pending qualification and owner review.
