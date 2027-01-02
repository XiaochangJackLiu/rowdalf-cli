# Rowdalf development roadmap

**Phase 2 · Implementation merged, qualification open · 2 January 2027**

Rowdalf is a configuration-first CLI for reading and querying SDTM and ADaM datasets. The [product definition](product.md) explains how a programmer and an agent can investigate study definitions, resolve missing evidence and draft downstream programs. **No patient-level data may enter any model used by the agent.** Rowdalf governs its own responses. The deployment must protect other access paths.

The draft [priority list](roadmaps/R-00001-development.md) links the [Phase 2 milestone](milestones/M-00001-controlled-queries.md) and the later [source and knowledge milestone](milestones/M-00002-source-knowledge.md). Use `docbokki milestone M-00001 --json` to check which Features still need acceptance. The phase plans below specify dependencies and review gates.

## Implementation plans

Each phase has [one branch and one pull request](../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase). Use the plans for implementation order and review criteria. Track current progress in the open phase PR.

| Phase | Branch | Status or prerequisite |
| --- | --- | --- |
| [1 · Study queries and validation](plans/phase-1.md) | `phase/1-study-queries` | Merged in [PR #6](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6) |
| [2 · Read-only clinical queries](plans/phase-2.md) | `phase/2-repeatable-adoption` | Merged in [PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7) · [Synthetic evaluation](plans/phase-2-evaluation.md) completed. SQL feasible on both cases. Original usefulness threshold unmet. Deployment open. |
| [3 · Stable distribution](plans/phase-3.md) | `phase/3-stable-distribution` | Planned. Agree on the support matrix and the prior version for upgrade tests. |

## Product boundary

| Responsibility | Owner |
| --- | --- |
| Maintain user-wide policy, review clinical definitions and authorize exceptions | Policy and clinical owners |
| Register authorized sources automatically, query clinical datasets, manage scoped knowledge, enforce disclosure policy and record decisions | Rowdalf |
| Authenticate the caller, protect configuration and govern direct access to files, credentials and tools | Statistical computing environment and deployment owner |
| Derive analysis populations, run statistical methods and generate clinical tables, listings and figures | Downstream R, Python or SAS programs in an authorized environment |

A caller who can independently open the source file can bypass the CLI. Rowdalf cannot govern that separate access or control how a caller uses an approved response. A shell agent on the study machine therefore needs deployment controls if direct reads must be prevented. A mandatory local service would add operational complexity without changing the accountability for host access.

## How the preview works

Start with the [public preview](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) and [workspace architecture](architecture/A-00001-workspace-boundaries.md). Native preview checks cover Ubuntu 24.04 x86-64 and experimental, unnotarized macOS on Apple Silicon. The [Phase 1 changes](plans/phase-1.md) on main include validation and an opt-in Dataset-JSON reader absent from this preview.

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

## Phase 2 · Read-only clinical queries

**Current stage.** The [private worker](plans/phase-2-controller.md) implements two approved ADLB questions on synthetic data. Try the [laboratory tutorial](plans/phase-2-tutorial.md). The public CLI remains on version 1. The [design review](plans/phase-2-design-review.md) records risks. The [qualification record](plans/phase-2-checks.md#two-stage-assessment-update) separates the two blind comparisons from [deployment checks](plans/phase-2-deployment.md) still required on the target host.

**What we learned.** The [second comparison](plans/phase-2-evaluation.md#results-by-case) produced three fully supported SQL submissions out of four, including one on each case. One participant listed the correct observations but drew an unsupported conclusion about required visits. Under the original rule, that error prevented a positive finding on additional usefulness. Both comparisons demonstrated recovery after refusals. The [prospective rubric](design/DS-00012-observed-evaluation.md#scoring) separates information gained from clinical interpretation. Both original decisions stand.

**Goal.** Let an agent explore SDTM and ADaM under clinical disclosure policy. Start with distinct parameter and label pairs, then filter by a discovered parameter and order its visit pairs. No predefined answer list is required. The worker uses restricted SQL over a typed plan. Preserve existing version 1 commands.

| Work | Disposition |
| --- | --- |
| [Clinical queries](features/F-00023/F-00023-observed-disclosure.md) and [engine specification](design/DS-00013-query-engine.md#query-capabilities) | First priority. Authorize the actions, field combinations and output of a query, including earlier filters and disclosures. |
| [Study tutorial](features/F-00012/F-00012-study-tutorial.md) and [independent assessment](features/F-00017/F-00017-programming-evaluation.md) | Test the installed CLI on an [exploratory task](design/DS-00012-observed-evaluation.md). Require a blind comparison of interfaces under equal permissions and a separate comparison of SQL with and without observed answers. |
| [Organization defaults](features/F-00018/F-00018-organization-defaults.md), [onboarding](features/F-00014/F-00014-study-onboarding.md) and [semantic view](features/F-00016/F-00016-study-semantics.md) | Reuse current controls and approved definitions. Keep existing workspaces as regression cases. |
| [Automatic registration by path](features/F-00019/F-00019-source-registration.md) | Retain the direction. The same query engine should work through both bindings. |
| [Multi-dataset queries](design/DS-00013-query-engine.md#multi-dataset-queries) | Required after the single-dataset milestone. The [engine comparison](plans/phase-2-backend.md) includes ADSL to ADAE join diagnostics. Review timing and disclosure separately before enabling joins. |
| [Basic aggregation](features/F-00010/F-00010-teae-by-arm.md) | Evaluate grouped counts after distinct queries. Review repeated and complementary releases separately. |
| [Knowledge packages](features/F-00020/F-00020-knowledge-packages.md) and [agent updates](features/F-00021/F-00021-knowledge-updates.md) | Proposed deferral. Existing lookups stay useful. Package sharing and writes are independent of query delivery. |

**Exit criteria.** Review the [scope and decision conflicts](plans/phase-2.md#design-review). Complete the blind evaluation. Demonstrate useful exploration, safe denial, reference compatibility and independent disclosure checks. Report [host isolation](features/F-00005/F-00005-shell-isolation.md) separately. Keep clinical analysis and reporting in downstream programs.

## Phase 3 · Qualify stable distribution

| Workstream | Evidence for a support claim |
| --- | --- |
| Compatibility | Verify clean install, upgrade, rollback and configuration migration. Preserve active policy, state and audit integrity. Evaluate explicit updates separately. |
| Platforms | Reproduce native checks for each supported target. Assess macOS signing and notarization and Windows support separately. |
| Release | Repeat reader, query and disclosure checks on the exact candidate and matching skill. Review notices, limitations, recovery instructions and the [publication decision](decisions/D-00001-separate-publication.md). |

**Exit criteria.** A reviewer can identify the tested package, targets, reader fixtures and disclosure policies and reproduce the checks. Document remaining limitations before publishing.

## Next steps

Review the [query engine](design/DS-00013-query-engine.md), [disclosure controls](design/DS-00011-observed-sets.md) and [earlier decisions](plans/phase-2.md#approved-designs). Follow the [implementation order](plans/phase-2.md#implementation-order) and [qualification handoff](plans/phase-2-checks.md#independent-review-handoff). Keep held-out inputs and answer keys private. The [register](index.md) records review status and evidence.
