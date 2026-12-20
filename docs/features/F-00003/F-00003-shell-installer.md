---
schema: 3
uid: F-00003
type: feature
slug: shell-installer
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/3
evidence: []
---

# Install the native preview with one shell command

Install the [native preview](../F-00002/F-00002-native-preview.md "F-00002") with one command in an ordinary account. Support curl and GNU wget without requiring GitHub authentication. Keep the optional GitHub provenance verification in the README.

## Acceptance

Download the published archive for the native platform and check its pinned SHA-256 digest before extraction. Check a fresh install and repeat install in an isolated home. Reject a damaged archive and protect existing commands. Leave shell configuration and Rowdalf workspaces untouched.
