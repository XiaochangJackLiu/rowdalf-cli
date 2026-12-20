---
schema: 3
uid: DS-00001
type: design
slug: native-checks
state: active
approval:
  commit: f1556691d62d664bfcd8898188f6cbcd7fe0573e5c2a0f49c0d4d671b8364a51
  blob: 0c25de0c7cee7cba925d472a29c916969748641dae1f4a7dd752837798f1437b
---

# Native build and package checks

A read-only workflow checks pull requests, updates to main and manual runs. Each platform uses a fresh hosted machine. Check its OS and CPU before invoking Cargo. Fetch the locked dependencies once, then run the build and tests offline with the pinned Rust toolchain.

Stage the release executable and the skill from the same checkout. Check the native executable format, archive member names, modes and file digests. Run the unpacked CLI in the disposable runner account and use the separate probe for the synthetic catalog example. Discard the package after the job.

An independent Ubuntu job checks the docbokki register with full history. It checks for conflicting record allocations against the pull request base. No job needs a repository write token.

- [Check native CLI builds on GitHub Actions](../features/F-00001/F-00001-native-builds.md "F-00001")

- [Separate build checks from binary distribution](../decisions/D-00001-separate-publication.md "D-00001")
