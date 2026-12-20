# Phase 1 installed CLI checks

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

These results apply to the existing commands and the public fixtures. The proposed validator has no implementation in this run. Repeat against the final package and updated skill, including held-out independent programming tasks. A malformed audit destination exercises failure before delivery. It does not simulate every failure after an output stream opens. Timing, host isolation and exhaustive combinations of requests remain outside these observations. See the [implementation plan](phase-1.md) for the final review gate.
