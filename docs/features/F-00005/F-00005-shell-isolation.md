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

# Isolate a shell agent from study files

Let an agent run ordinary shell commands on the study host while a trusted component performs approved data operations. Start with the [proposed account separation](../../architecture/A-00002-shell-agent-boundary.md "A-00002") and the [disclosure contract](../F-00004/F-00004-disclosure-contract.md "F-00004").

## Acceptance

- Supply a repeatable synthetic setup, identity diagram, preflight check and teardown on one named OS and architecture. Document which steps require an operator.
- In the agent account, show that a normal project file is readable and an approved study request succeeds. Verify the account and its child processes cannot read study files, private state, staged results or raw audit logs, or change grants, sources or executable code used by the trusted component.
- Reject an unrecognized caller or workspace. Confirm that a second agent cannot reuse the first agent’s handles or tasks. Deny administrative requests through the agent interface.
- Revoke access between submission and collection and repeat after a restart. Withhold protected output when identity, policy or required audit recording is unavailable. Report each control separately.
- Preserve the existing local demo as a learning example. Label it clearly so an operator cannot mistake it for the isolated setup.
