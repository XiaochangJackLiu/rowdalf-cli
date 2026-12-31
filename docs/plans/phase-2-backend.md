# Choosing the single-dataset executor

**Engineering decision for draft PR #7 · 31 December 2026.** Use the [restricted parser](../../src/gateway/v2/sql.rs) with `sqlparser` 0.61.0 and the [direct Rust executor](../../src/gateway/v2/engine.rs). Keep the [native readers](../../src/gateway/source/rows.rs) as the only source of decoded cells. These choices apply to the [single-dataset grammar](../design/DS-00013-query-engine.md#query-capabilities) and the [two approved ADLB relationships](../decisions/D-00003-controlled-observations.md). A join engine remains a separate decision.

The direct path was the smallest and fastest in this test on each host. It allows us to check every record, including records outside the requested predicate, and track distinct contributors before dropping duplicates. A mature engine would still require that evidence and a restricted planner. The extra conversion and execution layers did not pay for themselves on these small single-member requests.

## Native probe

The [experiment at 1c38e54](https://github.com/XiaochangJackLiu/rowdalf-cli/tree/1c38e54/tests/backend_probe) builds an isolated copy of the readers at `e1afced` and four binaries. The adapters receive the same fixed typed operation on public synthetic data. No user SQL enters any backend. The experiment does not ship in the installed CLI.

| Host | Adapter | Stripped bytes | Routine ms | Routine peak MiB | 10,000 pairs ms | 10,000 peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Apple Silicon | Direct ordered set | 9,405,552 | 2.937 | 4.56 | 4.144 | 6.64 |
| Apple Silicon | Polars 0.52.0 lazy | 36,711,248 | 3.070 | 11.20 | 4.811 | 14.31 |
| Apple Silicon | DataFusion 52.3.0 | 48,876,992 | 4.697 | 20.58 | 4.869 | 23.16 |
| Apple Silicon | DuckDB 1.4.4 | 40,481,408 | 9.410 | 23.98 | 11.369 | 26.31 |
| Ubuntu x86-64 | Direct ordered set | 11,323,568 | 0.971 | 16.85 | 3.597 | 16.85 |
| Ubuntu x86-64 | Polars 0.52.0 lazy | 42,439,728 | 2.566 | 18.26 | 7.338 | 20.79 |
| Ubuntu x86-64 | DataFusion 52.3.0 | 58,039,848 | 4.325 | 33.09 | 7.563 | 35.14 |
| Ubuntu x86-64 | DuckDB 1.4.4 | 47,563,352 | 9.384 | 29.25 | 14.112 | 31.20 |

Local macOS 27.3.1 arm64 and [hosted Ubuntu 24.04](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/52936195453). See the [recorded measurements](../../tests/measurements/phase-2-backends.jsonl). Times are the median of the five per-format medians. Each median covers five new processes. Peaks are the maximum child `ru_maxrss` per case, including process and launch overhead. On Linux this can include the spawning process's footprint. Compare within each host. File and operating system caches were warm across runs.

### Reproduction and limits

Use a full checkout, CPython 3.13 and the pinned Rust toolchain. Run `python3 tests/backend_probe/run.py` or select `--engine direct`, `lazy`, `fusion` or `duck`. All 1,000 process checks passed across both hosts. Each covers RDS, SAS7BDAT, XPT v5, XPT v8 or CDISC Dataset-JSON 1.1. Each process verifies and reads the seven-record ADLB member. The routine case selects ALT and checks exact ordered pairs. AST has no matches. The cancellation case interrupts the reader at the first record. The two size cases substitute generated tuples in memory after decoding, accept 10,000 and reject 10,001. The probe checks for remaining files in its scratch directory.

These measurements include conversion and process startup. They exclude authorization, private support checks, the ledger, the experiment relay and agent latency. The high-cardinality cases do not measure a large native file. The cancellation case does not interrupt a backend in mid-operation. Empty scratch directories cannot establish that no transient spill occurred. The production controller needs separate tests for incomplete work, cancellation, peak process resources and output limits.

## Future joins

Run `uv run --python 3.13 tests/engine_comparison.py`. The [fixed comparison](../../tests/engine_comparison.py) at [e42652a](https://github.com/XiaochangJackLiu/rowdalf-cli/commit/e42652aedf48c6eaf4cf95b295ae9adba064bd4034c7fb923fe05fc612c4b518) passed locally against all eight [independent cases](../../tests/query_oracle/README.md) with Python bindings for the three mature engines.

A duplicate ADSL subject raised the raw join count from three to five with the same two distinct pairs. Omitting study ID produced a spurious third pair. A non-qualifying orphan event left the selected result unchanged. Before any future join, verify the complete declared key, parent uniqueness, missingness and every child reference before filtering. Preserve all contributing identities. Reassess native join execution and cancellation with realistic inputs before choosing a backend for that scope. All eight join requests remain unsupported in Phase 2.
