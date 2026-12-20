---
schema: 3
uid: F-00003
type: feature
slug: shell-installer
state: accepted
approval:
  commit: 02d2964a94dcb5510a7720188f091522a96a63cfd7e6557d391c84744942d0fd
  blob: beab8c38e516d299dcb416365b4fab9ad4609fcc2eb3d01adc0ac797df5f4ed9
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/3
evidence:
- stage: delivery
  commit: 5f7a79dbef35c90fad717e2588b8ab680dbcd3d3ce6d06aee14282b34870f803
  path: install.sh
- stage: acceptance
  commit: 5f7a79dbef35c90fad717e2588b8ab680dbcd3d3ce6d06aee14282b34870f803
  path: .github/scripts/test-install.sh
  command: sh .github/scripts/test-install.sh
---

# Install the native preview with one shell command

Install the [native preview](../F-00002/F-00002-native-preview.md "F-00002") with one command in an ordinary account. Support curl and GNU wget without requiring GitHub authentication. Keep the optional GitHub provenance verification in the README.

## Acceptance

Download the published archive for the native platform and check its pinned SHA-256 digest before extraction. Check a fresh install and repeat install in an isolated home. Reject a damaged archive and protect existing commands. Leave shell configuration and Rowdalf workspaces untouched.

## Verification notes

### Delivery 1

The installer selects the release archive, verifies it before extraction and links the versioned installation into the user’s local bin directory.

### Acceptance 2

On Apple Silicon, the public archive installed twice in an isolated home. The checks rejected a damaged download and preserved an existing command. A separate install with curl and sha256sum absent verified the GNU wget and shasum fallback.
