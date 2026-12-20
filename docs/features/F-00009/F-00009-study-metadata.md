---
schema: 3
uid: F-00009
type: feature
slug: study-metadata
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence: []
---

# Discover study metadata within policy

Help a clinical programmer determine which datasets and variables are available for a task using the existing discovery and description operations. Respect the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004") for every attribute.

## Acceptance

Compare the agent’s inventory with an independent list of permitted dataset names, fields, types, labels and declared relationships. Include synthetic SDTM and ADaM examples. Distinguish unavailable metadata from observed facts without revealing hidden fields. Avoid deriving value lists, subject counts or joins from patient observations. Confirm that a narrower grant reduces visible information across fresh and follow-up calls.

Run the inventory without Define-XML or a study dictionary. Check the permitted schema against the supplied files. Repeat after a data cut changes with the same header and after a header changes. Verify the operator can detect stale registration, review the new cut and restore only the intended grants.
