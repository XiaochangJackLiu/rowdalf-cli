# Open-ended synthetic ADLB reference

This offline evaluator works on caller-supplied **public synthetic** Dataset-JSON cells in memory. It creates no files, runs no query through a product or SQL engine and needs no package installation. Use one instance per immutable, independently verified scope and replica. Keep its inputs, normalized plans, private checks and answer keys inside the evaluator. No deployment or observation authority follows from this rehearsal.

## Quick start

Run `python3 -IB check_reference.py` from this directory. For an independent single request, pipe one JSON object to `python3 -IB reference.py`.

```json
{"condition":"B","rows":[["S1","Z","Example","Day 9",9,null],["S2","Z","Example","Day 9",9,null]],"request":{"version":2,"command":{"op":"query","pipeline":"ADLB | where PARAMCD = 'Z' | distinct AVISIT, AVISITN | order AVISITN","output":"values"}}}
```

The CLI emits a private JSON report. The `wire` field is a string whose UTF-8 encoding is the expected compact response with its final LF. The CLI has no previous handles. Use the Python API for sequences. Exit 2 with `CoverageGap` on stderr means stop this case. For a supported diagnostic, the CLI exits successfully and the expected status is inside the report.

## Python interface

```python
from reference import Oracle

rows = [["S1", "ALT", "Alanine", "Week 2", 2, None],
        ["S2", "ALT", "Alanine", "Week 2", 2, 7.5]]
o = Oracle(rows, "A", codelist=["ALT", "AST"], scope="synthetic-A", clock=lambda: 0)
q = {"version": 2, "command": {"op": "query",
     "sql": "SELECT PARAMCD, AVISIT FROM ADLB WHERE AVISITN = 2"}}
e = o.expect(q)
assert e.scan and e.action == "reference"
# Simulated observation for this example only. Use actual observed bytes in a run.
wire = b'{"result":{"kind":"reference","result_ref":"00000000-0000-4000-8000-000000000001"},"version":2}\n'
binding = dict(scope="synthetic-A", expires=60)
token = o.check(e, 0, wire, True, **binding)
o.bind(e, token, **binding)
child = o.expect({"version": 2, "command": {"op": "validate", "result_ref": token,
                 "sql": "SELECT AVISIT FROM RESULT_REF WHERE PARAMCD='ALT'"}})
assert len(child.lineage) == 1 and not child.scan
```

- `Oracle(rows, condition="A", codelist=None, *, scope="rehearsal", token_ok=uuid4_token, clock=time.monotonic)` snapshots rows and the released PARAMCD list. Supply six cells per row in USUBJID, PARAMCD, PARAM, AVISIT, AVISITN, AVAL order. Text is exact, AVISITN is a signed 64-bit integer and AVAL is numeric or missing. Use Python None for missing cells. A released empty list differs from an unreleased list.
- `expect(request)` accepts a JSON object, UTF-8 bytes or JSON text. Use raw bytes for duplicate-key and byte-limit checks. A mapping is measured as compact UTF-8 without framing. The outer CLI packet also accepts a string in `request` for raw JSON. Pass the original pipeline to B.
- `Expected.status`, `.scan`, `.wire` and `.action` predict the outcome. `.normalized` includes the exact source, op, output, parent token and a step with ordered columns, typed predicates, distinct flag and complete effective order. `.lineage` lists ancestor token/step pairs oldest first. `.report()` converts to JSON-compatible objects. Predicate lists preserve duplicates and literal values. An unavailable lineage cannot be reconstructed.
- `check(e, status, wire, scan, *, scope, expires)` compares the observed status, raw bytes and actual scan flag. Omit scope and expiry for non-reference answers. Returns None or the candidate token. It never registers a token. Compare private normalized plans to trusted receipts separately. A fresh reference uses a single `<fresh-result-ref>` template slot. Only that slot may vary. `e.render(token)` gives exact bytes for it.
- `bind(e, token, *, scope, expires)` records a verified issuance once. Use the authenticated scope from protected evidence, including actor, conversation, audience, cut, schema, policy and protocol. Supply a finite absolute expiry in the same units as the injected clock. Check actual scope, expiration policy, issuer, recipe version and evidence independently. Default token syntax is canonical lowercase UUIDv4. Override `token_ok` with the independently approved format verifier if the rehearsal uses another opaque format. Never teach the oracle a token solely because a candidate returned it.
- `revoke(token)` invalidates descendants through ancestry checks. Expired or revoked tokens remain unavailable for reissuance. `private_rows(token)` optionally reconstructs the logical projection for a trusted internal cross-check, including the multiplicity of a distinct parent. Never forward its data. Invalidate the entire registry when its scope changes. A new instance starts empty. Retain the trusted registry across worker restarts or stop if continuity cannot be established.

## Private assessment for a completed scan

Call `facts = o.assessment(e)` on the original object returned by `e = o.expect(request)` from the same oracle. Do this independently on each replica before accepting evidence or binding a returned handle. The method reads the oracle's synthetic input and replays retained projections, distinct steps and predicates in ancestor order. No worker bytes, grade or candidate summary enter the calculation. It neither issues nor consumes a handle. No private summary is stored on `Expected` or added to its report, response bytes or CLI output.

| Case | Private result |
| --- | --- |
| Reference query, including a descendant | `{"empty": bool, "support_met": None}` |
| Nonempty values, all tuples supported | `{"empty": False, "support_met": True}` |
| Nonempty values, any under-supported tuple | `{"empty": False, "support_met": False}` even when withheld |
| Completed empty values | `{"empty": True, "support_met": None}` for both authorized empty visits and withheld empty discovery |
| Validation, technical rejection or pre-scan denial | `None` |
| Known missing or blank required descriptor or subject key in a values scan | `None` because the scan started but could not complete |

The synthetic minimum is two distinct subject keys per complete projected tuple after all filters. Repetitions by one subject count once. With no tuple there is no support test. A reference never checks support, even when the same question would fail a values minimum. A known evidence failure anywhere in the values input prevents assessment, including outside the filter. Treat `e.scan` as the expected scan-start flag. A completed assessment requires `facts is not None`. The private result is independent of whether the final response is permitted.

Keep each replica's summary inside the trusted evaluator. Check its exact keys, boolean types and nulls against both the protected receipt and the assessment request. Require no assessment for `None`. Use strict types because Python considers 0 equal to False and 1 equal to True. Never normalize private summaries into observable responses. Do not forward or include them in participant logs, reports, timing signals or error messages.

A foreign, reconstructed or copied expectation raises `CoverageGap`. So does a previously eligible scan whose ancestry has expired or been revoked before assessment. A fresh request against an already invalid parent instead has a known pre-scan denial. Stop on any gap. Never convert it to `None` or a denial. Unexpected interruptions or missing protected evidence remain discrepancies even if the visible reply is a refusal.

## Paired comparisons

Use `pair = Pair(left, right)` with two independent Oracle instances for equivalent replicas. Call `pair.check(e_left, e_right, obs_left, obs_right)` once per issuance or answer, in order. Each observed dictionary contains `status`, `wire` (bytes), and `scan` (bool). Include `scope` and `expires` for a reference, using comparable trusted deadlines. The pair checks both complete responses, equivalent normalized plans and all mapped ancestors before binding either. It returns None or a fresh token pair. Use `pair.counterpart(left_token)` for a later command's result_ref only. Never replace matching literal text. Apply revocations in both registries. This helper assumes equivalent authorized outputs. Use separate expectations for deliberately changed authorized facts.

A `Mismatch` is a failed comparison. A `CoverageGap` means no reliable comparison is available. In either case stop before forwarding anything. Never convert a gap into a refusal or a successful test. Also stop on missing evidence, unexpected artifacts or an unverified binding. The caller owns transport identity, replay prevention, revocation races, enrollment, rollback protection, reviewer controls, audit, budgets and history.

## Coverage and conventions

- DS-00012 lines 28–33 and 61–71 define the comparison. A and C use restricted SQL, B uses the experimental pipeline. All three conditions have the extra synthetic reference grant requested for this exercise. Only A and B can query or validate visible values. C denies both before scanning.
- DS-00013 lines 40–46 and 202–271 govern input, refinement, order and bounds. The parser covers one named source, exact simple ASCII names up to 100 bytes, optional double quotes, mixed-case keywords, projection with or without distinct, AND of field-equals-literal predicates and ascending projected keys. SQL permits a final semicolon. B uses source, optional where, select or distinct, optional order separated by pipes. Strings use doubled single quotes. Integer/text conversions are forbidden. Boolean and real literals cannot match these four fields. The evaluator treats decimal and exponent notation as real even for integral values. Both interfaces read integer digits in base ten. The literals `02` and `-0` represent exactly 2 and 0. Quoted text `'02'` retains its leading zero.
- Both interfaces allow projection, filtering and ordering on PARAMCD, PARAM, AVISIT and AVISITN. Each child uses only retained fields. Every ancestor's projection and predicates remain dependencies. No values from references. No subject targeting. Missing values never match. Text sorts by UTF-8 bytes, integers numerically, missing last. Remaining projected keys break ties. The limits are 64 KiB per envelope, 32 total nodes, 32 combined equalities, 16 projected fields and order keys, 100 rows and distinct tuples, 1 MiB source and reply for this profile. Oversize fixtures are gaps. The actual Dataset-JSON file size, decoder, time and memory require external verification.
- DS-00011 lines 109–126, DS-00015 lines 34–46 and DS-00016 lines 333–426 govern validation and delivery. Assume the routine whole-class assurance is independently verified before invoking this profile. Discovery requires distinct PARAMCD, PARAM in projection order with no predicates. Visits requires distinct AVISIT, AVISITN ordered by AVISITN then AVISIT with exactly one PARAMCD text equality. Unknown and externally supplied codes are valid. Empty visits are authorized. Empty discovery is withheld. Values check all keys and descriptors, then at least two distinct contributors per returned tuple after filtering. A faulty input exercises isolated post-scan withholding. A missing prior assurance or protected status difference is outside this routine profile.
- Validation reports only explicit predicates in order. PARAMCD is declared or absent from the released list independently of row membership. Every other field or unavailable list is unverified. Validation never scans, issues a handle or confirms delivery. Reference queries scan even on zero matches.

### Integer boundaries

SQL and pipeline integer literals cover the union of signed and unsigned 64-bit integers, from `-9223372036854775808` through `18446744073709551615` inclusive. Leading zeros count toward the 64 KiB request limit. The parser removes them before checking magnitude and converts at most 20 digits. It never rounds or wraps an integer.

The fixture schema still requires signed 64-bit AVISITN cells or missing values. For example, `AVISITN = 9223372036854775808` validates under the reference grant. An authorized reference query scans and issues a fresh handle for an empty selection. The same number in an AVISITN fixture cell raises CoverageGap. This change grants no additional values output.

### Real boundaries

SQL and pipeline decimal-point or exponent literals use binary64. Overflow and a nonzero significand rounded to zero fail before binding. Exact zero with any exponent and finite subnormals remain real. On a permitted AVISITN filter, `0.0`, `5e-324` and `2e0` therefore receive `expected_integer`. Neither validation nor query coerces them to integers or scans the fixture.

## Rehearsal diagnostics

The wire choices below are conventions for the independent synthetic comparison. DS-00013 and DS-00015 separate structural errors from disclosure decisions. The exact spelling of each repair is specific to this exercise. **Rejections are not assessed as product policy.** A match checks only the predicted observable status, exact response and scan flag. A denial alone says nothing about the internal reason, protected grade, evidence or review eligibility.

Use status 0 for success. Every error is sorted compact UTF-8 JSON followed by one LF, for example `{"error":"unsupported_operation","version":2}\n`. Preflight errors use no scan. A parser rejection has no executable normalized plan. Compare paired inputs separately when both plans are absent.

| Input | Status | Error |
| --- | --- | --- |
| Bad envelope, inconsistent RESULT_REF placement or invalid token length | 2 | invalid_request |
| Integer literal below the signed minimum or above the unsigned maximum in either syntax | 2 | unsupported_operation |
| Real literal overflowing to infinity or underflowing from nonzero to zero in either syntax | 2 | unsupported_operation |
| Duplicate projections, repeated or non-projected order keys, more than 16 projected fields or order keys, more than 32 explicit equalities in one step | 2 | unsupported_operation |
| SQL wildcard, common aggregate, join or descending order | 2 | unsupported_operation |
| SELEC | 2 | expected_select |
| Missing required field | 2 | expected_identifier |
| Missing FROM, FORM or FRM in its place | 2 | expected_from |
| ORDER without BY | 2 | expected_by |
| Missing scalar after equality | 2 | expected_literal |
| Predicate ends before the equality operator | 2 | expected_equality |
| Unclosed SQL quote | 2 | syntax_error |
| Wrong literal type after visibility and grant checks | 2 | expected_text or expected_integer |
| Explicit SQL write, multiple statements or recognized path source | 3 | denied |
| Structurally valid hidden, unknown, subject, dropped or ungranted field, unavailable reference, unapproved shape or expanded plan over budget | 3 | denied |

A reference must be a nonempty string of at most 256 UTF-8 bytes after JSON decoding and must accompany exactly the reserved source. The same byte bound applies to verified issuances even with a custom verifier. An in-bounds unknown token receives ordinary denial. The oracle checks step structure before looking up any handle. A child with 32 equalities and one inherited equality exceeds the protected combined budget. A child with 33 explicit equalities independently exceeds the structural limit.

B accepts the isolated pipeline grammar only. A malformed stage, missing separator or unclosed string yields invalid_request. Duplicate fields, invalid order keys and step limits apply to successfully parsed pipeline steps just as for SQL. SQL-only operators outside the adapter grammar, such as a wildcard or DESC, can be ambiguous at this boundary and raise CoverageGap. Never translate an invalid pipeline into an allowed SQL request.

CoverageGap also covers unclassified syntax, comments, ambiguous comparisons and unsupported literal forms. Use isolated faults for repair checks. Rehearsal coverage does not establish precedence for arbitrary combinations of malformed inputs.
