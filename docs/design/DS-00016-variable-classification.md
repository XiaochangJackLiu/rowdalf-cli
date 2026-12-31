---
schema: 3
uid: DS-00016
type: design
slug: variable-classification
state: draft
approval: null
---

# Variable classification and query disclosure policy

## Review in one page

**What may an agent learn by querying a clinical dataset?** Rowdalf should let an agent discover facts such as which visits have ALT records while preventing it from obtaining a participant's observations. The same visit label can be routine in one study and disclose a clinical fact about a known participant in another.

This draft brings the policy decisions, configuration, examples and acceptance criteria together for review. It proposes how to supply facts to the [existing risk matrix](DS-00015-disclosure-risk-matrix.md "DS-00015"). That matrix remains the single decision procedure. The [ADLB decision](../decisions/D-00003-controlled-observations.md "D-00003") and [delivery rules](DS-00011-observed-sets.md "DS-00011") continue to limit what may be piloted. No observed output is enabled by this draft.

| Question | Design direction |
| --- | --- |
| What does a field represent here? | The organization assigns three independent attributes through named classification profiles and rules matching the trusted schema. |
| What can the agent do with it? | Keep permissions separate. Grant selection, filtering and ordering at variable level within one authorized scope. Deny missing permissions. |
| What can be combined? | Assess all field uses in the typed query, including hidden filters. Apply organization limits without enumerating every combination. The first pilot retains its two approved relationships. |
| When does a result become attributable? | When the observable answer together with the audience's available facts establishes a protected fact about a particular person. Neither a column flag nor the number of contributors decides this alone. |
| Who intervenes? | Run eligible requests automatically. Route only authorized exceptions to an independent reviewer. Keep mandatory stops in force. |

**Agreed direction.** Named profiles, pattern matching, independent attributes, variable-level control and deterministic assessment. **Recommendations for review.** Profiles carry classification only. Use the matching and precedence rules below, two independent dimension limits and whole-answer decisions. The names, limits and TOML syntax illustrate a synthetic policy.

## Follow one clinical question

An agent is writing a lab table with a downstream R program. The SAP names ALT. The agent needs the observed visit labels and their numeric order to prepare the table layout. It can ask directly even if it learned the code from another tool. If it needs to discover codes first, it can ask the first question too.

```sql
SELECT DISTINCT PARAMCD, PARAM
FROM ADLB
ORDER BY PARAMCD, PARAM;

SELECT DISTINCT AVISIT, AVISITN
FROM ADLB
WHERE PARAMCD = 'ALT'
ORDER BY AVISITN, AVISIT;
```

For the pilot, request values explicitly on one authorized ADLB cut. The complete projection, resolved order and predicates above define the two eligible shapes. A direct follow-up gets the same checks as one after discovery, including the actual prior history. A code supplied by the caller conveys no authority. Even an empty answer tells the caller something.

| Study context | What the agent may learn |
| --- | --- |
| Routine visits, authorized labels and occurrence, all checks pass | An ordered answer such as `[["Week 2",2],["Week 6",6]]`. No measurements, identifiers or contributor counts. |
| Protocol reserves Week 6 for the sole sentinel participant only on suspicion of liver injury | Withhold the mapping whether Week 6 appears or not. Presence would confirm suspicion. A refusal only when it appears would do the same. |
| Required schedule assessment unavailable | Withhold the affected mapping until trusted evidence is available. Rowdalf cannot infer a protocol exception from the column names. |

The second study needs a study restriction covering the entire affected question. Suppressing Week 6 alone could give the agent a false complete schedule. The first study supplies a positive control against a system that refuses everything.

```mermaid
flowchart TD
    A["Agent asks a question"] --> B["Parse, type and bind the full plan"]
    C["Trusted schema and named profiles"] --> B
    D["Organization grants and narrower source rules"] --> E
    B --> E["Check field uses, combinations and computation risk"]
    E -->|Authorized| F["Run privately on the bound cut"]
    F --> G["Assess complete result and observable response"]
    H["Audience history and study evidence"] --> E
    H --> G
    G -->|Authorized| I["Recheck and commit audit and history before handoff"]
    I --> J["Deliver complete approved answer"]
    E -->|Stop or eligible review| K["No answer pending a valid decision"]
    G -->|Stop or eligible review| K
```

A denial ends the request. Only an eligible hold can resume, at the exact stage reviewed. The diagram omits technical repair messages and independent reference-only operations.

## What Rowdalf protects

Assume the audience knows the protocol, specifications and ordinary study context and remembers earlier interactions. Include additional facts the deployment knows this audience has. The organization must supply restrictions or verified assurances where those facts matter. An agent may know literals independently. A model never decides what a field means or whether a result is safe.

* **Prevent** participant rows even without names, identifiers, subject targeting and established attribution of membership or a clinical fact. Apply the same protection to errors, metadata, artifacts and observable changes of behavior.
* **Mitigate and test** singling out, inference from uniform groups, presence and absence, comparisons and repeated queries. Withhold where a required check cannot be completed.
* **State the limits** of the guarantee. Arbitrary external rosters, undisclosed encodings, an incorrect trusted classification and bypass through direct file access remain deployment risks. Restrict known cases. The surrounding computing environment isolates the agent from raw files, policy edits and unmediated execution.

The organization can add restrictions such as treatment blinding even where there is no participant disclosure. Clinical derivation, population definitions, statistical verification and generation of tables belong with the SAP, authorized people and downstream R, Python or SAS programs. An agent investigating an unexpected zero can check permitted codes and visit mappings. Exact patient counts stay private. A future Boolean existence test could reveal the same protected fact as a count of one.

## Three independent attributes

Classify a bound variable in its study context. A profile names a reusable set of answers to these questions. It carries no permission, risk grade, clinical derivation or implied inheritance.

| Attribute | Question | Consequence |
| --- | --- | --- |
| `identifier` | Does this value identify or directly link a particular participant, including through a stable pseudonymous key? | Prohibit agent use in the new query path, even for filtering, inherited targeting or validation. Internal subject linkage requires separate private authority. |
| `patient_specific` | Does it describe a participant's characteristic, assignment, measurement or event? | Include it in the patient-specific dimension count. A permitted distinct set still needs result assessment. |
| `quasi_identifier` | Could it help single someone out or link to outside information in this context, alone or in combination? | Include it in the separate quasi-identifier count and assess relevant linkage scenarios. |

Examples below use synthetic local conventions. An organization can classify the same name differently in another scope. No CDISC release or universal field dictionary is embedded in the product.

| Bound field | Identifier | Patient specific | Quasi-identifier | Reason in this example |
| --- | --- | --- | --- | --- |
| `USUBJID` | Yes | No | No | Direct linkage key. The hard stop applies independently of the other flags. |
| `ADSL.AGE`, `SEX`, `RACE` | No | Yes | Yes | Participant characteristics may be known outside the dataset. |
| `ADSL.SITEID` | No | No | Yes | A site descriptor can narrow a cohort even without describing a clinical observation. |
| `ADSL.TRT01A`, `ADLB.AVAL` | No | Yes | No | Assignment or measurement. A public rare measurement could require a stricter classification. |
| `ADLB.PARAMCD`, `PARAM`, `AVISIT`, `AVISITN` | No | No | No | Reviewed test and visit descriptors. Their occurrence can still be attributable. |

**Patient-specific becomes identifiable in context.** A number alone may describe a measurement. An audience that can link the only qualifying record to one person can learn that person's measurement. Conversely, a routine visit descriptor can disclose participation without any patient-specific dimension. Distinguish the ability to isolate a record from the ability to link a person or infer their attribute. Sensitivity is an outcome of assessment. There is no fourth `sensitive` switch.

The reasoning draws on the equivalence classes in [NIST SP 800-188](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-188.pdf) and the discussion of replicability, availability and distinguishability in [HHS guidance](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html). The [reference notes](../disclosure-references.md) explain their limits. The choices here are product design, with no claim of certification or universal safe group size.

## How an organization configures this

For the first pilot a versioned query section belongs in the trusted organization policy for the existing workspace. Bind it to the current policy epoch and digest, catalog, workspace revision, approved collection, dataset, schema, cut, principal, audience and release contract. The [longer-term organization model](../organization.md) puts global policy in `~/.rowdalf/config.toml` with narrower source settings under `~/.rowdalf/`. Clinical defaults and packages can suggest roles. Only trusted policy grants use. The SCE protects files and identities. Policy and clinical maintainers are responsibilities that may be shared by one team.

### 1. Classify many fields with a small library

This is illustrative organization TOML. It cannot be installed in the current build. Each profile defines the three flags once. Rules choose where to apply it. New conventions can be added by changing a versioned policy.

```toml
[query]
version = 1

[query.profiles]
participant_key = { identifier = true,  patient_specific = false, quasi_identifier = false }
descriptor      = { identifier = false, patient_specific = false, quasi_identifier = false }
observation     = { identifier = false, patient_specific = true,  quasi_identifier = false }
demographic     = { identifier = false, patient_specific = true,  quasi_identifier = true  }
site            = { identifier = false, patient_specific = false, quasi_identifier = true  }

[[query.rules]]
datasets = ["*"]
variables = ["USUBJID", "SUBJID"]
profile = "participant_key"

[[query.rules]]
datasets = ["ADLB"]
variables = ["PARAMCD", "PARAM", "AVISIT"]
type = "string"
profile = "descriptor"

[[query.rules]]
datasets = ["ADLB"]
variables = ["AVISITN"]
type = "numeric"
profile = "descriptor"

[[query.rules]]
datasets = ["AD*"]
variables = ["TRT[0-9][0-9]A", "ANL??FL", "AVAL"]
profile = "observation"

[[query.rules]]
datasets = ["ADSL"]
variables = ["AGE", "SEX", "RACE"]
profile = "demographic"

[[query.rules]]
datasets = ["ADSL"]
variables = ["SITEID"]
profile = "site"
```

**Matching contract.** Match the full, exact-case dataset and variable names from the trusted schema before aliases. Alternatives within a list use OR. Dataset, variable and optional bound type use AND. Type names refer to verified reader types normalized for policy, including a common numeric family. An unknown or incompatible binding cannot activate a grant.

| Pattern | Matches | Misses |
| --- | --- | --- |
| `AD*` | `ADLB` and `ADSL` | `XADLB` |
| `ANL??FL` | `ANL01FL` and `ANLABFL` | `ANL1FL` |
| `TRT[0-9][0-9]A` | `TRT01A` | `TRT1A` and `TRT01P` |
| `*DTC` | `AESTDTC` | `AESTDTCX` |

Use literal name characters, `*` for zero or more characters, `?` for exactly one and `[0-9]` for one ASCII digit. Reject unsupported syntax, malformed patterns, empty selectors, unknown profile references, duplicate definitions and invalid types at activation. Keep profiles flat. Match no labels, paths, values or inferred clinical meanings. Show authorized maintainers the expanded matches, overlaps and uncovered fields privately before activation and on schema change. A broad pattern can misclassify a newly added variable. Require fresh binding and content evidence independently of its name.

**Resolve each flag separately.** Across applicable central rules, any true wins, otherwise an explicit false wins, otherwise the flag is unknown. Neither file order nor a more specific name can undo a true. An unmatched variable stays unknown. For instance, applying both `site` and `observation` gives `false, true, true`. Distinct classification matches are allowed. Competing clinical role bindings still fail. A source may add true restrictions, never change true or unknown to false. Withhold any dependent use with incomplete classification. Correct a mistaken central classification by reviewing a new policy revision.

### 2. Grant uses separately

The following fragment belongs to the same organization policy. It illustrates only the field permissions inside one already authorized ADLB scope. An actual binding also needs both stage permissions, verified roles, permitted question shapes, evidence rules, limits and audience authority. The name `lab_visits` cannot create them.

```toml
[query.scopes.lab_visits]
dataset = "ADLB"
selectable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
filterable = ["PARAMCD"]
orderable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]

[query.limits]
max_patient_specific_dimensions = 3
max_quasi_identifier_dimensions = 2
singleton_action = "assess"
```

Use exact bound fields for these lists. Omitted uses are denied. Explicit denials prevail. A field may be filterable while hidden from projection. An allowed projection has no implied sort authority. Separately control schema visibility, protected computation and delivery of values. A name visible only in private evidence must stay out of suggestions and diagnostics.

**Why separate profiles and grants?** Matching `ANL??FL` can classify a new flag immediately without giving the agent permission to filter on it. In a future scope that admits analysis flags, adding `ANL01FL` to `filterable` would let the agent choose that predicate wherever the scope permits it. No per-variable list of SQL operators or templates is needed. The restricted language still checks syntax, types, supported operators and bounds. No extra flag predicate qualifies in the first pilot.

One effective scope must cover the entire plan. A future scope can explicitly allow subsets of its field lists within the applicable limits. Permission for age with sex and separate permission for sex with treatment do not authorize age with treatment. Never merge scopes via a common field. A narrower source rule can remove rights. An agent cannot create a grant by changing a profile, refreshing a catalog or proposing a clinical fact.

### 3. Narrow a study without changing shared policy

This is a **separate** source fragment for the sentinel study. Remove the filter that makes the visit question possible. Discovery can remain eligible if its own assessment succeeds. This deliberately restricts all parameter-specific mappings for this source. A policy maintainer can choose a narrower authorized scope if other mappings are needed.

```toml
[query.scopes.lab_visits]
deny_filterable = ["PARAMCD"]

[query.limits]
max_patient_specific_dimensions = 1
singleton_action = "withhold"
```

The effective caps become one and two. A missing optional restriction inherits its central setting. For a blinded study, remove selection, filtering and ordering of `TRT01A` in every applicable treatment scope and check proxies such as treatment codes and order. A clinical label change cannot remove those restrictions.

## Assess combinations before reading records

Use the [query specification](DS-00013-query-engine.md "DS-00013") to produce one typed plan before optimization. Collect distinct canonical field identities across projection, predicates, ordering and inherited restrictions. Include a field even if a literal came from the SAP, an optimizer removes the predicate or the field never appears in the answer. Count each bound field once per applicable limit. Aliases and repeated uses do not add dimensions. Two different fields bound to the same profile still count twice. Keep internal verification keys outside the caller's field set.

For each limit, count fields whose corresponding flag is true. A field carrying both contributes one to each. Apply the smallest applicable maximum, inclusively. A configured zero forbids that dimension. An omitted optional central cap adds no numerical rule. An exceeded cap denies under policy. It does not prove attribution. An identifier stops the new path regardless of the totals.

The following calculations use only the central example limits of three and two. Assume a separate illustrative ADSL scope covers the stated uses. These are policy tests outside the ADLB pilot.

| Plan dependencies | Patient specific | Quasi-identifiers | Dimension decision |
| --- | ---: | ---: | --- |
| Return distinct `SEX, RACE` and order by `SEX` | 2 | 2 | At the second limit. Continue assessment. |
| Return `TRT01A` filtered by `AGE` and `SEX` | 3 | 2 | At both limits. Check blinding and linkage. |
| Add a `RACE` filter to the preceding request | 4 | 3 | Deny under both limits. |
| Return `SITEID` filtered by `AGE` and `SEX` | 2 | 3 | Deny under the second limit only. |
| Return distinct `AVAL` in a future authorized ADLB scope | 1 | 0 | Within both limits. Assess whether the set exposes individual measurements. |

For example, `SELECT DISTINCT TRT01A FROM ADSL WHERE AGE = 67 AND SEX = 'F' AND RACE = 'ASIAN'` uses four fields even though only one is returned. An independently known literal does not remove the corresponding field. The routine ALT mapping uses three fields and counts zero in both categories. The sentinel example shows why zero cannot certify safety.

## From a valid query to an answer

1. **Check validity.** Separate malformed SQL, unsupported features and type errors from disclosure denials. Offer repairs using only visible schema. A well-typed subject predicate is a disclosure prohibition. Do not scan to diagnose either case. The existing v1 route can compute an explicitly authorized subject predicate into a protected handle. It cannot deliver those rows or pass that authority to the new route. Reject direct and inherited targeting there.
2. **Bind trust.** Verify the authority snapshot, unambiguous roles, study family, cut and audience. Include previous answers, refusals and related releases. Pin the first request even if it starts with a known literal. Invalidate on replacement or revocation. Never silently answer a delayed request from a newer cut.
3. **Decide computation.** Apply all field uses, scope, bounds, mandatory rules and the combination checks above. Assess what success, absence, refusal and activation could reveal. Stop before scanning if there is no permitted route to the requested output. Handle eligible computation review here.
4. **Compute privately.** Execute only the authorized plan. Validate complete contents, missingness, context and contributor evidence where required. Keep raw data, counts, request literals and detailed findings out of agent diagnostics. Reject incomplete scans and truncated answers.
5. **Decide delivery.** Assess the complete proposed response, including empty results and observable differences from other outcomes. Recheck the release history and route any eligible delivery review separately. Never substitute a partial list, zero, false or an empty result for withholding.
6. **Commit before handoff.** Serialize decisions for the audience, recheck authority and history under the release fence, then durably record the decision before exposing it. Record refusals too. Treat an uncertain handoff as potentially disclosed. Stop on unavailable audit storage or unresolved recovery. A retry cannot restore a consumed approval or erase prior disclosures.

### How the flags affect risk

Use the [risk catalog](DS-00014-query-result-risks.md "DS-00014") to identify applicable harms. Supply verified attributes, role combinations, restrictions, findings and evidence status to the matrix. Keep its maximum applicable floor and most restrictive ceiling. The delivery floor cannot fall below computation risk. A field count is never added to a risk grade.

| Level | Interpretation in this design |
| --- | --- |
| 0 · No new patient risk | Authorized definitions independent of observations. Even an empty observed answer falls outside this level. |
| 1 · Minimal | Routine approved visit mapping with all required evidence and no higher finding. Automatic within the effective ceiling. |
| 2 · Medium | A combination designated quasi-identifying by trusted policy. Automatic only with explicit standing authority for that stage and context within the ceiling. |
| 3 · High | An otherwise eligible high-risk context needs independent scoped review. |
| 4 · Definitely prohibited | Subject targeting or established participant disclosure. Always block. |

For example, a future ADSL scope could designate every combination of two quasi-identifiers as quasi-identifying. Then `SEX, RACE` fits the example caps but has at least a medium floor. A standing medium computation grant allows the private calculation. If the delivery ceiling is minimal, even a clean result still needs an eligible delivery review or must be withheld. Adding a third quasi-identifier exceeds the example cap and ends the request before computation.

A policy denial can occur without a level 4 finding. Missing required evidence leaves the decision unassessable. Neither case can be waived through review. For a permitted hold bind a one-use decision to the exact stage, caller, audience, plan, cut, policy, history and proposed result where applicable. Expire it on relevant changes. Recheck before consumption. If review is unavailable, withhold.

### Five checks on the complete interaction

| Check | Private evidence and response |
| --- | --- |
| Uniqueness | For each output tuple count distinct verified subjects after all filters and before duplicate elimination. Also check relevant groups sharing quasi-identifiers. Twenty records from one participant still give support of one. Enforce mandatory minima. |
| Homogeneity | Check whether a known, fully assessed group shares one protected attribute at the relevant time. Even 999 contributors can reveal it. A predicate selecting that attribute cannot establish uniformity in the original population. |
| Coverage | Require an independently justified population and ascertainment rule for conclusions about all members. Nine assessed out of ten leaves one unknown. The absence of a lab record cannot establish a normal lab value. |
| Differencing | Compare additions and removals across overlapping questions, aliases and related cuts. If the only possible contributor to a disappearing visit is known, the difference can reveal their participation. |
| Reconstruction | Assess sequences of answers and refusals. For integer values, “any below 4?” no, “below 6?” yes and “below 5?” no establish a minimum of 5. If only one person could have supplied it, the sequence discloses their measurement. |

**Singleton behavior.** Proposed `assess` adds no automatic outcome. `review` requires an eligible private review or withholding. `withhold` forbids delivery. Apply the stricter applicable action in that order. None weakens a minimum, prohibition or evidence requirement. When support is required, missing trustworthy linkage stops delivery. An empty set has no supported tuple to count and still needs absence assessment.

A visible switch from success to withholding at a private threshold can itself reveal the threshold result. Restrict the entire affected question class consistently if the distinction is unsafe. The [worked experiments](../patient-disclosure.md) include a case where a Boolean answer stays fixed but the refusal identifies a participant's status. These checks target reproducible scenarios. They do not promise exhaustive detection of arbitrary inference.

### What an agent can inspect

Offer the agent a structured description of approved fields, permitted uses and public scope constraints that are independent of protected values. For example, an authorized description might show that `PARAMCD` can be filtered and `AVISITN` can be ordered. Keep private rule matches, study exceptions, support, review reasons and hidden fields out of the response. Include changes in suggestions, timing, retries and generated artifacts in disclosure tests. The agent can request a refresh or suggest a correction. Trusted maintainers review policy changes and record the reason and revision.

## What must be proved before use

| Gate | Required demonstration |
| --- | --- |
| Policy resolution | Expand the example patterns on a synthetic schema. Test exact case, wrong type, malformed patterns, overlapping profiles in reverse order, new fields, missing flags, narrower sources and attempted relaxation. Verify that classification alone never grants access. |
| Query enforcement | Check the two positive ADLB plans and direct `ALT` input. Reject extra predicates, partial projections, unapproved order, unauthorized role unions and inherited targeting. Check all dimension examples, including repeated and hidden fields. |
| Result protection | Use independent expected answers for routine and sentinel variants. Compare full transcripts, including refusal and absence. Exercise singletons, repeated records, missing support, homogeneous groups and changes across cuts. Confirm private ADAE checks remain private. |
| Continuity and recovery | Use one isolated audience under one trusted local controller. Map all sharing users, agents, aliases and copies to the same history. Test simultaneous requests, rollback, restart, crash around handoff and replay of approvals. Withhold if another route escapes coordination. |
| Installed evidence | Repeat on synthetic RDS, SAS7BDAT, XPT v5 and v8, and CDISC Dataset-JSON 1.1. Verify reader equivalence, isolation, role activation, private evidence and independent review replay before the [blind evaluation](DS-00012-observed-evaluation.md "DS-00012"). Measure successful task completion and leakage separately. |

**Before implementation**, freeze the example syntax and limits against a versioned synthetic policy, the SQL and response contracts, and independent expected outcomes. **Before visible delivery**, demonstrate the gates above and obtain the required deployment authorization. Existing matrix examples exercise decisions on supplied inputs. They do not qualify profile resolution or the installed query path.

**Deferred** work includes broader composable grants, joins, Boolean probes, exact counts, partial suppression and knowledge writes. None is required to answer the two pilot questions. The immediate review is whether the classification rules and the separation of permissions give organizations enough control to express both studies without requiring a list of every possible query.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
