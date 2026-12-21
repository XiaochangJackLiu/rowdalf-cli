---
schema: 3
uid: D-00002
type: decision
slug: agent-managed-setup
state: accepted
approval:
  commit: 3faf35433efe9b4cd7c4aa185a6158c6b2c43f1e188de44303da99688a7aa43a
  blob: fe1da5f7fe4f3f1e1480cfbf90a1a23ce2c57663070e73505cdf5667959a8264
---

# Separate agent-managed setup from disclosure authority

A programmer should be able to give an agent an assigned study and a task without editing configuration. Giving that agent control over its own grants would undermine the [workspace boundary](../architecture/A-00001-workspace-boundaries.md "A-00001").

## Decision

Let the agent author study configuration and request activation. A trusted component independently checks the proposed change against an operator-controlled policy, approved sources and the current revision. Only a prior grant can authorize automatic activation. Keep policy administration, raw profiling evidence and approval of new disclosures outside the agent’s authority. Editing a project file alone has no effect on active grants.

Keep two views of a study. Deterministic code may inspect protected records locally to prepare a private profile. Build the agent’s view from explicitly permitted facts with reviewed provenance. Do not send the profile to a model for classification or redaction. Keep observed values and any inferences that depend on them private. A reviewer can publish a separate definition from an approved study source without confirming whether a value occurs.

## Alternatives and trade-offs

Manual configuration for every field imposes recurring work on the programmer. Automatic release based on a guessed role or small number of distinct values risks disclosing observations. Reusable policies reduce repetitive work while preserving human review of exceptions. When evidence is insufficient, the agent may have to leave a parameter unresolved.

The standalone CLI governs its own responses. Restricting the caller’s other access to a shared host is a [separate deployment responsibility](../features/F-00005/F-00005-shell-isolation.md "F-00005"). Specific enforcement mechanisms and initial permissions belong in the implementation designs.
