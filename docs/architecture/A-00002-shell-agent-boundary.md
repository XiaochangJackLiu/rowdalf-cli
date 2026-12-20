---
schema: 3
uid: A-00002
type: architecture
slug: shell-agent-boundary
state: draft
approval: null
---

# Protect study data from a same-host shell agent

This proposal extends the [workspace model](A-00001-workspace-boundaries.md "A-00001") to an agent that can run arbitrary shell commands on the study machine. The operator controls the machine and study. The agent can write its own programs and read anything its operating system account can read. A project skill can guide the agent. It cannot enforce access.

## Where the preview stops

On Unix the CLI uses the effective user and that account’s home directory. Workspace grants, state and audit files belong to that identity. The demo creates its CSV and configuration there. Running the agent in the demo account therefore gives it access outside the CLI. Starting the same CLI in a second account changes which workspace it sees.

## Proposed boundaries

| Component | Responsibilities | Must stay out of the agent shell |
| --- | --- | --- |
| Operator | Register and validate sources, approve outputs, grant access and revoke it | Administrative credentials, configuration and policy writes |
| Trusted computation | Read approved sources, bind each request to the caller, enforce grants, calculate and review results, record decisions | Source files, patient rows, working files, handles’ backing state and raw audit records |
| Agent | Request approved metadata, use opaque query handles and present approved summaries | Any way to assume the operator or computation identity |

The first experiment would use separate OS identities and a narrow local request interface on Ubuntu. A trusted process would run data operations outside the shell’s account. Bind the authenticated caller to the workspace and recheck permissions at delivery. The caller cannot supply its own identity or inherit the service account’s full grants. Keep operator commands off this interface.

An alternative is a confined agent process whose only route to the study is an operator-controlled tool. It still needs to isolate tools launched by the agent and to preserve caller identity. Compare both designs on installation burden, audit attribution, revocation and the consequences of a failed launch. The choice remains open until a prototype passes the same tests.

## One table request

1. The agent asks for an approved table by name in its assigned workspace. The request carries no analysis code, grouping expression, filter or input path.
2. The trusted component resolves the requesting identity, checks its grant and selects the approved definition, study snapshot and disclosure policy. A definition specifies the population, groups, measures and displayed precision.
3. Compute the table on demand inside the trusted environment. The subject-to-event linkage, working set, intermediate counts and unreviewed results stay there. A public example table cannot stand in for this computation.
4. Review the complete output under the current disclosure rule, including the effect of earlier releases. Verify the source revisions, authorization and definition again before delivery. Record the decision with enough information for the operator to reproduce it.
5. Return the approved cells and permitted explanatory metadata or a neutral status with no values. Refuse unauthorized requests. Hold flagged results for operator review inside the trusted environment. The agent may render an approved table. It must not need raw rows to reproduce a displayed measure.

The approval to run a definition and the permission to disclose its result are distinct. A valid definition can still produce a result that must be withheld.

## What the operator may claim

Test the installed configuration with a nonprivileged shell and its child processes. No other copy of the study or privileged credentials may be accessible to that account. Assume a trusted OS, host administrator and operator. A user who controls the host or has an independent copy of the data is outside this model.

Treat approved responses as visible to the agent and potentially to its model provider. Review metadata, errors, logs, small groups and combinations of responses as possible disclosures. Record untested channels, including timing and resource usage. No claim of universal anonymity, regulatory compliance or real-study readiness follows from a synthetic test.
