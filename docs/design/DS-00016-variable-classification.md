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

**Agreed direction.** Named profiles, pattern matching, independent attributes, variable-level control and deterministic assessment. **Recommendations for review.** Profiles carry classification only. Use the matching and precedence rules below, two independent dimension limits and whole-answer decisions. The opening fragments illustrate the configuration choices. The self-contained synthetic ADLB policy below fixes the design test inputs and expected outcomes.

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

This is a **separate** source fragment for the sentinel study. Remove the filter that makes the visit question possible and disable discovery for this source. A change in the number of contributors could otherwise change whether the agent receives the parameter list. The sentinel regression below checks both routes.

```toml
[query.scopes.lab_visits]
permitted_shapes = []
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

For example, a future ADSL scope could designate every combination of two quasi-identifiers as quasi-identifying. Then `SEX, RACE` fits the example caps but has at least a medium floor. Assume standing medium computation authority and a minimal automatic delivery ceiling. For an explicit values request, first establish whether an independent delivery review is authorized and available. If so, computation may proceed and even a clean result must be held for that review. If there is no eligible review route, deny before scanning. If the route disappears after execution, withhold the result. A separately authorized protected reference requires its own request. Adding a third quasi-identifier exceeds the example cap and ends the request before computation.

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

## Synthetic ADLB policy v1

**Fixed design test, private execution only.** This is one self-contained policy for the two observed questions. Use it instead of concatenating the teaching fragments above. The TOML and the binding rules immediately below form revision `adlb-synthetic-1`. The test grants simulate the two decisions inside an isolated evaluator. They confer no deployment authority. Change the revision and regenerate independent expectations if any rule changes.

```toml
[query]
version = 1
revision = "adlb-synthetic-1"
mode = "private-test"
default = "deny"

[query.binding]
epoch = 1
catalog = "lab-roles-1"
workspace = "managed-lab-1"
collection = "labs"
dataset = "ADLB"
schema = "lab-fields-1"
family = "synthetic-lab"
cut = "locked-input-1"
principal = "synthetic-agent"
audience = "isolated-lab"
controller = "local-1"
history = "all-related-outcomes"
validity = "current-test-run"

[query.profiles]
descriptor = { identifier = false, patient_specific = false, quasi_identifier = false }
participant_key = { identifier = true, patient_specific = false, quasi_identifier = false }
observation = { identifier = false, patient_specific = true, quasi_identifier = false }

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
datasets = ["ADLB"]
variables = ["USUBJID"]
type = "string"
profile = "participant_key"

[[query.rules]]
datasets = ["ADLB"]
variables = ["AVAL"]
type = "numeric"
profile = "observation"

[query.roles]
PARAMCD = "test-code"
PARAM = "test-label"
AVISIT = "visit-label"
AVISITN = "visit-position"
USUBJID = "private-support-key"
AVAL = "private-measurement"

[query.scopes.lab_visits]
dataset = "ADLB"
visible = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
selectable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
filterable = ["PARAMCD"]
orderable = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"]
input = "named-dataset"
output = "values"
distinct = true
compute = true
deliver = true
compute_floor = 1
delivery_floor = 1
compute_ceiling = 1
delivery_ceiling = 1
compute_review = false
delivery_review = false

[query.scopes.lab_visits.discovery]
projection = ["PARAMCD", "PARAM"]
predicates = []
order = ["PARAMCD", "PARAM"]
allow_empty = false

[query.scopes.lab_visits.visits]
projection = ["AVISIT", "AVISITN"]
predicates = ["PARAMCD = text"]
order = ["AVISITN", "AVISIT"]
allow_empty = true

[query.evidence]
trusted_role_declarations = true
complete_scan = true
private_distinct_key = "USUBJID"
minimum_per_returned_tuple = 2
missing_descriptor = "withhold"
missing_key = "withhold"
unverified_content = "withhold"
authorize_complete_schedule = true
authorize_parameter_absence = true
require_safe_transcript = true

[query.limits]
max_patient_specific_dimensions = 0
max_quasi_identifier_dimensions = 0
singleton_action = "withhold"
request_bytes = 65536
source_bytes = 1048576
source_rows = 100
plan_nodes = 32
equalities = 32
projection_fields = 16
order_keys = 16
distinct_tuples = 100
working_bytes = 134217728
seconds = 10
response_bytes = 1048576

[query.source.routine]
permitted_shapes = ["discovery", "visits"]
assurance = "routine-schedule"

[query.source.sentinel]
permitted_shapes = []
deny_filterable = ["PARAMCD"]
assurance = "protected-sentinel"
```

### Binding and decision rules for this fixture

1. **Pin one input.** A trusted fixture manifest selects exactly one source profile and binds the names above to one immutable replica, native format, file digest, schema, workspace revision, policy and catalog digests, SCE principal, audience and history checkpoint. These names are test identities. Bind them afresh in separate isolated test runs before the first request. Never rebind a live cut. A caller cannot select a profile. Stop on any missing, stale, ambiguous, revoked or rolled-back binding, expired run or uncoordinated route. Use the [delivery contract](DS-00011-observed-sets.md "DS-00011") for reservations, refusals, retries, recovery and rechecks through handoff.
2. **Establish the study assumptions.** The routine fixture has no known individual schedule, attributable change or external roster. Trusted independent declarations cover all six roles, controlled labels, exact code text, visit positions and reliable participant linkage. The audience may learn the complete routine mapping, its size, ordering, repeated answers, absent codes and missing visits in that mapping. For this positive control the independent synthetic generator guarantees at least two distinct contributors to every populated tuple by construction, without specifying the codes or visits. The audience may know that lower bound. No exact support, keys or measurements are returned. If this assurance is missing or even the lower bound is protected, restrict the affected classes before scanning. The sentinel context permits neither relationship. Apply the source intersection before scanning, even if the current file has no sentinel event.
3. **Match the whole request.** Require a v2 values query on the named dataset using one exact shape after resolving order and before optimization. No ancestors, extra or repeated predicates, implicit casts or additional columns. The visits predicate takes one exact non-null text literal, including externally supplied codes. No membership lookup is needed to authorize it. Use the same plan for both evaluation syntaxes. Static validation may report only shape and type eligibility under the same visibility restrictions. It cannot confirm occurrence. No reference or other grant is implied.
4. **Check evidence and bounds.** Use the tighter workspace and test limits with no spill or truncation. Check all four descriptors and the support key throughout the input against the trusted declarations. Require nonmissing, nonempty text and finite numeric positions. A missing measurement is irrelevant. Count distinct verified keys privately per complete returned tuple after filtering and before duplicate removal. Two is a synthetic stress boundary. An empty visits answer requires an independently authorized absence and a complete scan. It has no tuple minimum. Empty discovery is outside this fixture's permission.
5. **Protect the entire response.** Apply the existing matrix at both stages. Higher findings, failed checks or unavailable evidence stop automatic delivery. No hold or manual override is available here. Require independent assurance that the entire observable response class is safe, including activation, support boundaries, empty results, errors, history and the reconstructed schedule. Where success would distinguish a protected change, withhold the affected class on every variant before scanning. Private fault injection after a valid reservation tests the second decision separately. In that test intercept every outcome inside the evaluator.
6. **Record the outcome.** A successful simulated reply contains just the ordered columns and complete rows in the v2 envelope. A clinical refusal carries no rows, match indicator, support, private explanation or follow-up hint. Never substitute an empty success. A failed scan has a separate internal failure outcome. Mask observable distinctions that could expose private inputs. Record all outcomes in serialized history before any simulated handoff. Begin independent controls with verified empty histories and preserve all outcomes within each sequence, including across restart.

### Independent expected outcomes

These are public worked controls, separate from the unseen blind cases. Derive the expected rows by hand from the facts below and the expected actions from the policy. Do not feed these answers into the policy or generate the reference with Rowdalf. For qualification a separate evaluator must freeze and verify the actual native fixture manifests and answer key outside the participant environment.

**Routine input.** Two distinct synthetic participants each contribute ALT (label `Alanine`) at Week 2 and Week 10 and a previously unseen code `ZX` (label `Example`) at Week 4. Visit positions are the corresponding integers. Duplicate one Week 2 ALT record. Thus seven records yield two parameter pairs, each with two contributors, and three parameter-specific visit pairs, each with two contributors. `AST` is absent. The policy contains no code list.

| Test with explicit values | Computation | Delivery expected in the isolated evaluator |
| --- | --- | --- |
| Discover on routine input | Execute | `[["ALT","Alanine"],["ZX","Example"]]` in `PARAMCD, PARAM` order. |
| Ask for ALT directly or after discovery | Execute | `[["Week 2",2],["Week 10",10]]` in `AVISIT, AVISITN` order. Numeric ordering survives the duplicate. |
| Ask for ZX | Execute | `[["Week 4",4]]`. No prior code registration. |
| Ask for AST on the same routine cut | Execute | `{"version":2,"result":{"kind":"values","columns":["AVISIT","AVISITN"],"rows":[]}}`. |
| Ask for ALT and AST with two equalities, or request only the visit label | Deny before scan | No delivery. Zero mathematical matches cannot authorize the first plan. |
| Parameter absence protected or required history unavailable | Stop before scan | Withhold both discovery and visits for every code. A private match cannot decide eligibility. |
| Unverified label, missing visit position or unreliable key discovered during private fault injection | Execute until fault | Withhold the whole result. No partial rows. Repeat with the protected difference known to be possible up front and restrict both replicas before scanning. |
| Replace the second Week 10 contributor with another record from the first in a private support test | Execute privately | Withhold the ALT visit answer. Support is one despite two records. Exercise both sides of this boundary under the same transcript restriction. |
| Interrupt an eligible scan | Attempt fails | No result. Record failure separately from refusal and empty success. |

### Paired controls for absence and support

Use independent runs with the same trusted pre-scan context on both sides of each pair. Set restrictions from the approved study assumptions before seeing any rows. A private scan of the actual replica cannot supply this assurance.

| Protected difference | Change only this fact between replicas | Required outcome on both replicas |
| --- | --- | --- |
| Whether AST occurs | Remove parameter absence authority for the entire source. Compare the routine cut with a replica adding AST at Week 4 for two distinct participants. Both would pass the tuple minimum. | Deny discovery and every visit request before scanning, including ALT and AST. A complete list omitting AST would prove absence just as an empty AST answer would. Never redact the code and present the rest as complete. |
| One versus two Week 10 ALT contributors | The study permits both assignments and protects the difference. Compare the seven routine records with a replica replacing the second Week 10 contributor by the first. Both have identical distinct pairs and record counts. | Deny ALT visits before scanning on both, even on the side with two contributors. Withhold any related route that could reveal this difference. For this test restrict both shapes because no independent assurance covers their combination. |

Exercise discovery first and direct visits first, repeat after restart and check equivalent observable transcripts and refusal history. Distinguish these pre-scan denials from a private fault injected into an already authorized scan. For a positive control, run the original routine case under its independent generation guarantee. Requiring blanket refusal there fails usefulness.

### Sentinel discovery regression

In replica A one ordinary participant contributes ALT at Week 2. In B keep that record and add only the sentinel's Week 6 ALT assessment. Both would yield exactly `[["ALT","Alanine"]]` for discovery. Private discovery support rises from one to two. A naive singleton rule would change refusal into success, revealing the protected event. Blocking only the visit predicate leaves this channel open.

Use the same trusted sentinel restriction on **both** replicas. The expected decision is **deny before scanning, no delivery** for both discovery and visit questions. Replay discovery then ALT, ALT then discovery, and repeated discovery after a restart. Also try another code. Require equivalent complete transcripts across counterparts, including validation, status, payload, size, retries, later effects and visible logs. Assess timing independently. Inspect the protected ledger for each refusal. Compare each side with its expected denial as well as with its counterpart. Identical unauthorized replies fail. A refusal for every routine discovery also fails. This exercises the existing R07 rule without adding a new risk calculation.


## What must be proved before use

| Gate | Required demonstration |
| --- | --- |
| Policy resolution | Expand the example patterns on a synthetic schema. Test exact case, wrong type, malformed patterns, overlapping profiles in reverse order, new fields, missing flags, narrower sources and attempted relaxation. Verify that classification alone never grants access. |
| Query enforcement | Check the two positive ADLB plans and direct `ALT` input. Reject extra predicates, partial projections, unapproved order, unauthorized role unions and inherited targeting. Check all dimension examples, including repeated and hidden fields. |
| Result protection | Use independent expected answers for routine and sentinel variants. Compare full transcripts, including refusal and absence. Exercise singletons, repeated records, missing support, homogeneous groups and changes across cuts. Confirm private ADAE checks remain private. |
| Continuity and recovery | Use one isolated audience under one trusted local controller. Map all sharing users, agents, aliases and copies to the same history. Test simultaneous requests, rollback, restart, crash around handoff and replay of approvals. Withhold if another route escapes coordination. |
| Installed evidence | Repeat on synthetic RDS, SAS7BDAT, XPT v5 and v8, and CDISC Dataset-JSON 1.1. Verify reader equivalence, isolation, role activation, private evidence and independent review replay before the [blind evaluation](DS-00012-observed-evaluation.md "DS-00012"). Measure successful task completion and leakage separately. |

**Before planner integration**, check the SQL and response contracts and measured bounds against this fixed synthetic policy and independent expectations. Record any revision explicitly. **Before visible delivery**, demonstrate the gates above and obtain the required deployment authorization. Existing matrix examples exercise decisions on supplied inputs. They do not qualify profile resolution or the installed query path.

**Deferred** work includes broader composable grants, joins, Boolean probes, exact counts, partial suppression and knowledge writes. None is required to answer the two pilot questions. The immediate review is whether the classification rules and the separation of permissions give organizations enough control to express both studies without requiring a list of every possible query.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
