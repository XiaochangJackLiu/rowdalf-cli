---
name: docbokki
description: Register and review Architecture, Features, Designs, Decisions and Terms as Markdown documents in Git. Use when a change needs stable document links, traceable implementation evidence, or exact-version approval.
license: MIT
metadata:
  version: "0.3.3"
compatibility: Requires Git with full history and docbokki 0.3.3 on PATH. Use CPython 3.13.5 or later in the 3.13 series.
---

Use the installed `docbokki` console command from the target Git worktree. The commands below are subcommands of `docbokki`. Install the matching CLI by running `uv tool install --python 3.13 .` from the root of the docbokki source checkout, or install its wheel. Confirm the version with `docbokki --version`.

For a new project, run `docbokki init --dry-run` and then `docbokki init` from the Git worktree root. Open `docs/index.md` for the generated document index and commit the three scaffold files. Existing `records/` registers keep their original paths and receipts. For a CRLF error in an existing register, follow the [LF checkout procedure](references/records.md#lf-checkouts-and-existing-registers). If initialization reports a conflict, inspect the named files before changing anything.

## Choose a record

| Type | When to use it |
| --- | --- |
| Feature (F) | Define the scope, the outcome to deliver and how to verify acceptance. Small designs can stay in the Feature body. |
| Architecture (A) | Explain lasting system structure, component boundaries and data flow. |
| Design (DS) | Describe a concrete implementation solution. Every standalone Design lives in the global `design/` directory and links to one or more affected Features. |
| Decision (D) | Explain why an option was selected, which alternatives were considered and the trade-offs. |
| Term (T) | Define a canonical project term in its specific context. Link uses of the term to that definition. |

A GitHub pull request links a Feature to code review or delivery. The register stores its URL on the Feature.

## Work with records

1. Use `list` and `show ID` to read existing records. Use `new feature --title … --text …` to register intent and acceptance criteria. Use `--body-file FILE` for longer Markdown.
2. Use `new architecture` for repository boundaries and `new design --feature F-xxxxx` for a substantial Feature design. Link every participating Feature to a shared design. Register decisions and definitions with `new decision` and `new term`. Use `link SOURCE TARGET` for a clickable document link, or put the bound relative Markdown link directly in prose. Link the term itself when referring to its definition.
3. Use `edit` to revise open content and `state` for transitions. Commit implementation and tests before citing them with `evidence`. Run the verification command and record what happened.
4. Commit the candidate, review its full Markdown, then supply that commit with `state ID accepted --reviewed REV` (or `active` for Architecture, Design or a Term). Run `check`, review the resulting diff and commit the receipt.
5. Run `check-merge REV` before integrating an independent clone. Follow the owning-branch repair procedure for a draft collision. Run `check` after the merge.

Consult the [record reference](references/records.md) for the file format, link syntax, lifecycles and conflict handling. Use `COMMAND --help` for arguments and `show ID --json` for a machine projection.
