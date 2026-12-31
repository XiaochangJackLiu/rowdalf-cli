---
schema: 3
uid: DS-00011
type: design
slug: observed-sets
state: draft
approval: null
---

# Authorize clinical query actions and results

**Proposed behavior.** An agent chooses fields, filters and order from the authorized schema. A policy owner controls which operations and combinations can produce model-visible results. The agent should be able to discover a new code, then ask a new question using it. No new operation is available in the current build.

## One query interface

An agent preparing a laboratory report needs to find tests in a delivery and arrange visits for one test. SQL illustrates the questions. The product does not require a SQL parser.

```sql
SELECT DISTINCT PARAMCD, PARAM
FROM ADLB
ORDER BY PARAMCD, PARAM
```

After learning a parameter code, the agent can use it in a second request.

```sql
SELECT DISTINCT AVISIT, AVISITN
FROM ADLB
WHERE PARAMCD = 'ALT'
ORDER BY AVISITN, AVISIT
```

A proposed structured spelling of the second request follows. An unfiltered query uses an empty predicate list. The caller selects a permitted source through the existing binding or the [path interface](../architecture/A-00003-source-architecture.md "A-00003"). The values and field names are synthetic.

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

Prefer extending the existing typed request model first. A future SQL subset or other language must produce the same plan and decisions. Never send arbitrary SQL to the registry database. Reject writes, external reads, functions and unsupported syntax. Keep version 1 behavior unchanged.

## Initial operations

- Read one bound dataset. Select named fields with zero or more typed equality conditions combined with AND. Filter before projection. Compare exact decoded values and preserve text such as `"01"`. Never infer presence by consulting a declared list.
- For visible results, remove duplicates on the complete projected tuple. Sort only by projected fields, using numeric order for numbers and deterministic text order for strings. Break ties with the remaining projected fields. Never order by frequency or source position. A missing cell cannot match an equality literal. Represent missing selected values explicitly, sort them last and deduplicate them consistently. If disclosing missingness is unsafe, withhold that class of results.
- Preserve the default [query handle](../terms/T-00001-query-handle.md#definition "T-00001") for permitted computation. Request visible values explicitly. Review grouping and counts separately. No user-defined expressions, joins or rendered clinical reports are required for the first demonstration.

## Who can authorize the answer?

Use global rules with source restrictions. Authorize the operations on fields individually **and** the relationship they disclose together. A deployment can assign clinical roles through trusted configuration. An ambiguous role cannot create authority. A source owner can narrow access. Templates, definitions and agent proposals cannot grant it.

| Policy question | Illustrative decision for a synthetic source |
| --- | --- |
| Which data may be read? | Only the current approved delivery of ADLB, for the authenticated audience. |
| What may the agent do? | Select eligible coded dimensions, use a parameter code as an equality filter, request distinct tuples and order by selected fields. |
| Which relationships may reach the model? | Permit parameter codes with reviewed parameter labels, and authorized visit labels with their numbers by parameter. Permit narrower projections only when their meaning is also authorized. |
| What must stay private? | Subject identifiers, clinical results, verbatim text, subject filters, and subsets or combinations outside those rules. Deny unknown combinations. |

The policy can cover a class of questions without naming each parameter, visit, literal or query string. The agent may choose any eligible parameter. A code list can constrain a field when needed. A trusted source contract must establish that its contents are suitable for the requested use. A column name, a small result or a code-like string alone cannot establish that. Withhold unverified labels even when their paired codes are permitted.

## Check both the request and the answer

1. **Before execution**, bind caller, source revision and policy. Validate names, types, actions, filters, ordering, outputs and their combination. Expand inherited predicates from handles. Reject a subject filter even if the final projection omits the identifier. Keep validation independent of whether records match.
2. **During execution**, use the native reader locally with bounded resources. Compute only the authorized plan. Do not sample, truncate or silently drop unapproved values to produce an apparently complete answer.
3. **Before delivery**, evaluate the full result and its implications under the effective policy. Presence, absence, cardinality, relationships, implied filters and differences from prior answers can all disclose information. Consider earlier releases to the same audience across aliases, users, restarts and cuts. When the risk cannot be bounded, deny the affected class of queries. A data-dependent refusal can also reveal a fact. Never rely on `DISTINCT` or a minimum count alone.
4. **At delivery**, recheck freshness, revocation and required history. Coordinate competing releases and commit audit evidence before output. Return only authorized tuples with their fields and permitted scope. An empty success reveals absence and requires authorization. Denial reveals no match status, partial answer or hidden reason. Treat interrupted delivery as possible disclosure.

The [authority decision](../decisions/D-00002-agent-managed-setup.md "D-00002") and [active disclosure policy](DS-00004-disclosure-policy.md "DS-00004") currently withhold observations. Review changes to both before enabling visible query results. Keep existing knowledge, validation and reference behavior separate. A query result cannot become an approved clinical definition.

## Review cases

- A new permitted parameter appears without a package change. The first query may disclose it. A follow-up for that parameter may disclose the authorized visit mapping. Neither result establishes the correct analysis population.
- A subject restriction inherited through a handle, a hidden sort key or an unauthorized pair must fail even when the individual projected fields are visible.
- A single added participant could explain a change between two deliveries. Withhold the comparison if policy cannot safely authorize both answers. Never signal which participant or code prompted the restriction.

- [Query clinical datasets under disclosure policy](../features/F-00023/F-00023-observed-disclosure.md "F-00023")
