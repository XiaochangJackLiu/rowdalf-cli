---
schema: 3
uid: F-00011
type: feature
slug: declared-terminology
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: c54783f9ba7aa7cfb47fde31a9eb486691993678ba3ba9f28abc6f71556b7f8d
  path: .github/scripts/check_study.py
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Explain declared clinical terminology

Extend the [study inventory](../F-00009/F-00009-study-metadata.md "F-00009") so the agent can explain a study code from approved declarations and identify when no supported interpretation is available.

## Acceptance

Use examples with leading zeros, mixed case, a missing declaration, an ambiguous label and a withheld mapping. Verify the returned explanation against the authorized dictionary version. Preserve exact codes and distinguish declared meanings from assumptions. Do not enumerate observed patient values to fill gaps. Recheck authorization after a dictionary or policy change.

Include an ongoing study without Define-XML. Start with the file schema alone, then add a versioned operator declaration from a reviewed working specification. Check availability and term access separately. If the approved evidence conflicts or is incomplete, leave the interpretation unresolved until the operator reviews it.

## Verification notes

### Delivery 1

The installed-workspace regression checks missing and withheld terminology, leading zeros, mixed case, repeated meanings and version changes. Interpretation by a fresh agent remains pending.

### Acceptance 2

The installed checks covered withheld mappings and version changes. The fresh agent cited the exact released declaration and requested operator evidence for the unverified code in the other study. See the [qualification report](../../plans/phase-1-checks.md).
