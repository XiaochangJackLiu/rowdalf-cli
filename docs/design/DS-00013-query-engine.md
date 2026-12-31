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

**Current** means the version 1 development CLI. **First milestone** is the proposed Phase 2 extension. **Later** identifies candidates that require a separate decision. SQL names describe operations. The CLI does not currently parse SQL, and the choice of query language remains open.

| Operation | Current | First milestone | Later candidates |
| --- | --- | --- | --- |
| `FROM` | One bound dataset or one prior result | Same | Joins across datasets |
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

**Today.** Rowdalf implements the clinical query logic in Rust. The [request model](../../src/gateway/data.rs) represents one equality and a projection. The [planner](../../src/gateway/query.rs) checks the source, permissions, prior filters and types. [Format readers](../../src/gateway/source/rows.rs) decode the data and apply that selection. SQLite stores [gateway state](../../src/gateway/store.rs), including the registry. It does not execute clinical queries.

**Recommendation for review.** Let the agent write a restricted SQL `SELECT`. Keep the version 1 CLI and JSON interface working. JSON can carry a SQL string and return structured results. The operations in the typed plan determine expressiveness. Changing the syntax alone cannot add grouping or even a second predicate.

1. Parse a single statement with an existing Rust parser such as [sqlparser](https://docs.rs/sqlparser/latest/sqlparser/). Translate only explicitly supported syntax into the same typed plan as structured requests. Reject any unhandled clause, expression or additional statement. Resolve only bound datasets and authorized handles. Parsing establishes syntax alone.
2. Apply Rowdalf's checks to the entire plan, including inherited filters. Keep delivery mode separate. Equivalent SQL and structured requests must have the same field dependencies, authorization, outputs and audit treatment. Never pass agent SQL directly to a database.
3. For the first milestone, reuse the existing readers and bounded Rust execution for selection, distinct tuples and sorting. If grouping or joins enter scope, compare this path against a mature engine such as [Apache DataFusion](https://datafusion.apache.org/) using its Rust API over approved Arrow batches. Construct operations from the checked plan. Compare type fidelity, missing values, memory, temporary files, latency and binary size before adopting a backend.

No parser or new execution engine has been selected. The public syntax and the execution backend can change independently.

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

One possible structured request for the second query follows. The version number and spelling are proposals. The existing CLI cannot execute this example.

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

The same visit question could use a SQL string in the request. This is an alternative spelling for review.

```json
{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = 'ALT' ORDER BY AVISITN, AVISIT","output":"values"}}
```

| Question | Structured JSON | SQL in JSON | SQL text alone |
| --- | ---: | ---: | ---: |
| ADAE reference from the version 1 example | 40 | 33 | 19 |
| ADLB visit pairs for ALT | 62 | 48 | 30 |
| ADAE severity for serious treatment-emergent events | 62 | 46 | 28 |

Measured in tokens with `tiktoken 0.12.0` and `o200k_base`. Both full requests use minified JSON with the same version, operation and output setting. Replace the dataset, projection, predicates, distinct and ordering fields with one `sql` field. Use single spaces between SQL words and after commas. For the first row use `SELECT AEDECOD, AESEV FROM ADAE WHERE TRTEMFL = 'Y'`. The SQL variant is hypothetical even for that row.

Compare the first two columns for equivalent requests. Bare SQL omits the envelope and delivery choice. These counts exclude tool definitions, prompts, shell wrappers, responses and retries. Other tokenizers can differ. In the agent assessment, measure total tokens and successful completion per task, including repairs after a rejected query.

### Request rules

| Input | Proposed behavior |
| --- | --- |
| `dataset` or `result_ref` | Exactly one source. Resolve within the current binding. Do not accept a path expression or executable code as a dataset name. |
| `columns` | Required, nonempty list of distinct field names in output order. Resolve exact names. Unknown names, duplicate fields and wildcard expansion cannot yield a result. |
| `where` | Omitted or empty means no additional filter. Each entry compares one named field with one typed scalar. All entries must match. A predicate field need not be returned. |
| `distinct` | Defaults to false. When true, collapse duplicate projected tuples, including repeated missing values in the same positions. |
| `order_by` | Omitted or empty requests the default order. Each key must be a unique projected field. Reject hidden or repeated keys. |
| `output` | Defaults to `reference`. For `values` require `distinct: true` and independent authorization. A reference cannot be converted into visible tuples by changing its output label. |

Validate syntax and types against the same plan used for execution. Reject unknown keys, ambiguous sources, unsupported operators and type errors. For a validation request, report structural compatibility, computation eligibility and applicable terminology evidence for each predicate, subject to disclosure rules. An empty predicate list has no terminology checks. Validation creates no handle, evaluates no records and grants no future delivery rights.

### Evaluation order

1. Bind one dataset revision or a valid parent reference. Recover the full chain of earlier conditions and dependencies. A child may use only the fields retained by the parent. A child with no new filters retains all parent restrictions.
2. Apply the predicates to the input. Equalities on different columns are conjunctive. Two contradictory equalities produce no matches. Project the requested fields, preserving column order.
3. Apply `distinct` to complete projected tuples. If two rows share a visit number but have different labels, retain both pairs. Never invent a one-to-one mapping or fill in an unused level from metadata.
4. Sort by the requested keys in order, then by remaining projected fields in projection order. With no explicit keys use projection order. Sort ascending with missing values last for each key. Filter and deduplicate before sorting. A later query specifies its own order.
5. Return a protected reference or the complete authorized tuple set. An authorized empty result retains its columns and has `rows: []`. A denial or failed scan is never an empty success. Do not truncate, silently drop disallowed tuples or return a partial page.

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

Keep the [existing error categories](../../src/gateway/mod.rs). Malformed or unsupported syntax fails independently of the dataset. Hidden and absent fields receive the same denial. Reject expired, revoked or incompatible references. Recheck the source before delivery. A resource limit or incomplete scan cannot yield a successful result. Specify and test bounds for predicates, distinct keys, memory, elapsed time and output bytes before enabling the extension.

## Later decisions

- **Filters.** Prioritize membership and explicit missing tests if clinical cases require them. Specify empty lists, null behavior under negation, typed bounds, inclusive ranges and escaping before adding compound or pattern predicates.
- **Counts.** A row count includes every matching record. A column count excludes missing cells. A distinct column count counts unique nonmissing values. For repeated events these can differ from a subject count. Review the grouping keys, missing groups, zero matches and disclosure across earlier results before adding them.
- **Joins.** Keep multi-dataset analysis downstream until key semantics, cardinality, missing keys and combined disclosure have a separate design.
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
| Request contradictory predicates, an unauthorized subset and an incomplete scan | Distinguish authorized empty success, denial and failure. None yields patient-level output. |
| Request an unsupported join, count or hidden sort key | Reject it. Never silently simplify the query. |

Use the [exploratory assessment](DS-00012-observed-evaluation.md "DS-00012") to verify whether these operations let an agent answer an unfamiliar question. Verify the engine and its disclosure controls independently.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
