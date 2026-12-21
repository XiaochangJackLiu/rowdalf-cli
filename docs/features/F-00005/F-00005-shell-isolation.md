---
schema: 3
uid: F-00005
type: feature
slug: shell-isolation
state: planned
approval: null
pull_requests: []
evidence: []
---

# Verify isolation for deployments with shell agents

A deployment owner may need to keep an agent with shell access away from study files on the same host. Document and test that environment separately from the [query contract](../F-00004/F-00004-disclosure-contract.md "F-00004"). This work is required before claiming protection against direct file access in that deployment.

## Acceptance

- Identify the OS, accounts, allowed tools and trusted components. Show how the agent submits a query without receiving the operator’s full authority.
- Show that the agent and its child processes can read ordinary project files and obtain an authorized response but cannot independently read study files, private results, policy credentials or raw audit logs.
- Verify that the agent cannot change the effective policy or collect another caller’s results. Check revocation and restart.
- Document prerequisites and residual risks. The local demo shares an account with its files and cannot establish this property. Compare deployment approaches only when a host requires this guarantee.

- [Activate agent proposals under independent authority](../../design/DS-00006-configuration-authority.md "DS-00006")
