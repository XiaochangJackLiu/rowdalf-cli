# Rowdalf development roadmap

**Draft for discussion · 20 December 2026**

Can an AI agent with a shell produce a useful clinical table while the patient records stay under the operator’s control? The next milestone tests that question on one machine using synthetic data.

## What we have agreed

- The agent can run shell commands on the same machine as the study. It must be isolated from study files.
- The agent may receive approved metadata, opaque query handles and preapproved summaries. Patient-level rows stay out of this workflow.
- The first demonstration uses synthetic ADSL and ADAE to report treatment-emergent adverse events by treatment arm.
- The operator approves a fixed table definition, including the groups and measures. When the agent requests it, the trusted environment calculates the result from the approved study snapshot. The agent presents the reviewed output.
- If a small group or a combination of values raises a disclosure concern, hold the result for an operator’s review. The agent receives no cells while the result is held.

The implementation, platform, statistical conventions, disclosure rules and release criteria below are proposals. Feature numbers identify records. The phase tables give the order of work.

## Starting point

The [public preview](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) ships a CLI, agent skill, synthetic demo and installer. The [document register](index.md) records accepted work on builds, distribution and installation. Ubuntu 24.04 x86-64 and experimental, unnotarized macOS on Apple Silicon have native preview checks.

Three gaps determine the next milestone.

| What works today | What remains to demonstrate |
| --- | --- |
| [Queries](../src/gateway/data.rs) default to references. [Returning rows](../src/gateway/query.rs) requires separate permission. | The [demo](../examples/demo.py) gives the same account access to its CSV and configuration. A shell in that account can read them directly. |
| The agent can discover datasets, inspect approved metadata and refine a result by handle. | The current command set has no fixed summary operation spanning ADSL and ADAE. Exporting rows for the agent to aggregate would defeat the goal. |
| [Public package checks](features/F-00002/F-00002-native-preview.md) exercise a permitted trial-arm query, a restricted field and the audit trail. | Test the new workflow with a real shell agent, a separately computed expected table and the exact package intended for distribution. Earlier evaluations of other packages cannot establish this result. |

## Phase 1 · Produce one protected table

**Priority P0.** Start on Ubuntu 24.04 x86-64 as the proposed reference host. Keep preview support and isolation claims separate on every platform.

| Order | Planned work | Evidence needed to move on |
| --- | --- | --- |
| 1 | [Define what a shell agent may learn](features/F-00004/F-00004-disclosure-contract.md) | An operator can classify each visible output, including refusals and combined answers. |
| 2 | [Isolate the agent](features/F-00005/F-00005-shell-isolation.md) | An ordinary shell can complete an approved request while study files, policies, private results and raw audit records remain inaccessible. |
| 3 | [Compute the approved table](features/F-00010/F-00010-teae-by-arm.md) and [review flagged results](design/DS-00003-summary-review.md) | The trusted component calculates the table on demand. The agent receives only cleared results. An operator can inspect a held result and record a decision. |
| 4 | [Check for disclosure across requests](features/F-00006/F-00006-disclosure-regression.md) | Run the checks from step 2 onward. Include a repeated request, a revoked grant, a restart and a case where a percentage would reveal a withheld count. |
| 5 | [Evaluate the candidate independently](features/F-00007/F-00007-candidate-evaluation.md) | A fresh agent completes the task on two held-out variants. Report table accuracy and disclosure findings separately. |

### The demonstration

> Show the number and percentage of safety subjects in each treatment arm with at least one treatment-emergent adverse event. Explain who is in the denominator.

The operator approves the study snapshot and table. The agent reads the permitted definition, requests the named table and formats the released cells. Only the trusted component links subject and event records. An illustrative expected result follows.

| Synthetic safety population | Arm A (N = 120) | Arm B (N = 100) |
| --- | ---: | ---: |
| Subjects with at least one treatment-emergent adverse event, n (%) | 30 (25.0%) | 18 (18.0%) |

Count a subject with three qualifying events once. Keep a subject with no events in the denominator. A second request to list the affected people must be refused. A request to rerun the table after excluding a selected individual must also be refused. The operator should be able to verify each decision.

In a separate synthetic case, let an approved table trigger review. Show the operator the reason. Give the agent only a neutral status. Recheck the current grant, source revisions and disclosure policy before releasing any reviewed result. A rejected or expired review returns no cells.

### How we would test it

| Synthetic case | Expected observation |
| --- | --- |
| Change which subjects have events while preserving the approved counts | The agent receives the same table. No response or final report identifies which subjects changed. |
| Add a second event for a subject who already has one | The subject count stays the same. |
| Hide a count but show 2.0% for an arm of 100 subjects | The percentage reveals the count of two. If that count is protected, hold the entire result for operator review before sending anything. |
| Give a different approved snapshot one more affected subject in Arm B | Recompute on request. Expect 19 (19.0%) in an isolated accuracy test. Check separately whether a caller may see both snapshots together. |
| Remove the agent’s grant after a calculation starts | Collection is refused. The operator can verify why the result was withheld. |

The first two cases need independent checks. A table can be numerically correct while its accompanying diagnostics still identify a subject.

**Exit criteria.** Every released cell matches the independent reference on both variants. All expected denials and review holds occur. No confirmed disclosure or unresolved finding remains. A missing control, skipped evaluation or unavailable reference leaves the corresponding claim pending. Passing this exercise supports only the tested configuration and synthetic task.

## Phase 2 · Make the workflow repeatable for another team

**Priority P1.** Use the same protected workflow to find and remove setup and interpretation problems before allowing a wider range of questions.

| Planned work | User outcome |
| --- | --- |
| [Operator setup](features/F-00008/F-00008-operator-setup.md) | Validate a workspace, preview permissions, check effective access and undo changes safely. |
| [Study metadata](features/F-00009/F-00009-study-metadata.md) | Identify permitted datasets, variables and declared relationships without reading subjects. |
| [Declared terminology](features/F-00011/F-00011-declared-terminology.md) | Explain study codes with supporting declarations and identify unknowns. |
| [Synthetic tutorial](features/F-00012/F-00012-study-tutorial.md) | Reproduce the table, a denied request and the operator’s audit review from a clean install. |

**Exit criteria.** An operator and a clinical programmer unfamiliar with the implementation can complete the guide without manual intervention from a developer. Review a second table proposal against the same disclosure tests before broadening the first definition. New combinations of approved outputs need their own review.

## Phase 3 · Qualify stable distribution

**Priority P2.** Select the supported targets from actual evidence. Keep this backlog provisional until the installation model is settled.

| Workstream | Required evidence for a support claim |
| --- | --- |
| Compatibility and maintenance | Exercise a clean install, upgrade, rollback and configuration migration. Preserve policy, state and audit integrity. Decide whether an explicit updater adds value over versioned installation. |
| Platform trust | Verify installation, isolation and the table workflow per target. Evaluate Developer ID signing and notarization for macOS. Evaluate Windows separately. Neither expansion needs to delay a narrower stable release. |
| Reader coverage | Publish a fixture-by-fixture matrix for the formats claimed. Include data types, missing values, labels, denied fields and audit checks for the installed CLI. |
| Release review | Verify the exact binary, matching skill, installer and trusted runtime. Repeat the independent evaluation after relevant changes. Review notices, limits, recovery instructions and the [publication decision](decisions/D-00001-separate-publication.md). |

**Exit criteria.** A release reviewer can reproduce the checks and identify which targets, file formats, table definitions and deployment assumptions the evidence covers. Record remaining limitations explicitly. Stable distribution does not authorize use with a particular real study.

## Decisions for the first design review

| Decision | Proposed starting point | What would change it |
| --- | --- | --- |
| Who runs trusted computation? | Compare separate OS accounts and a narrow local service with a confined agent that can invoke only an operator-controlled study tool. See the [draft architecture](architecture/A-00002-shell-agent-boundary.md). | The chosen approach must preserve shell access for ordinary work, bind requests to a caller and support revocation. Reject a design that simply hands the agent the operator’s access. |
| How do we keep an on-demand result current? | Pin the approved definition and source revisions at the start. Verify them again along with caller permissions before delivery. | A change during calculation must prevent release of a stale result. Decide whether a subsequent request requires new operator approval. |
| Who may clear a held result? | Give a separately authorized operator permission to resolve a flag within policy. Explicit prohibitions still apply. | Agree on review triggers, reviewer authority, expiry and whether wait times themselves reveal protected facts. No universal cell threshold is assumed. |
| What does the demonstration establish? | Verify one fixed table under the agreed policy. Keep general row grants outside the protected agent workflow. | Additional populations, arbitrary code, interactive aggregates and real-study use each require a separate decision. |

## Next work and tracking

Review the [proposed allow and deny matrix](features/F-00004/F-00004-disclosure-contract.md) and construct the synthetic reference cases. Then run a small isolation experiment that permits one metadata request and refuses direct file access. A failed experiment should change the architecture before we build the table interface.

Use this page for sequencing and the [docbokki register](index.md) for scope, acceptance criteria and evidence. Update both when a milestone changes. Record significant design choices in a decision record after review. Follow the [contributor guide](../CONTRIBUTING.md) to link implementation PRs and verification results. Keep held-out inputs, answer keys and raw evaluation traces outside the public repository.
