---
schema: 3
uid: DS-00013
type: design
slug: query-engine
state: draft
approval: null
---

# Query Engine Specification

**Draft for review.** Rowdalf reads SDTM and ADaM datasets. An agent can use the result of one query to formulate the next. This document defines what a query means. The [disclosure design](DS-00011-observed-sets.md "DS-00011") determines whether the caller may compute it and receive its result. No patient-level information may reach a model.

## Query capabilities

**Current** means the version 1 development CLI. **First milestone** covers the Phase 2 implementation in private synthetic verification. **Later** covers the required join capability and candidates for separate decisions. Restricted SQL is the selected agent interface for Phase 2. The published preview remains on version 1.

| Operation | Current | First milestone | Later candidates |
| --- | --- | --- | --- |
| `FROM` | One bound dataset or one prior result | Same | Required multi-dataset joins |
| `SELECT` | Explicit, ordered list of unique field names | Same | Aliases and computed expressions |
| `WHERE` | One typed equality per request | Zero or more typed equalities in one request | `IN`, `!=`, `<`, `<=`, `>`, `>=`, `BETWEEN` |
| Logical conditions | Refinement retains earlier filters | All conditions combined with `AND` | `OR`, `NOT` and nested conditions |
| Missing and text predicates | No explicit missing or pattern test | Same | `IS NULL`, `IS NOT NULL`, `LIKE` |
| `DISTINCT` | Unavailable | One field or a tuple of fields | |
| `ORDER BY` | No caller-defined sort | Ascending on projected fields with deterministic ties | Descending and explicit missing-value placement |
| `GROUP BY` and aggregates | Unavailable | Deferred | Row count, nonmissing count and distinct count, optionally by group |
| `LIMIT`, `OFFSET`, sampling | Unavailable | Excluded from the milestone | No proposed use yet |
| Query validation | One named dataset, equality and projection | Check the extended plan without testing membership | |
| Result delivery | Protected reference by default. A narrow manual trial-design exception exists. | Add explicit delivery of authorized distinct tuples | Grouped results after separate review |

Reject all operations outside the supported set. A saved query or a predefined scenario is optional. The caller does not need to know every possible answer before querying.

## How Rowdalf runs a query

**Version 1.** Rowdalf implements the clinical query logic in Rust. The [request model](../../src/gateway/data.rs) represents one equality and a projection. The [planner](../../src/gateway/query.rs) checks the source, permissions, prior filters and types. [Format readers](../../src/gateway/source/rows.rs) decode the data and apply that selection. SQLite stores [gateway state](../../src/gateway/store.rs), including the registry. It does not execute clinical queries.

**Interface decision.** Agents write one restricted SQL `SELECT`. Preserve version 1 CLI and JSON compatibility. JSON can carry the SQL string, delivery choice and structured response. The operations in the typed plan determine expressiveness. Changing the syntax alone cannot add grouping or even a second predicate.

1. Use the tokenizer and nonrecursive parser primitives of [sqlparser 0.61.0](https://docs.rs/sqlparser/0.61.0/sqlparser/) to parse one statement. The [restricted grammar](../../src/gateway/v2/sql.rs) accepts exact ASCII names up to 100 bytes, case-insensitive keywords, typed literals, optional double quotes for names and one optional final semicolon. Reject comments. Translate only supported syntax into the typed plan. Reject any unhandled clause, expression or additional statement. Resolve only bound datasets and authorized handles. Parsing establishes syntax alone.
2. Apply Rowdalf's checks to the entire plan, including inherited filters. Keep delivery mode separate. Equivalent SQL and structured requests must have the same field dependencies, authorization, outputs and audit treatment. Never pass agent SQL directly to a database.
3. Use the [bounded Rust executor](../../src/gateway/v2/engine.rs) over existing clinical readers. Bind the schema, input revision, budget and start time to the plan. Keep support keys private. Retain the last distinct tuple as the multiplicity key when a child drops a column without requesting another distinct operation.

**First milestone.** Accept named columns from one bound source with optional `DISTINCT`, typed equality filters combined with `AND` and ascending `ORDER BY` on selected fields. Resolve names against the authorized schema. Reject implicit casts, wildcards, functions, subqueries, joins and additional statements. A text code such as `'01'` requires a text literal. Neither SQL syntax nor `DISTINCT` authorizes disclosure.

Use the transport and ceilings below for synthetic verification. Any change requires repeating the affected equivalence and safety checks. The [blind interface evaluation](DS-00012-observed-evaluation.md "DS-00012") is required before qualification. Its pipeline comparator is confined to the experiment.

## Current contract

The [version 1 request model](../../src/gateway/data.rs) accepts exactly one of `dataset` and `result_ref`. The [short CLI syntax](../../src/gateway/readable.rs) takes a named dataset and a JSON scalar. For a configured synthetic workspace, these requests are equivalent.

```sh
rowdalf --workspace study query ADAE TRTEMFL '"Y"' AEDECOD AESEV
```

```json
{
  "version": 1,
  "command": {
    "op": "query",
    "dataset": "ADAE",
    "equals": {"column": "TRTEMFL", "value": "Y"},
    "columns": ["AEDECOD", "AESEV"]
  }
}
```

A successful request returns a [query handle](../terms/T-00001-query-handle.md#definition "T-00001") by default, including when nothing matched. A follow-up can use that handle as `result_ref`, filter `AESEV` and select `AEDECOD`. The second request cannot reintroduce a dropped field. See the [runnable refinement example](../../skills/rowdalf/SKILL.md).

- [Managed workspaces](../../src/gateway/managed/mod.rs) accept synchronous reference queries only. Manual workspaces also support authorized [asynchronous execution](../../src/gateway/tasks.rs). Explicit row grants are restricted to trial-design `ARMCD` and `ARM` under [the existing profile](../../src/gateway/source.rs). These mechanisms do not provide general distinct results.
- [Validation](../../src/gateway/query.rs) requires a named dataset. It reports structure, computation permission and declared terminology separately. It can inspect the file for schema and freshness. It never tests which records match.
- [Protocol limits](../../src/lib.rs) include a 64 KiB request ceiling. A reference chain can contain at most 32 query nodes including the root. Keep version 1 requests and defaults stable.

## Proposed Phase 2 contract

### Worked example

An agent configuring a laboratory report first discovers the tests in a delivery.

```sql
SELECT DISTINCT PARAMCD, PARAM
FROM ADLB
ORDER BY PARAMCD, PARAM
```

Suppose the authorized answer includes `ALT`. The agent can now ask which visits occur for that parameter and in what numeric order.

```sql
SELECT DISTINCT AVISIT, AVISITN
FROM ADLB
WHERE PARAMCD = 'ALT'
ORDER BY AVISITN, AVISIT
```

The structured form below illustrates the typed plan for the second query and provides a token comparison. It is not a second required public syntax. The existing CLI cannot execute this example.

```json
{
  "version": 2,
  "command": {
    "op": "query",
    "dataset": "ADLB",
    "columns": ["AVISIT", "AVISITN"],
    "where": [{"column": "PARAMCD", "equals": "ALT"}],
    "distinct": true,
    "order_by": ["AVISITN", "AVISIT"],
    "output": "values"
  }
}
```

In this synthetic example, ALT occurs repeatedly at weeks 10 and 2. Only AST occurs at week 4. The following authorized result illustrates the filter and sort.

```json
{
  "version": 2,
  "result": {
    "kind": "values",
    "columns": ["AVISIT", "AVISITN"],
    "rows": [["Week 2", 2], ["Week 10", 10]]
  }
}
```

The two fields stay paired. Independent lists of labels and numbers would lose that relationship. The result describes this delivery and filter. It cannot establish the planned visit schedule, clinical eligibility or the presence of a nonmissing laboratory result.

### Clinical programming examples

These are questions a programmer might ask while writing a derivation or a report. The studies, values and flags below are illustrative. Confirm the actual fields and meanings for each study. Each example assumes a single study and a bound delivery. The SQL shows the requested computation. Returning even a single observed category requires a separate disclosure decision.

#### SDTM LB to ADaM ADLB. Can I use one unit for creatinine?

Before drafting the parameter mapping, inspect the **standardized** units used for serum creatinine. The synthetic study uses `CREAT` for creatinine.

```sql
SELECT DISTINCT LBTESTCD, LBSTRESU
FROM LB
WHERE LBSPEC = 'SERUM' AND LBTESTCD = 'CREAT'
ORDER BY LBTESTCD, LBSTRESU
```

If the answer contains both `mg/dL` and `umol/L`, flag the mismatch before assigning one analysis unit. Check the approved conversion and parameter rules. Do not infer a conversion from the frequency of a unit or request individual results. This check does not establish that every creatinine record has a numeric result.

#### ADSL. Which treatment columns should a safety table display?

Suppose the analysis instructions specify actual treatment in period 1 and the safety population. Inspect the observed labels alongside their numeric keys for a table built with rtables or tern.

```sql
SELECT DISTINCT TRT01A, TRT01AN
FROM ADSL
WHERE SAFFL = 'Y'
ORDER BY TRT01AN, TRT01A
```

If `Placebo` maps to 1 and `Drug 10 mg` to 2, the programmer can check the shell against that order. A label with two keys needs reconciliation. A planned arm with no qualifying subjects can be absent here. Use the shell to decide whether to retain its column. This query supplies neither the denominator nor the definition of safety.

#### ADAE. Which severity categories occur among serious treatment-emergent events?

The study defines `TRTEMFL` and `AESER` as separate flags. A programmer wants to check the severity rows of a serious TEAE table. Seriousness and severity answer different questions.

```sql
SELECT DISTINCT AESEV
FROM ADAE
WHERE TRTEMFL = 'Y' AND AESER = 'Y'
ORDER BY AESEV
```

An authorized answer containing only `MILD` means that only this severity was observed under the filters in this cut. Keep the specified `MODERATE` and `SEVERE` rows if required. Use the clinical order from the table instructions. Alphabetical order is unsuitable. This query cannot establish that the events occurred in the safety population.

#### Later candidate. How many events versus participants had a serious TEAE by arm?

Suppose ADAE carries the study's safety flag and actual treatment, each record represents one event, and the trusted environment has verified complete subject keys. The following is a candidate for a future aggregate test. The first milestone must reject it.

```sql
SELECT TRTA, COUNT(*), COUNT(DISTINCT USUBJID)
FROM ADAE
WHERE SAFFL = 'Y' AND TRTEMFL = 'Y' AND AESER = 'Y'
GROUP BY TRTA
ORDER BY TRTA
```

Two qualifying events for one participant contribute two events and one affected participant in that arm. A participant with no events contributes to neither count. A group with no qualifying events is absent. For percentages, obtain the denominator independently from the approved population in ADSL. A downstream program must reconcile treatment assignment, zero rows and denominators. Subject keys must stay inside trusted computation. Neither aggregate is automatically safe to disclose.

### Request size for an agent

The version 2 data envelope carries one restricted SQL statement. The [private installation](../plans/phase-2-controller.md) accepts this envelope only inside an authenticated submission using synthetic inputs. The ordinary CLI accepts version 1 and withholds observed answers.

```json
{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = 'ALT' ORDER BY AVISITN, AVISIT","output":"values"}}
```

| Question | Structured JSON | SQL in JSON | SQL text alone |
| --- | ---: | ---: | ---: |
| ADAE reference from the version 1 example | 40 | 33 | 19 |
| ADLB visit pairs for ALT | 62 | 48 | 30 |
| ADAE severity for serious treatment-emergent events | 62 | 46 | 28 |

Measured in tokens with `tiktoken 0.12.0` and `o200k_base`. Both full requests use minified JSON with the same version, operation and output setting. Replace the dataset, projection, predicates, distinct and ordering fields with one `sql` field. Use single spaces between SQL words and after commas. For the first row use `SELECT AEDECOD, AESEV FROM ADAE WHERE TRTEMFL = 'Y'`. The first row illustrates syntax size only. The pilot does not authorize that ADAE request.

Compare the first two columns for equivalent requests. Bare SQL omits the envelope and delivery choice. These counts exclude tool definitions, prompts, shell wrappers, responses and retries. Other tokenizers can differ. In the agent assessment, measure total tokens and successful completion per task, including repairs after a rejected query.

### Protocol and references

Use one version 2 public query syntax. Require `version`, `command`, `op` (`query` or `validate`) and `sql`. Permit optional `output` and `result_ref` only. Reject unknown or duplicate keys and mixed version 1 fields. The structured examples describe the internal plan. The blind pipeline adapter targets the same plan and policy in the harness only.

The trusted adapter attaches a durable submission identity outside the JSON as described in the [delivery contract](DS-00011-observed-sets.md "DS-00011"). A request literal, SQL hash or agent-supplied ID cannot establish retry identity.

Use a bound dataset name in `FROM` without a reference. For refinement require both the reserved source `FROM RESULT_REF` and one opaque `result_ref` alongside `sql`. Resolve the server-held recipe, caller, version, current audience, source revision and grants before planning. Never treat the token as SQL or accept client-supplied ancestry. Storage recipe numbers and wire versions are distinct. Existing recipes 1 and 3 both belong to v1. Use a disjoint recipe family for v2 and verify every ancestor. A reference preserves its projection and predicates. Projecting away an input cannot erase a dependency or revive a dropped field.

| Requested route | Required behavior |
| --- | --- |
| Managed v1 equality with explicit subject compute authority | Preserve the opaque reference and v1 refinement under current grants. Deny rows for both parent and descendant. The manual trial-design exception cannot expose subject fields. |
| Protected v2 validation, reference or values | Reject a direct or inherited subject predicate before scanning, even on a narrower projection, an empty selection or an otherwise authorized reference. Recheck all ancestors before optimization. |
| Either protocol with a foreign or unknown recipe version | Deny before execution. No conversion, implicit retry or fallback. Test both directions and a subject restriction buried in a same-version test recipe. |

### Request rules

The following fields describe the checked plan and delivery options after parsing.

| Input | Proposed behavior |
| --- | --- |
| `dataset` or `result_ref` | Exactly one source. Resolve within the current binding. Do not accept a path expression or executable code as a dataset name. |
| `columns` | Required, nonempty list of distinct field names in output order. Resolve exact names. Unknown names, duplicate fields and wildcard expansion cannot yield a result. |
| `where` | Omitted or empty means no additional filter. Each entry compares one named field with one typed scalar. All entries must match. A predicate field need not be returned. |
| `distinct` | Defaults to false. When true, collapse duplicate projected tuples, including repeated missing values in the same positions. |
| `order_by` | Omitted or empty requests the default order. Each key must be a unique projected field. Reject hidden or repeated keys. |
| `output` | Defaults to `reference`. For `values` require `distinct: true` and independent authorization. A reference cannot be converted into visible tuples by changing its output label. |

### Validation and refinement

**Internal verification contract.** Apply the same typed plan to both interfaces. The [design review](../plans/phase-2-design-review.md) proposes narrower pilot delivery than the grammar allows.

| Operation and output | Named dataset | Current v2 reference |
| --- | --- | --- |
| `validate`, default or `reference` | Assess structure and computation eligibility only. | Also check the full ancestry, current binding and retained fields. |
| `validate`, `values` | Require `DISTINCT`. Check static plan eligibility only. Never imply that a result will be delivered. | Apply the same checks with all dependencies. The proposed pilot withholds reference-derived values. |
| `query`, default or `reference` | Require computation authority. Return only an opaque reference. | Reauthorize every ancestor before creating a child. |
| `query`, `values` | Require `DISTINCT`, the pilot shape, an independent delivery grant and complete result assessment. | Withhold in the pilot. A different output mode cannot upgrade a handle. |

Apply the [error precedence](DS-00015-disclosure-risk-matrix.md "DS-00015") to mixed failures. For example, reject malformed input before binding. Deny a hidden field before revealing a type error. Technical success never overrides a clinical prohibition. An integrity failure always prevents delivery.

Validation may decode a file to verify the source and schema, as in [v1 validation](../ongoing-study.md). Never test predicate membership, assess match counts or create a handle. For each explicit predicate in request order, including repeated fields, report only independently permitted terminology evidence. Use `unverified` without a released list. Return no entries for an empty list. Recheck inherited predicates privately without disclosing prior literals or hidden field names.

A child filters the parent's logical output. A distinct parent remains deduplicated. Preserve the protected mapping from each tuple to its contributing records before deduplication, or recompute it under the identical authorized snapshot. Union verified subject keys across contributing tuples when projecting fewer fields. Never infer support from the number of distinct rows. Missing required evidence blocks the affected result.

### Evaluation order

1. Bind one dataset revision or a valid parent reference. Recover the full chain of earlier conditions and dependencies. A child may use only the fields retained by the parent. A child with no new filters retains all parent restrictions.
2. Apply the predicates to the input. Equalities on different columns are conjunctive. In a privately authorized engine test, two contradictory equalities produce no matches. The ADLB values pilot rejects multiple predicates before scanning, even if they are contradictory. Project the requested fields, preserving column order.
3. Apply `distinct` to complete projected tuples. If two rows share a visit number but have different labels, retain both pairs. Never invent a one-to-one mapping or fill in an unused level from metadata.
4. Sort by the requested keys in order, then by remaining projected fields in projection order. With no explicit keys use projection order. Sort ascending with missing values last for each key. Filter and deduplicate before sorting. A later query specifies its own order.
5. Return a protected reference or the complete authorized tuple set. An authorized empty result retains its columns and has `rows: []`. A denial or failed scan is never an empty success. Do not truncate, silently drop disallowed tuples or return a partial page.

Apply the [query and result risk catalog](DS-00014-query-result-risks.md "DS-00014") separately at planning and delivery. The [result policy](DS-00011-observed-sets.md "DS-00011") may require private contributor checks by role and scope. Preserve the information needed for those checks before `DISTINCT` collapses tuples. Keep identifiers and internal counts out of the reply. A configured minimum cannot authorize an otherwise prohibited answer.

### Types and missing values

Use the native reader's decoded values. Apply the same comparisons across RDS, SAS7BDAT, XPT v5/v8 and CDISC Dataset-JSON 1.1. Record any difference or unsupported type in reader qualification.

| Type | Comparison and ordering |
| --- | --- |
| Text and R factors | Compare exact decoded text, including leading zeros, case and whitespace. Use UTF-8 byte order. A factor compares by level text. Unused levels supply no rows. |
| Integer and number | Compare numerically in the bound column's type. Preserve integer precision. Reject nonfinite or unrepresentable values and unsafe conversions. Never order visit 10 before 2 by converting to text. |
| Boolean | Only boolean literals match. False sorts before true. |
| Missing | A missing field never matches an equality. A null equality literal is invalid. Represent a selected missing cell as JSON `null`. Distinguish empty text, a literal text code and a decoded missing value. |

No implicit date parsing, locale conversion, case folding, string-to-number conversion or clinical ranking. A declared display order belongs to the reporting instructions unless the query explicitly selects and sorts its numeric key.

### Failure and resource limits

Preserve [version 1 errors](../../src/gateway/mod.rs). For SQL use the [validation and disclosure decisions](DS-00015-disclosure-risk-matrix.md "DS-00015") to separate parsing, unsupported operations and safe type feedback from clinical denials. Assess the full query before execution and its proposed reply before delivery. Malformed or unsupported syntax fails independently of the dataset. Hidden and absent fields receive the same denial. Reject expired, revoked or incompatible references. Recheck the source before delivery. A resource limit or incomplete scan cannot yield a successful result. For the synthetic pilot set hard maxima of 64 KiB input, 32 total nodes, 32 equalities across the expanded plan, 16 projected fields, 16 order keys, 10,000 distinct tuples, 128 MiB working memory, 10 seconds and 1 MiB serialized output. Apply the stricter of these and all workspace limits, including row and source byte budgets. Include private support sets and sort buffers. Test each boundary and one beyond on candidate backends before freezing these choices. Keep optional profiling budgets separate. Omission of a profiling budget neither grants computation nor removes query limits. An explicit computation denial always wins. Missing mandatory query budgets prevent execution. Prohibit uncontrolled spill. Treat a data-dependent limit failure as a possible disclosure.

For the [two assessments](DS-00012-observed-evaluation.md "DS-00012"), distinguish the working memory of a query from a ceiling on the whole worker process. Keep the same query maxima in both stages. Before a synthetic product session, bound memory across all admitted requests on the frozen inputs, including native decoding, private state, intermediate copies and response construction. Reject an unbounded path. Check failures before forwarding any result. A peak measurement alone proves neither bound. Deployment qualification also requires independent evidence of an enforced process-wide ceiling on the target host.

## Multi-dataset queries

**Required capability.** An agent must eventually be able to relate records across clinical datasets. The first milestone remains single-dataset. Its parser must reject joins until the controls below are implemented and reviewed. Supporting several datasets does not imply permission to link arbitrary sources or studies.

### Which body systems occur by treatment among safety subjects with a TEAE?

Suppose the approved analysis uses actual period 1 treatment from ADSL and treatment-emergent events from ADAE. The agent is preparing table sections. It needs the distinct treatment and body-system pairs, with no subject keys in the response.

```sql
SELECT DISTINCT s.TRT01A, e.AEBODSYS
FROM ADSL AS s
INNER JOIN ADAE AS e
  ON s.STUDYID = e.STUDYID AND s.USUBJID = e.USUBJID
WHERE s.SAFFL = 'Y' AND e.TRTEMFL = 'Y'
ORDER BY TRT01A, AEBODSYS
```

This example assumes compatible deliveries and an approved subject key. For a different study, confirm the relationship and treatment period. An inner join omits subjects with no qualifying events. It cannot supply a safety denominator or all planned table sections.

**Proposed first join.** Support a single inner equality join over a declared one-to-many relationship. Prove the relationship on the bound inputs before applying user filters or `DISTINCT`. A valid ADSL subject can have zero or many ADAE records. Every ADAE record in this example must map to exactly one ADSL subject.

- Bind both source revisions and authorize the relationship, key use, filters, projections and output together. Reject a partial key, incompatible types or implicit normalization. For this example, withhold the answer if a key is missing, a subject is duplicated or an event has no matching subject. Keep diagnostics private. Review any data-dependent refusal as a potential disclosure.
- Allow subject keys only for the approved internal linkage. An agent cannot filter on their values or receive them through output, errors, logs or a handle. Distinct pairs may themselves reveal sensitive associations. Apply [disclosure checks](DS-00011-observed-sets.md "DS-00011") to the relationship and earlier answers.
- Carry both inputs and all dependencies through refinement, audit and delivery. If either input changes or loses authorization, invalidate the result. Test this even when the final projection uses just one side.

## Execution engine comparison

Use the same checked plan for all candidates. Evaluate a mature backend before building general join machinery in Rowdalf. Keep version 1 as a compatibility baseline.

| Candidate | Integration to test | Key question for the Rust prototype |
| --- | --- | --- |
| [Apache DataFusion](https://docs.rs/datafusion/latest/datafusion/dataframe/struct.DataFrame.html) | Construct DataFrame operations over authorized Arrow batches. | Can we feed bounded batches from each clinical reader and prevent intermediate data from spilling to disk? |
| [Polars](https://docs.rs/polars/latest/polars/prelude/struct.LazyFrame.html) | Construct a LazyFrame plan with explicit predicates, projections and [join validation](https://docs.polars.io/api/python/stable/reference/lazyframe/api/polars.LazyFrame.join.html). | Which Rust execution modes enforce the intended cardinality, and what copies or materialization does each reader require? |
| [DuckDB](https://docs.rs/duckdb/latest/duckdb/vtab/arrow/index.html) | Bind approved batches and generate operations from trusted plan nodes. | Can we limit external access and temporary storage while keeping the native CLI easy to distribute? |

### What the synthetic comparison showed

The [optional comparison](../../tests/engine_comparison.py) uses fixed synthetic Arrow inputs and Python bindings for DataFusion 52.3.0, Polars 2.2.0 and DuckDB 1.4.4. Run `uv run --python 3.13 tests/engine_comparison.py` from the repository root. This experiment uses fixed SQL as a diagnostic and also constructs DataFusion and Polars plans programmatically. No user SQL or clinical files enter the test.

| Case | Observed behavior | Implication |
| --- | --- | --- |
| Two events for one subject and one for another | All three SQL paths returned three matches and two distinct pairs, including with reversed input order. | Repeated qualifying events are legitimate. |
| Duplicate the ADSL record for the first subject | The raw joins grew from three to five matches while the two distinct pairs stayed identical. Polars LazyFrame with explicit `validate="1:m"` rejected the duplicate. | Validate uniqueness before deduplication. A correct-looking answer can hide an invalid join. |
| Reuse a subject code across synthetic studies | Dropping the study component produced two extra matches. | Require every component of the declared key. |
| Missing keys on both sides or an unmatched event | Inner joins silently omitted these records. Polars uniqueness validation alone also allowed them. | Check completeness and referential integrity separately. |
| Compare text codes `01` and `1` with numeric literal `1` | DuckDB SQL matched both. DataFusion SQL and Polars SQL matched only `1`. Polars LazyFrame rejected the comparison. Quoting the text literal matched only `1` in all three SQL paths. | Reject mismatched literal types in Rowdalf before execution, regardless of backend. |

**First executor selected.** The [native comparison and its limitations](../plans/phase-2-backend.md) cover all four adapters on Apple Silicon and Ubuntu. Use the direct executor for single-member queries. Revisit the mature engines before any relational extension. The independent join cases show why a clean distinct result cannot establish valid cardinality or complete keys.

## Later decisions

- **Filters.** Prioritize membership and explicit missing tests if clinical cases require them. Specify empty lists, null behavior under negation, typed bounds, inclusive ranges and escaping before adding compound or pattern predicates.
- **Counts.** A row count includes every matching record. A column count excludes missing cells. A distinct column count counts unique nonmissing values. For repeated events these can differ from a subject count. Review the grouping keys, missing groups, zero matches and disclosure across earlier results before adding them.
- **Joins.** Start with the proposed ADSL to ADAE relationship. Defer outer joins, chained joins, many-to-many relationships and cross-study linkage until each has a reviewed use case.
- **Outside scope.** Arbitrary SQL execution, data or schema changes, external file access through queries, user-defined functions, script execution and clinical statistical analysis. Read-only access to clinical sources still allows internal audit and reference state.

## Acceptance cases

| Test | Expected behavior |
| --- | --- |
| Replay the version 1 example through both interfaces | Equivalent plans and authorization. Fresh opaque handles need not match byte for byte. |
| Express the same approved question using two supported interfaces | Require the same plan and decision. Reject unsupported syntax before a reader runs. |
| Run the first laboratory query without a filter or terminology package | Discover actual permitted pairs, including a previously unknown eligible code. |
| Reverse record order and change duplicate frequencies | The same authorized distinct tuples appear in the same order. |
| Filter on a field omitted from the projection | Apply it before projection and retain it as a dependency for later checks. |
| Use `"01"`, `"1"`, `""` and missing values | Preserve their distinctions. A numeric literal cannot match a text column. |
| Request visits for one absent code on an authorized routine cut | Execute the complete scan and return the projected columns with `rows: []` only when absence is authorized. See the [synthetic ADLB policy](DS-00016-variable-classification.md "DS-00016"). |
| Request two contradictory equalities or a subset of the required projection as pilot values | Deny before scanning. Test zero matches for the contradiction separately in private engine tests. |
| Interrupt a permitted scan | Record failure and return no result. Never report empty success. |
| Request an unsupported join, count or hidden sort key | Reject it. Never silently simplify the query. |

Use the [exploratory assessment](DS-00012-observed-evaluation.md "DS-00012") to verify whether these operations let an agent answer an unfamiliar question. Verify the engine and its disclosure controls independently.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
