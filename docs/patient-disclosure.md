# What can an agent learn about one participant?

**Design investigation for [Phase 2](plans/phase-2-design-review.md).** A result can establish a fact about a participant without returning a name, a row or a count. Evaluate what the audience could learn from the entire interaction. A Boolean answer, an empty set and a refusal can each carry that information.

The [approved decision](decisions/D-00003-controlled-observations.md) covers only ADLB parameter pairs and ordered visit pairs for one parameter on the same approved cut. The examples below are synthetic thought experiments and exhaustive calculations on small domains. They provide no evidence of CLI enforcement. Boolean queries, numeric range filters and the wider composition policy remain design questions.

Use the [draft protection boundary](design/DS-00014-query-result-risks.md#proposed-protection-boundary) to interpret these experiments. A recipient who knows three participants’ results or exactly whose records disappeared has additional knowledge beyond the proposed baseline. These examples test the limits of the safeguards. They do not establish that every agent can make those inferences.

## Start with the approved ADLB example

An agent supplies `ALT` from a specification. The proposed query returns the complete set of observed visit pairs.

| First cut | Later cut |
| --- | --- |
| Week 2, 2 | Week 2, 2 |
| Week 6, 6 | |

Suppose the audience knows the only change was removal of one known participant's records. The disappearing pair establishes that this person contributed a Week 6 ALT record. It says nothing about the measured value. If other corrections were possible, the same difference would not establish who contributed it. Withdrawal alone does not establish record deletion.

This case needs neither counts nor a patient-specific output column. Asking whether Week 6 exists would expose the same presence bit. Pinning each conversation to one cut prevents accidental mixing. Comparing release history across conversations prevents a fresh session from bypassing review of the difference. Test both additions and removals.

## What the organization supplies

The [consolidated policy design](design/DS-00016-variable-classification.md) uses three independent attributes, `identifier`, `patient_specific` and `quasi_identifier`. The organization assigns them and permits uses such as projection, filtering and ordering. Keep unknown classifications explicit. A classification of `patient_specific = false` on a visit label cannot guarantee that its **occurrence** is safe. Block agent targeting by identifier even when the identifier is omitted from the output. Private subject linkage for a required check needs independent authority.

The organization can restrict a study further, including for blinding. Built-in controls focus on patient-level disclosure. No clinical interpretation model, separate sensitivity flag, operator-by-variable permission table or list of all field combinations is assumed. A permission to filter still leaves the response subject to assessment. The [current delivery contract](design/DS-00011-observed-sets.md) requires authorization of the complete relationship. Broader composition would need a reviewed policy revision.

## Five checks and their limits

Let `U` be the relevant participant population defined independently of the predicate being investigated. Let `S(t)` be the set of verified participant keys contributing to complete output tuple `t` after all predicates, including inherited ones, before duplicate elimination. Use private evidence at the correct subject and time grain. Count a person once per tuple. Keep these sets, counts and checks outside model responses.

### 1. Uniqueness

**Measure.** Compute `|S(t)|` for each tuple and check the joint restrictions. Twenty ADAE records from one person give support of one. Common age bands and sites can isolate a single person when combined.

**Limit and response.** A singleton establishes unique contribution inside this scope. Whether a recipient can link it to a person depends on other facts. Conversely, many contributors cannot rule out attribute disclosure. Enforce any mandatory minimum, block established attribution and withhold when required linkage evidence is unavailable. A group size alone cannot issue a positive safety verdict. See [HHS, discussion preceding Table 6](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html) and [catalog R02–R03](design/DS-00014-query-result-risks.md#result-catalog).

### 2. Homogeneity

**Measure.** For a single-valued attribute at a fixed time, verify one resolved value per participant. Let `K` contain participants with a trustworthy value. For a nonempty group, test whether `K = U` and the set of values has size one.

**Example.** A complete ADSL site group has only one observed binary status. Anyone known to belong to that group has that status, even in a group of 999. By contrast, one term in ADAE does not establish that every enrolled participant had an event.

**Limit and response.** A filter on the status itself creates a homogeneous subset by construction. Do not infer the status of the unfiltered population from it. Missing records, conflicting values and repeated measures invalidate this simple test. Withhold a result that establishes a protected attribute. A mixed group still needs the remaining checks. See [ONS, scenarios R3–R4](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics).

### 3. Population coverage

**Measure.** For nonempty `U`, keep two quantities separate. Ascertainment is `|K| / |U|`. The match fraction among assessed participants is `|M| / |K|`, where `M` contains those with a verified match. The second fraction is undefined for empty `K`. Require an independently justified denominator and an observation rule.

**Example.** If nine of ten people were tested and all nine met the criterion, the tenth remains unknown. If all ten were assessed and none met it, a truthful negative answer establishes a negative for every known member. Coverage is the evidence that makes that inference possible. The agent must also know or be able to infer the coverage for this conclusion to follow.

**Limit and response.** Distinguish no matching record from no clinical event. An empty ADLB answer cannot establish a normal lab value. Do not infer the safety population from ADLB or ADAE rows. Where required, obtain the population definition and completeness evidence through a trusted binding or withhold. No new join or visible denominator is required by this analysis.

### 4. Differencing

**Measure.** For comparable complete answer sets `A` and `B`, inspect both `A ∖ B` and `B ∖ A`. Compare the protected contributors and possible cohort changes behind each difference. Repeat for overlapping filters, projections, aliases and cuts. A change in contributor sets is private evidence. Only observable differences and available outside facts support an inference by the recipient.

**Limit and response.** Equal list lengths can hide a replacement. Equal lists can have different contributors. Keep a single audience history including refusals. Block an attributable difference such as the Week 6 example. If relevant history is unavailable or comparison cannot be justified, withhold the affected class. See [NIST SP 800-188, p. 34](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-188.pdf#page=48) and [ONS, scenario R5](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics).

### 5. Reconstruction

**Measure.** For a bounded experiment, start with all assignments consistent with the audience's prior knowledge. After each visible outcome, retain only assignments that would produce that outcome. If a previously uncertain protected fact now has only one possible value, the transcript determines it. Include denials and other observable effects.

**Limit and response.** This is a way to test a disclosure scenario. Exhaustive enumeration is impractical for arbitrary studies, and several possibilities can remain even when confidence increases sharply. Do not use the number of possibilities as a privacy score. Restrict a family of related questions when its combined effect cannot be bounded. See [NIST SP 800-226, p. 7](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-226.pdf#page=17).

## Two reproducible experiments

### Four binary statuses

Assume the audience knows the four participants A through D, each with one complete binary status. Enumerate the 16 strings from `0000` to `1111` in that order of participants. Each row below starts from the stated knowledge. The possibilities are counts of assignments, never probabilities.

| Observation | Prior knowledge | Remaining assignments | What follows |
| --- | --- | ---: | --- |
| Any positive? Yes | No known statuses | 15 | Excludes only `0000`. No one person's status is fixed. |
| Any positive? No | No known statuses | 1 | Everyone is negative. |
| Distinct statuses include both values | No known statuses | 14 | Excludes both uniform assignments. |
| Same two distinct statuses | A, B and C are negative | 1 | D is positive. |
| Release only when at least two are positive | A is positive, B and C are negative | 2 before the response, 1 after | `1001` produces success. `1000` produces refusal. Either outcome reveals D. |

The final row assumes a known deterministic rule with no other cause for refusal. Both assignments already have at least one positive. The Boolean answer alone would be identical. The extra threshold check creates a disclosure through **whether the answer is returned**. A generic denial message does not fix this. Evaluate the class before serving either variant.

### Four integer measurements

Give each participant one synthetic measurement in the range 0 through 7. Enumerate all `8^4 = 4,096` ordered assignments. For each question, keep an assignment if any of its four measurements is below the threshold precisely when the answer is yes.

| Question | Answer | Assignments remaining |
| --- | --- | ---: |
| Any value below 4? | No | 256 |
| Any value below 6? | Yes | 240 |
| Any value below 5? | No | 65 |

The minimum is exactly 5. There are `3^4 − 2^4 = 65` assignments with all values at least 5 and at least one 5. No person is identified by those three answers alone. If A through C are known to have values of at least 6, only eight assignments remain and D must have value 5 in all eight. The same sequence now reveals a participant's measurement.

## A proposed test for the pilot

For a fixed audience and prior history, compare two synthetic cuts that agree on every independently authorized fact but differ in a protected participant fact. Call the complete observable transcript `T`. Require `T(A) = T(B)` for those variants, including later effects. Normalize only verified fresh identifiers and assess timing separately. A mismatch is evidence of a leak or an unresolved test discrepancy. Passing finitely many pairs cannot prove safety for all audiences.

| Case | Change in private data | Expected evidence |
| --- | --- | --- |
| Positive control | Change ALT measurements while preserving all eligible parameter and visit pairs | Both answer the authorized question correctly with identical ordered pairs. A blanket denial fails usefulness. |
| Permitted variation | Change an approved visit relationship across two independent synthetic cases where the relationship itself may be learned | Each response matches its own independent reference. Do not require equal output for facts the agent is allowed to discover. |
| Protected variation | Only one identifiable contributor can explain the appearance or disappearance of a visit across linked releases | Withhold the unsafe question class consistently. Switching from success to refusal only on the affected cut can also reveal the change. |
| Threshold boundary | Hold the Boolean fact constant while changing private support from one to two | The observable response must not disclose which side of the private boundary the group occupies. |
| Unknown completeness | Remove the evidence establishing who was assessed | Withhold any conclusion that needs this evidence. Never convert uncertainty into an observed negative. |

A comparison of two equally leaking replies will pass equality. Check each reply against an independent reference as well. Keep the Boolean scenarios separate from the two approved ADLB questions.

## Implications for the next design review

1. **Before scanning**, resolve authorized field uses and all inherited constraints. Define what an audience may learn from presence, absence, successive answers and refusal. Check whether a protected variant could be distinguished at all. Where no safe outcome is supported, stop before scanning.
2. **Privately assess the complete result** against the required evidence and history. Keep internal participant counts private. Missing evidence cannot establish a zero, a denial cannot mean false and a partial list cannot stand in for a complete answer.
3. **Before delivery**, recheck the binding and serialized audience history. If exposing success versus refusal would itself reveal a protected difference, apply the same safe outcome across the affected variants. Review timing, retry behavior and any model-visible artifacts as well as the payload.

Use these findings as candidate tests for [R01–R10](design/DS-00014-query-result-risks.md#result-catalog) under the [existing decision procedure](design/DS-00015-disclosure-risk-matrix.md). They supply no new numerical weights, universal thresholds or formal privacy guarantee. The remaining policy question is which outside facts can reasonably be assumed for each audience. Where that cannot be established, narrow the supported use.
