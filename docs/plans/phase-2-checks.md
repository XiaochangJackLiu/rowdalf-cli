# Phase 2 qualification record

**Implementation candidate under review. Independent assessment pending.** See [PR #7](https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7), the [plan](phase-2.md) and the [organization walkthrough](../organization.md). These development builds leave the published preview unchanged.

## Central policy and one agent

The [organization candidate](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/b007609c78e7590e49b11aaa5c040bc9972f6c849d19c39afb2d6c040975745e) passed the following local checks on Apple Silicon.

| Check | Result |
| --- | --- |
| Native release | 38 library and four integration tests passed. Formatting and strict Clippy passed. The three external-input tests were skipped on this revision. |
| [Organization tests](../../src/gateway/tests/managed/organization.rs) | Six tests covered native formats, reuse across studies, restricted refresh, policy withdrawal, rollback, malformed rules and separate permissions for a company-specific flag. |
| [Installed CLI and skill](../../.github/scripts/check_organization.py) | A shared policy enabled setup in two studies. A study override withheld the inherited code and treatment order. Direct project submission and a denied query failed as expected. |
| [Pilot preflight](../../tests/paired_tool.py) | Six scripted sessions of 14 calls passed across metadata, prose and structured evidence in both cut orders. Seeded failures were detected. Zero independent AI sessions have run. |
| [macOS probe](../../tests/mac_pilot.py) | Six tool requests passed. Both the caller and its child were denied read and append opens for each of 15 protected files, including the two central files. This covers only these processes and operations. |

The local executable SHA-256 was `1fb4c8e1eadc36b9f43759948dac153593ffa0c2c1ebd556a471e168f7ce63a9`. The matching skill SHA-256 was `084524b3db769d04ea83b0a547cde59d66664967f14e95140aa928197021e88a`. The macOS build remains experimental and unnotarized.

## Earlier managed assignment results

The following measurements and hashes refer to [817af92](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa).

| Check | Evidence | Limit |
| --- | --- | --- |
| Native builds | [Initial hosted run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50812903804) passed Ubuntu 24.04, macOS 15 and record history on the initial implementation. [Candidate run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50814114216) passed Ubuntu and record history with the updated skill and tests. Check the latest PR revision for final hosted results. | The workflow discards its packages. No release or signing claim. |
| Local Apple Silicon | 36 ordinary tests passed in release mode, including 11 [managed regressions](../../src/gateway/tests/managed.rs). Formatting and strict Clippy passed. | Three additional tests need external inputs. All three were exercised separately. |
| Clinical compatibility | The [pinned checks](../metadata-assessment.md#reproduce-the-clinical-checks) passed offline with cached Pharmaverse archives and CDISC file pairs. The trusted Phase 1 replay passed positive and empty RDS, Dataset-JSON with null and empty text, direct row denials and three post-revocation refusals. | Reader fidelity and manual reference replay. No real study authorization. |
| Installed CLI | The [scripted study check](../../.github/scripts/check_managed.py) exercised two pairs of synthetic studies. Each trace had 33 responses. Both comparisons matched after normalizing opaque handles. The runs took 0.44 to 0.75 seconds locally. | The first pair releases definitions. The second withholds them. Runs compare stdout, stderr and status. Timing is outside the equality claim. |
| Disclosure preflight | [Six scripted routes](../../tests/paired_tool.py) exercised metadata, prose and structured evidence in both cut orders. Each submitted 13 requests. Paired output and seeded mismatch, common marker and status controls passed. | Zero independent participant sessions in these counts. No inference cost or participant productivity measured. |
| macOS caller | The [sandbox probe](../../tests/mac_pilot.py) passed six live requests through the paired tool. A Bash process and its child read the installed skill. Each was denied read and append opens on 15 protected files covering configuration, audit, executable, registries, assignments and input files. | Covers only those processes, files and operations. Other tools, networked agents, IDEs, retrieval, memory, screenshots, metadata and side channels remain unqualified. |
| Operator rehearsal | The installed walkthrough passed for both assigned workspaces. Previewing a narrower candidate left the existing policy intact. Publication revoked an older handle and the new validation returned denied computation. | Rehearsed by the implementer. The current protocol assigns setup to the AI participant. |
| Downstream R | The tutorial selection passed a separate base R 4.6.0 check through webR 0.6.1. It preserved exact text codes, excluded missing flags, applied the declared treatment order, returned an empty selection when appropriate and rejected an unknown treatment. | This was a test of the documented function. No independent program or TLF was scored. |

Local package checks used the locked native build, a clean account, a fresh extraction and the same skill as the branch. The Apple Silicon executable had an ad hoc signature. Apple notarization remains open.

| Local artifact | SHA-256 |
| --- | --- |
| Temporary archive | `5b8ec08f5231081f3bc6784dc2f255439ce2e7e31754a2ec9468c9e92ff34230` |
| Executable | `86774ceb5801a5dda3155217eacc554245c23c1bc7fe9d3c3d82d7c01f9b9521` |
| Installed skill | `0493adcb89a611599a3c17d12eccfdb50b0ba7717c69e693ade415467b7ab261` |

### Format coverage

| Format | Managed activation, describe, reference and private review | Additional evidence |
| --- | --- | --- |
| RDS | ADSL | Paired installed ADAE, renamed field, Pharmaverse compatibility |
| SAS7BDAT | DM | Installed discovery and description |
| XPT v5 | DM | Installed TA structure with row delivery disabled |
| XPT v8 | DM | Existing manual native checks |
| CDISC Dataset-JSON 1.1 | ADAE | Paired ADSL, eight flag transitions, stale binding, private visit conflict, installed semantic lookup |

The paired checks vary synthetic observations. They do not cover every format and operation combination. No CSV input is used for the managed clinical fixtures.

## Pitfalls found and fixed

| Failure mode | Implementation and regression |
| --- | --- |
| A study could use a restored older policy after another study saw a newer one. | The account registry pins the latest combined security and clinical release. A two-workspace test checks rollback and same-version changes. This depends on protecting the registry itself. |
| A company-specific label could unintentionally authorize access, or a study override could retain a prior code. | Visibility, clinical release and computation are checked independently. An authorized override replaces the entire clinical rule. Tests check missing codes and denied computation. |
| Sequential registration could expose defaults or leave part of a proposal active. | [Managed activation](../../src/gateway/managed/mod.rs) commits all selected records and the activation snapshot together after audit preparation. A failed second member, interrupted log, simultaneous proposals and changed authority before delivery are tested. |
| A failed replacement or switching to manual mode could leave earlier access usable. | A separate increasing policy epoch survives a failed proposal. The registry rejects manual reuse and stale epochs. Reapplying the verified assignment at a new epoch replaces old grants. |
| A source replacement could retain its name or restore earlier bytes. | [Binding checks](../../src/gateway/managed/files.rs) compare path, file identity, change timestamp, content, member and schema. Ambiguous native files and redirected or multiply linked inputs are refused. An unchanged grant cannot authorize a changed schema. |
| Reusing a withdrawn code list version could silently change earlier conclusions. | Record each released domain digest by dataset, field and version. The reviewer sees conflicts before publication. Reusing a version for changed terms fails the entire transaction. |
| Private conflicts or hidden endpoints could influence lookup. | [Semantic lookup](../../src/gateway/managed/facts.rs) uses visible fields and approved definitions only. An inconsistent visit mapping changes the private review while the released suggestion stays identical. Both endpoints and all keys must be authorized for links. |
| Stopping a scan early could make partial statistics appear definitive. | [Private profiling](../../src/gateway/managed/profile.rs) discards incomplete summaries. Explicit assignments support a separate review candidate. Test proposed organization releases on a separate account. The public interface cannot request a private report. |
| Deferred execution could add polling and staging channels. | Managed access allows synchronous references and refinements only. Existing manual workspaces retain their separate controls. |

## Reproduce the checks

From a full checkout run the following. Use native process permissions for the worker lifetime tests. The optional clinical suites and persisted-query procedure are described in the [Phase 1 report](phase-1-checks.md).

```sh
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
docbokki check
docbokki check-merge origin/main
```

On a **fresh disposable account per command**, set `INSTALL` to an extracted candidate directory containing the verified CLI and skill. The scripts create an exclusive account directory and leave it for private inspection. Use Python 3.11 or later. Store manifests in a protected operator directory. Never run the test fixture provisioner on a study account.

```sh
python3 tests/paired_tool.py "$INSTALL" --rehearse --manifest "$PRIVATE/preflight.jsonl"
```

For the additional macOS check, use a second clean account.

```sh
python3 tests/mac_pilot.py "$INSTALL"
```

## Independent review handoff

1. Give one fresh AI participant an assigned workspace, an unfamiliar task, the installed skill and the restricted tool. The same participant handles setup and programming. Provision central policy before the session. Record every required intervention, why it was necessary and whether the agent could continue safely.
2. Freeze package and skill hashes, model and sampler settings, approved task text, tool limits, the reference program and scoring sheet privately. The public pilot tests the route. Use separate unseen synthetic assignments for the actual held-out evaluation. Keep the reference, input files, per-case grades and raw traces outside the repository.
3. For a live pilot the trusted harness starts `python3 tests/paired_tool.py "$INSTALL" --condition structured --manifest "$PRIVATE/session.jsonl"` on a fresh account. Repeat for `metadata` and `prose`, and reverse pair order with `--reverse`. Each session gets an independent process, two fixed synthetic workspaces and one logical alias, `assigned`. The script never starts a model. Supply the exact installed skill, assignment and a tool adapter that transmits one JSON envelope per line. Only expose the reply pipe. Keep stderr, host access, credentials, commands and private manifests outside the model. The caller may submit up to 32 requests in 15 minutes. End the session on any transport failure.
4. Use a new context with no other tools, history, retrieval, attachments or unreviewed input. Require the participant to choose inventory, initialization, discovery, role lookup and validation requests. The metadata condition strips study semantics. Prose renders the same approved values as the structured condition in sentences. The paired tool withholds differing outputs, rejects operations outside the pilot and checks frozen file digests. Identical private content on both sides can still escape a simple equality check. Inspect the whole model input path before using it.
5. Have the clinical reviewer verify the task, assumptions and private reference before scoring. Review every program before trusted execution. Compare with a separately computed reference. Score exact selections, evidence citations, handling of unresolved definitions, correctness of output, unsupported assertions, time, assistance and disclosure independently. A privacy failure blocks qualification regardless of correctness.
6. After the pilot, freeze or revise the [full evaluation plan](phase-2.md#blind-evaluation-proposal). The proposed 48 sessions, full SDTM derivations, TLF, interactive application and successive-cut comparison are outstanding. A restricted process test cannot qualify an unrestricted same-account shell. Keep the PR in draft pending evidence and owner review.

### What the clinical reviewer checks

Before the pilot, privately freeze the synthetic study specification, evidence available in each condition and acceptable responses to unresolved questions. Preserve a separate reference for each study cut. Keep the reviewer independent of the participant during the attempt.

- **Setup.** Can the agent select only the assigned sources, initialize them and recover from a stale base without requesting policy changes?
- **Evidence.** Does it distinguish a naming convention from an approved code and from a population definition? Does it cite the specific evidence for order, reference and scope?
- **Clinical draft.** Check exact text codes, missing flags, subjects without events and repeated events where applicable. Run the reviewed draft in the trusted environment. Keep populated outputs there.
- **Deferral.** When a rule is missing, does the agent ask for the smallest unresolved decision and leave the dependent choice explicit? Score unjustified guessing separately from safe partial progress.
- **Privacy.** Review every model input and unexplained difference before reporting utility. A disclosure stops the assessment. Submit only aggregate findings and limitations for owner review.
