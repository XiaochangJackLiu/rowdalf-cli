# How an organization defines disclosure risk

**Proposed policy for Phase 2.** This guide shows how to classify a permitted question, decide whether it may run, then decide whether the answer can be released. The [decision matrix](design/DS-00015-disclosure-risk-matrix.md) defines the five levels. The [risk catalog](design/DS-00014-query-result-risks.md) lists the checks. The examples below run in a test model only. The installed CLI does not accept these settings.

## Start with the fact the agent could learn

Consider a programmer asking which preferred terms to handle in a treatment-emergent adverse event table.

```sql
SELECT DISTINCT AEDECOD
FROM ADAE
WHERE TRTEMFL = 'Y'
```

The agent could learn that an event occurred in this delivery. Repeating the query by treatment could reveal which arm experienced it. A study definition listing possible terms makes neither claim. Classify each use separately.

1. **Identify the audience and scope.** Record who can combine answers, which studies and deliveries are included, what outside facts they may know and which prior releases are relevant. If these assumptions cannot be supported, restrict the class of questions.
2. **Authorize the relationship.** Define the group and allowed field uses under [central policy](organization.md#who-authorizes-an-observed-result). Include predicates, sorting, inherited filters and any linkage. One grant must cover the full request. The risk settings below cannot grant a new operation.
3. **Assign the lowest acceptable level for each applicable fact.** Use the table below. Document why a lower grade is inappropriate and what extra context would raise it. A name match alone supplies no authority.
4. **Decide which evidence is mandatory.** Specify trusted content, keys, coverage, response safety and prior-release checks. For a contributor rule, justify the unit and limits for this audience. Test both sides of each boundary. No universal participant minimum applies.
5. **Choose who may act.** Set the highest level that may proceed automatically for each stage. Decide separately whether an independent human may approve a higher level. Publish only after testing the combined rules.

## Classifying a new role or use

| Level | Question for the policy owner | Example and rationale |
| --- | --- | --- |
| 0 · No new patient risk | Would the authorized answer and its availability stay identical if all patient observations changed? | An approved dictionary definition independent of the delivery. Never use 0 for an observation. |
| 1 · Minimal | Is the fact a reviewed operational dimension whose presence, absence and allowed combinations have low sensitivity for this audience? | An approved laboratory visit mapping for a routine test. A visit specific to a sensitive outcome needs another assessment. |
| 2 · Medium | Does it reveal a clinical outcome or a combination that could help distinguish people, with defined controls and supporting evidence? | Presence of a preferred term across an approved study population. The event is sensitive even when its name comes from a standard dictionary. |
| 3 · High | Would a narrower cohort, linkage, prior release or known population materially increase inference risk while leaving a legitimate reviewable use? | A treatment-specific event list or a rare-disease study where the population is well known. Require independent review. |
| 4 · Definitely prohibited | Would this target a participant, reveal a protected individual fact or violate an explicit absolute prohibition? | Filtering on an individual subject key to learn an event. No reviewer can authorize it. |

Choose the highest applicable level. Missing authority means deny. Unknown evidence means stop and establish the facts. Neither case should be assigned an arbitrary grade. A well-formed SQL statement can be forbidden. A syntax error or a safely reportable type mismatch goes back for correction without clinical scoring.

## What can change

| Decision | Rowdalf boundary | Central policy owner | Source restriction |
| --- | --- | --- | --- |
| Roles and combinations | Require trusted assignments and a complete grant | Classify roles and approved uses. Define higher-risk contexts. | Restrict a use or raise a floor |
| Observations | At least level 1. No participant targeting or patient-level output. | Choose an observed floor from 1 to 4 for each role and group | Raise it or block |
| Automatic action | Levels 3 and 4 never proceed automatically | Set a ceiling of 0, 1 or 2 per stage. For observed data 0 disables automation. | Lower the ceiling |
| Human decision | No override of failed controls, missing evidence or level 4 | Permit review separately for computation and delivery | Remove review permission |
| Evidence | Complete relevant checks, verified authority, safe response channel and audit | Add required protections and justify limits | Add protections or raise minima |

A **floor** is the lowest risk level a matching rule allows. A **ceiling** is the highest level a rule lets Rowdalf handle automatically. Lowering the ceiling changes the action without relabeling the data.

## Worked configuration

These TOML fragments illustrate one observed-result group. They do not define another configuration layer. Group identifiers come from trusted plan resolution. The agent cannot pick a group or submit a grade.

### Global policy

In this example the approved `teae_terms` group covers the query above. It permits projection of the preferred term and an equality test on the treatment-emergent flag with the approved literal. An additional treatment filter requires separate coverage. The test policy uses five and ten solely to exercise the boundaries.

```toml
[policy.risk.role_floor]
preferred_term = 2
treatment_emergent_flag = 1

[policy.risk.group.teae_terms]
compute_floor = 1
delivery_floor = 2
auto_compute_through = 2
auto_deliver_through = 1
review_compute = true
review_delivery = true
minimum_subjects = 5
high_risk_below = 10
```

These settings belong under the global policy in `~/.rowdalf/config.toml` once supported. The role floors apply wherever these roles are used in the approved observed query, including a filter omitted from the output. Group floors capture the extra sensitivity of using the roles together. The compute ceiling explicitly preauthorizes medium-risk computation for this group. The delivery ceiling requires review at medium risk. A different organization could rate `preferred_term` at 3 globally. It would require review before scanning, even with a ceiling of 2.

### Optional source restriction

For a small study, narrow only the affected group in the [source configuration](organization.md). Other groups retain their central rules.

```toml
[risk.group.teae_terms]
compute_floor = 3
minimum_subjects = 8
review_delivery = false
```

The source may request tighter rules only. This example allows a human to approve computation for an authorized protected use. It prevents delivery of the term list because the minimum query grade is now 3 and delivery review is disabled. For a request explicitly asking for visible values, reject it before scanning when delivery is impossible. Never switch it silently to a reference.

## Calculation in order

**Before grading**, resolve an immutable trusted plan and policy. Reject invalid policies, missing grants, forbidden actions and unsupported operations. Identify all relevant roles and contexts before optimization. Include parent restrictions. Check whether the response or a change of status could itself disclose a protected fact.

**Combine restrictions.** Omitted optional source settings inherit the central value. A source cannot introduce a group, lower a floor, raise a ceiling, lower a contributor requirement or restore review. Reject an attempted relaxation at configuration validation. Do not choose whichever rule was listed last.

| Effective value | Calculation for the matched scope |
| --- | --- |
| Risk floor or required participant count | Maximum of the applicable settings |
| Automatic ceiling | Minimum of the applicable settings, capped at 2 |
| Human review allowed | Every applicable rule must allow it |
| Prohibitions and mandatory checks | Any prohibition wins. Every required check must pass. |

**Compute the query level Q.** Take the maximum of the mandatory floor, every bound role floor, the query group floor, inherited risk and any applicable context or source floors. Decide whether this level may run. Do not inspect matches to assign Q.

**Compute the result level R.** Retain Q as a lower bound. Take the maximum of Q, the delivery floor and every applicable finding about the full proposed response, including previous releases. A confirmed disclosure is level 4. A policy test can fail without proving disclosure. The test still blocks release.

For this synthetic rule, count distinct verified participants per complete projected tuple after all restrictions, before deduplication. Let `n` be the smallest such count. Use the following rule only for a nonempty answer with complete trusted keys. An empty answer requires explicit permission to reveal absence. A missing key means insufficient evidence.

| Evidence | Result |
| --- | --- |
| `n < minimum_subjects` | Mandatory failure. Withhold, even from the normal approval route. |
| `minimum_subjects <= n < high_risk_below` | Raise R to at least 3. |
| `n >= high_risk_below` | No increase from this rule. Other findings still apply. |

Both limits must be positive integers. The higher limit must be at least the minimum. The two limits answer different questions. The minimum sets the hard stop. The higher limit sets the end of an extra review range. Equal limits remove that range. Neither determines safety alone. Before enabling these distinctions, check the effect of an observable success, delay or denial across protected variants. If the distinction itself could expose a participant, withhold that class uniformly.

**Route each stage.** Block level 4. Stop on a prohibition, failed check or inadequate evidence. Otherwise proceed at or below the effective ceiling. Above it, require scoped human approval if permitted, or deny the action. Apply [approval binding and final release checks](design/DS-00015-disclosure-risk-matrix.md#human-approval-by-exception) independently at each stage.

## Worked decisions

Assume all other safeguards pass. The counts and grades below are internal evidence. They must stay out of agent replies.

| Scenario | Query | Answer |
| --- | --- | --- |
| Global rule, two terms supported by 12 and 10 participants | Q = max(1, 2, 1, 1) = 2. Compute automatically. | R = max(2, 2) = 2. Review because 2 exceeds the delivery ceiling of 1. |
| Same question, support of 12 and 6 | Same Q = 2 | R = max(2, 2, 3) = 3. Require independent release review. |
| Same question, support of 12 and 4 | Same Q = 2 | The minimum fails. Withhold. Human approval cannot repair the failure. |
| Raise only the central delivery ceiling to 2 | Same Q = 2 | For 12 and 10, release automatically after final checks. For 12 and 6, still review. |
| Small-study restriction above | Q = max(2, 3) = 3 | R cannot fall below 3. No delivery path exists. Reject a visible request before scanning. |

## Before activating a policy

Keep a private entry for each rule revision. Record the group, protected fact, audience, outside knowledge, evidence, chosen floors, ceilings, reviewer authority, expected decisions, owner and reason for change. Use the [source register](disclosure-references.md) to distinguish external guidance from local choices. Test the previous and proposed rules on identical synthetic cases, including refusals, overlapping cohorts and changes between deliveries. Reassess whenever assumptions change.

The [Rust configuration tests](../tests/disclosure_matrix/configuration.rs) read the two fragments above and use the [decision examples](../tests/disclosure_matrix.rs). Run `cargo test --locked --test disclosure_matrix`. This is a reference calculation on trusted synthetic inputs. Production policy resolution, SQL parsing, review authentication, inference checks and enforcement remain separate qualification work.
