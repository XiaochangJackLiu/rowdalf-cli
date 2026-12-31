# Contributing to Rowdalf CLI

## One branch and one pull request per phase

The [roadmap](docs/roadmap.md) defines the intended outcome. Each linked implementation plan sets the work order and review criteria. The phase PR tracks progress and evidence.

1. Start the phase from current `origin/main` after the owner merges its predecessor. Create the named branch and open a draft PR to `main` with the plan and current gaps.
2. Keep related code, tests, documentation and review fixes in that PR. Use focused commits so a reviewer can follow each change. Link the relevant docbokki records. Update the PR checklist when scope or evidence changes.
3. Merge current `main` into the phase branch if it advances. Preserve reviewed commits. Recheck affected evidence and the final diff after changes.
4. When the plan’s exit criteria are met, summarize the tested revision, remaining risks, deferrals and recovery steps. Mark the same PR ready for owner review. Return it to draft if substantive work remains.
5. The repository owner decides whether to merge. Agents must leave the final merge to the owner and must not approve, enable auto-merge, bypass protections or push directly to `main`. Use a merge commit to preserve docbokki history. Begin the next phase only after the merge.

The [main ruleset](https://github.com/XiaochangJackLiu/rowdalf-cli/settings/rules/30050996) requires an up-to-date PR, resolved review threads and three GitHub Actions checks. It blocks force pushes and deletion. The checks are `Documentation and record history`, `Build and test on ubuntu-24.04` and `Build and test on macos-15`.

The owner currently opens PRs through the same account used for review. [GitHub prevents self-approval](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews), so the final review is a manual owner decision. Revisit required approvals if another author or reviewer gains write access.

## Find or propose a change

Start with the [document index](docs/index.md). Use [docbokki 0.4.0](https://pypi.org/project/docbokki/0.4.0/) from a full Git clone with CPython 3.13.5 or later in the 3.13 series. The [agent instructions](.agents/skills/docbokki/SKILL.md) and [record reference](.agents/skills/docbokki/references/records.md) come from the [reviewed skill](https://github.com/XiaochangJackLiu/docbokki/tree/810d3f43e88a927b153c63d8410b5f0a729b83a6a0d306d2a391eeea75a7bb2b/.agents/skills/docbokki) under its [MIT license](.agents/skills/docbokki/LICENSE).

```sh
uv tool install --python 3.13 'docbokki==0.4.0'
docbokki --version
docbokki list
docbokki roadmap R-00001 --json
docbokki milestone M-00001 --json
docbokki show F-00023
```

Register version 3 requires a planning-aware CLI on each checkout and in CI. Read the draft roadmap by ID until the owner approves a primary plan. Check the revision, local edits and outstanding Feature IDs before reporting progress. A milestone needs explicit owner confirmation for completion.

Use a Feature for an outcome and its acceptance criteria. A short implementation plan can stay in that Feature. When multiple features share a design, create one Design and associate it with each Feature.

| Record | Purpose |
| --- | --- |
| Roadmap (`R`) | Priorities for now, next and later |
| Milestone (`M`) | Goal and the Features required to meet it |
| Architecture (`A`) | System boundaries and data flow |
| Feature (`F`) | Observable outcome and acceptance criteria |
| Design (`DS`) | Implementation of one or more features |
| Decision (`D`) | A choice and its trade-offs |
| Term (`T`) | A definition in context |

Use the CLI to allocate IDs, maintain links and update the index. For example, on your work branch run `docbokki new feature --title 'Your change' --body-file /path/to/plan.md`. Use the returned ID for subsequent edits and links. General guides such as this one can use ordinary filenames.

## Verify and review

Run these checks from the checkout root. Run the merge check after committing your records and fetching the latest main.

```sh
cargo fmt --all -- --check
cargo test --locked --workspace
docbokki check
docbokki check --staged
git fetch origin main
docbokki check-merge origin/main
```

Commit the implementation and tests before recording delivery and acceptance evidence. Record the actual command, outcome, path and commit. Review the entire candidate at its exact commit before recording an approval. Preserve the original commits when merging a branch with records or evidence. A squash can remove the history that a receipt needs.

The normal suite uses synthetic RDS, SAS7BDAT, XPT and CDISC Dataset-JSON files. The [optional clinical reader checks](docs/metadata-assessment.md#reproduce-the-clinical-checks) use pinned Pharmaverse and CDISC data. They can run from a local cache. Only the Pharmaverse runner needs R.

## Native builds

[GitHub Actions](.github/workflows/native.yml) checks Ubuntu 24.04 x86-64 and macOS 15 Apple Silicon on pull requests to main, pushes to main and manual runs. Each runner builds both binaries, runs the locked tests and checks a temporary CLI and skill package. The package check needs a clean account with no configured Rowdalf workspace.

The jobs discard the packages. They do not sign, upload or publish binaries. A successful build alone does not qualify an installer. See the [distribution decision](docs/decisions/D-00001-separate-publication.md) for the remaining release work.

## Pre-release candidates

Only maintainers can dispatch [candidate staging](.github/workflows/candidate.yml). Select main and enter its full reviewed revision. Each hosted job runs the same installation checks as the PR, generates build provenance and stages its archive for one day. Artifacts on this public repository are accessible to signed-in readers. Never use private data or signing keys in the builds.

Verify both archive hashes and the GitHub attestations against the selected revision and workflow. Review native dependencies and platform warnings. Promote those exact files after approval, with a checksum list and the matching release tag. The workflow cannot write release contents.
