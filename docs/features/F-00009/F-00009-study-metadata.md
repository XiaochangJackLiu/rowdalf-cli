---
schema: 3
uid: F-00009
type: feature
slug: study-metadata
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: 241cca2054e8770cc09a2745578c002eae0cfbd5fff70d28abd10e165eccaf27
  path: src/gateway/tests/metadata.rs
- stage: delivery
  commit: d57c900dd206e19d3aea21f8a6ad9f4b5644baf61c1c7741e5421000cab8187b
  path: src/gateway/tests/metadata.rs
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Discover study metadata within policy

Help a clinical programmer determine which datasets and variables are available for a task using the existing discovery and description operations. Respect the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004") for every attribute.

## Acceptance

Compare the agent’s inventory with an independent list of permitted dataset names, fields, types, labels and declared relationships. Include synthetic SDTM and ADaM examples. Distinguish unavailable metadata from observed facts without revealing hidden fields. Avoid deriving value lists, subject counts or joins from patient observations. Confirm that a narrower grant reduces visible information across fresh and follow-up calls.

Run the inventory without Define-XML or a study dictionary. Check the permitted schema against the supplied files. Repeat after a data cut changes with the same header and after a header changes. Verify the operator can detect stale registration, review the new cut and restore only the intended grants.

## Verification notes

### Delivery 1

Native fixtures check the visible inventory, stale cuts, hidden identifiers, labels and field types. The optional Pharmaverse runner compares filtered metadata against independent R references.

### Delivery 2

The optional suites passed the filtered inventory on 98 RDS inputs and tested validation with DM, AE, ADSL and ADAE. Five paired XPT and Dataset-JSON inputs passed validation and selection checks.

### Acceptance 3

Both hosts passed the six-dataset inventory and policy changes. The separate blind assessment matched all released field names, types and permitted labels in both ADAE workspaces. See the [qualification report](../../plans/phase-1-checks.md).
