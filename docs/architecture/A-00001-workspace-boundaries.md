---
schema: 3
uid: A-00001
type: architecture
slug: workspace-boundaries
state: draft
approval: null
---

# Agent and workspace boundaries

The agent sends a JSON request to the local CLI. The operator configures the workspace, available datasets and access policy. The gateway checks which fields the caller can discover, use for computation or receive in the response.

A query can return a [query handle](../terms/T-00001-query-handle.md#definition "T-00001") while data remains in the workspace. Follow-up requests still pass through the gateway. The audit journal records decisions locally.

The [project skill](../../skills/rowdalf/SKILL.md) explains the request sequence. The skill helps the agent use the CLI. The executable enforces the policy.
