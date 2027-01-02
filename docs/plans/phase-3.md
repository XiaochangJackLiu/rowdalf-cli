# Phase 3 · Stable distribution

**Planned** · `phase/3-stable-distribution` → `main`

Start from updated `main` with the [Phase 2 implementation](phase-2.md) merged. Open one draft PR using the [phase workflow](../../CONTRIBUTING.md#one-branch-and-one-pull-request-per-phase). Agree on the support matrix and the prior version used in upgrade tests. Use the [release checklist](../releasing.md) for each version change.

## Implementation order

1. **Prove compatibility.** Rehearse clean installation, upgrade, configuration migration, interrupted upgrade and rollback with synthetic workspaces. Always verify active grants, revocation, audit continuity and recovery from incompatible state. Where observed delivery exists, prove that rollback preserves release history and spent approvals or leaves delivery disabled. Test alias continuity and source migration only for builds claiming path-based registration. Test independent versions, missing packages and withdrawn definitions only for builds claiming clinical package support. Record omitted capabilities as outside the support matrix.
2. **Verify each claimed platform.** Repeat native builds and installed-package checks on clean hosts. Record architectures and toolchains. Track macOS signing and notarization separately from functional results. Leave untested platforms outside support claims.
3. **Qualify the exact candidate.** Record hashes, provenance, dependency notices and the matching skill. Repeat the [reader and agent evaluation](../features/F-00007/F-00007-candidate-evaluation.md) and disclosure checks on those bytes. Recheck any changed artifact.
4. **Prepare the release decision.** Document known limits, install and recovery instructions, operator impact, platform trust and unresolved risks. Follow the [distribution decision](../decisions/D-00001-separate-publication.md). A phase merge grants no publication authority.

If a clinical package is distributed, verify its provenance, redistribution terms, dependency pins and compatibility independently of the executable. Installing the CLI must work without downloading clinical knowledge.

## Review gate

- [ ] A reviewer can identify the tested artifacts and reproduce the checks on each claimed target.
- [ ] Upgrade and rollback preserve the expected policy and audit behavior. The recovery procedure was exercised.
- [ ] The owner can review the support matrix, outstanding limitations and publication recommendation before merging.

If the release candidate is built from a different revision after merge, repeat its qualification before any separately authorized publication. See the [roadmap](../roadmap.md).
