# How the private query installation works

**Engineering rehearsal on public synthetic fixtures.** The [release decision](../decisions/D-00003-controlled-observations.md) still requires separate deployment authority and independent preflight. The ordinary installed CLI, release installer and public skill remain on version 1. Neither a TOML edit nor a command-line flag can enable this exercise on the published binary.

## What gets installed

The [ADLB tutorial](phase-2-tutorial.md) exercises the same installation on two public practice cuts. It shows what a model could receive after a successful decision. This rehearsal has no model recipient.

Run the [rehearsal](../../tests/qualification/README.md) in a private temporary directory. The [installer](../../tests/qualification/install.py) builds a separate executable with two disposable public verification keys and the digests of the generated example files. Its manifest identifies the source commit, checkout state, inputs, binary and skill. A new installation has new keys and therefore a different executable digest. Keep the supervisor, signing material, reference answers, operational journal and protected decision history away from participants. A copy of this worker alone cannot serve queries.

```mermaid
sequenceDiagram
    participant S as Test supervisor
    participant W as Installed worker
    participant H as Protected audience history
    participant A as Separate checkpoint
    S->>W: Signed enrollment or persisted submission
    W->>H: Lock and verify chain against checkpoint
    W->>W: Check source, authority, ancestry and typed plan
    W->>H: Record refusal or reserve eligible work
    H->>A: Confirm each history advance
    opt Eligible query with authority to compute
        W->>W: Scan and check complete candidate
        W->>S: Request protected combined-release finding
    end
    W->>W: Recheck authority and prepare operational audit
    W->>H: Commit outcome, evidence and any approval use
    H->>A: Confirm the final head
    W->>S: Recheck recipient and hand off exact bytes
```

The diagram summarizes the successful query path. A refusal before reservation has its own terminal record. Every worker invocation uses a fresh challenge on a private local socket. The supervisor checks the binary and workspace. The worker checks the signed response and its binding to this exchange. It has no public fallback, administrative route or standard output channel. The [driver](../../tests/qualification/driver.py) treats unexpected output as a failed check.

## What the worker trusts

- **Managed installation.** [Enrollment](../../src/gateway/v2/installed.rs) pins one account, managed workspace, authenticated principal, collection, dataset, schema, immutable cut, study family, audience, authority and expiry. It checks the existing three configuration files and the [managed source](../../src/gateway/managed/protected.rs). The organization query section can narrow the installation. An agent request cannot set these fields. A different UID, alias or cut never selects a fresh history.
- **Clinical evidence.** The trusted assertion covers the allowed transcript class, role declarations, exposure and linkage checks, support guarantees, absence, review availability and prior releases. The test supervisor supplies these facts explicitly. It does not discover them from a standard, a variable name or a sample of data. An explicit empty inventory is valid only for a new isolated synthetic exercise. The separate ADAE control can bind an earlier complete term release. It cannot reconstruct unknown external disclosures.
- **Recipient.** A transport submission has a fresh ID, exact request digest, conversation, recipient and deadline. The original connection must still exist. The authenticated conversation owns its handles. Reusing a submission ID cannot perform work again or retrieve an old response. Deliberately asking the same question with a new ID requires a new decision.
- **Separation.** The supervisor and reviewer have different keys. The rehearsal runs both under the test account. It cannot certify an independent reviewer, authenticate a real SCE user, prevent a privileged controller from resetting both history and checkpoint, or control other copies of a study. Keep those deployments closed until the independent authority establishes the full audience, earlier disclosures and isolation.

## How each decision is made

The [planner](../../src/gateway/v2/engine.rs) checks the same normalized steps for validation and execution. The [policy resolver](../../src/gateway/v2/policy.rs) requires one grant for the whole operation. It rechecks inherited fields and predicates. A reference retains a protected recipe, the source, owner, expiry and earlier restrictions. The worker can recompute a parent only against the same authorized source. A list of declared codes supports validation. Only a separately authorized scan establishes what occurred.

The [risk calculation](../design/DS-00015-disclosure-risk-matrix.md) is implemented [once](../../src/gateway/v2/risk.rs). The [decision receipt](../../src/gateway/v2/receipt.rs) keeps the applicable checks, evidence, stage, floors, findings, scan start, completeness and result decision private. The [catalog](../design/DS-00014-query-result-risks.md) describes what can go wrong. A check identifier records an applicable question. It does not establish that every possible inference in that class can be detected.

| Catalog | Where to look | Scope of the evidence |
| --- | --- | --- |
| Q01, Q02, Q07 | [Restricted grammar](../../src/gateway/v2/sql.rs) and [engine cases](../../src/gateway/v2/tests/native.rs) | Single member or reference. Unsupported operators and joins fail before execution. No link is authorized. |
| Q03–Q06 | [Role controls](../../tests/qualification/roles.py) and [ancestry tests](../../src/gateway/v2/tests/native/rules.rs) | Direct targeting, inherited restrictions, unavailable roles, filter-only fields and whole-plan grants. |
| Q08–Q10 | [Paired histories](../../tests/qualification/sequences.py) and [failure controls](../../tests/qualification/controls.py) | Definition versus observation, unapproved schedules, invalid binding and stale authority. |
| R01–R05 | [ADLB comparison](../../tests/qualification/compare.py) and [ADAE controls](../../tests/qualification/events.py) | Trusted content and linkage classification, contributor support, sensitive relationships and empty answers. Unknown assurance closes the affected route. |
| R06, R07 | [Prior release check](../../src/gateway/v2/policy/events.rs) and paired histories | Known overlap and protected status changes. No general inference detector or timing guarantee. |
| R08–R10 | [Result policy](../../src/gateway/v2/policy.rs), [controller](../../src/gateway/v2/controller.rs) and [ledger](../../src/gateway/v2/ledger.rs) | Unknown support, incomplete answers, interruptions, review races, authority changes and continuity. |

## What happens on failure

1. The controller serializes decisions for one audience. It commits a reservation before private execution. The operational journal records a prepared event with digests and a broad category. The protected ledger contains the authoritative outcome, including refusals and the exact potential release. Protect both stores.
2. A review hold has the same visible reply as a denial. A live recipient must acknowledge the hold before a continuation is possible. A signed review binds one stage, submission and exact history head. A later decision, changed request, disconnected recipient or expired grant closes that continuation. Computation approval is spent with the execution reservation. Delivery approval is spent with the final commit.
3. An interrupted reservation is reconciled before later work. A committed response counts as seen even if output fails. Never replay its payload. If the local chain disagrees with the independent checkpoint, stop. Preserve both copies and the journal for independent reconciliation. Never initialize a new workspace to clear the problem.
4. A detected replacement or revocation can suspend the installation. A durable local marker covers loss of the supervisor acknowledgement. Restoring the file does not restore authority. This rehearsal has no automatic reset or live cut migration. A new cut needs its own authority and a verified account of all earlier releases.

For exact checks and remaining blockers see the [qualification record](phase-2-checks.md) and [blind evaluation design](../design/DS-00012-observed-evaluation.md).
