---
schema: 3
uid: F-00002
type: feature
slug: native-preview
state: active
approval: null
pull_requests: []
evidence: []
---

# Install and use the native CLI preview

Distribute versioned CLI archives for the selected native platforms. A user should be able to check the download, install without Cargo, discover an assigned workspace and run a synthetic example. Include the matching agent skill and license notices.

## Acceptance

Build from a reviewed revision in a separate manual workflow. Check native architecture, runtime dependencies and platform trust status. Install the actual package on a clean runner. Demonstrate discovery and an allowed query, verify denial of a restricted result and inspect audit output. Verify archive provenance, checksums and the published files. Keep ordinary CI read-only.

- [Separate build checks from binary distribution](../../decisions/D-00001-separate-publication.md "D-00001")

- [Verify and promote native archives](../../design/DS-00002-archive-promotion.md "DS-00002")
