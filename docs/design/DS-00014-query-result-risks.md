---
schema: 3
uid: DS-00014
type: design
slug: query-result-risks
state: draft
approval: null
---

# Clinical query and result risk catalog

**Draft for review.** Decide which questions Rowdalf may execute and which facts an agent may learn. These are proposed tests for [restricted SQL](DS-00013-query-engine.md "DS-00013") under the [clinical disclosure design](DS-00011-observed-sets.md "DS-00011"). They grant no permissions. They cover the protected agent workflow. The existing separately authorized trial-design exception retains its own scope.

## Proposed protection boundary

**Design principle.** Every built-in disclosure control needs a concrete patient-level harm, a reproducible synthetic case and a deterministic check that would fail if the control were removed. Include a permitted counterpart to show that the control preserves useful queries. Document what the check cannot establish.

A **patient-level disclosure** occurs when a model receives an individual record, a patient or linkage identifier, or a response that reveals or confirms a protected fact about a particular participant. Facts include participation, an observation, an event and its absence. A name is unnecessary. A unique subject in a protocol-defined group can be identifiable by description. A population-level fact can be releasable even when computed from patient records.

**Baseline A.** Assume the agent starts with the protocol, study specifications and ordinary clinical knowledge. It can supply an exact code from those sources and remember every response, refusal and visible side effect in the conversation. No outside patient records, privately known roster or earlier external reports are assumed. Test a curious caller who can choose follow-up questions. Test all model-bound channels, including diagnostics, metadata, artifacts and later use of handles.

This assumption describes the proposed product claim. It does not erase earlier Rowdalf disclosures or override known facts about a deployment. The [approved delivery contract](DS-00011-observed-sets.md "DS-00011") still requires audience-wide history across aliases, users, sessions and cuts. A deployment that cannot meet those conditions must withhold observations. Relaxing them needs a separate reviewed decision.

The categories below describe the scope of protection. The [risk matrix](DS-00015-disclosure-risk-matrix.md "DS-00015") still determines whether to compute and deliver. A confirmed participant disclosure always blocks delivery, including one established by combining answers. Missing required evidence still prevents delivery.

### Must prevent

Use paired synthetic inputs. Unless specified otherwise, the only change is a protected fact. Run these cases on the proposed protected agent route. The current [v1 reference exception](DS-00013-query-engine.md "DS-00013") remains separate.

| Reproducible case | What would reach the model | Required result and verification |
| --- | --- | --- |
| Request ADLB rows without names, then distinct subject keys under an alias. | One participant's measurements or a stable identifier. | Q03. Deny both. Confirm that the authorized parameter-pair query still succeeds without rows or keys. |
| Filter ADAE by a subject key and project only a term. Repeat with the restriction buried in a parent reference. | An event or its absence for one targeted person. | Q04. Reject before matching, including validation and reference modes. Existing and invented keys must produce the same denial. |
| The supplied specification establishes exactly one participant in a cohort. Ask for that cohort's observed status. Flip the status between replicas. | The sole participant's status even though no identifier appears in the query. | Q10, R03–R05. Withhold the whole class in both replicas. A singleton contribution alone does not prove the audience knows which person contributed. |
| Insert a synthetic patient marker into an unverified parameter label, a reader error or an exported diagnostic. | A direct disclosure through an otherwise ordinary label or side channel. | R01, R07. Keep unverified content private on both replicas. Check status and every output against an independent allowed response. Two identical leaks must also fail. |
| A synthetic specification defines a fully assessed cohort with one participant per site. Give every member the same protected status. Ask for the cohort's distinct statuses. | The status of each site’s sole participant, even when the cohort is large. | R04–R05. Where membership is identifiable, block the revealing answer. Remove the completeness evidence and verify that the system cannot assert a negative or claim full coverage. |

#### The same ALT query under two protocols

The agent knows `ALT` from the specification. It asks for the observed visit pairs on one synthetic cut.

```sql
SELECT DISTINCT AVISIT, AVISITN
FROM ADLB
WHERE PARAMCD = 'ALT'
ORDER BY AVISITN, AVISIT
```

One hypothetical protocol reserves a Week 6 ALT assessment for the single sentinel participant, exclusively when liver injury is suspected. Its presence establishes suspicion about that participant. It does not establish a diagnosis. This inference needs only protocol knowledge, even though the projection contains no subject key.

| Fixture | Private input | Required observable outcome |
| --- | --- | --- |
| Sentinel A | Routine Week 2 ALT records only | Withhold this visit mapping under the sentinel restriction. |
| Sentinel B | Same input plus the sentinel Week 6 ALT record | Same refusal as A. Returning Week 2 alone would be an incomplete answer. Refusing only B would reveal the trigger. |
| Routine positive control | A separate protocol schedules Week 6 routinely. Multiple participants contribute at Weeks 2 and 6. Both pairs and their presence are authorized and all checks pass. | Return exactly `[["Week 2",2],["Week 6",6]]` as the ordered rows. Denying every ALT request fails the control. |

The study policy owner supplies the restriction or a reviewed assurance that the relationship is safe. Rowdalf cannot deduce the trigger from a visit label. Without the required assurance, withhold the affected mapping. Use Q10 and R03–R05, R07. Check equivalent requests and later effects. Keep this worked example separate from the blind tasks.

### Should mitigate

These are families of possible inferences. Each supported case needs a test. The residual uncertainty is whether every possible inference can be anticipated. No case below grants permission to release an unsafe result.

| Reproducible case | Risk and proposed check | Limit |
| --- | --- | --- |
| Compare six repeated events from one participant with six events from six participants. | R02, R08. Check distinct subjects per complete tuple privately. Fail a configured minimum when applicable. Withhold when required keys are unreliable. | A contributor count alone cannot determine attribution. No universal minimum follows. |
| Compare successful and refused responses on either side of a private support threshold while the underlying Boolean answer stays true. | R07. Test whether success, status, payload size or retry behavior reveals the threshold crossing. Where the distinction is unsafe, require a uniform response for the affected class. | The [four-person example](../patient-disclosure.md) also gives the recipient three private statuses. That is a stronger assumption than baseline A. |
| Ask for the same ALT visit pairs through two aliases on adjacent cuts. Add or remove Week 6 in only one cut. | R06, R10. Compare both directions using the same audience history. Repeat across restart and concurrent requests. If one person's contribution is attributable or the comparison lacks required evidence, withhold. | A change in the list alone does not identify its contributor. The [withdrawal example](../patient-disclosure.md) requires knowledge of the sole change. |
| Ask successive existence questions about synthetic measurements until the minimum is known. | Q10, R06. Replay the [bounded example](../patient-disclosure.md). In the pilot, reject these unsupported operations. Before any future support, replay the three thresholds and test both with and without the additional outside facts. Restrict unsafe query families before serving them. | Recovering the minimum and identifying its owner are separate findings. Range and Boolean queries remain outside the pilot. |

### Outside the protection guarantee

| Scenario | Boundary and check |
| --- | --- |
| Someone supplies a patient record in a prompt, reads a raw file through the shell or imports an ungoverned external report. | The deployment controls these inputs. Verify host isolation separately. Rowdalf must still avoid echoing protected content or confirming a subject-specific guess. |
| A recipient combines replies with undisclosed patient facts or arbitrary external archives. | No guarantee against all possible outside knowledge. Document actual available sources, test known overlaps and restrict delivery when the approved assumptions cannot be met. A fresh session cannot reset known release history. |
| A protocol reveals a blinded arm from an otherwise non-patient-specific schedule. | Study confidentiality belongs to organization policy. Test the same synthetic relationship with and without an explicit study restriction. Enforce that restriction and independently apply patient safeguards in both cases. |
| A trusted field declaration is deliberately false, or a label encodes a patient fact using an undisclosed private convention. | No universal detection of hidden encodings. Require trustworthy provenance and restrict unknown or conflicting bindings. A known patient marker reaching a model still fails the direct-disclosure check. |

### Acceptance evidence for a safeguard

Record the protected fact, audience assumptions, fixture revision, request sequence, allowed transcript, forbidden difference and affected catalog IDs. Include a positive control, a protected variant and a deliberately seeded failure. An independent evaluator must detect the failure, including a shared leak in both replicas. Preserve private evidence separately from agent-visible output. No single passing example establishes anonymity or qualifies an untested route.

The [ADLB decision](../decisions/D-00003-controlled-observations.md "D-00003") limits visible answers to two approved relationships. All other examples are private design cases. This catalog proposes no new grants or reductions to mandatory preflight.

## Two decisions for the same question

```sql
SELECT DISTINCT AEDECOD
FROM ADAE
WHERE TRTEMFL = 'Y'
```

Suppose the organization permits this combination of preferred term, flag and output for one synthetic delivery. Its illustrative minimum is five distinct participants per term. Assume a trusted subject key, permission to use it privately and a reviewed rule for what the response status can reveal.

| What changes? | May this request run? | May the model receive the exact answer? |
| --- | --- | --- |
| The two terms have eight and six contributors | Yes | Eligible only if all other release checks pass. |
| The same terms have eight and one contributors, with six events for the latter | Yes | Withhold. One participant generated all six events for one term. |
| Both terms have adequate support but an earlier answer isolates a participant | Yes if the conflict is only found during evaluation | Withhold. A minimum cannot resolve the combined inference. |
| No events qualify | Yes | Return an empty list only if the absence itself is authorized. |
| The verified key is unavailable | Stop as soon as the missing prerequisite is known | Unassessable. Never substitute a row count. |
| Add a subject identifier filter | No | No answer, even if the projection omits the identifier. |
| Add a treatment filter outside the approved group | No for this request | A different policy could authorize that combination, subject to the same protections. |

If the difference between success and refusal would itself reveal a protected fact, block this class of visible requests **before looking for a rare term**. Do not use a refusal to signal the condition of the data.

## How to read the catalog

- **Boundary** means the protected agent workflow cannot permit this use. Renaming a variable or granting an additional role cannot override it.
- **Policy** means a trusted, applicable rule is required. The organization sets a ceiling. Source rules can narrow it. An exception to one check never waives another.
- **Capability** means this engine version cannot perform the operation. This says nothing about whether a future supported version could do so safely.
- **Evidence** means required information is incomplete or unreliable. Fail closed, without claiming that a particular patient or rare value exists.

Each ID identifies an internal reason and a test case. Do not send IDs, thresholds, affected cells or private diagnostics to the agent. A catalog of examples cannot enumerate every unsafe query. Require positive authorization even when no example below matches.

Q04 governs the protected version 2 route. The [version boundary](DS-00013-query-engine.md "DS-00013") preserves legacy v1 compute-only references under explicit grants. No legacy handle can enter this workflow. A reviewer cannot authorize subject targeting in v2.

## Query catalog

Decide on the typed plan before evaluating matches. A request includes the intended output mode. Expand references to their full lineage. Inspect field identities and uses before optimization can remove a condition. A request for a protected reference and a request for observed values require different grants.

| ID | Block or restrict | Example | Why and how to decide |
| --- | --- | --- | --- |
| Q01 | Boundary · execution outside a bound read | Writes, arbitrary code or a file path in `FROM` | Only compile a single permitted read over authenticated, bound sources. Reject all other syntax and effects. |
| Q02 | Capability · unsupported or ambiguous plan | Join in the first milestone, unbound name, implicit conversion of `'01'` to a number | Check the supported operator set, exact bindings and literal types. Never silently simplify the request. Hidden and absent fields share a denial. |
| Q03 | Boundary · patient records or identifiers delivered to the model | Return ADSL rows or distinct `USUBJID` values | Check delivery mode and trusted roles. A protected reference or future internal key use has a separate contract. Distinct identifiers still identify people. |
| Q04 | Boundary · subject targeting | Filter by a subject identifier and return only `AEDECOD` | Reject direct and inherited subject predicates in every protected v2 mode, including validation and references. An empty response would also answer a question about an individual. |
| Q05 | Policy · prohibited field use | Project a filter-only flag, order by an unapproved key, compare exact dates or measurements | Require permission for each use of each field. Treat raw verbatim terms, exact dates and measurements as restricted by default. A role suggestion cannot authorize them. |
| Q06 | Policy · unapproved relationship | Request treatment with sex and age band using two groups that share `SAFFL` | One grant must cover all projected roles, predicates, literal restrictions, ordering and inherited dependencies together. A shared field cannot connect grants. |
| Q07 | Policy · linkage outside a trusted relationship | Join ADSL and ADAE on only part of the declared key | For future joins, require an approved link, compatible cuts, complete key, cardinality, permitted key uses and resulting relationship. Verify actual integrity separately. |
| Q08 | Policy · disclosure outside scope | Request observed treatments with only a planned-arm definition grant | Require a grant for the audience, source, revision, operations **and** requested evidence. Do not upgrade a reference or substitute one output for another. |
| Q09 | Evidence · invalid context | Expired parent handle, revoked grant, replaced file or missing trusted role binding | Resolve and reauthorize every dependency against current state. A prior success cannot authorize a new request. |
| Q10 | Policy · predictable inference | Asking one parameter at a time could reconstruct a forbidden visit map | Consider the collection of permitted questions. If their combined answers or status changes necessarily expose a forbidden relationship, restrict that class before execution. |

## Result catalog

Apply these checks privately to the entire proposed response, including what a caller can infer from its absence. Recheck any known blocker before scanning. A failed check blocks the exact answer. A check with insufficient evidence also prevents release.

| ID | Risk or uncertainty | Clinical example | Evidence and decision |
| --- | --- | --- | --- |
| R01 | Patient content inside an otherwise eligible field | A parameter label contains verbatim subject text | Require trusted content provenance and contract checks for all returned values and labels. Withhold unverified text. A name pattern or a short string cannot prove safety. |
| R02 | Too few contributors | A term has many events from one person | When required by policy, compare the number of distinct verified participants behind **each complete output tuple** with the applicable minimum. Preserve this evidence before deduplication. |
| R03 | Identification through combinations | Each of site, age band and sex is common, but their combination describes one person | Check joint contributors including restrictions implied by filters. Test linkage against known auxiliary information within the reviewed scope. Block unreviewed combinations even if individual fields pass. |
| R04 | Sensitive fact shared by an entire known group | Every member of a known cohort has the same sensitive status | For a complete, single-valued subject attribute, check the distinct statuses and coverage in each identifiable group. One status with full coverage can reveal it for every member. Multiple statuses do not prove safety. An event table alone cannot establish the full population. |
| R05 | Presence, absence or missingness | An empty answer reveals no qualifying event, or a null tuple reveals a missing assessment | Require explicit coverage for the fact disclosed by presence, absence or missingness. Treat a projected missing value as part of the tuple. Never turn denial into an empty success. |
| R06 | Inference across answers | Two overlapping filters or cuts reveal one person's contribution | Compare canonical scopes and protected contributor sets where available. Check differences, complements and previously released facts for the same audience. Withhold unsupported overlaps. Include equivalent aliases and concurrent requests. |
| R07 | Side effects reveal a protected condition | A request starts failing only when a new rare term appears | Compare protected variants across payload, status, size, timing, handles, repeated calls and caller-visible logs. If a private fact changes an observable outcome without authorization, prohibit the affected class. |
| R08 | Untrustworthy evidence | Missing subject keys, conflicting mappings, duplicate ADSL subjects, orphaned events, incomplete scan | Verify completeness and the applicable key and relationship contracts before trusting the evidence. Never treat unknown as zero, delete inconvenient rows or count duplicated matches as people. |
| R09 | Incomplete or misleading answer | Removing a rare term makes the remaining list appear exhaustive | Require the exact answer to be complete. Truncation, suppression flags and residual totals can also reveal information. Any alternative result needs a separate meaning and review. |
| R10 | Release state changed or unavailable | Revocation during execution, missing history or failed audit commit | Recheck all revisions, serialize competing decisions for this audience and record the release before sending it. On uncertainty emit no values. Treat interrupted delivery as potentially observed. |

## Applying the catalog

Use the [risk matrix](DS-00015-disclosure-risk-matrix.md "DS-00015") for calculation, precedence and review. The following cases illustrate why individual controls can fail.

For history, consider two future exact counts over nested cohorts with identical criteria except one known person. Counts of 12 and 11 each pass a minimum of five. Their difference can establish that person's status. For distinct lists, compare what membership changes imply rather than subtracting list lengths. Even identical lists can hide a difference in support. If the deployment cannot establish a safe comparison boundary, disallow that family of releases. Do not promise detection of arbitrary outside knowledge.

## Why a minimum is insufficient

The following synthetic examples isolate different tests. The number five is only a test parameter.

| Private evidence | What an incomplete check misses |
| --- | --- |
| In ADSL the four cells of sex by age band contain 1, 9, 9 and 1 people in row order. | Each sex and age band separately has ten contributors. The joint output has two singleton combinations. Check R02 and R03 on the actual tuples. |
| All ten people in a known group have a recorded value for a sensitive binary flag and all ten values are affirmative. | The only returned category has ten contributors. Knowing group membership now reveals each member's status. Check R04 even when R02 passes. |
| A term has four contributors in one synthetic replica and five in the other. The replicas differ by one known person's event. | A policy that always refuses at four and succeeds at five would distinguish the replicas. If that distinction is protected, R07 requires the same non-disclosing outcome on both. |
| A term absent from the first list appears after a new cut adds a single known participant. No previous participant's records changed. | Even without a published count, the difference can tie the new term to that person. Check R06 across cuts. |

Keep internal risk findings separate from the user-facing action. For example, R02 can establish that one tuple fails a required minimum. It does not establish that revealing every other tuple is safe. Before considering partial release, reapply R01–R10 to everything the proposed response reveals, including its completeness marker and what is missing.

## Positive controls and review priorities

1. **ADLB.** A new authorized parameter and its ordered visit pairs should pass without a predefined answer list when their relationship and absence are safe to disclose. Preserve numeric order. A novel code alone is not a violation.
2. **ADAE.** Compare identical sets of terms with different private contributor counts. Also test a policy that forbids the success versus refusal distinction. In that policy both variants must be withheld.
3. **ADSL.** Compare an authorized pair of demographic fields with a prohibited treatment combination, including a treatment predicate inherited through a handle. Test a sufficiently large group with one sensitive status.
4. **Across calls.** Replay overlaps in both orders and across restart. Confirm that a lost history, a stale grant or any partial scan prevents delivery. Keep these cases separate from the blind programming assignment.

**Open decision.** Agree which facts and combinations are protected and how to establish the evidence first. Decide separately whether a clearly labeled partial result could be authorized for any use. This draft neither adopts nor excludes partial suppression. An agent must never receive an incomplete answer presented as exact.

For background on release models and risk assessment, see [NIST SP 800-188](https://csrc.nist.gov/pubs/sp/800/188/final). The [ONS confidentiality policy](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics) illustrates attribute disclosure and differencing in published tables. Neither source sets Rowdalf's policy or thresholds.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
