# Changelog

The [installer](https://github.com/XiaochangJackLiu/rowdalf-cli/blob/main/install.sh) tracks a published release. Changes under Unreleased and Candidate are for source builds until publication.

## Unreleased

### CLI and agent skill

- Validate a proposed selection before running it. The reply separates structure, permission to compute and the status of declared terminology.
- Read CDISC Dataset-JSON 1.1 through an opt-in source configuration. Operators can still use RDS, SAS7BDAT and XPT.
- Inspect assigned studies, initialize and refresh approved datasets, look up clinical roles and explain fields. The matching agent skill walks through these operations.
- Audit denials when an assignment presents an older policy epoch. Previously revoked access stays revoked.

### Distribution and evaluation

- Separate the installation and usage guide from developer instructions. Check the release notes, package version, agent skill and public download pins before switching versions.
- Test restricted SQL on synthetic laboratory data in a separate supervised installation. The original evaluation missed its usefulness threshold. Qualification remains open. Ordinary binaries do not enable that installation.

## 0.1.0-rc.1 — 2026-12-20

- First [native preview](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) for Ubuntu 24.04 x86-64 and experimental, unnotarized Apple Silicon macOS.
- Discover authorized datasets, inspect metadata and refine queries by handle with protocol v1. Explicit row delivery is limited to approved trial design fields.
- Includes a synthetic demo, matching project skill, dependency notices and build provenance. Use synthetic data for evaluation.
