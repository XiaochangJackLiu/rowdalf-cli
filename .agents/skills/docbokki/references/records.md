# Records in a Git worktree

## Files and links

Each formal record has one UTF-8 Markdown file. YAML front matter carries its typed ID, type, immutable slug, state and approval information. A Feature also carries PR URLs and evidence coordinates. The first Markdown heading gives the title. Write intent, rationale or a definition in the body. Verification observations appear as readable paragraphs under the managed Verification notes heading. Use the CLI to manage formal metadata, filenames and evidence, and use `--body-file` to supply prose.

The registrar assigns IDs independently from 00001 through 99999 for each type. Architecture files live in `docs/architecture/` (A). Every standalone Design has a repository-wide DS number and lives in `docs/design/`. Use `new design --feature ID` (repeat the option for shared designs). The registrar writes clickable links at both ends in one transaction. Use `link` to associate another open Feature. An association requiring an edit to a closed record fails. Small designs may stay inline in a Feature. A Feature owns the folder named for its ID. File stems combine the ID and slug, as in `docs/features/F-00001/F-00001-offline-install.md`. Decisions and Terms use `docs/decisions/` and `docs/terms/`. Existing `records/` registers retain the same internal structure. Registration derives a lowercase ASCII slug of up to 40 characters from the title. Supply `--slug` for a preferred spelling. A title without ASCII words defaults to the type name. Editing the title keeps the original path.

For example, after registering two open Features, pass their actual IDs on the command line:

```sh
docbokki new design --title 'Offline cache' --text 'Keep one local copy.' --feature F-00001 --feature F-00002
```

If the assigned ID is `DS-00001`, the file is `docs/design/DS-00001-offline-cache.md`. A participating Feature uses `[Offline cache](../../design/DS-00001-offline-cache.md "DS-00001")`. The Design links back with the Feature's title and a path relative to `docs/design/`, such as `[Offline install](../features/F-00001/F-00001-offline-install.md "F-00001")`. Both directions are ordinary Markdown. The CLI derives `show --json` links from these bodies.

A formal Markdown link binds the readable label, relative filename and typed target ID. The standard Markdown link title carries the ID. For example, a Feature could include this sentence:

```markdown
Install packages from the [local cache](../../terms/T-00001-local-cache.md#definition "T-00001").
```

Use `link SOURCE TARGET` to append a validated link using the current target title. In an inline sentence, use the appropriate word or phrase for the term in context. Its link opens the definition heading in that particular Term. The registrar checks the target ID and the exact expected path and fragment. A bare cross-document ID in prose fails validation. Inline code, fenced code and indented code are examples and are excluded. Choosing the right sense of an ordinary word is an authoring decision.

Use repository-relative paths for local supporting files and absolute HTTP(S) URLs for external material. The checker verifies local files. External destinations are checked syntactically. Raw HTML and arbitrary local fragments are outside the supported profile.

## LF checkouts and existing registers

Commit the `docs/.gitattributes` created by `init` with the scaffold. The grouped index is `docs/index.md`. Keep hand-written guides alongside it. It scopes LF checkout to the scaffold and formal filenames. A repository policy already setting `text eol=lf` on these paths is also sufficient.

For a register created before 0.3.2 or directly with `new`, inspect `git ls-files --eol -- records`. If committed files show `i/lf w/crlf`, preserve any local edits first. Merge the following rules into `records/.gitattributes`, reviewing existing rules. Commit only the attributes and inspect a fresh worktree at that commit. Managed files should now show `i/lf w/lf` and `docbokki check` should pass. If the index itself reports CRLF or mixed endings, inspect the committed bytes and receipts before changing any record.

```gitattributes
/.gitattributes text eol=lf
/docbokki.toml text eol=lf
/README.md text eol=lf
/index.md text eol=lf
features/F-*/F-*-*.md text eol=lf
decisions/D-*-*.md text eol=lf
terms/T-*-*.md text eol=lf
architecture/A-*-*.md text eol=lf
design/DS-*-*.md text eol=lf
```

Worktree checks and approvals use raw Markdown bytes. Staged checks validate the proposed Git blobs after Git's clean filters. An existing receipt continues to identify the exact reviewed blob. Checking the register never converts its files.

## Lifecycle and review

Features progress from planned to active to delivered to accepted. Decisions progress from proposed to accepted or rejected and can later be superseded. Terms progress from draft to active to retired.

Older docs scaffolds continue to work for Features, Decisions and Terms. Before registering an Architecture or Design, append the final two LF rules above to the existing managed rules.

Architecture and Design start in draft. Activate the exact committed candidate with `state ID active --reviewed REV`. To revise an active record, commit its receipt, run `state ID draft`, and commit that transition before editing. Git retains the previous version and receipt. Review the new draft before activating it. A retired record is closed.

For delivery, run `evidence ID delivery --commit REV --path FILE --note OUTCOME` before marking a Feature delivered. Run the verification and use `evidence ID acceptance --commit REV --path FILE --command COMMAND --note RESULT`. The commit and file must exist. A PR is an optional external reference.

Commit the complete candidate record and review that revision. Accept a delivered Feature or proposed Decision with `state ID accepted --reviewed REV`. Activate a draft Term with `state ID active --reviewed REV`. The registrar checks the candidate blob, Git ancestry and current bytes, then records the reviewed commit and blob. Any mismatch invalidates that approval. Superseding or retiring preserves the receipt. The receipt identifies the content reviewed. Reviewer identity and access policy are managed through the repository’s review process.

## Independent branches

Linked worktrees on one host coordinate allocations using the shared Git directory. Linux uses a directory lock. The native Windows backend uses a named kernel mutex keyed by the directory’s volume and file identity. Use one operating-system environment for concurrent writers to a register; Windows and WSL have separate lock domains. Separate clones allocate locally. Commit the records and fetch the original incoming history. Run `check-merge REV` before merging. The checker compares creation commits even when two independent records have identical bytes.

On the clean owning branch of an initial-state draft, use `renumber-draft ID --against REV` for a reported collision. Review and commit the new path and rewritten draft links, then repeat the merge check. Non-draft dependents, ambiguous inline syntax or competing approved records require owner resolution. Do not merge a detected conflict by choosing one file. Run `check` again after merging. Squashes or history rewrites can erase creation provenance, so check the original branch tips first.
