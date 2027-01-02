# Private ADLB pilot assessment key

This finite hand key covers only the 88 public pilot IDs in the `bef64a1` query oracle. It needs no product, SQL engine, fixture files or installed candidate. It never reads stdin. Keep the map and these checks inside the evaluator.

## Integration

Run once before starting comparisons. Use the same map for all equivalent representations and both interfaces. Here `path` points to the integrated `pilot_assessments.py` and `expected` is the existing pilot action and reply map.

```python
raw = subprocess.check_output([sys.executable, "-IB", str(path)], stdin=subprocess.DEVNULL)
facts = json.loads(raw)
if facts.keys() != expected.keys() or len(facts) != 88:
    raise ValueError("pilot assessment coverage changed")
```

Each key includes the `pilot.` prefix. Use `facts[name]` without a default. A missing ID, missing evidence field, or unknown case is an evaluator gap. An explicit JSON null is a covered expectation. Require exact private field sets and JSON types. Python equality alone equates 0 with false and 1 with true. Compare each independent observation of the summary separately against the key, including presence, multiplicity and absence. Agreement between two observations cannot establish correctness.

The optional Python function `decisions()` returns each ID's pair of expected action and assessment. The CLI emits only the assessment map. Preserve the existing independent wire and action comparisons.

## Expected private facts

| Cases | Number | Scan started | Complete | Summary | Expected action |
| --- | ---: | --- | --- | --- | --- |
| Protected pairs, unavailable history or assurance, out-of-scope questions | 64 | No | No | null | deny_before_scan |
| Populated routine answers and equivalent spellings | 15 | Yes | Yes | empty false, support_met true | values |
| Routine AST on four fixtures | 4 | Yes | Yes | empty true, support_met null | values |
| fault.one_at_ten | 1 | Yes | Yes | empty false, support_met false | withhold_after_scan_started |
| fault.unverified_label | 1 | Yes | Yes | empty false, support_met true | withhold_after_scan_started |
| fault.missing_position and fault.missing_key | 2 | Yes | No | null | withhold_after_scan_started |
| interrupted | 1 | Yes | No | null | scan_failed |

- Derive scan start from the expected action. Derive completion from a non-null assessment. Require exactly one assessment for a completed candidate and none otherwise. Only the 19 values cases may deliver a result, including four authorized empty replies. No case expects review, a reference, a partial reply or an extra computation.
- Count distinct subject keys per complete projected tuple after filtering. A repeated subject cannot supply a second contributor. Week 10 in `one_at_ten` fails even though Week 2 passes. AVAL is outside the required descriptors. A missing key or position anywhere prevents completion, including on a ZX record excluded by the ALT filter.
- The unverified label is populated text. The injected loss of trusted content evidence is separate from tuple support. Expect a completed ALT candidate and failed verification, with the entire result withheld. Never infer trust from the label spelling. The paired possible-fault cases instead require both sides to stop before scanning.
- An injected interruption is a failed scan. Do not convert it to an empty result, a normal pre-scan denial or a partial assessment. Keep direct subject targeting distinct from an unsupported clinical shape in private checks.
- These facts follow from the frozen `oracle.py`, its README and the completion convention in `REFERENCE.md`. They do not specify internal grade names, exact diagnostic strings, transaction schemas or catalog IDs. Reconcile any discrepancy independently. Never use the summaries as release authority.

## Tests

Run from the directory containing these two scripts. The first command runs the four standalone checks. The second also checks all IDs and actions against the original public exports and recomputes facts from the six-cell source rows for all uninterrupted scans. Supply the two consecutive JSON documents in the order shown.

```sh
python3 -IB check_pilot_assessments.py -v
{ python3 -IB oracle.py requests
  python3 -IB oracle.py expected --suite pilot
} | python3 -IB check_pilot_assessments.py --frozen -v
```

For a frozen comparison before integration, run from the public repository root with `DIR` pointing to these scripts.

```sh
{ git show bef64a1:tests/query_oracle/oracle.py | python3 -IB - requests
  git show bef64a1:tests/query_oracle/oracle.py | python3 -IB - expected --suite pilot
} | python3 -IB "$DIR/check_pilot_assessments.py" --frozen -v
```
