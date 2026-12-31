# Installed query controls

This rehearsal uses only generated public examples. Run it from the checkout root on Apple Silicon macOS or Ubuntu x86-64 with the pinned Rust toolchain, Python 3.13 and OpenSSL 3. Set `OPENSSL` to the path to the OpenSSL 3 executable if needed. Optimized Python disables assertions and is rejected.

```sh
cargo fetch --locked
python3.13 -B tests/qualification/run.py --json-only
```

The short run tests all five checked-in ADLB representations and generates variants as CDISC Dataset-JSON 1.1. For the full run prepare the [native fixture writers](../fixtures/query/README.md), set `READSTAT_WRITER` and `NODE_PATH` for those writers and omit `--json-only`. The full run reproduces the variations as RDS, SAS7BDAT and XPT v5 and v8 too. The runner discards its temporary directory when it finishes. No tool needs a real study, a model, GitHub credentials or production keys.

## What runs

1. [Installation](install.py) compiles a separate `rowdalf` worker with `private-qualification` in a temporary target directory. It pins two disposable **public** verification keys and the digests of newly generated public inputs. Its manifest records revision, checkout cleanliness, executable and skill digests. Keep the directory private. Never ship this worker, its configuration, test signing material or decision records.
2. [The controller](driver.py) enrolls a local managed workspace with a single approved fixture. It serializes dispatch, creates an immutable ticket before the first attempt and checks each new process against the installed executable. A fresh signed challenge binds each response. Review decisions have a separate signer. The expected history head and an outstanding dispatch marker are outside the account directory. An uncertain interruption suspends service even if the supervisor never received the worker's suspension message. Only the test suite can reconcile a known, intentionally injected interruption after checking the exact chain. The original recipient connection and timeout survive worker replacement but cannot be restored from a ticket.
3. [Failure controls](controls.py) exercise handoff, independent checkpoint loss, interruption, duplicate submissions, approval races, authority changes, restoration and denial logging. The protected ledger records the actual start of a query scan. Opening a member to verify its digest or schema is separate. Some native decoders read the entire file for schema access.
4. [The comparison](compare.py) runs SQL and the [evaluation-only pipeline](pipeline.py) against the same installed worker in separate histories. It compares normalized plans, decisions, byte-for-byte responses including newline and exit category against the [public reference](../query_oracle/README.md). The pipeline is translated before dispatch. An adapter rejection outside its grammar is a harness limitation, never a Rowdalf policy decision.
5. [Paired histories](sequences.py) check both discovery-first and direct-code requests, validation, deliberate repetitions and a retry across restart. Protected variants must have identical observable responses. Eight mutations challenge the independent wire check. Per-request times are recorded separately inside the temporary directory. There is no constant-time claim.
6. [Adverse-event controls](events.py) use a separate signed evaluator command, [test policy](events.toml) and [independent reference](../query_oracle/ADAE.md). They exercise the same scanner, risk calculation and review protocol. Five contributors per term is specific to this exercise. The new-term comparison assumes an independently attested earlier complete release, unchanged earlier events and a bounded set of possible new contributors. It blocks the specific attribution that follows from these facts. Other unverified changes have no release route. Ordinary submissions against this installation cannot return ADAE observations.
7. [Clinical flag and reference tests](roles.py) add an unfamiliar analysis flag. They distinguish a schema-based grant from a private domain check. The latter stays restricted on both conforming and nonconforming data. The test also validates opaque handle issuance, refinement, independent grants, withdrawal and earlier role restrictions.

## Limits

This driver co-locates the supervisor, recipient, reviewer and worker under the test account. It exercises separate credentials and failure behavior. It cannot establish operating-system isolation, an independent human review, safety of provider-bound inputs, or a blind agent's clinical performance. Keep the [independent evaluation gates](../../docs/design/DS-00012-observed-evaluation.md) open. The ordinary preview has no private query entry point.
