---
schema: 3
uid: A-00002
type: architecture
slug: shell-agent-boundary
state: draft
approval: null
---

# Define the boundary of a Rowdalf query

**Existing manual CLI.** This record documents the workspace implementation. The [source architecture](A-00003-source-architecture.md "A-00003") describes the planned path interface and the transition for existing users.

Rowdalf reads SDTM and ADaM datasets under a configured policy. Its responsibility starts when a caller sends a request and includes every response it returns. The [workspace model](A-00001-workspace-boundaries.md "A-00001") applies to human and agent callers.

## Configuration and active state

The operator owns the study configuration and checks that the selected profile and metadata match the source. A label, free-text description or declared term can itself contain sensitive information.

| Input on Unix | Purpose | When it takes effect |
| --- | --- | --- |
| `~/.rowdalf/config.toml` | Account and workspace grants, audit settings | The CLI reads account configuration for the request. A proposed audit route has a separate activation step. |
| `~/.rowdalf/workspaces/<id>/workspace.toml` | Dataset bindings, paths, formats, profiles and declared codelists | An authorized `register` operation inspects the proposed source and records a revision. |
| `~/.rowdalf/workspaces/<id>/policies/<dataset>.toml` | Visibility, allowed metadata, computation and exposure | An authorized `activate_policy` operation validates the proposal against the registered source and records a revision. |

Configuration files express intent. The CLI applies and audits authorized changes. A proposed policy edit alone does not revoke an active grant. Operators must confirm the active revision after a change. The [configuration regression](../../src/gateway/tests.rs) exercises this distinction.

## Query contract

- Resolve the caller and workspace from trusted configuration. Check discovery and each requested metadata attribute against the active policy.
- Permit filtering and projection only on authorized fields. Return a [query handle](../terms/T-00001-query-handle.md#definition "T-00001") by default. A handle gives no independent permission to retrieve values.
- Keep patient records inside the configured workspace. Check delivery separately, including inherited filter fields. The current row exception is limited to authorized trial design fields. Review errors, audit views, staged results and repeated requests as possible disclosure channels.
- Preserve the policy boundary across processes and recheck authority when a result is collected. Test the [disclosure contract](../features/F-00004/F-00004-disclosure-contract.md "F-00004") with synthetic studies.

## Deployment and analysis

The CLI runs under the caller’s account. A shell with independent file access can read those files without sending a Rowdalf request. The [deployment checks](../features/F-00005/F-00005-shell-isolation.md "F-00005") cover this separate concern. No particular service, sandbox or administrative UI is required by the query contract.

R, Python and SAS programs run under their own authorization. They can consume approved outputs, or a separately trusted analysis environment can read study sources under its own controls. An opaque handle is neither a file path nor an export permission. Rowdalf does not execute arbitrary analysis code or control what happens after authorized delivery.
