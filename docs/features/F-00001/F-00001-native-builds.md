---
schema: 3
uid: F-00001
type: feature
slug: native-builds
state: accepted
approval:
  commit: f1556691d62d664bfcd8898188f6cbcd7fe0573e5c2a0f49c0d4d671b8364a51
  blob: 99c404710e0c1c3f0c7711e76946b1052f7ba8dc70792390878611b423505e5b
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/1
evidence:
- stage: delivery
  commit: 5b8c55b8deb207726b6a0acbc6f0eee8848c11b6a89683ec974cf4efcef4c8c7
  path: .github/workflows/native.yml
- stage: delivery
  commit: 5b8c55b8deb207726b6a0acbc6f0eee8848c11b6a89683ec974cf4efcef4c8c7
  path: .github/scripts/check_package.py
- stage: acceptance
  commit: 5b8c55b8deb207726b6a0acbc6f0eee8848c11b6a89683ec974cf4efcef4c8c7
  path: .github/workflows/native.yml
  command: cargo test --locked --offline --release --workspace --target "$TARGET"
- stage: acceptance
  commit: 5b8c55b8deb207726b6a0acbc6f0eee8848c11b6a89683ec974cf4efcef4c8c7
  path: .github/docbokki-requirements.txt
  command: docbokki check && docbokki check-merge "$BASE"
---

# Check native CLI builds on GitHub Actions

Contributors need to know whether one source revision builds and runs on both Ubuntu 24.04 x86-64 and macOS 15 Apple Silicon.

## Acceptance

Run the locked test suite on each native runner. Build the CLI, pair it with the project skill, unpack the pair in a temporary directory and verify the contents. Run the synthetic discovery example. Check the documentation register against full Git history. Report a failure on either platform independently.

These runs must leave no downloadable binary, signing credential or release behind. A green build alone does not establish a supported installation target.

- [Native build and package checks](../../design/DS-00001-native-checks.md "DS-00001")

## Verification notes

### Delivery 1

PR #1 adds two native build jobs and a full-history check for project records.

### Delivery 2

The temporary package check verifies the two member files, confirms denial on an unconfigured workspace and exercises synthetic discovery.

### Acceptance 3

Ubuntu 24.04 x86-64 and macOS 15 Apple Silicon each passed 16 tests with one ignored. Both temporary packages passed the denial and discovery checks. GitHub retained zero build artifacts. See [the hosted run](https://github.com/XiaochangJackLiu/rowdalf-cli/actions/runs/50595506987).

### Acceptance 4

Docbokki 0.3.3 validated five records and found compatible allocations between the original PR tips. Separate local checks rejected an edited index and an independent ID collision.
