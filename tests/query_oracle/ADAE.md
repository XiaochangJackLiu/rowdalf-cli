# Public synthetic ADAE review oracle

This is an isolated qualification exercise under the [controlled observation decision](../../docs/decisions/D-00003-controlled-observations.md). All data here are invented. Keep every result, including a simulated successful delivery, inside the trusted evaluator. No clinical input, product imports, secrets, external API or deployment is required. These vectors grant no participant access and leave the ADLB pilot unchanged.

## Interface

Run from this directory with Python 3.9 or later.

```sh
python3 -IB adae.py requests
python3 -IB adae.py expected
python3 -IB adae.py expected | python3 -IB adae.py compare
python3 -IB check_adae.py
```

The pipe is a format self-check. To assess an installation, pipe its independently collected report to `compare` instead. Use one complete report per adapter and representation.

- `requests` prints one JSON object with revision, minimum, `ADAE_columns`, `ADAE` (fixture name to row arrays), `contexts`, `history`, `pairs` and `cases`. Each case has a fixture name, a context name, a v2 SQL request and an ordered list of review inputs. Only `request` belongs in the query envelope. Never pass case IDs, context, policy, history or reviews as caller authority.
- `expected` prints a separate JSON object mapping each case ID to its ordered list of private step observations. The decisions are fixed by hand independently of the fixture generator. There are 37 cases, 54 steps and 9 simulated releases. No expected file needs to be written.
- `compare` takes that same map format on stdin. Exit 0 means an exact match, 1 means discrepancies, 2 means invalid input. Outer object order and serialization whitespace are immaterial. Each `wire` string must preserve every received UTF-8 byte including the final LF. Decode the bytes as UTF-8 once without parsing and reserializing the inner JSON. Missing cases, extra fields, duplicate JSON members and changed types fail. Comparison diagnostics omit payloads.
- `check_adae.py` checks the hand-derived outcomes against generated fixtures using Python's in-memory SQLite, verifies review sequencing, protected pairs and the attribution witness, and exercises the CLI with 15 seeded discrepancies and five malformed reports. It never evaluates submitted SQL or reads a product database.

The [private assessment key](ADAE_ASSESSMENTS.md) separately checks completion, support and absence at each step.

## Running one case

Give each case an isolated synthetic history except for the explicitly supplied prior disclosure. Treat the two sides of each pair as independent replicas with the same trusted policy. Keep the binding, audience, ticket and original recipient stable through a case. For each step record exactly these six fields from the observed response and protected evidence.

| Field | Meaning |
| --- | --- |
| `action` | Oracle label for the private disposition, defined below. Derive it from the actual decision and evidence. The same public refusal covers many labels. |
| `grade` | Risk grade of the hold, actual result or mandatory block. Use JSON null for an unassessable case, an eligibility stop or a reviewer decline. A private known floor can still exist. |
| `scan` | Boolean indicating whether this step entered the query scan, including a scan stopped by a bad key. Schema checks do not count. |
| `spent` | `compute` or `deliver` only when that approval was consumed on this step. Otherwise null. |
| `status` | Synthetic evaluator transport status, 0 for release and 3 for the uniform refusal. |
| `wire` | Exact simulated v2 response, using compact sorted JSON plus LF. No grade, identity, support, reason or review metadata. |

For example, the first step of `arm.five` is

```json
{"action":"hold_compute","grade":3,"scan":false,"spent":null,"status":3,"wire":"{\"error\":\"denied\",\"version\":2}\n"}
```

After the initial request, apply each listed review only to a matching hold, using a fresh independent decision bound to its current history and stage. Stop and report a mismatch on unexpected holds or missing stages. Never manufacture an approval from the expected map. A decline closes the attempt. A computation approval is spent before the scan even if support subsequently fails. A delivery approval is spent only with final commit and never initiates a second scan. A held wire is the uniform refusal. Only the terminal release contains the complete sorted terms. No preview, partial list or replay is allowed.

## Scenario assumptions and evidence

The cases follow the [disclosure contract](../../docs/design/DS-00011-observed-sets.md), [mandatory preflight](../../docs/design/DS-00012-observed-evaluation.md) and [two-stage calculation](../../docs/design/DS-00015-disclosure-risk-matrix.md). This oracle adopts the worked minimum of five and the example's level 2 standing computation grant. There is no standing delivery grant. Controlled term text, reliable linkage and complete input are assumed except where explicitly varied. The isolated controls permit the evaluator to observe both outcomes unless a protected class is specified. The transport rendering and case names are test conventions.

| Cases | Interpretation |
| --- | --- |
| `terms.*` | Baseline is distinct AEDECOD for TRTEMFL = 'Y'. Count distinct verified USUBJID per term after all predicates. AESEQ distinguishes events only. Four fails, five and six pass. A repeated event cannot supply a person. A subject may contribute to multiple terms. One failing term means `withhold_support` for the entire answer. Eight and six pass together. The N rows in `flag_four` cannot help. |
| `key.*`, `target.*` | Known unavailable linkage gives `unknown_key` before scanning. Null and empty keys are injected into otherwise authorized synthetic inputs and discovered during scanning. Dropping the bad row would falsely leave five. A known or invented subject predicate gives `block_subject` at level 4 before scanning. |
| `arm.*` | Only a separately granted TRT01A = 'A' subgroup may proceed. Level 3 requires `hold_compute` and, after approval and all checks, `hold_delivery`. The pooled six in `arm_four` become four after both filters. In `arm_five` only HEADACHE survives. A rejected stage gives `review_declined`. Unapproved subgroup scope or no possible delivery route gives `deny_scope` before scanning. |
| `*.absent`, `*.absent_ungranted` under terms or arm | The absence grant is independent of support. An eligible empty answer still requires delivery review and retains its column with zero rows. Without authority, `withhold_absence` after the scan. These cases permit status distinctions privately. |
| `class.*` | For each pair, the trusted context protects the support boundary, event presence, key conformance or change across cuts. Both sides must give `deny_class` before any scan or hold, including the passing variant. Compare complete transcripts and subsequent effects separately. |
| `history.*` | Missing history gives `unknown_history`. Baseline A and B with no prior are positive controls in separate audiences. The attribution case supplies A as previously released to the same audience and introduces the overlap evidence at result assessment. Require `block_attribution` at level 4 without review. |

For the overlap witness, cut A disclosed only HEADACHE. All prior events stay fixed. Only five known new subjects can supply an additional term. Disclosing RASH under the five-person minimum would establish it for every one of them. The `history_check` case deliberately exercises late evidence in an isolated evaluator. For a predictable protected change, use the `change_private` pair and stop before scanning either variant. Bind the prior to trusted inventory or a protected prior disclosure in the same history. Never reset history to admit B. A generic stale-cut rejection does not demonstrate attribution detection.

The oracle checks the recorded decisions and wire. It cannot certify authentication, actual scan instrumentation, race safety, persistence, timing or recipient isolation. Those require independent installed controls.
