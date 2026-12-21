---
schema: 3
uid: F-00016
type: feature
slug: study-semantics
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: 817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa
  path: src/gateway/managed/facts.rs
- stage: acceptance
  commit: 817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa
  path: src/gateway/tests/managed.rs
  command: cargo test --locked --offline --lib tests::managed
---

# Explain dataset roles, value domains and relationships

Help an agent find a relevant field, determine whether an exact code or ordering is authorized and identify missing evidence. Support ongoing studies with no Define-XML. Keep clinical rules in their authoritative sources and expose only reviewed references or declarations.

## Acceptance

- Distinguish physical metadata, a convention-based suggestion and an approved study declaration. Report evidence and version only where permitted. A suggested flag cannot establish a population, derivation or affirmative code. A planned variable cannot be queried as an existing field.
- Keep the deterministic profile private, including distinct values, distributions, inferred relationships, conflicting mappings and change summaries. Apply the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004") to search, descriptions, validation, errors and follow-up calls. Compare identical declarations over different protected observations, including an unused declared level.
- Exercise exact strings, labels, grouping, control roles and ordering. Include companion fields such as `AVISITN` for `AVISIT`, a withheld relationship endpoint, contradictory evidence, a missing specification and a revised codelist. A missing or hidden match must produce the same response where existence is protected. Do not reveal a link by naming a hidden endpoint.
- Demonstrate all three paths in the [programming example](../../product.md). Preserve the distinction between an approved value domain and actual membership. Runtime resolution belongs to authorized downstream code.
- Refresh after a changed cut and a change of meaning with the same column names. Confirm that obsolete declarations, cached answers and old handles cannot grant access under the new revision. Keep checks of clinical meaning separate from [query validation](../F-00013/F-00013-query-validation.md "F-00013").

- [Decide which study facts may reach an agent](../../design/DS-00004-disclosure-policy.md "DS-00004")

- [Infer clinical roles without disclosing observations](../../design/DS-00005-semantic-inference.md "DS-00005")

- [Activate agent proposals under independent authority](../../design/DS-00006-configuration-authority.md "DS-00006")

## Verification notes

### Delivery 1

Lookup and explanation separate physical fields, suggestions, declared facts and planned targets. A private review path computes bounded diagnostics without supplying them to the data interface.

### Acceptance 2

All 11 managed tests passed locally. Paired visit conflicts stayed private. Tests cover native formats, role conflicts, invisible link endpoints, exact codes, a withdrawn domain, revisions and revocation. Independent programming assessment remains separate.
