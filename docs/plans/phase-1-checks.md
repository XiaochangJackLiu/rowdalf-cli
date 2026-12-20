# Phase 1 installed CLI checks

## Candidate with live validation

[Run 50642860926](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50642860926) checked commit `d57c900dd206e19d3aea21f8a6ad9f4b5644baf61c1c7741e5421000cab8187b`. Both native targets passed 25 Rust tests with three ignored, then passed the [installed exercise](../../.github/scripts/check_study.py) with the new validator. The documentation job passed. No archive was uploaded.

| Host | Temporary archive SHA-256 |
| --- | --- |
| [Ubuntu 24.04 x86-64](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50642860926/job/156266765059) | `9c32ec9a21d7ba08049fcc47794a0228633fada8678698979dfeba3f375fbbeb` |
| [macOS 15 Apple Silicon](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50642860926/job/156266764952) | `9d6215f70168f6dd8aa2331786cbb162c36491948d6f7cbcbfc421c01ac75240` |

Both packages used the [skill](../../skills/rowdalf/SKILL.md) with SHA-256 `f82daf2cef5c6324b269c23e86aa87e031e1be62bbc1b99342fff5a8c0f3d0c3`. The [protocol](../features/F-00013/F-00013-query-validation.md#validation-protocol) checks the registered source during assessment and again before delivery. The following results supplement the initial exercise below.

| Check | Observed result |
| --- | --- |
| Paired validation | Both studies returned the same assessments for the same permissions and declarations, regardless of matches. |
| Disclosure | A hidden projection and an absent projection received identical denials. A visible selection without computation access reported `compute: denied`. |
| Terminology | The exact released code was declared. A case variant was absent from the released version. Withholding the mapping returned `unverified`. |
| Failure | Invalid execution options were rejected. An altered source blocked validation. The unwritable journal prevented delivery. |
| No execution | [Rust checks](../../src/gateway/tests/metadata/validation.rs) found no query execution, handles, tasks, lineage or sessions after validation alone. No sentinel literal appeared in the journal. |

### Local checks at the same revision

The two [optional suites](../metadata-assessment.md#reproduce-the-clinical-checks) passed on macOS. Validation ran on the four primary Pharmaverse RDS inputs and both readers for all five CDISC pairs. The RDS inventory covered 98 inputs. The packaged skill’s R function passed an independent synthetic check for case, missing flags, retained missing terms and zero matches.

A separate local Apple Silicon build produced archive SHA-256 `da41033c475c1af89cc72f11947a76ee905e14f5395a7168115d0d465f7dde2f` and executable SHA-256 `924abdd44616279a80b4bf48c3b4ce79aaf4562a546537104e3f58a553683e27` with the same skill. The [operator walkthrough](../operator-setup.md) returned the expected sequence of 17 responses. The harness created a fresh account directory exclusively and moved its synthetic state to private scratch afterward.

Two held-out synthetic study packets were prepared with the local build. A macOS sandbox probe could read the skill and the two approved packets. It could not open the two input files, two references, account configuration or audit journal. This checks the test process’s file boundary only. Independent agent performance remains unscored.

## Initial exercise before validation

The [hosted run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50641038627) checked commit `c54783f9ba7aa7cfb47fde31a9eb486691993678ba3ba9f28abc6f71556b7f8d` on disposable native hosts. Each runner passed 22 Rust tests with three ignored, then exercised the extracted CLI. Documentation and record history passed. No archive was uploaded. The archives are development builds that still use the preview version string.

| Host | Result | Temporary archive SHA-256 |
| --- | --- | --- |
| [Ubuntu 24.04 x86-64](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50641038627/job/156261063235) | Passed | `7ab1fb4fa6d1b2d17e38dbb415db39d684111f5acfc904f48463b878a17b7407` |
| [macOS 15 Apple Silicon](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50641038627/job/156261063520) | Passed | `ea6bf909e71541ec305c2a7a015a58b848b5b0cc3e0468e7b7361cc5ddce7e4a` |

Both included the same skill with SHA-256 `0d5ffd5936d9c33b19ef0843734bf8f3d98652e10a776809b64f90fbdf20e35b`. The [native workflow](../../.github/workflows/native.yml) runs [package rehearsal](../../.github/scripts/package_preview.py) with a fresh demo account. To repeat on both targets, rerun the workflow at the tested revision. New branch commits run it again and produce their own receipts.

## Expected behavior and results

The [study checker](../../.github/scripts/check_study.py) invokes a fresh installed process for each request. Its two public synthetic RDS studies vary the only treatment-emergent flag between a match and a nonmatch. The checker compares ordered public responses after replacing opaque identifiers and ignoring the number of worker polls. It checks stderr and exit status separately. It excludes administrative receipts, which include content fingerprints.

| Case | Expected result | Observed on both hosts |
| --- | --- | --- |
| Inventory and terminology | Approved fields only. Keep absent, withheld and versioned terms distinct. Preserve `01`, mixed case and repeated meanings. | Matched. The old version grant failed after changing the declaration. |
| Queries and tasks | Return handles for both studies. Deny hidden and absent projections, direct rows, handle exposure and deferred rows. | Matched across processes. The protected reference left no staged result file. |
| Operator changes | Ignore unactivated proposals. Reject stale and invalid changes. Revoke access for old handles, tasks and audit views. Restore approved access through a new revision. | Matched. Restoration did not restore earlier handles. A changed source blocked access until re-registration and activation. |
| Session and audit | Reject renewal after idle expiry. Return only an authorized decision. With the audit destination unavailable, withhold the description. | Matched. The next description succeeded after journal recovery. |
| Native readers | SAS7BDAT and XPT v5/v8 allow the approved TA label and deny DM rows. Dataset-JSON permits a reference and denies ADAE rows. | Matched for all tested readers. The seeded marker control fired and the response checks detected no escaped marker. |

## Remaining work

These results apply to the existing commands and the public fixtures. The initial run predates validation. Complete the independent programming exercise with the updated skill and rerun affected checks after any candidate change. A malformed audit destination exercises failure before delivery. It does not simulate every failure after an output stream opens. Timing, host isolation and exhaustive combinations of requests remain outside these observations. See the [implementation plan](phase-1.md) for the final review gate.
