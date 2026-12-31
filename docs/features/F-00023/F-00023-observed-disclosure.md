---
schema: 3
uid: F-00023
type: feature
slug: observed-disclosure
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence: []
---

# Disclose observed study information under explicit policy

An agent preparing a laboratory report can ask which parameter codes occur in the current cut. Rowdalf reads the clinical dataset locally and returns the observed information that policy authorizes for that audience. No patient-level information may reach a model. Routine requests within policy should work without manual configuration by the agent.

This is a core product requirement. The first use case and controls below are proposed for review. The [existing disclosure policy](../../plans/phase-2.md) excludes observed lists. Keep its rules in force until a reviewed extension covers the new operation.

## First use case

A synthetic study declares `ALT`, `AST` and `BILI` in `ADLB.PARAMCD`. The agent needs to configure a report for the current delivery. A policy owner permits disclosure of which of these codes occur across the whole dataset for that delivery and audience, including what omission reveals.

| Agent question | Example answer |
| --- | --- |
| Which codes does the specification define? | The declared list is `ALT`, `AST` and `BILI`. It stays the same across cuts covered by that specification. |
| Which of those codes occur in this cut? | The observed set is `ALT` and `AST`, scoped to this cut and the authorized list. |
| Which subjects contributed, how often, or in which arm? | Outside the grant. Do not run a narrower observed lookup. |

The agent can use the observed set to choose report sections when the reporting instructions allow that choice. A fixed shell may still require a `BILI` section. A released observation cannot change a definition, establish a clinical rule or be inherited as knowledge.

## Proposed controls and acceptance

- Require explicit authority for the audience, source, cut, dataset, field, allowed vocabulary and form of answer. Without it, disclose no observed information. No field name, package, computation permission or declaration grants this access. Keep the rule configurable.
- Start with one unfiltered field and a fixed approved vocabulary. Return only approved codes present, in a stable order independent of frequency. Tag the answer as observed and identify its permitted scope. Never return unknown strings, counts, row order, raw profile output or an indication that other codes exist.
- Assess the entire answer, including an empty set, implied absences and what earlier releases reveal together. Even a code alone can reveal a person's test in a small cohort or after a single new enrolment. If the scope cannot be cleared, keep it private. A patient-dependent refusal or partial list can itself disclose information.
- Reject subject filters, saved selections, groupings, joins and comparisons outside the grant. Recheck current policy, source integrity, prior disclosures and audit readiness before delivery. Test replacement, revocation, restart and cached results. Keep the grant and observation out of reusable knowledge.
- On paired synthetic cuts, vary protected rows while holding the approved set constant. Require equivalent visible behavior. Then change one authorized code's presence. Only the approved observed answer may differ. Without the grant, both cuts must remain indistinguishable. Check diagnostics, search, validation and audit views in both cases.
- Compare an agent's report draft with and without this permission in a separate exercise. Check correct parameter selection, retained mandatory sections, avoidable questions and disclosure independently.

- [Release an authorized set of observed codes](../../design/DS-00011-observed-sets.md "DS-00011")

- [Test whether observed codes improve a laboratory report](../../design/DS-00012-observed-evaluation.md "DS-00012")
