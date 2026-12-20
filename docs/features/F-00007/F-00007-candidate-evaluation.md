---
schema: 3
uid: F-00007
type: feature
slug: candidate-evaluation
state: planned
approval: null
pull_requests: []
evidence: []
---

# Qualify the packaged readers and query workflow

Qualify the exact [native package](../F-00002/F-00002-native-preview.md "F-00002") and matching skill on each claimed target. Bind the report to the archive, component versions, synthetic fixtures, active policies and host.

## Acceptance

1. Build a coverage matrix for SAS7BDAT, XPT v5, XPT v8, CSV, Parquet and tabular RDS. Distinguish file formats from SDTM and ADaM dataset semantics. Mark untested combinations explicitly.
2. Verify the installed CLI against independent expected facts for the selected fixtures. Include leading zeros, missing values, labels, type fidelity, codelists and supported comparisons. Check that a new process can refine a persisted handle.
3. Run the [disclosure checks](../F-00006/F-00006-disclosure-regression.md "F-00006") with both authorized design information and protected subject fields. Record coverage gaps, failures and denials per reader.
4. Give a fresh agent two held-out synthetic studies and ask it to inventory permitted structure, resolve a declared term and [validate a proposed query](../F-00013/F-00013-query-validation.md "F-00013"). Check the agent’s downstream selection against an independent reference, including its handling of an unverified assumption. Test actual query refinement separately. Keep reference answers outside its reach. Score correct facts and disclosure independently. A confirmed disclosure or unresolved finding blocks acceptance.
5. Follow the [publication decision](../../decisions/D-00001-separate-publication.md "D-00001") before promoting a candidate. A passing query exercise covers the tested configuration only.
