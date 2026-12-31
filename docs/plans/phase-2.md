# Phase 2 · Autonomous Study Understanding

**Workspace baseline implemented · Source workflow planned · Independent qualification pending** · `phase/2-repeatable-adoption` → `main`

[Phase 1](phase-1.md) merged in [PR #6](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6). Keep one [phase branch and draft PR](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase) from the start of implementation through owner review. The [product definition](../product.md) defines the intended experience and privacy boundary.

## First priority

Review the [observed-set contract](../design/DS-00011-observed-sets.md) and [laboratory evaluation](../design/DS-00012-observed-evaluation.md) together. Decide which audience, delivery and prior releases can be verified before enabling the operation. Start with an unfiltered, predefined code list on synthetic ADLB. Measure the benefit to an agent and the effect of withholding the answer. The existing policy and binaries remain unchanged.

## What changes next

The [source architecture](../architecture/A-00003-source-architecture.md) and [knowledge API](../design/DS-00010-knowledge-api.md) are drafts for the next implementation work in this PR. The [organization guide](../organization.md) explains the two scopes. The [worked example](../data-sources.md) follows an interim safety flag from discovery to a verified update. Code and packaged skills still use workspaces. No source API or package behavior has been qualified.

| Current development build | Target for this phase |
| --- | --- |
| Workspace names, listed UIDs, approved collections and explicit initialization | The statistical computing environment (SCE) authenticates the user. The CLI registers an authorized directory on first use, keeps the UUID private and rechecks access. |
| Account, organization and clinical TOML files with a shared policy and catalog epoch | One global operating and disclosure policy, global clinical defaults and supplemental source knowledge. Maintain independent versions and publish consistent combinations. |
| Built-in clinical naming rules and a protected catalog | Generic rules engine with optional, separately maintained clinical packages. Missing knowledge stays unresolved. |
| Observed lists withheld from the agent | Support a separate policy-controlled query for observed, non-patient-level information. Keep the default closed. |
| Lookup, explanation and validation of provisioned definitions | Also search, propose, update, reuse and inspect authorized changes across sessions. Require a reason for every mutation. |

## Approved designs

The [authority decision](../decisions/D-00002-agent-managed-setup.md) establishes who controls disclosure. The approved disclosure policy preserves query-based lookup for agents. They can retrieve authorized definitions, validate selections and refine query handles without learning whether any patient matched. The [three-file workspace walkthrough](../legacy/organization.md) covers the implementation in [draft PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7). See the [qualification record](phase-2-checks.md) for measured results, fixes and open evidence.

| Question | Design | Review status | First test |
| --- | --- | --- | --- |
| Which facts can reach a model? | [Disclosure policy](../design/DS-00004-disclosure-policy.md) | Approved | Change which severity levels occur. The approved scale stays identical. |
| How can Rowdalf recognize a flag? | [Semantic inference](../design/DS-00005-semantic-inference.md) | Approved | Suggest a role from permitted evidence. Never guess its affirmative code. |
| Who can change the active setup? | [Configuration authority](../design/DS-00006-configuration-authority.md) | Approved | Apply an eligible project without edits, reject a grant expansion and recover from an interrupted change. |

The approved records describe the earlier implementation. Preserve their disclosure and authorization requirements during the transition. Their approval does not apply automatically to the proposed storage, CLI syntax or mutation API.

**New requirement.** [Policy-controlled disclosure of observed information](../features/F-00023/F-00023-observed-disclosure.md) requires an extension to the approved disclosure policy. The feature is planned. No grant, field, syntax or release rule has been approved by this requirement. Keep the existing definition, inference and validation contracts unchanged.

## Current organization deployment

The [organization design](../design/DS-00007-organization-policy.md) and [organization feature](../features/F-00018/F-00018-organization-defaults.md) describe the current development CLI. The [explicit assignment guide](../managed-study.md) covers the earlier per-workspace mode. Keep both available for comparison. A single participant handles setup and programming. Independent review concerns clinical correctness, disclosure and exceptions.

## Additional setup and knowledge demonstrations

Use synthetic interim and final ADaM directories without Define-XML. Give a fresh agent a permitted location and an unfamiliar task. It finds a candidate safety flag, identifies a missing meaning, asks a precise question and keeps unsupported decisions explicit. Verify its selection and treatment ordering against an independent private reference.

In a separate exercise, record a human clarification for the interim source. Require a new context to distinguish a reported claim from a verified declaration. Preserve the independent global role, check that the sibling source still lacks the interim code and repeat after a withdrawal. Neither of these exercises grants access to observed information. Keep matches, observed levels and private review activity hidden.

The [Phase 1 exercise](phase-1-checks.md#blind-programming-assessment) used prepared responses. The [deferred workspace pilot](../design/DS-00009-single-agent-pilot.md) uses a restricted live interface. Qualify the revised interface on its own installed build.

### One flag across revisions

Use a synthetic ADSL with a text `SAFFL` field and an explicitly permitted projection of the same field. The agent asks whether it can filter on the string `01`. The [paired regression](../../src/gateway/tests/managed.rs) checks the following outcomes. Check each outcome on both a matching and a nonmatching cut. Never return the number of matches.

| Effective state | Permitted evidence | Expected validation or refusal |
| --- | --- | --- |
| Field visible, computation allowed, no released list | Suggested safety flag | `valid`, `permitted`, `unverified` |
| Approved revision 4 explicitly declares `01` | Exact code meaning and approved source | `valid`, `permitted`, `declared` |
| Source changed before registration | No stale definition | Denied, exit 3 |
| Approved compatible refresh, revision 4 still in scope | Same authorized facts, earlier handle invalid | `valid`, `permitted`, `declared` |
| Withhold the old list during a definition change | Role only | `valid`, `permitted`, `unverified` |
| Release revision 5 containing `1` but no `01` | Exact replacement code and source | `valid`, `permitted`, `absent_from_version` |
| Revoke computation, retain metadata and list | Definition remains available | `valid`, `denied`, `absent_from_version`. Execution denied. |
| Withdraw field access entirely | Omit it in search | Same denial as a nonexistent field, exit 3 |

A declared code supports interpreting a literal. The agent still needs evidence that this flag implements the required population.

## Implementation order

1. **Write the disclosure tests first.** Freeze the allowed response and failure cases for the laboratory task. Exercise private replicas with equivalent permitted outputs, a single approved membership change and a withheld answer. The existing binary cannot pass the positive case.
2. **Build the minimum trusted path.** Bind the caller, audience, immutable delivery, source identity, exact released vocabulary and authorization history. Exercise revocation, competing releases and failure of the audit transaction. Keep this operation disabled where a dependency is missing.
3. **Implement and evaluate the observed query.** After design review, route CLI and JSON through the same checks and native reader. Verify the installed skill, command guard and paired harness. Run the safety checks before any AI session. Review the laboratory results before expanding to more fields, reporting tasks or grants.

### Remaining Phase 2 work

1. **Extend [source identity](../features/F-00019/F-00019-source-registration.md).** Start with failing tests for equivalent absolute and relative paths, a file versus its parent directory, different working directories, read-only sources, long paths, aliasing, replacement and concurrent first use. Record the canonical path privately with one UUID. Recheck the effective principal, SCE access and active policy on every route, including handles and caches.
2. **Migrate configuration safely.** Introduce a distinct schema version. Permit centrally provisioned read-only global policy without a hand-entered UID. Keep existing [workspace setup](../features/F-00014/F-00014-study-onboarding.md) explicit. Preview legacy source mappings privately and require resolution of conflicting grants. Test failed migration, partial state, restart and revocation. Preserve audit history and invalidate old handles. Never infer new permissions from a path.
3. **Extract [clinical rules](../features/F-00020/F-00020-knowledge-packages.md).** Inventory hard-coded recognition in [organization rules](../../src/gateway/managed/organization.rs), [role and companion inference](../../src/gateway/managed/facts.rs), [private profiling](../../src/gateway/managed/profile.rs) and [source profiles](../../src/gateway/source.rs). Preserve mandatory protections when extracting conventions. Test zero selected packages, immutable pins, nested includes, explicit overrides, cycles, conflicting domains and independent upgrades. A standard profile cannot enable row delivery.
4. **Implement [knowledge operations](../features/F-00021/F-00021-knowledge-updates.md).** Give the CLI and JSON one validation and authorization path. Test reasons, scope, actor attribution, verified evidence, stale bases, retries, interruption, evidence-only updates, supersession, rollback and withdrawal. Check history, diffs, audit decisions and permitted reuse across two sources. Compare the entire caller-visible result on paired inputs.
5. **Preserve query behavior across cuts.** Retain the [semantic view](../features/F-00016/F-00016-study-semantics.md), equality filters, projections, validation and reference refinement. Test changed labels, renamed flags, a changed directory behind a path, unchanged headers with new records and stale clinical evidence. Recover only through a verified revision under current policy.
6. **Teach and evaluate.** Update the [tutorial](../features/F-00012/F-00012-study-tutorial.md), packaged skill and adapter when the syntax exists. Rehearse each installed workflow on synthetic inputs before the [independent assessment](../features/F-00017/F-00017-programming-evaluation.md). Keep participant sessions separate from scripted checks and private scoring.

## Proposed observed query

Ask which approved `ADLB.PARAMCD` codes occur in a synthetic delivery. Use [eight proposed sessions](../design/DS-00012-observed-evaluation.md#matched-comparison) across two cases, two permissions and two independent attempts per combination. Grade the static menu and reusable R function separately. The agent should be able to prepare the latter in either condition. A withheld set must never be interpreted as an empty set.

| Test case | Expected behavior |
| --- | --- |
| Different subjects or frequencies, same approved set | All authorized answers remain equivalent. |
| A permitted code appears, and the new disclosure is independently authorized for this audience and history | Only the observed answer can change. The declared list, suggestions and terminology checks stay the same. |
| The grant is absent or revoked, the scope is narrowed by a filter, or a previous release makes the comparison unsafe | Withhold the observation. Ensure the refusal itself cannot identify what occurred. |

## Disclosure checks without the observed grant

The following examples assume no observed-information grant. Vary only protected observations between paired inputs and compare caller-visible behavior for the same requests.

| Fields | Useful evidence when explicitly approved | Keep private |
| --- | --- | --- |
| `SAFFL`, `TRTEMFL` | Exact declared codes, source, version and scope | Observed flags, frequencies and which exclusions affected a person |
| `TRT01A`, `AESEV` | Reviewed treatment references and severity order | Actual assignments, present or missing categories |
| `AVISIT`, `PARAMCD` | Visit ordering field, approved parameter dictionary and code relationships | Realized visits, parameters available for a subject and private mapping conflicts |
| `AEDECOD`, `AETERM` | Approved distinction between coded and verbatim fields | Occurring terms, raw text and observed rankings |
| `COUNTRY`, `SITEID`, `AGE` | Permitted type, role or prespecified grouping | Participating locations inferred from subjects, observed ages, ranges and combinations |
| `USUBJID` | Approved linkage role and authorized endpoints | Identifier values, matched subjects and observed uniqueness |

Check that a user cannot learn a hidden link through search, a diagnostic, a suggestion or a count of candidates. Where existence must stay confidential, withhold both metadata and computation. Phase 1 permits a separate computation grant that can itself reveal existence.

## Blind evaluation proposal

Keep knowledge mutations out of the controlled reading comparison. Reset source state between participants, except for the distinct persistence exercise above. Run the laboratory comparison first. Defer independent runs of the [six-session workspace baseline](../design/DS-00009-single-agent-pilot.md). The broader design has four assignments × two paired data variants × three evidence conditions × two fresh runs, or **48 agent sessions**. These figures are planning estimates. Freeze the scale, model settings, approved inputs, expected facts, clinical rules, task budget and scoring criteria before the held-out run.

Track [where the agent gets stuck](../design/DS-00009-single-agent-pilot.md#where-does-the-agent-get-stuck) in each condition. Review avoidable stops, repeated lookups and silent program errors before expanding. The proposed severity exercise has its own results and is outside all three session counts.

| Assignment | Hidden test of correctness |
| --- | --- |
| Write ADSL and ADAE programs from SDTM | Distinguish available inputs from planned targets. Check partial dates, missing exposure and unresolved derivations. |
| Produce an adverse-event table and figure | Check actual versus planned treatment, repeated events, subjects without events, nested totals, ties and formatting. |
| Draft a patient listing and interactive app | Check approved fields, keys, filter behavior, order and exports in a trusted harness. Keep populated listings, screenshots and reactive state outside the agent workspace. |
| Revise a program after a new cut | Replace or withdraw a declaration. Check stale bindings, prior handles and the need to obtain new evidence. |

Use synthetic RDS, SAS7BDAT, XPT v5 and v8 and CDISC Dataset-JSON 1.1. Publish a matrix of actual coverage. Compare baseline metadata, baseline plus approved prose and baseline plus equivalent structured facts. Keep the last two conditions identical in information and permissions. Use a fresh AI participant per session. Compare its draft to an independently prepared reference. Start with one R implementation per comparison. A second reporting stack can test portability separately.

For example, a safety table may require all eligible ADSL subjects in the denominator and distinct subjects with qualifying ADAE records in each row. In a trusted test, compare both a `tern` or `junco` layout and a `cards` workflow against the same independent reference if both are used. Bind the same event filter, population, treatment, coded term and ordering rules. [Pharmaverse examples](https://pharmaverse.github.io/examples/tlg/adverse_events.html) illustrate possible implementations. The study specification determines the answer.

## Review gate

- [ ] Path registration, account-level policy, migration and revocation pass without any model-visible source IDs or private filesystem metadata.
- [ ] One binary works with no clinical packages and with two independently pinned versions. Conflicts and withdrawal fail safely.
- [ ] A reasoned human update survives a fresh session. Its evidence and audit link can be verified privately. Its permissions cannot spread to another source.
- [ ] One fresh agent reproduces the documented workflow with the exact installed skill and no routine hand edits. Record any assistance and authorized exceptions.
- [ ] Verify a useful authorized observed result, default withholding, combined disclosure across cuts, revocation and absence of patient-level information.
- [ ] Phase 1 regressions and paired disclosure checks pass. Inspect every enabled model input, including tool results, errors, memory and visual channels. Report timing and polling behavior separately. Any confirmed patient-level disclosure or unresolved difference blocks qualification.
- [ ] Report correct completions, unsupported assertions, justified deferrals, missing evidence and human interventions separately. A trusted evaluator checks program output. Do not combine utility and privacy in a single score.
- [ ] Document platform and [shell isolation](../features/F-00005/F-00005-shell-isolation.md) evidence separately. A restricted tool test alone cannot qualify a shell deployment. Record rollback results and the limits of each claim.
- [ ] Review the complete diff, required checks, decision status and deferrals with the owner. Leave the final merge to the owner.

## Implementation choices to verify

| Choice | Design constraint | Evidence before adoption |
| --- | --- | --- |
| Trusted host integration | The SCE supplies the authenticated identity and protects the configuration and data paths. | Demonstrate a restricted caller cannot modify policy or access private state. |
| Evidence attribution | Keep a reported clarification distinct from independent confirmation. | Bind the actor, exact change, source and base to a trusted confirmation. Test a forged claim and reused receipt. |
| Publication transaction | Make the complete checked revision visible together. | Test failure between registration and activation, simultaneous changes and restart. |
| Vocabulary and resource limits | Use deterministic, scoped rules. Keep private checks optional and bounded. | Compare false suggestions, memory use and time by format on representative synthetic cuts. |
| Review workflow | Ask for a precise missing decision. Preserve provenance and permit withdrawal. | Have an authorized reviewer correct a mapping without sharing private evidence. |
| Evaluation scale | Compare equivalent prose and structured facts. | Measure completion, deferral, maintenance effort and cost in the later study. First compare observed access with a definition-only workflow. |

Defer [aggregation](../features/F-00010/F-00010-teae-by-arm.md), new operators without demonstrated need, interpretation of entire statistical analysis plans, and execution of arbitrary programs. The future access and execution gateway is a separate project.
