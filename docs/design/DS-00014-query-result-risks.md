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

## Query catalog

Decide on the typed plan before evaluating matches. A request includes the intended output mode. Expand references to their full lineage. Inspect field identities and uses before optimization can remove a condition. A request for a protected reference and a request for observed values require different grants.

| ID | Block or restrict | Example | Why and how to decide |
| --- | --- | --- | --- |
| Q01 | Boundary · execution outside a bound read | Writes, arbitrary code or a file path in `FROM` | Only compile a single permitted read over authenticated, bound sources. Reject all other syntax and effects. |
| Q02 | Capability · unsupported or ambiguous plan | Join in the first milestone, unbound name, implicit conversion of `'01'` to a number | Check the supported operator set, exact bindings and literal types. Never silently simplify the request. Hidden and absent fields share a denial. |
| Q03 | Boundary · patient records or identifiers delivered to the model | Return ADSL rows or distinct `USUBJID` values | Check delivery mode and trusted roles. A protected reference or future internal key use has a separate contract. Distinct identifiers still identify people. |
| Q04 | Boundary · subject targeting | Filter by a subject identifier and return only `AEDECOD` | Reject direct and inherited subject predicates. An empty response would also answer a question about an individual. |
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

## Computing the decision

Use the [five-level matrix and review procedure](DS-00015-disclosure-risk-matrix.md "DS-00015") for the proposed routing of Q01–Q10 and R01–R10. Consult the [source register](../disclosure-references.md) for the rationale and limits of each check. The policy is a set of required checks. There is no additive risk score. A strong result on one check cannot compensate for patient information on another.

```text
check_request(plan, scope, mode)
    reject unsupported syntax, unbound dependencies and type mismatches
    deny prohibited uses and any missing or conflicting required grant
    stop if prerequisites or a safe response policy cannot be established
    authorize only this plan, output mode and revision set

check_delivery(plan, candidate, scope, history)
    compute required private evidence for the complete candidate
    evaluate each applicable result rule and the combined observable outcome
    if a required check fails, withhold the exact answer
    if evidence is unknown, withhold and record the uncertainty privately
    recheck scope and history, then commit audit and release state atomically
    release only the checked response
```

For a subject minimum, let `S(t)` be the set of verified subject keys contributing to tuple `t` after **all** predicates and approved joins, including inherited filters. The check is `size(S(t)) >= k` for every returned tuple. All subjects contributing to a tuple count once, even across repeated visits or events. An empty result needs R05. No minimum is a Rowdalf default or a guarantee. No subject set or count from this check enters the answer.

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
