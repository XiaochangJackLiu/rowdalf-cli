<p align="center">
  <img src="assets/rowdalf.svg" width="224" height="224" alt="Rowdalf guards three rows of patient data as an AI agent peers past his staff">
  <br>
  <strong>YOU SHALL NOT PASS</strong>
</p>

# Rowdalf CLI

Rowdalf helps prevent patient-level data leaks when AI agents query SDTM and ADaM clinical study datasets.

By default, a query returns a [query handle](docs/terms/T-00001-query-handle.md#definition). The agent can use it for follow-up queries while the rows stay in the local workspace. The current row output exception is limited to approved trial design fields.

Operators control which fields an agent can discover, use in a query or receive in a result. Rowdalf records each decision in a local audit journal.

## Install a prebuilt binary

Run one command as your ordinary user. Choose **curl** or **wget**.

```sh
curl -fsSL https://raw.githubusercontent.com/XiaochangJackLiu/rowdalf-cli/main/install.sh | sh
```

```sh
wget -qO- https://raw.githubusercontent.com/XiaochangJackLiu/rowdalf-cli/main/install.sh | sh
```

The [installer](install.sh) detects your platform, checks the archive against its pinned SHA-256 digest and links `rowdalf` into `~/.local/bin`. No sudo, GitHub account or Rust toolchain is needed. If that directory is missing from your PATH, run `export PATH="$HOME/.local/bin:$PATH"` and add it to your shell profile.

[**v0.1.0-rc.1**](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) is a pre-release for synthetic evaluation. We tested Ubuntu 24.04 x86-64 (glibc 2.39) and macOS 15 on Apple Silicon.

**macOS is experimental and unnotarized.** The executable has an ad hoc signature. Gatekeeper may block it. Keep protections enabled and [build from source](#build-from-source) if needed.

<details>
<summary>Manual downloads and optional GitHub provenance verification</summary>

Download the [Ubuntu archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-x86_64-unknown-linux-gnu.tar.gz) or [Apple Silicon archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-aarch64-apple-darwin.tar.gz). Compare it with [SHA256SUMS](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/SHA256SUMS). To check the build origin independently, set `archive` to the downloaded file path and use an authenticated [GitHub CLI](https://cli.github.com/).

```sh
gh attestation verify "$archive" --repo XiaochangJackLiu/rowdalf-cli \
  --signer-workflow XiaochangJackLiu/rowdalf-cli/.github/workflows/candidate.yml \
  --source-ref refs/heads/main --source-digest 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb \
  --deny-self-hosted-runners
```

After verification, extract the archive with `tar -xzf "$archive"` in an empty directory. The extracted folder contains the binary, demo, agent skill and licenses. Add that folder to your PATH and use its path for the demo below.

</details>

## Try the CLI with synthetic data

Use a **fresh, ordinary OS account** for this example. The optional demo needs Python 3, creates `~/.rowdalf` in the account’s actual home, and refuses to touch an existing workspace. It leaves a small synthetic trial arms dataset, policy, state and audit records there for the commands below.

```sh
python3 "$HOME/.local/opt/rowdalf/0.1.0-rc.1/demo.py" --create
```

The demo verifies that an allowed query returns `Design A`, that the restricted `INTERNAL` column stays hidden and that the audit decisions match the CLI responses.

**Discover the available datasets.** The CLI takes one JSON request on standard input and writes one JSON response.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' | rowdalf --workspace demo
```

```json
{"version":1,"result":{"kind":"discovery","datasets":["TA"]}}
```

**Find the arm named by code 01.** Keep the leading zero in the string.

```sh
printf '%s\n' '{"version":1,"command":{"op":"query","dataset":"TA","equals":{"column":"ARMCD","value":"01"},"columns":["ARM"],"output":"rows"}}' |
  rowdalf --workspace demo
```

```json
{"version":1,"result":{"kind":"exposure","columns":["ARM"],"rows":[["Design A"]]}}
```

Without `"output":"rows"`, a query returns a handle by default. Exit code 3 means access was denied. Ask the operator to check the workspace and grants before retrying.

## Use an existing workspace

Skip the demo. Use the workspace ID assigned by your operator in place of `study`.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' | rowdalf --workspace study
```

For an agent project, follow the [skill instructions](skills/rowdalf/SKILL.md). The demo account owns its own files and is intended for learning. Before using sensitive data, have the deployment owner verify access controls, process isolation and audit permissions. An agent with unrestricted access to the underlying files could bypass the gateway.

### Set up a managed study

In the Phase 2 development build, a central team can provision a shared policy
and clinical vocabulary. Give the agent an assigned workspace and a restricted
data tool. When inventory returns `"setup":"initialize"`, the agent can select
datasets without writing configuration files. The published preview predates
these commands. See the [three-file workspace walkthrough](docs/legacy/organization.md) for
shared defaults, study exceptions and recovery.

```sh
rowdalf --workspace assigned inventory
# Use the base and epoch from inventory. These values assume a fresh tutorial.
rowdalf --workspace assigned initialize 0 1 ADSL ADAE
rowdalf --workspace assigned lookup safety_population_flag
rowdalf --workspace assigned explain ADSL TRT01A
```

A suggestion identifies a candidate field. Approved declarations can supply
exact codes and order. Keep patient observations and private profiles out of
every model input. The deployment must restrict other paths to study data.

### Check a proposed query

In the development build, use `validate` to check a named dataset, equality filter and projection without evaluating the filter against records. For a workspace that exposes the two ADAE fields, try

```sh
printf '%s\n' '{"version":1,"command":{"op":"validate","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}' |
  rowdalf --workspace study
```

A successful assessment reports structure, computation permission and terminology separately. Check all three before relying on the selection. The CLI can read the whole file to verify freshness. It returns no observations, counts or handles. See the [worked example](docs/ongoing-study.md#validate-the-selection). This command is unavailable in the published `v0.1.0-rc.1` binaries.

### Clinical input formats

Operators can configure tabular RDS, SAS7BDAT and XPT v5 or v8. The development branch also includes an opt-in CDISC Dataset-JSON 1.1 reader. The published `v0.1.0-rc.1` binaries predate that reader. See [configure an ongoing study](docs/ongoing-study.md) for TOML examples, permissions and limitations.

## Build from source

With Git, rustup, a C compiler and native build tools installed, run the following. The repository pins the Rust toolchain.

```sh
git clone https://github.com/XiaochangJackLiu/rowdalf-cli.git
cd rowdalf-cli
cargo build --locked --release --bin rowdalf
cargo test --locked
```

The executable is `target/release/rowdalf`. To explore discovery without creating a workspace, use the separate synthetic probe.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' |
  cargo run --locked --quiet --bin rowdalf-probe -- contract --synthetic-catalog
```

## Project documentation

**Phase 2 development.** The [laboratory tutorial](docs/plans/phase-2-tutorial.md) uses a separate test installation to discover parameter codes and order their observed visits on synthetic ADLB. The [qualification record](docs/plans/phase-2-checks.md) covers the checks and remaining limits. The published CLI uses version 1 commands. It cannot run these SQL examples.

The [Query Engine Specification](docs/design/DS-00013-query-engine.md#query-capabilities) compares version 1, the Phase 2 operations and later candidates. The [risk catalog](docs/design/DS-00014-query-result-risks.md), [approved risk matrix](docs/design/DS-00015-disclosure-risk-matrix.md), [organization policy examples](docs/defining-risk.md) and [source register](docs/disclosure-references.md) explain how Rowdalf separates permission to run a query from permission to return its answer.

**Planned source workflow.** The [organization guide](docs/organization.md) explains global policy and source-specific knowledge. The [design walkthrough](docs/data-sources.md) shows how an agent would query a dataset by path, share versioned clinical knowledge and record a human clarification with a reason. The commands above use the existing workspace interface. The proposed source and knowledge commands are not available in the preview or current development CLI.

[Product definition](docs/product.md) · [Development roadmap](docs/roadmap.md) · [Current workspace architecture](docs/architecture/A-00001-workspace-boundaries.md) · [Proposed source architecture](docs/architecture/A-00003-source-architecture.md) · [Document index](docs/index.md) · [Contributor guide](CONTRIBUTING.md)

Rowdalf is available under the [MIT License](LICENSE). See the [dependency notices](third-party/README.md) and [test fixture provenance](tests/fixtures/manifest.json) for third-party terms.
