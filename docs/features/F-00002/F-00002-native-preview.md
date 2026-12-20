---
schema: 3
uid: F-00002
type: feature
slug: native-preview
state: accepted
approval:
  commit: ca62fee2f1d5e70d275f0204298b9cfea1df5f0a1759f2eb5c42e28190845db5
  blob: 22355554b411b77f40d132555b504b99039abf5b108d08d28fb1152e541c7ce4
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/2
evidence:
- stage: delivery
  commit: 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb
  path: .github/workflows/candidate.yml
- stage: delivery
  commit: 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb
  path: examples/demo.py
- stage: acceptance
  commit: 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb
  path: .github/scripts/native.sh
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/candidate"
- stage: acceptance
  commit: 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb
  path: .github/workflows/candidate.yml
  command: gh attestation verify "$file" --repo "$SLUG" --signer-workflow "$SLUG/.github/workflows/candidate.yml" --source-ref refs/heads/main --source-digest "$REV" --deny-self-hosted-runners
---

# Install and use the native CLI preview

Distribute versioned CLI archives for the selected native platforms. A user should be able to check the download, install without Cargo, discover an assigned workspace and run a synthetic example. Include the matching agent skill and license notices.

## Acceptance

Build from a reviewed revision in a separate manual workflow. Check native architecture, runtime dependencies and platform trust status. Install the actual package on a clean runner. Demonstrate discovery and an allowed query, verify denial of a restricted result and inspect audit output. Verify archive provenance, checksums and the published files. Keep ordinary CI read-only.

- [Separate build checks from binary distribution](../../decisions/D-00001-separate-publication.md "D-00001")

- [Verify and promote native archives](../../design/DS-00002-archive-promotion.md "DS-00002")

## Verification notes

### Delivery 1

The manual workflow stages one attested native archive per target. Release publication is separate.

### Delivery 2

The CLI demo creates a synthetic workspace in a fresh account, checks audit records and refuses to overwrite existing state.

### Acceptance 3

In [the candidate run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50598310045) both native runners passed 16 tests, with one ignored. The installed CLI discovered TA, returned Design A, refused INTERNAL and passed audit verification. The Apple Silicon executable is experimental and unnotarized.

### Acceptance 4

Both [v0.1.0-rc.1 archives](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) passed GitHub provenance verification for this revision. Both public downloads and the [checksum file](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/SHA256SUMS) matched the verified files byte for byte.
