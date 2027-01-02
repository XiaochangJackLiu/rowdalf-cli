# Phase 1 · Study queries and validation

**[Merged in PR #6](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6) · 21 December 2026** · `phase/1-study-queries` → `main`

A programmer should be able to draft a downstream ADAE selection from authorized metadata while a study is ongoing. The agent must be able to explain what it knows and what still requires study evidence. See the [roadmap](../roadmap.md) and [phase workflow](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase).

## Starting point

The [reader checks](../metadata-assessment.md#clinical-reader-checks) cover in-process requests and synthetic fixtures. The branch adds CDISC Dataset-JSON and RDS time metadata. It also tests stale data cuts and documents the [workflow without Define-XML](../ongoing-study.md). The published preview predates these changes.

## Current evidence

The [installed study checks](phase-1-checks.md) passed on Ubuntu and macOS. The [operator walkthrough](../operator-setup.md) covers setup, effective grants, rejected changes, revocation and recovery. The [validation protocol](../features/F-00013/F-00013-query-validation.md#validation-protocol) uses live source inspection and independent structure, computation and terminology results. The development CLI and skill include the [worked example](../ongoing-study.md#validate-the-selection). The [blind assessment](phase-1-checks.md#blind-programming-assessment) passed all five programming criteria and both disclosure checks for two synthetic studies. Repeat affected checks if the candidate changes. [PR #6](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6) tracks required checks on the final revision.

## Implementation order

| Step | Work | Evidence for final review |
| --- | --- | --- |
| 1. Agree on observable behavior | Complete the [disclosure matrix](../features/F-00004/F-00004-disclosure-contract.md). Decide how to check schema freshness and how to report errors for denied fields. | Paired examples distinguish useful feedback for visible fields from a neutral reply for hidden or absent fields. |
| 2. Verify the workspace | Complete [operator setup](../features/F-00008/F-00008-operator-setup.md) for a synthetic study. Exercise registration, policy activation, recovery, revision checks and revocation. | A fresh operator can reproduce allowed and denied calls and verify which version is active. |
| 3. Verify study facts | Check the [inventory](../features/F-00009/F-00009-study-metadata.md) and [declared terms](../features/F-00011/F-00011-declared-terminology.md) against independent references. Cover RDS, SAS7BDAT, XPT v5/v8 and Dataset-JSON. | Compare names, types, labels and permitted mappings. Include a cut with no dictionary, withheld terms and a later version change. |
| 4. Add non-executing validation | Implement the agreed [validation response](../features/F-00013/F-00013-query-validation.md) with live source checks. Share type and policy checks with query execution. Update the skill and examples together. | Equality and projection checks report structural, authorization and terminology evidence. Tests prove that validation evaluates no predicate, creates no handle or task and returns no observations. |
| 5. Test disclosure across calls | Run the [disclosure regressions](../features/F-00006/F-00006-disclosure-regression.md) against changed permissions, restart, expired handles, deferred tasks and audit failure. | A seeded disclosure is detected by the harness. Document the effect of each observed difference across paired inputs. |
| 6. Qualify a candidate | Test the [installed CLI and skill](../features/F-00007/F-00007-candidate-evaluation.md) on the claimed platforms. Run an independent programming exercise on held-out synthetic studies. | Record package identity, host, permitted facts, expected denials, agent correctness, limitations and rerun commands. Keep answer keys private. |

## Review gate

- [x] The agent can draft `TRTEMFL = "Y"` with `AEDECOD` retained, cite a declared meaning when available and flag unverified assumptions otherwise.
- [x] Matching and nonmatching studies yield the same authorized validation response. Execution separately checks current permissions.
- [x] The packaged exercise passes with no protected disclosure or unexplained differences. Missing coverage is visible to the owner.
- [x] The phase PR contains a final change summary, evidence at the tested revision, remaining risks and recovery steps. All required checks pass.

A confirmed disclosure blocks completion. If correcting a reader requires withdrawing support, document the affected format, keep unsafe requests denied and rerun the affected cases. Only the owner decides whether to merge the final PR.
