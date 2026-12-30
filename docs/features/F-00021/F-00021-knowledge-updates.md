---
schema: 3
uid: F-00021
type: feature
slug: knowledge-updates
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence: []
---

# Query and update clinical knowledge with reasons

Allow a fresh agent to find approved definitions and preserve a clinical clarification for future sessions. Keep proposal, evidence verification, use and disclosure separate.

## Acceptance

- Explain a flag, find missing evidence and record a human clarification through the agent API with a reason and expected base revision. Repeat in a fresh session. Preserve the distinction between agent-reported and independently verified human input.
- Reject an empty reason, a forged approval, a stale revision and an unauthorized disclosure. A retry must not duplicate a committed change. Fail safely on interruption between the update and audit.
- Append a revision for stronger evidence even when the value is unchanged. Exercise conflict, rejection, correction, supersession and withdrawal. No earlier handle, cache or historical query can restore withdrawn authority.
- Link immutable changes to audit decisions. Compare responses, search, history, diffs, diagnostics and receipts on paired synthetic inputs. Never expose private notes, correspondence, patient observations or hidden changes through these routes.

- [Resolve, share and update clinical knowledge through the agent API](../../design/DS-00010-knowledge-api.md "DS-00010")
