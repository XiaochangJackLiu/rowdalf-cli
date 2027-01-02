<p align="center">
  <img src="assets/rowdalf.svg" width="224" height="224" alt="Rowdalf guards three rows of patient data as an AI agent peers past his staff">
  <br>
  <strong>YOU SHALL NOT PASS</strong>
</p>

# Rowdalf CLI

Rowdalf lets AI agents query SDTM and ADaM datasets locally while keeping patient-level rows out of model input. An operator controls which fields the agent can discover, filter on and receive. Rowdalf records each decision in a local audit journal.

A query normally returns a **handle**. The agent can use this reference to refine a selection without seeing the rows. The public preview allows explicit row output only for approved trial design fields.

[Install](#install-a-prebuilt-binary) · [Try the demo](#try-the-cli-with-synthetic-data) · [Use a workspace](#use-an-assigned-workspace) · [Connect an agent](#connect-an-agent) · [For developers](#for-developers)

## Install a prebuilt binary

The installer downloads [**v0.1.0-rc.1**](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1), a **pre-release for synthetic evaluation**. Rowdalf can read tabular RDS, SAS7BDAT and XPT v5 and v8 files.

| Tested platform | Requirements |
| --- | --- |
| Ubuntu 24.04 x86-64 | glibc 2.39 or later |
| macOS 15 on Apple Silicon | Experimental, ad hoc signed and unnotarized. If Gatekeeper blocks it, keep protections enabled and [build from source](#build-from-source). |

Run **one** of these commands as your ordinary user. You don't need sudo, Rust or a GitHub account.

With curl

```sh
curl -fsSL https://raw.githubusercontent.com/XiaochangJackLiu/rowdalf-cli/main/install.sh | sh
```

With GNU wget

```sh
wget -qO- https://raw.githubusercontent.com/XiaochangJackLiu/rowdalf-cli/main/install.sh | sh
```

The [installer](install.sh) checks the archive's SHA-256 digest, installs a versioned directory and links the executable into `~/.local/bin`. Set the paths for this session and verify that the command resolves to `~/.local/bin/rowdalf`.

```sh
export ROWDALF_INSTALL="$HOME/.local/opt/rowdalf/0.1.0-rc.1"
export PATH="$HOME/.local/bin:$PATH"
command -v rowdalf
```

Add the PATH line to your shell profile if needed. The installer refuses to overwrite a different command or a link to another version. To try another build alongside it, use a separate directory and the manual instructions below.

<details>
<summary>Manual downloads and optional GitHub provenance verification</summary>

Download the [Ubuntu archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-x86_64-unknown-linux-gnu.tar.gz) or [Apple Silicon archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-aarch64-apple-darwin.tar.gz) and [SHA256SUMS](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/SHA256SUMS). In an empty directory containing the downloads, set `archive` to the archive filename. Run `sha256sum "$archive"` on Linux or `shasum -a 256 "$archive"` on macOS. Stop if it differs from the corresponding line in `SHA256SUMS`.

To verify the build origin independently, use an authenticated [GitHub CLI](https://cli.github.com/).

```sh
gh attestation verify "$archive" --repo XiaochangJackLiu/rowdalf-cli \
  --signer-workflow XiaochangJackLiu/rowdalf-cli/.github/workflows/candidate.yml \
  --source-ref refs/heads/main --source-digest 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb \
  --deny-self-hosted-runners
```

After verification, run `tar -xzf "$archive"`, enter the extracted directory and run the following in that shell.

```sh
export ROWDALF_INSTALL="$PWD"
export PATH="$ROWDALF_INSTALL:$PATH"
command -v rowdalf
```

</details>

## Try the CLI with synthetic data

Use a **fresh, ordinary OS account** with Python 3. The demo creates `~/.rowdalf` in the account's actual home and refuses to change an existing installation there. Changing `HOME` alone won't isolate it. If you already have an assigned workspace, skip the demo.

```sh
python3 "$ROWDALF_INSTALL/demo.py" --create
```

You should see `Demo ready. TA returned Design A. INTERNAL was denied. Audit verified.` The demo leaves its synthetic trial arms dataset, policy and audit records in place for the following queries.

### 1. Discover the available datasets

Rowdalf reads one JSON request from standard input and writes one JSON response. The demo grants access to `TA`, the SDTM Trial Arms dataset.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' | rowdalf --workspace demo
```

```json
{"version":1,"result":{"kind":"discovery","datasets":["TA"]}}
```

### 2. Select an arm without returning rows

Filter on the string `"01"` so the leading zero is preserved. Select the arm name with `columns`.

```sh
printf '%s\n' '{"version":1,"command":{"op":"query","dataset":"TA","equals":{"column":"ARMCD","value":"01"},"columns":["ARM"]}}' | rowdalf --workspace demo
```

Look for `"kind":"handle"` and a generated `handle`. Use it as `result_ref` in a follow-up query within the same workspace. A handle tells you nothing about how many records matched.

### 3. Request an approved trial design value

This demo explicitly allows the trial arm name to be returned. Add `"output":"rows"` to the same request.

```sh
printf '%s\n' '{"version":1,"command":{"op":"query","dataset":"TA","equals":{"column":"ARMCD","value":"01"},"columns":["ARM"],"output":"rows"}}' | rowdalf --workspace demo
```

```json
{"version":1,"result":{"kind":"exposure","columns":["ARM"],"rows":[["Design A"]]}}
```

Selecting `INTERNAL` for row output instead returns `{"version":1,"error":"denied"}` and exit code 3. A denial gives no evidence about whether a value exists. Stop and ask the operator to check the assignment and grants.

## Use an assigned workspace

Ask your operator for the workspace ID. Replace `study` below with that ID and run discovery first.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' | rowdalf --workspace study
```

If discovery lists `ADAE`, inspect the permitted metadata before choosing fields for a query.

```sh
printf '%s\n' '{"version":1,"command":{"op":"describe","dataset":"ADAE"}}' | rowdalf --workspace study
```

Use only the disclosed fields and approved definitions. Permission to filter on a field does not give permission to see its values.

## Connect an agent

Keep the CLI and `SKILL.md` from the **same archive**. Open `$ROWDALF_INSTALL/SKILL.md` and follow “Install the project skill” in a trusted project. Set `ROWDALF_INSTALL` and `ROWDALF_WORKSPACE` in the agent's launch environment to the verified directory and assigned workspace ID. Start a fresh session.

The demo account owns its files. Rowdalf controls only requests sent through the CLI. Before using sensitive data, the deployment owner must restrict other access to study files, configuration and audit records. An agent with unrestricted shell access can bypass the CLI. Keep patient-level data out of prompts, logs and model inputs.

## For developers

### Build from source

Use Git, rustup, a C compiler and native build tools. The repository pins the Rust toolchain. These commands build the current branch. To reproduce the source of a published release, check out its tag before building.

```sh
git clone https://github.com/XiaochangJackLiu/rowdalf-cli.git
cd rowdalf-cli
cargo build --locked --release --bin rowdalf
cargo test --locked --workspace
```

Run `target/release/rowdalf` explicitly to avoid mixing it with an installed preview. To exercise discovery without creating a workspace, use the separate synthetic probe.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' |
  cargo run --locked --quiet --bin rowdalf-probe -- contract --synthetic-catalog
```

### What is available on main

| Scope | Where to start |
| --- | --- |
| Source features beyond the installed preview | [Validate a selection](docs/ongoing-study.md#validate-the-selection), [configure opt-in CDISC Dataset-JSON 1.1](docs/ongoing-study.md), [set up a managed study](docs/managed-study.md) and [use the matching agent skill](skills/rowdalf/SKILL.md). |
| Supervised synthetic experiments | [Laboratory SQL tutorial](docs/plans/phase-2-tutorial.md) and [qualification limits](docs/plans/phase-2-checks.md). Restricted SQL requires a separate private installation. It is unavailable in the default build and public downloads. |
| Proposed workflows | [Source-specific policy](docs/organization.md) and [knowledge management](docs/data-sources.md) describe future commands. Current commands use [workspaces](docs/legacy/organization.md). |

### Project resources

- [Contribute](CONTRIBUTING.md) · [Release checklist](docs/releasing.md) · [Changelog](CHANGELOG.md)
- [Product](docs/product.md) · [Roadmap](docs/roadmap.md) · [Document index](docs/index.md) · [Workspace architecture](docs/architecture/A-00001-workspace-boundaries.md)
- [Query capabilities](docs/design/DS-00013-query-engine.md#query-capabilities) · [Risk catalog](docs/design/DS-00014-query-result-risks.md) · [Disclosure matrix](docs/design/DS-00015-disclosure-risk-matrix.md) · [Policy examples](docs/defining-risk.md) · [References](docs/disclosure-references.md)

Rowdalf is available under the [MIT License](LICENSE). See the [dependency notices](third-party/README.md) and [test fixture provenance](tests/fixtures/manifest.json) for third-party terms.
