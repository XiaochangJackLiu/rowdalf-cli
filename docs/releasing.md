# Release checklist

Use this checklist before every version change. Copy the relevant steps into the PR and link the evidence. Start with the [distribution decision](decisions/D-00001-separate-publication.md) and the [support and recovery criteria](plans/phase-3.md).

**Two versions can be correct at the same time.** Cargo names the build. The installer and the README installation steps name the verified public download. The JSON protocol version is independent of both.

| Step | Source package | Public installer | Decision |
| --- | --- | --- | --- |
| Develop | Last package version | Last release | Record user-visible changes under Unreleased |
| Prepare a version | Next version | Last release | Owner reviews the source PR |
| Stage and qualify | Next version | Last release | Owner reviews the exact archives and publication scope |
| Publish, then update downloads | Next version | Next version after the installer PR merges | Verify the published bytes and user journey |

## 1. Before editing a version

- [ ] Fetch `origin/main` and tags. Identify the last installed release, compare its tag with the proposed source and review the [changelog](../CHANGELOG.md) and [qualification record](plans/phase-2-checks.md). Name the supported targets and the previous version for upgrade tests.
- [ ] Choose `X.Y.Z-rc.N` for a preview or `X.Y.Z` for a qualified release. Increment the RC number for another candidate of the same version. Explain compatibility and the reason for a patch, minor or major change. Never reuse a published tag.
- [ ] Check the CLI contract, exit codes, agent permissions, policy defaults, reader formats, workspace state, handles, audit continuity, revocation and any approval history. Document migration, downtime and recovery if affected. Identify what remains experimental or disabled. Never infer deployment qualification from a merge or a successful synthetic test.
- [ ] Confirm that only redistributable source, assets, synthetic examples and notices enter the release. Exclude private qualification builds, study files, credentials, local evaluation records and signing material.

## 2. Prepare a source PR

- [ ] Change `[package].version` in the root `Cargo.toml`. Run `cargo check --offline` with dependencies cached to refresh the root `Cargo.lock`. Inspect the diff for unrelated dependency changes. Preserve old evidence and frozen experiment lockfiles.
- [ ] Move the selected Unreleased notes into `## X.Y.Z-rc.N — Candidate` directly below `## Unreleased`. Include user impact, fixes, incompatible changes, upgrade steps and limits as applicable. Use the chosen version without the `v` prefix. Leave a section for later unreleased work.
- [ ] Update the [README](../README.md) and [agent skill](../skills/rowdalf/SKILL.md) together. Check every command, response, grant, denial and fallback against the intended build. Keep the published installation links, digest, directory and installer smoke test on the previous release. Keep the shared demo compatible with both builds. Separate source-only commands from the published user guide.
- [ ] Run the following from a full checkout. The first two checks run in the required documentation job. A changed file alone cannot establish accurate instructions, so review the examples as well.

```sh
git fetch origin main --tags
python3.13 -B .github/scripts/test_release.py
python3.13 -B .github/scripts/check_release.py --base origin/main
cargo fmt --all -- --check
cargo test --locked --workspace
docbokki check
```

- [ ] Check the release diff and [contributor checks](../CONTRIBUTING.md#verify-and-review). The documentation job replays the README queries on the published Ubuntu binary. Require both native jobs. They rehearse the packaged demo and agent workflow, exercise the published installer and test the private controller separately. Record the tested revision, results, skipped checks and risks. Obtain owner review for the merge.

## 3. Stage and qualify the exact build

- [ ] On the reviewed main commit, run `python3.13 -B .github/scripts/check_release.py --candidate`. Confirm the tag is unused. With staging approval, dispatch [candidate.yml](../.github/workflows/candidate.yml) on `main` with its full revision. Both jobs must use that commit. The workflow attests the archives and keeps them for one day. Anyone signed into GitHub can access these public build artifacts.
- [ ] Download both archives into one empty directory. Record the run URL, source revision, platform and SHA-256 for each archive. Check the signer and source of **each** archive using the commands below. Set `run` to the reviewed run ID, `revision` to the full source commit and `artifacts` to the empty directory.

```sh
repo=XiaochangJackLiu/rowdalf-cli
gh run download "$run" --repo "$repo" --pattern 'candidate-*' --dir "$artifacts"
(
  set -eu
  cd "$artifacts"
  set -- candidate-*/*.tar.gz
  test "$#" -eq 2
  for archive in "$@"; do
    gh attestation verify "$archive" --repo "$repo" \
      --signer-workflow "$repo/.github/workflows/candidate.yml" \
      --source-ref refs/heads/main --source-digest "$revision" \
      --deny-self-hosted-runners
    (cd "$(dirname "$archive")" && shasum -a 256 "$(basename "$archive")")
  done
)
```

- [ ] Check both distinct target names, license and dependency notices, native linkage and platform warnings. Compare each packaged `SKILL.md` to the staged source. The archive README uses the shared user guide with its own version and extracted directory. The bundled changelog reflects build time.
- [ ] On clean native hosts, verify the exact downloads with synthetic data. Rehearse installation, repeat installation, the README and skill, denials, upgrade, interruption and rollback. Check that grants, revocations and audit history survive, or leave access disabled. Document untested cases. Keep macOS experimental and unnotarized until separately verified.
- [ ] Ask the owner to approve the exact source, two archive names and hashes, `SHA256SUMS`, release notes, tag, audience and pre-release status. A rebuild needs fresh verification and approval. Staging never publishes a release.

## 4. Publish and switch the public installer

- [ ] After publication approval, tag the qualified commit with `v` followed by the package version. Publish those exact two archives and `SHA256SUMS` with the approved notes. Use one lowercase SHA-256 digest, two spaces and the bare archive name per line. Mark a preview as a pre-release. Verify the tag and both attestations again on freshly downloaded files.
- [ ] In a follow-up PR, update `install.sh` with the new version and both verified digests. Update `.github/scripts/test-install.sh`, the README version, download links, directory, provenance commit, available features and relevant operator guides. Change the Candidate heading to `## X.Y.Z-rc.N — YYYY-MM-DD` using the actual version and publication date. Keep dated history. Recheck the bundled skill against the tagged commit.
- [ ] Run the checks below with `tag` set to the new tag and `downloads` set to a new empty directory. Check the installer on both platforms and verify the documented commands once the installer PR merges.

```sh
git fetch origin main --tags
gh release download "$tag" --repo XiaochangJackLiu/rowdalf-cli --dir "$downloads"
python3.13 -B .github/scripts/check_release.py --base origin/main --archives "$downloads"
sh .github/scripts/test-install.sh
```

## Recovery

If qualification or publication fails, leave the installer on the last verified release. If a published release is defective, warn users, stop affected use and prepare a corrected version. Never retag or replace published files in place.

For an existing installation, try the verified replacement in a separate directory first. To switch the shell installer, verify `~/.local/bin/rowdalf` is the link to the expected old executable and that the backup name is unused. Move only that link aside. Run the installer, verify the new link and update the agent's skill and path together. If installation fails, restore the previous link only when the destination is free. If the command is unfamiliar, stop.

Restoring a link does not restore workspace compatibility. Check the approved migration and recovery procedure before reopening a workspace. Never roll back audit records, revocations or spent approvals to make an older binary work.
