---
schema: 3
uid: F-00018
type: feature
slug: organization-defaults
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: b007609c78e7590e49b11aaa5c040bc9972f6c849d19c39afb2d6c040975745e
  path: src/gateway/managed/organization.rs
---

# Inherit central policy and clinical defaults across studies

A central team provisions one effective security policy and a separate clinical vocabulary for an account. A fresh agent discovers eligible study sources, initializes approved datasets, investigates definitions and refreshes compatible cuts through the data interface. No agent-authored configuration files are needed.

## Acceptance

- Exercise two workspaces with the same central defaults. A human-approved study exception may narrow permissions and replace only unlocked conventions. It cannot add roots, fields, computation or disclosure grants.
- Detect native formats in approved collections and classify a bounded set of recognized fields. Restrict unknown fields. Keep observed values, labels and private evidence off the agent route.
- Recheck authority before output. Withhold access after missing, invalid, stale or rolled-back central configuration. Verify that a policy update seen by another workspace also prevents rollback here.
- Verify an agent cannot submit configuration text in organization mode. Keep explicit assignments and manual workspaces compatible in accounts outside this mode.
- Exercise both operational and clinical programming responsibilities in one fresh participant session. Humans review clinical assumptions, policy exceptions and outcomes.

- [Apply central rules before autonomous study setup](../../design/DS-00007-organization-policy.md "DS-00007")

- [Evaluate one agent from study setup to a clinical draft](../../design/DS-00009-single-agent-pilot.md "DS-00009")

## Verification notes

### Delivery 1

Implemented central security and clinical rules with study exceptions, agent initialization and refresh. The installed synthetic rehearsal passed on Apple Silicon. A fresh agent assessment remains open.
