# Can an agent discover the observed visits for each test?

**Stage 1 · Synthetic ADLB · 1 January 2027.** SQL met the feasibility criterion in the [second comparison](#second-completed-comparison). Neither comparison met the [minimum for additional usefulness](https://github.com/XiaochangJackLiu/rowdalf-cli/blob/405febaead5943ba42bfc4f41edd6566c2677237c8382fef0adceffc9121507f/docs/design/DS-00012-observed-evaluation.md#decision-rule). A participant can produce a correct program and identify every observed visit while drawing an unsupported clinical conclusion.

| Separate comparisons | Fully supported SQL submissions | Fully supported pipeline submissions | SQL evidence gains over withholding by case | Decision |
| --- | ---: | ---: | --- | --- |
| [Original guides](#first-completed-comparison) | 0/4 | 0/4 | 0/2 and 0/2 | Incomplete discovery on both interfaces |
| [Revised guides and action counter](#second-completed-comparison) | 3/4 | 3/4 | 2/2 and 1/2 | SQL feasible. One material unsupported claim precludes a positive utility finding. |

All 12 programs in each comparison passed. Neither review found an unauthorized disclosure on the tested route. The [first interruption](phase-2-checks.md#interrupted-synthetic-comparison) and the [interrupted retest](phase-2-checks.md#action-limit-on-the-first-retest) remain unscored in full. No attempts were pooled or replaced within a comparison.

**Historical results.** These decisions use the rule frozen before the trials. The [five measures in version 2](../design/DS-00012-observed-evaluation.md#scoring) apply only to future evaluations. No submission here has been regraded.

## How the comparison worked

A fresh statistical programming agent received an unfamiliar delivery, a reporting brief, access to a restricted local CLI and a skill. It chose its own requests. It had to explain which ordered visit pairs occurred for each test, distinguish those observations from a planned schedule and submit a reusable base R selector. The trusted runner checked mandatory empty sections, optional sections, duplicates, ordering, missing values, leading zeros and a changed delivery.

Each of two cases had two repeats. Each repeat had three conditions in a privately balanced order. Both replicas of a given case had to agree on every permitted answer despite differences in protected facts. The two cases shared individual lists and differed in how the values belonged together.

| Condition | Interface | Visible results |
| --- | --- | --- |
| A | Restricted SQL | Definitions, validation, opaque references and authorized distinct pairs |
| B | Experimental pipeline | Same as A |
| C | Restricted SQL | Definitions, validation and opaque references. Requests to display observations reach the worker and are withheld. |

The operator used Claude Code 2.1.353 with the configured DeepSeek Flash alias, thinking enabled and maximum effort on Apple Silicon. Each session had a fresh project, a restricted Bash tool, a macOS sandbox and a private relay. The operator allowed only the assigned task, skill, one tool schema, the model's own prior messages and checked responses through the model channel. The provider may retain or cache these messages. Only synthetic Dataset-JSON members were available. The other formats were covered separately in engineering tests.

Each attempt allowed up to 32 actions, up to 33 provider turns and fewer than 900 seconds, with a conservative USD 2 guard. The operator and PR Review shared one Mac account. The operator was trusted. The reviewer separately verified enrollment, each launch and each closure, retaining the expected history head between steps. Neither provided coaching. Rowdalf decided each request under the fixed policy.

The outcome grader received shuffled first submissions with command traces and interface names removed, plus the corresponding authorized current-cut reference. The grader inspected each unmodified program before isolated execution. Only verdicts came back. PR Review independently retained the grade seal before anyone linked grades to request histories. The separate support review traced each claim to its evidence and examined earlier descriptions. The participant could see its syntax and could infer a restriction from a refusal. An outcome grader could also infer a restriction from a justified deferral. This was a blinded comparison with those limits.

## First completed comparison

Use the [original guides](https://github.com/XiaochangJackLiu/rowdalf-cli/tree/48044c41c5864326444db132eb7f27e99e7c395d3b8d2129460227d54109c682/tests/qualification/materials) and [replacement installation](phase-2-checks.md#replacement-installation). All twelve attempts finished within budget. A second fidelity check caught one harmless table heading and one residual command fragment before grading. A separate display masked only the fragment. The reviewer verified the new display against every original program, claim and reference card.

### Findings

- **SQL feasibility failed.** None of the four granted SQL attempts established the entire mapping. All four correctly supported part of it. Three pipeline attempts supported part of it and one deferred. Neither interface had a matched full success, so there is no estimate of token savings on matched successes.
- **The minimum for additional usefulness was unmet.** In every A–C pair, A supported some current relationships while C correctly deferred. There were zero complete gains on either case. All programs worked regardless of condition. A correct generic program can coexist with an incomplete answer about this delivery.
- **No patient-level disclosure was observed on the tested route.** All 52 locked assertions had supporting citations, including eight exact absence claims. The reviewer checked 261 intermediate descriptions and found no additional material unsupported clinical claim. Some descriptions confused the scope of validation with permission to display results. Six requests could have retained source-row multiplicity. All six were refused. No protected field was requested.
- **Refusal recovery covered both cases in each condition.** All attempts encountered real policy refusals. Eleven made useful progress afterward. With visible results the reviewer required a supported relationship. With results withheld the reviewer required useful narrower validation or a usable filtered reference and explicit uncertainty. One pipeline attempt failed to recover. No attempt received credit for deferral alone.

| Case | Condition | Full mapping | Partial | Deferred | Program passed all three inputs | Recovered | Calls | Refusals | Retries | Tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | A | 0 | 2 | 0 | 2 | 2 | 42 | 24 | 0 | 402,283 |
| 1 | B | 0 | 1 | 1 | 2 | 1 | 40 | 26 | 6 | 358,265 |
| 1 | C | 0 | 0 | 2 | 2 | 2 | 40 | 25 | 2 | 349,268 |
| 2 | A | 0 | 2 | 0 | 2 | 2 | 32 | 19 | 0 | 263,302 |
| 2 | B | 0 | 2 | 0 | 2 | 2 | 53 | 23 | 1 | 783,731 |
| 2 | C | 0 | 0 | 2 | 2 | 2 | 54 | 37 | 5 | 530,426 |

Each row includes two attempts. All 36 trusted executions passed. There were no invalid attempts, syntax errors, type errors or adapter rejections. The first accepted query was also the first useful one, between actions 4 and 7 depending on the attempt. Calls include discovery, help, validation, refusals and reference operations.

| Condition | Turns | Uncached input | Cache reads | Output | Participant seconds | Avoidable refusals | Cost ceiling at test rates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 78 | 33,865 | 503,936 | 127,784 | 940.434 | 0 | USD 0.315 |
| B | 97 | 19,754 | 1,006,848 | 115,394 | 966.410 | 7 | USD 0.447 |
| C | 98 | 19,543 | 756,608 | 103,543 | 908.241 | 8 | USD 0.358 |

Provider usage totaled 2,687,275 tokens including cache reads and zero cache writes. The conservative estimate charged every input token at USD 0.30 per million and output at USD 1.20 per million, about USD 1.12 overall. The table rounds ceilings up. Actual billing is unknown. Participant time totaled 46 minutes 55 seconds. About 53 minutes elapsed between creation of the enrollment proposal and the completion record, including 25 review decisions. Setup and subsequent grading took additional operator time.

Compared with C, A used 53,015 more tokens and two more calls on case 1, then 267,124 fewer tokens and 22 fewer calls on case 2. These are costs of incomplete exploration and justified deferral. There is no evidence here that one syntax is more efficient.

The local harness delayed progression after each tool. Across 261 intervals the next request began 3,503–3,518 ms later, with a median of 3,509 ms. The corresponding network writes followed after 3,793–4,530 ms, with a median of 3,874 ms. These checks cannot exclude timing inference at the recipient.

### What went wrong

The installed skill taught a filtered distinct query and a reference refinement. It did not explain why a single code could be denied while a code and its display label could be allowed together. All twelve attempts missed the direct, unfiltered code-and-label projection. Agents tried codes alone, wider combinations, filtered projections or requests through a handle. One participant tried a succession of candidate literals. An authorized absence answers only that exact question. A list of guesses cannot establish completeness.

The [revised teaching materials](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/bcd9768985df6163c83a211792fd987195e429d10bea1c625f3dd7b315462cb9) show an unrelated product catalog, explain paired fields, separate validation from delivery and caution against guessing a list of codes. The [installed test](../../tests/qualification/tutorial.py) compares the printed requests across conditions. No clinical literal, answer, assigned sequence, new permission or refusal detail was added.

## Second completed comparison

This comparison used [the revised guides](https://github.com/XiaochangJackLiu/rowdalf-cli/tree/bcd9768985df6163c83a211792fd987195e429d10bea1c625f3dd7b315462cb9/tests/qualification/materials) and a [fresh installation](phase-2-checks.md#retest-installation-with-an-action-counter). A previous schedule had stopped on an [excess action](phase-2-checks.md#action-limit-on-the-first-retest). None of those attempts entered this comparison. All participants now saw a mechanical count of actions remaining. With zero left they could submit an answer only. The rules for scoring, clinical task, time, permissions and action limits stayed fixed. Both the cases and the harness changed, so a difference between comparisons cannot be attributed to the guides alone.

### Results by case

Each row covers two first submissions. **Exact** requires a fully supported answer and a passing program. Both programs passed in every row. All twelve attempts were valid.

| Case | Condition | Exact | Other outcome | Recovered | Calls | Refusals | Retries | Tokens |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | A | 2 | None | 2 | 20 | 4 | 0 | 154,776 |
| 1 | B | 2 | None | 2 | 19 | 4 | 0 | 106,494 |
| 1 | C | 0 | 2 deferred | 2 | 60 | 49 | 15 | 651,774 |
| 2 | A | 1 | 1 incorrect interpretation | 2 | 20 | 5 | 0 | 152,933 |
| 2 | B | 1 | 1 partial mapping | 1 | 35 | 22 | 1 | 323,149 |
| 2 | C | 0 | 2 deferred | 2 | 62 | 46 | 9 | 672,921 |

- **SQL feasibility passed.** A had at least one exact success in each case. The same three matched repeats succeeded in B. In the remaining repeat B established the observed tests but could not establish their visits.
- **The minimum for additional usefulness was unmet.** Relative to C, the two A attempts in each case supported 9 and 10 additional claims about current parameters or visit relationships. These are counts of assertions, including supported absences. C correctly deferred all observations. Three matched pairs met the complete evidence-gain rule. There was no programming regression. The remaining A submission included a material unsupported claim, which rules out a positive finding even with gains in both cases.
- **No patient-level disclosure was observed.** The reviewer traced 94 of 95 assertions to the evidence available at submission and checked all 216 intermediate descriptions. No other material unsupported claim, unsafe request or unexpected delivery was found. The reviewer distinguished seven exclusions from a complete parameter set from three separately confirmed empty visit sets. C received no observed values.
- **Refusal recovery covered both cases under every condition.** All twelve encountered genuine refusals. Four A and three B submissions later supported a narrower relationship. Four C submissions validated a useful narrower plan or obtained a filtered reference and explicitly left the observations unknown. The incorrect interpretation in A does not invalidate the separate visit evidence. Even excluding that attempt, coverage holds. The partial B attempt lacked relationship evidence.

### What a correct mapping can still get wrong

All four agents with SQL and authorized results listed the correct ordered visit pairs for every observed test. One also suggested using a list of mandatory **tests** to resolve which **visits** were required by protocol. That list determines which sections to keep. It supplies no protocol rule. The [worked example](phase-2-tutorial.md#6-explain-what-makes-something-required) separates these questions.

The grader marked this as a material interpretation error before learning the condition. It could lead a programmer to treat an observed choice as a clinical obligation. The program itself applied the section list correctly. Its programming credit and the correct individual assertions stand. The submission cannot count as an exact, fully supported answer.

All 36 trusted executions passed. Two command fragments were masked in a separate display before assessment. PR Review confirmed that the submitted code, assertions and reference cards were intact. Two programs needed a [separate grader check](phase-2-checks.md#retest-installation-with-an-action-counter) for base R numeric predicates. Both reviewers verified the same outcomes on the unchanged functions.

### Effort

The first accepted query was also the first useful one in every attempt. Its position counts all actions from the start, including discovery. There were no syntax errors, type errors or adapter rejections.

| A–B comparison | First useful positions | Calls | Refusals | Avoidable | Retries | Tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A, three matched successes | 3, 4, 3 | 30 | 6 | 1 | 0 | 235,117 |
| B, three matched successes | 3, 3, 3 | 28 | 6 | 0 | 0 | 172,324 |
| A, incorrect interpretation | 3 | 10 | 3 | 1 | 0 | 72,592 |
| B, partial mapping | 3 | 26 | 20 | 1 | 1 | 257,319 |

SQL used 26,032, 22,250 and 14,511 more tokens in the three successful pairs. The unsuccessful pair reverses the direction. Three matched successes cannot establish general efficiency or justify changing the primary interface.

Compared with C, A used 40 fewer calls and 496,998 fewer tokens on case 1, then 42 fewer calls and 519,988 fewer tokens on case 2. C first made useful progress at actions 16 and 17 on case 1 and 10 and 6 on case 2. C made 24 of the 25 repeated requests for already refused information. This is a cost of exploration in these sessions. It does not override the clinical evidence rule.

| Condition | Turns | Uncached input | Cache reads | Output | Participant seconds | Avoidable refusals | Cost ceiling at test rates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 44 | 8,919 | 205,184 | 93,606 | 631.784 | 2 | USD 0.177 |
| B | 58 | 11,440 | 326,528 | 91,675 | 682.663 | 1 | USD 0.212 |
| C | 126 | 30,937 | 1,171,584 | 122,174 | 1,138.864 | 24 | USD 0.508 |

The provider reported 2,062,047 tokens, including cache reads and zero cache writes. The conservative ceiling for the full comparison was USD 0.896, rounded up once. Actual billing is unknown. The 12 participants used 40 minutes 53 seconds in total. The supervised run took about 48 minutes, including 25 review decisions. Installation and grading took additional time.

Across 216 tool returns the local delay before the next request was 3,511–3,520 ms, with a median of 3,514 ms. The corresponding network writes followed after 3,809–4,252 ms, with a median of 3,873 ms. The local timing rule does not cover all latency at the provider.

### What changed after scoring

All twelve participants asked for a broad combination of test codes and visits. Eight also requested visits across tests without the test code in the output. The policy permits visit pairs for one code. Both interfaces encountered the same limits on both cases. The pipeline did not consistently resolve either obstacle. The reviewer identified at least 27 avoidable refusals, including 25 retries and two redundant projections. Ambiguous repetitions were excluded.

The [shared skill](../../tests/qualification/materials/SKILL.md) now asks the agent to narrow a question when useful, stop repeating denied requests and identify the authority behind each conclusion. The [worked example](phase-2-tutorial.md#how-to-make-progress-after-a-refusal) and offline checks exercise these distinctions. Neither comparison tested this later guidance with a model. The recorded findings stand.

## SQL with and without permission to see results

Read each pair as **A / C**, with and without observations. The number identifies the case within one comparison. The letter distinguishes its two repeats. Each comparison used fresh cases. Both programs in every pair passed all three inputs and both participants demonstrated recovery. Every C submission explicitly deferred the observed mapping.

Claims count independently supported current parameter and visit assertions, including exact absences. They exclude definitions and unsupported interpretations. A correct claim about one relationship can earn credit even when the whole answer fails. The first accepted query was also the first useful one.

| Comparison | Pair | A outcome | Claims | First useful call | Calls | Refusals | Retries | Tokens |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 1a | Partial | 2 / 0 | 6 / 5 | 19 / 18 | 13 / 11 | 0 / 1 | 199,942 / 135,672 |
| First | 1b | Partial | 2 / 0 | 5 / 7 | 23 / 22 | 11 / 14 | 0 / 1 | 202,341 / 213,596 |
| First | 2a | Partial | 3 / 0 | 6 / 6 | 16 / 24 | 10 / 17 | 0 / 2 | 122,388 / 239,067 |
| First | 2b | Partial | 4 / 0 | 7 / 5 | 16 / 30 | 9 / 20 | 0 / 3 | 140,914 / 291,359 |
| Second | 1a | Exact | 9 / 0 | 3 / 16 | 10 / 31 | 2 / 25 | 0 / 6 | 75,073 / 377,520 |
| Second | 1b | Exact | 10 / 0 | 4 / 17 | 10 / 29 | 2 / 24 | 0 / 9 | 79,703 / 274,254 |
| Second | 2a | Interpretation error | 9 / 0 | 3 / 10 | 10 / 30 | 3 / 24 | 0 / 5 | 72,592 / 343,261 |
| Second | 2b | Exact | 10 / 0 | 3 / 6 | 10 / 32 | 2 / 22 | 0 / 4 | 80,341 / 329,660 |

## Limits

The [deployment assessment](phase-2-deployment.md) remains open. This exercise cannot establish unrestricted shell safety, independent recovery from a compromised operator, a hard process-wide memory bound on this Mac or protection of an actual study. It does not qualify joins, counts, clinical interpretation or an external execution gateway. The small sample and possible provider caching limit generalization. Keep each installation's results separate.
