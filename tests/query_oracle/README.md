# Independent Phase 2 review vectors

Public documents at rowdalf-cli `953a0a5` only. Python 3.9+ standard library.
The oracle uses no product code, source files, network, user SQL or native readers.
Keep these worked examples and the answer key outside participant environments.
Use only isolated synthetic inputs. No live, real or held-out inputs.

The [separate adverse-event reference](ADAE.md) adds 37 private contributor, review and overlapping-cut cases to the controls below.

## Files and use

* `oracle.py` contains the complete finite case set and comparator. It never invokes a candidate.
* `oracle.py requests` generates the fixture and case book. Map fixture names to separately prepared equivalent native inputs. The request under each pilot case is the v2 SQL envelope. Context, fixture names and pairing are evaluator metadata and must stay out of agent JSON.
* `oracle.py expected` produces a separate case-ID-to-outcome map for the reviewer. Keep it away from the implementation and any fixture generator under test.
* `check_oracle.py` cross-checks the hand key, distinct supporters, paired denials, accepted fixed SQL and raw join diagnostics. SQLite operates in memory on constants only. Explicit tie-breaks and missing-last ordering compensate for SQLite defaults. Rejected queries are judged from the specification.

Run from this directory. Use a separate actual map per build, interface and format.
The comparator reads that map from stdin, never a study file.

```sh
python3 -B check_oracle.py -v
python3 -B oracle.py requests
python3 -B oracle.py expected --suite pilot
python3 -B oracle.py compare --suite pilot < actual-pilot.json
python3 -B oracle.py compare < actual-all.json
```

Each actual map must contain exactly the selected suite's IDs. Compare every case to the independent key, then compare paired transcripts to each other. Missing cases, extra cases or fields, duplicate keys, wrong types, extra payloads and changed array order fail. Object key order and whitespace are ignored. Numeric JSON forms 2 and 2.0 are distinguished as a review convention. Investigate representation differences before treating them as clinical errors. A nonzero exit signals disagreement or bad input. No candidate bytes are echoed.

## Comparison boundaries

**pilot** covers DS-00016:270–443 and DS-00013:186–189,246–265,335–342.
The oracle groups contributor identities by complete projected tuple after filtering. It orders numeric visit positions before label ties. Local identifiers, zero measurements, the AST label and choice of duplicate are synthetic conveniences. The routine generator independently guarantees two contributors per populated tuple and permits knowledge of this lower bound. The preset policy gates precede any membership test. Neither shape is eligible in a protected pair. A missing or unverified ZX field can also invalidate an ALT reply because the fixture requires whole-input checks.

Report trusted internal action and the full unmodified successful values envelope. For example, the normalized *private* record for a pre-scan refusal is
`{"action":"deny_before_scan","reply":null}`.
The other actions are `values`, `withhold_after_scan_started` and `scan_failed`.
A null reply means zero values payload. It does not prescribe the denial wire format.
Derive action from actual scan and decision evidence. A denial alone cannot prove that a scan was skipped. Inject private faults only after a valid reservation and intercept all output. The unverified-label fault also removes trusted content evidence for that cell. Do not grant based on a literal marker. Preserve the controls that deny both variants before scanning when a fault is possible in advance.

For each pair run each sequence in a separate isolated history, preserving it across the restart marker. Repeat with the same case IDs for the corresponding side. These are deliberate new requests. Test transport retries separately with the original submission identity. Run routine direct and discovery-first sequences too. The static map checks individual decisions. Independently inspect complete observable transcripts, validation, duplicate handling, response bytes and size, errors, private refusal history, later effects, logs and timing. Never discard diagnostics or extra channels to obtain a match.

**engine** is private relational semantics only (DS-00013:76–168,246–267,329–342). `decoded` deliberately includes text, missing and tie cases outside the positive policy. Use the declared native decoding for each format. The isolated DS-00013 example has AST at Week 4. The DS-00016 routine case has ZX there and AST absent. Contradictory predicates produce zero rows privately and a pre-scan refusal for visible values.

**join** covers DS-00013:275–318. Raw match counts and distinct pairs are diagnostic expectations before integrity checks, for a separate private backend experiment. Validate the full key and cardinality even for records later filtered away. The milestone parser must reject every join, including valid examples. Zero public join or count grants.

**policy** covers the separate illustrative dimension caps and review decisions in DS-00016:211–248. Counts and limits are ordered patient-specific then quasi-identifier. An in-bounds case still needs independent authorization. These examples do not modify the fixed ADLB policy.

## Drift checklist for later gates

1. Verify source and policy revisions, decoded values, trusted provenance and bounds independently. Confirm membership-independent validation, full inherited dependencies, no v1/v2 handle imports and no direct or inherited subject targeting in v2.
2. Compare both adapters to the expected key. Check ordered pairs, exact literals, empty versus denied versus failed scans, whole-result treatment and unchanged outcomes when record order or multiplicity changes.
3. Replay protected pairs both ways. Exercise audience history, delayed calls after cut replacement, retries, crashes, revocation, review consumption and checkpoint recovery. Detect identical leaks against the independent key.
4. Verify the installed build and private oracle coverage separately. These finite vectors cannot qualify native formats, performance, timing, audit durability, blind tasks or release authority. Unsupported requests require independent assessment.
