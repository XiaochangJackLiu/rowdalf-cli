---
name: docbokki
description: Register and review linked Markdown records in Git. Use for Architecture, Features, Designs, Decisions, Terms, acceptance evidence and exact-version approval. In planning-enabled projects, inspect Roadmap priorities and Milestone scope and readiness.
license: MIT
metadata:
  version: "0.4.0"
compatibility: Requires Git with full history and CPython 3.13.5 or later in the 3.13 series. Use docbokki 0.4.0 for both standard and planning-enabled registers.
---

Run commands from the target Git worktree. In docbokki’s own repository, use `uv run --locked docbokki` in place of `docbokki` throughout this guide.

Install the matching CLI and confirm its version.

```sh
uv tool install --python 3.13 'docbokki==0.4.0'
docbokki --version
```

To install the matching 0.4.0 skill for Codex in a consuming project, run the following from that project’s root.

```sh
gh skill install XiaochangJackLiu/docbokki docbokki@v0.4.0 --allow-hidden-dirs --agent codex
```

For a new project, run `docbokki init --dry-run` and then `docbokki init` from the Git worktree root. Open `docs/index.md` for the generated document index and commit the three scaffold files. Existing `records/` registers keep their original paths and receipts. For a CRLF error in an existing register, follow the [LF checkout procedure](references/records.md#lf-checkouts-and-existing-registers). If initialization reports a conflict, inspect the named files before changing anything.

## Choose a record

| Type | When to use it |
| --- | --- |
| Feature (F) | Define the scope, the outcome to deliver and how to verify acceptance. Small designs can stay in the Feature body. |
| Architecture (A) | Explain lasting system structure, component boundaries and data flow. |
| Design (DS) | Describe a concrete implementation solution. Every standalone Design lives in the global `design/` directory and links to one or more affected Features. |
| Decision (D) | Explain why an option was selected, which alternatives were considered and the trade-offs. |
| Term (T) | Define a canonical project term in its specific context. Link uses of the term to that definition. |
| Roadmap (R, planning enabled) | Order outcomes under Now, Next and Later. |
| Milestone (M, planning enabled) | Set a goal and list the Features that count toward it. |

A GitHub pull request links a Feature to code review or delivery. The register stores its URL on the Feature.

## Review a plan

Confirm every checkout and CI uses a CLI that supports register version 3. Enable planning only when the project has chosen to upgrade its register.

1. Read `docbokki roadmap --json` for the selected [Roadmap](references/records.md#roadmaps) and priorities. A plain outcome has no bound Milestone. Use `docbokki list` to find registered Milestones even when the Roadmap has no links to them.
2. Run `docbokki milestone ID --json` for the [Milestone](references/records.md#milestones). Check `revision` and `dirty` before reporting progress. Follow the member IDs with `docbokki show ID` to verify evidence and approval receipts.
3. Report outstanding IDs from `outstanding_ids`. When `ready_for_review` is true, report that the goal awaits maintainer review. An empty scope cannot be ready. Only record completion after a maintainer explicitly confirms the goal and reviewed commit.

In docbokki’s own checkout, try `uv run --locked docbokki milestone M-00001 --json` to inspect the 0.4 scope. Use the target project’s own IDs elsewhere.

## Work with records

1. Use `list` and `show ID` to read existing records. Use `new feature --title … --text …` to register intent and acceptance criteria. Use `--body-file FILE` for longer Markdown.
2. Use `new architecture` for repository boundaries and `new design --feature F-xxxxx` for a substantial Feature design. Link every participating Feature to a shared design. Register decisions and definitions with `new decision` and `new term`. Use `link SOURCE TARGET` for a clickable document link, or put the bound relative Markdown link directly in prose. Link the term itself when referring to its definition.
3. Use `edit` to revise open content and `state` for transitions. Commit implementation and tests before citing them with `evidence`. Run the verification command and record what happened.
4. Commit the candidate, review its full Markdown, then supply that commit with `state ID accepted --reviewed REV` (or `active` for Architecture, Design or a Term). Run `check`, review the resulting diff and commit the receipt.
5. Run `check-merge REV` before integrating an independent clone. Follow the owning-branch repair procedure for a draft collision. Run `check` after the merge.

Consult the [record reference](references/records.md) for the file format, link syntax, lifecycles and conflict handling. Use `COMMAND --help` for arguments and `show ID --json` for a machine projection.
