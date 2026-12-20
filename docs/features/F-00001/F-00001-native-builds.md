---
schema: 3
uid: F-00001
type: feature
slug: native-builds
state: active
approval: null
pull_requests: []
evidence: []
---

# Check native CLI builds on GitHub Actions

Contributors need to know whether one source revision builds and runs on both Ubuntu 24.04 x86-64 and macOS 15 Apple Silicon.

## Acceptance

Run the locked test suite on each native runner. Build the CLI, pair it with the project skill, unpack the pair in a temporary directory and verify the contents. Run the synthetic discovery example. Check the documentation register against full Git history. Report a failure on either platform independently.

These runs must leave no downloadable binary, signing credential or release behind. A green build alone does not establish a supported installation target.

- [Native build and package checks](../../design/DS-00001-native-checks.md "DS-00001")
