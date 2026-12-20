---
schema: 3
uid: D-00001
type: decision
slug: separate-publication
state: accepted
approval:
  commit: f1556691d62d664bfcd8898188f6cbcd7fe0573e5c2a0f49c0d4d671b8364a51
  blob: cc163e1f6b5d02df4df95100808d0bb49122be56325f76cee0ad4352bb231ec3
---

# Separate build checks from binary distribution

A contributor should be able to test a patch without gaining the ability to distribute a binary. Keep build jobs read-only. Do not upload their temporary packages, create tags or publish releases.

A future release requires a separately approved candidate, native installation and policy tests, integrity records, redistribution review and platform trust checks. Publish the exact qualified bytes. Rebuilding after qualification would leave the distributed executable outside the evidence collected for it.
