---
schema: 3
uid: D-00001
type: decision
slug: separate-publication
state: proposed
approval: null
---

# Separate build checks from binary distribution

A contributor should be able to test a patch without gaining the ability to distribute a binary. Keep build jobs read-only. Do not upload their temporary packages, create tags or publish releases.

A future release requires a separately approved candidate, native installation and policy tests, integrity records, redistribution review and platform trust checks. Publish the exact qualified bytes. Rebuilding after qualification would leave the distributed executable outside the evidence collected for it.
