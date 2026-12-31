# Native query backend experiment

Run from a full checkout with Python 3.13, a C++ compiler and the pinned Rust toolchain. The script builds four separate stripped binaries from the same reader revision at `e1afced`. Only the benchmark copy gains an entry point that reads the frozen public fixtures. No additional execution engine enters the release package.

```sh
python3 tests/backend_probe/run.py
```

Use `--engine direct`, `fusion`, `lazy` or `duck` for a single candidate. Expect a long first build, especially for bundled DuckDB. The separate lock pins the test dependencies. The Ubuntu job runs on changes to this experiment.

Each process binds the ADLB member, verifies the input, reads the three required fields, and checks a fixed parameter equality, distinct projection and numeric-first sort. The experiment compares a Rust ordered set, DataFusion DataFrame, Polars LazyFrame and DuckDB with a typed appender and constant prepared statement. There is no caller SQL, arbitrary file input or model delivery. All runs assert exact output internally.

- Record median elapsed milliseconds for five fresh processes per format. Filesystem caches may be warm. Peak resident memory is the largest observed across those formats and runs. Binary sizes describe standalone probes.
- `absent` checks an exact empty result. `cancel` interrupts the common scan on its first record. It does not test mid-operator cancellation.
- `limit` and `over` replace the decoded batch with 10,000 and 10,001 synthetic visit pairs. Check the exact boundary and stop on overflow. Only the ordered set can stop on insertion here. The other adapters check after materialization.
- The runner fails on residual files in its isolated temporary directory. This cannot rule out transient files or writes elsewhere. The DataFusion adapter disables spilling and the DuckDB adapter disables external access and temporary storage.

The timing excludes policy, service transport, journal and disclosure checks. These measurements inform the single-source execution choice. The separate [join comparison](../engine_comparison.py) and [review vectors](../query_oracle/README.md) cover diagnostic joins. No join is authorized by this experiment.
