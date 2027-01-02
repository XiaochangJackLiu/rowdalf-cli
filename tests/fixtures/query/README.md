# Private execution checks on public synthetic data

These fixtures exercise the [synthetic design](../../../docs/design/DS-00016-variable-classification.md#synthetic-adlb-policy-v1). Keep the fixtures, answer key and test drivers outside the participant installation. Use fresh unseen cases for the blind comparison.

The Dataset-JSON 1.1 files are the inputs to the native fixture writers. The routine laboratory case deliberately places Week 10 before Week 2 in storage and repeats an observation. The separate adverse event case has one, two and three distinct contributors per emergent term. Repeated events and a non-emergent record must not inflate support.

To regenerate from the repository root, use CPython 3.13 with the ReadStat shared library bundled in pyreadstat 1.3.8, and Node with webR 0.6.1 and ws 8 available. Set `READSTAT_WRITER` to the absolute path of the package's `_readstat_writer` extension. The SAS generator uses the exported ReadStat C functions.

```sh
python3 tests/fixtures/synthetic-sas/generate.py "$READSTAT_WRITER" query/adlb.json query/adae.json query/missing/adlb.json
node tests/fixtures/query/generate-rds.cjs
cargo test --locked --lib query_inputs
python3 -B tests/query_oracle/check_oracle.py
```

The separate `missing/adlb` case contains a missing visit number, a missing measurement and a missing participant key. It checks native missing-value decoding independently of disclosure decisions.

R serializes the test code as a factor. SAS numbers are compared to the integer visit positions after exact decoding. The native test checks the [manifest](../manifest.json) before comparing every decoded cell. Investigate any change before updating the digests. The independent [review vectors](../../query_oracle/README.md) derive their expectations separately.
