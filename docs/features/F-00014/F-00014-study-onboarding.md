---
schema: 3
uid: F-00014
type: feature
slug: study-onboarding
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: 817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa
  path: src/gateway/managed/mod.rs
- stage: delivery
  commit: b007609c78e7590e49b11aaa5c040bc9972f6c849d19c39afb2d6c040975745e
  path: skills/rowdalf/SKILL.md
---

# Set up a study without hand-editing configuration

A statistical programmer assigns a study and a task. The agent prepares one reviewable project configuration, proposes bindings within approved locations and requests activation under the [setup decision](../../decisions/D-00002-agent-managed-setup.md "D-00002"). The deployment owner establishes the initial trust boundary separately.

## Acceptance

- Starting from a clean assigned workspace with an existing trusted policy, a fresh agent configures an eligible synthetic study without manual TOML edits. Show which prior authorization permits each activation. A repeated run with identical inputs leaves effective grants unchanged.
- Detect ambiguous dataset names, unapproved sources and changed bindings. Do not silently bind a newly discovered dataset, publish paths, overwrite an unrelated workspace or widen an existing grant. Surface exceptions to the right reviewer. Unaffected datasets remain usable.
- Verify that writing an agent-controlled configuration cannot grant administrative access or change an active revision. Demonstrate a rejected proposal, stale revision, narrower policy, revocation and recovery using a reviewed configuration at a new revision.
- Provide human-readable commands and retain the existing JSON interface. Compare authorized facts, errors, exit status and side effects for equivalent operations. Keep private diagnostics out of both interfaces.
- Exercise the [study tutorial](../F-00012/F-00012-study-tutorial.md "F-00012") with a second operator. Record all undocumented help and any step requiring hand edits. Preserve the existing [manual setup](../F-00008/F-00008-operator-setup.md "F-00008") for current workspaces.

- [Decide which study facts may reach an agent](../../design/DS-00004-disclosure-policy.md "DS-00004")

- [Activate agent proposals under independent authority](../../design/DS-00006-configuration-authority.md "DS-00006")

- [Apply central rules before autonomous study setup](../../design/DS-00007-organization-policy.md "DS-00007")

## Verification notes

### Delivery 1

Managed activation validates a logical project against a protected assignment, fences policy revisions and commits selected datasets together. Manual workspaces remain separate.

### Delivery 2

In organization mode the agent selects eligible datasets through the data interface without writing a project. One AI participant now covers both setup and programming. The explicit project flow remains available separately.
