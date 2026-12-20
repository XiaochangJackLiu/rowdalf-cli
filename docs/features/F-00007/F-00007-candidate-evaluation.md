---
schema: 3
uid: F-00007
type: feature
slug: candidate-evaluation
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: c54783f9ba7aa7cfb47fde31a9eb486691993678ba3ba9f28abc6f71556b7f8d
  path: .github/scripts/package_preview.py
---

# Qualify the packaged readers and query workflow

Qualify the exact [native package](../F-00002/F-00002-native-preview.md "F-00002") and matching skill on each claimed target. Bind the report to the archive, component versions, synthetic fixtures, active policies and host.

## Acceptance

1. Use tabular RDS, SAS7BDAT, XPT v5 and v8, and CDISC Dataset-JSON 1.1 as the primary clinical inputs. Use actual files for each reader. Keep CSV and Parquet compatibility checks separate. Distinguish file formats from SDTM and ADaM dataset semantics. Mark untested combinations explicitly.
2. Verify the installed CLI against independent expected facts for the selected fixtures. Include leading zeros, missing values, labels, type fidelity, codelists and supported comparisons. Compare paired XPT and Dataset-JSON results with explicit expectations for blank character values, empty strings and nulls. Verify that unsupported types are denied. Check that a new process can refine a persisted handle.
3. Run the [disclosure checks](../F-00006/F-00006-disclosure-regression.md "F-00006") with both authorized design information and protected subject fields. Record coverage gaps, failures and denials per reader.
4. Give a fresh agent two held-out synthetic studies and ask it to inventory permitted structure, resolve a declared term and [validate a proposed query](../F-00013/F-00013-query-validation.md "F-00013"). Check the agent’s downstream selection against an independent reference, including its handling of an unverified assumption. Test actual query refinement separately. Keep reference answers outside its reach. Score correct facts and disclosure independently. A confirmed disclosure or unresolved finding blocks acceptance.
5. Follow the [publication decision](../../decisions/D-00001-separate-publication.md "D-00001") before promoting a candidate. A passing query exercise covers the tested configuration only.

## Verification notes

### Delivery 1

Hosted package rehearsal now exercises the extracted clinical CLI on both native targets. Independent held-out evaluation remains pending.
