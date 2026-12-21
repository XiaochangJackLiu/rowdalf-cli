# Rowdalf development roadmap

**Draft for discussion · 20 December 2026**

Rowdalf is a configuration-first CLI for reading and querying SDTM and ADaM datasets. Its first priority is to help a clinical programmer or agent write R, Python or SAS code from approved study metadata without seeing patient records. Its core promise is to protect patient-level data in every response **through Rowdalf**.

## Implementation plans

Each phase has [one branch and one pull request](../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase). Use the plans for implementation order and review criteria. Track current progress in the open phase PR.

| Phase | Branch | Starting condition |
| --- | --- | --- |
| [1 · Study queries and validation](plans/phase-1.md) | `phase/1-study-queries` | Implementation complete, awaiting owner review |
| [2 · Repeatable adoption](plans/phase-2.md) | `phase/2-repeatable-adoption` | Owner merges Phase 1 |
| [3 · Stable distribution](plans/phase-3.md) | `phase/3-stable-distribution` | Owner merges Phase 2 |

## Product boundary

| Responsibility | Owner |
| --- | --- |
| Select study sources, verify profiles, declare terminology and set access policy | Operator using TOML and authorized CLI operations |
| Read clinical datasets, describe permitted fields, filter, project, refine handles, enforce disclosure policy and record decisions | Rowdalf |
| Restrict direct access to files, accounts, credentials and other tools on the host | Deployment owner |
| Derive analysis populations, run statistical methods and generate clinical tables, listings and figures | Downstream R, Python or SAS programs in an authorized environment |

A caller who can independently open the source file can bypass the CLI. Rowdalf cannot govern that separate access or control how a caller uses an approved response. A shell agent on the study machine therefore needs deployment controls if direct reads must be prevented. A mandatory local service would add operational complexity without changing the accountability for host access.

## How the preview works

Start with the [public preview](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) and [workspace architecture](architecture/A-00001-workspace-boundaries.md). Native preview checks cover Ubuntu 24.04 x86-64 and experimental, unnotarized macOS on Apple Silicon. The next work focuses on query behavior.

1. **Declare.** Account grants live in `config.toml`. Each study workspace has a `workspace.toml` source map and `policies/<dataset>.toml` files. See the [configuration lifecycle](architecture/A-00002-shell-agent-boundary.md).
2. **Apply.** Authorized operators register a source and activate its policy. Editing a proposed source or policy file alone leaves the active revision in place. Verify effective permissions after a change.
3. **Query.** The caller discovers permitted datasets and metadata, applies an equality filter and selects fields. The default result is a [query handle](terms/T-00001-query-handle.md#definition). A later request can refine the result.
4. **Check delivery.** Computation and disclosure are separate permissions. The current [policy validator](../src/gateway/source.rs) limits explicit row grants to `ARMCD` and `ARM` under the `sdtm_ta` trial design profile. The [delivery check](../src/gateway/query.rs) also requires permission for cardinality, projected fields and all filter fields, including inherited filters.

The current binding profiles are generic, SDTM TA and SDTM DM. Test ADaM inputs through the generic profile. Reading a file does not establish that its study semantics, labels or values are appropriate to disclose. The operator must verify the binding and approved metadata.

## Phase 1 · Understand a study and validate a proposed query

**P0.** Start with synthetic TA, DM, ADSL and ADAE. The agent should be able to draft a selection, explain the declarations behind it and identify what it cannot verify. The governed query engine supports this workflow. Executing a query is a separate action.

Treat [ongoing studies without Define-XML](ongoing-study.md) as a first-phase requirement. Start with the permitted file schema. An operator can supply reviewed, versioned terms from a working specification. Keep missing meanings unresolved and repeat the checks on each new cut. Define-XML can inform a later review when available.

The [metadata assessment](metadata-assessment.md) compares the preview with a programmer’s needs. The [clinical reader checks](metadata-assessment.md#clinical-reader-checks) cover RDS, SAS7BDAT, XPT and CDISC Dataset-JSON separately from the held-out evaluation.

| Planned work | Evidence for completion |
| --- | --- |
| [Define what a query may disclose](features/F-00004/F-00004-disclosure-contract.md) | Explicit examples for metadata, computation, row delivery, errors, tasks and audit decisions. |
| [Configure a workspace from TOML](features/F-00008/F-00008-operator-setup.md) | An operator can apply a configuration, verify the active revision and demonstrate revocation. |
| [Discover study metadata](features/F-00009/F-00009-study-metadata.md) and [interpret declared terms](features/F-00011/F-00011-declared-terminology.md) | Approved facts match independent synthetic references. Undeclared or withheld information stays unavailable. |
| [Validate a proposed query](features/F-00013/F-00013-query-validation.md) | Check a selection against authorized schema, types, declared codes and computation grants. The answer stays the same when only the matching patient records change. |
| [Test disclosure across queries](features/F-00006/F-00006-disclosure-regression.md) | Paired studies with the same permitted facts and different protected records produce the expected observable behavior, including after restart and policy changes. |
| [Qualify packaged readers](features/F-00007/F-00007-candidate-evaluation.md) | Report reader fidelity, useful agent outcomes and disclosure findings separately for the exact CLI and skill tested. |

### First end-to-end exercise

Ask a fresh agent to draft the selection for a downstream adverse-event program and explain its assumptions. Give it the approved metadata and validation interface. Keep patient files and the independent reference outside its reach. The [validation example](ongoing-study.md#validate-the-selection) requires the development build. The released preview predates it.

| Request | Expected result under the proposed fixture policy |
| --- | --- |
| Discover TA, DM, ADSL and ADAE and describe approved fields | Authorized structure and declared meanings, with no sample patient rows |
| Check whether the study declares `Y` for `TRTEMFL` | Confirm the authorized declaration or report that the meaning is unverified. Do not report whether the value occurs. |
| Validate the proposed ADAE filter and projection, then draft a downstream code fragment | Explain which assumptions are supported. Return no handle, rows or counts. Independently check the draft against synthetic fixtures. |

Test actual query execution separately to ensure the existing engine still enforces the same policy.

| Request | Expected result under the proposed fixture policy |
| --- | --- |
| Look up the approved TA design label for arm code `01` | The permitted design label, with the leading zero respected |
| Filter synthetic ADAE on `TRTEMFL = Y` and refine the result in a new process | Opaque handles. A successful query alone reveals neither membership nor the number of subjects. |
| Request subject identifiers, individual treatment assignments or event records | A denial without protected content in the response, error or caller-visible audit view |
| Tighten and activate policy, then retry the previous handle | The earlier handle cannot restore revoked access |

The [qualification report](plans/phase-1-checks.md) separates the installed multi-dataset tests from the blind ADAE programming assessment. The standalone [demo](../examples/demo.py) covers one dataset. Use actual tabular RDS, SAS7BDAT, XPT v5 and v8, and CDISC Dataset-JSON 1.1 files for clinical qualification. Check typed fields, labels and missing values in each format. Keep CSV and Parquet compatibility tests separate. Record unsupported or untested combinations explicitly.

**Exit criteria.** The agent drafts a correct selection and identifies missing evidence without observing patient values. Demonstrate correct authorized reads and expected denials through the installed package. Resolve unexplained differences between paired fixtures. A confirmed disclosure fails qualification. A missing check remains pending.

## Phase 2 · Make adoption repeatable

- Use gaps in real programming tasks to prioritize compound conditions, membership tests, missing values and numeric comparisons. Specify the validation and execution rules together for each new operator. Keep dates, joins and observed-value profiling separate until their semantics and disclosure risks are reviewed.
- Publish the [synthetic study tutorial](features/F-00012/F-00012-study-tutorial.md). Have a second operator configure the study and a fresh agent reproduce the query exercise using only the documented instructions.
- Document [same-host shell isolation](features/F-00005/F-00005-shell-isolation.md) as a deployment track. An isolated deployment must demonstrate that the agent can make approved queries while direct file reads and policy changes remain unavailable. Test this before claiming host isolation for any target.
- Evaluate [basic aggregation](features/F-00010/F-00010-teae-by-arm.md) only if a concrete query needs it. Start with a proposed count or grouped count. Consider small groups, repeated requests and inference from combined answers. If introduced, hold risky results for [operator review](design/DS-00003-summary-review.md). Deferring the feature is acceptable.

**Exit criteria.** A new team can reproduce and audit the core workflow. State which host assumptions were tested. Document the decision on aggregation independently.

### Where the adverse-event table fits

Keep the synthetic ADSL and ADAE exercise as an example of the downstream boundary. Rowdalf can help the programmer inspect the approved schema and construct a selection. A trusted R, Python or SAS program with separate authorization defines the safety population, links records, counts distinct subjects, calculates percentages and renders the table. A query handle does not grant an external program access to rows.

The earlier proposal for a built-in treatment-emergent adverse event table is outside the product scope. Complex statistics and execution of arbitrary study programs stay downstream.

## Phase 3 · Qualify stable distribution

| Workstream | Evidence for a support claim |
| --- | --- |
| Compatibility | Verify clean install, upgrade, rollback and configuration migration. Preserve active policy, state and audit integrity. Evaluate explicit updates separately. |
| Platforms | Reproduce native checks for each supported target. Assess macOS signing and notarization and Windows support separately. |
| Release | Repeat reader, query and disclosure checks on the exact candidate and matching skill. Review notices, limitations, recovery instructions and the [publication decision](decisions/D-00001-separate-publication.md). |

**Exit criteria.** A reviewer can identify the tested package, targets, reader fixtures and disclosure policies and reproduce the checks. Document remaining limitations before publishing.

## Next design review

1. Which diagnostics help a programmer correct a query without revealing hidden fields? Start with precise feedback for authorized facts and one neutral response for hidden or absent fields.
2. Which metadata can be trusted for each study? Start with explicit allowlists for fields, attributes and declared codelists. Test sensitive free text separately.
3. Do ADSL and ADAE need dedicated binding profiles? Start with generic bindings and document concrete validation gaps before adding new profiles.
4. What makes configuration changes understandable? Compare the proposed TOML with the active revision and demonstrate how an operator confirms revocation.

Use the [docbokki register](index.md) for planned features, review status and evidence. This roadmap sets their order. Keep held-out study variants, answer keys and raw evaluation traces outside the public repository.
