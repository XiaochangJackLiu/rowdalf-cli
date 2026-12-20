---
schema: 3
uid: DS-00002
type: design
slug: archive-promotion
state: active
approval:
  commit: ca62fee2f1d5e70d275f0204298b9cfea1df5f0a1759f2eb5c42e28190845db5
  blob: 80cb9ea0134644c0eaf578571461c5bd059ce08cda3c22ad56b5a0b817af4f9e
---

# Verify and promote native archives

A maintainer dispatches a separate workflow against main. Check out the exact requested commit. Use standard hosted runners and locked dependencies. Build once per target, assemble the archive, and test the unpacked files before generating a GitHub build provenance attestation. Retain the verified candidate briefly for promotion.

The maintainer verifies the attested source revision and workflow, reviews the file hashes and platform limitations and promotes the same bytes to a GitHub release. Keep release write access outside the build workflow. Include the project license, third-party notices, instructions and a synthetic example. Use a versioned directory so existing installations remain intact.

- [Install and use the native CLI preview](../features/F-00002/F-00002-native-preview.md "F-00002")
