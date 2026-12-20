---
schema: 3
uid: F-00008
type: feature
slug: operator-setup
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: 7a1f7546bd4767ad21d189e55c15362e66d8f63de364e4fc3595a42c758c7f15
  path: docs/operator-setup.md
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Configure and verify a workspace from TOML

An operator should be able to review a study configuration in version control and understand its effect before applying it. Keep actual paths, credentials, sensitive metadata and study data out of shared examples. Use the [configuration lifecycle](../../architecture/A-00002-shell-agent-boundary.md "A-00002") as the guide.

## Acceptance

- Provide a minimal synthetic example of account grants, dataset bindings and per-dataset policies. Explain `metadata`, `compute`, `expose` and `expose_cardinality` with one permitted and one denied request.
- Show how to check proposed changes, register a source, activate a policy and verify the active revision. Distinguish existing admin operations from any proposed validation or preview command.
- Demonstrate that editing a proposal alone leaves the active revision unchanged. Test an invalid field, stale revision, changed source and a rejected change. Show how to restore a known configuration with an authorized new revision.
- Confirm the caller’s effective access after revocation and explain which actions require operator grants. Treat a UI or service as an optional deployment choice.

## Verification notes

### Delivery 1

The operator exercise covers a fresh workspace, registration, active revision checks, denied row delivery, rejection, revocation and restoration through a new revision.

### Acceptance 2

The installed exercise verified registration, inactive proposals, invalid changes, revocation and recovery. The local packaged walkthrough returned the expected 17 responses. See the [qualification report](../../plans/phase-1-checks.md).
