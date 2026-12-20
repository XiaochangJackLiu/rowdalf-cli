---
schema: 3
uid: A-00001
type: architecture
slug: workspace-boundaries
state: active
approval:
  commit: f1556691d62d664bfcd8898188f6cbcd7fe0573e5c2a0f49c0d4d671b8364a51
  blob: 897f832e6e2874c0d5db7e9607e8561d7c3b7ad9aeeb647a11240c780a8228c1
---

# Agent and workspace boundaries

The agent sends a JSON request to the local CLI. The operator configures the workspace, available datasets and access policy. The gateway checks which fields the caller can discover, use for computation or receive in the response.

A query can return a [query handle](../terms/T-00001-query-handle.md#definition "T-00001") while data remains in the workspace. Follow-up requests still pass through the gateway. The audit journal records decisions locally.

The [project skill](../../skills/rowdalf/SKILL.md) explains the request sequence. The skill helps the agent use the CLI. The executable enforces the policy.
