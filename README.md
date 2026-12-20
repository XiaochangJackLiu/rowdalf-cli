<p align="center">
  <img src="assets/rowdalf.png" width="224" height="224" alt="Rowdalf, a wizard guarding a bridge against a fire demon">
  <br>
  <strong>YOU SHALL NOT PASS</strong>
</p>

# Rowdalf CLI

Rowdalf is a local gateway for AI agents working with SDTM and ADaM clinical study datasets. Operators decide which fields an agent can discover, use in a query or receive in a result. Each decision goes into a local audit journal.

An agent can filter a dataset and get a [query handle](docs/terms/T-00001-query-handle.md#definition) for follow-up work. Returning the underlying rows requires separate permission.

## Install a prebuilt binary

[**v0.1.0-rc.1**](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/tag/v0.1.0-rc.1) is a pre-release for evaluation with synthetic data. No Rust toolchain is required. Each archive contains the CLI, the agent skill, a demo and license notices.

| Platform | Download |
| --- | --- |
| Ubuntu 24.04 LTS · x86-64 | [Linux archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-x86_64-unknown-linux-gnu.tar.gz) |
| macOS 15 · Apple Silicon · experimental | [Mac archive](https://github.com/XiaochangJackLiu/rowdalf-cli/releases/download/v0.1.0-rc.1/rowdalf-0.1.0-rc.1-aarch64-apple-darwin.tar.gz) |

**Mac users** — This build has an ad hoc signature. It has no Apple Developer ID signature or notarization. Gatekeeper may block it. If that happens, keep system protections enabled and [build from source](#build-from-source).

Run the following in Bash or zsh as your ordinary user. It requires a current [GitHub CLI](https://cli.github.com/) authenticated with `gh auth login`. It selects the archive for your machine, verifies its GitHub build provenance and installs it under a new versioned directory. If verification fails, stop.

```sh
(
  set -eu
  repo=XiaochangJackLiu/rowdalf-cli
  version=0.1.0-rc.1
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) target=x86_64-unknown-linux-gnu ;;
    Darwin-arm64) target=aarch64-apple-darwin ;;
    *) echo "No binary for this platform" >&2; exit 1 ;;
  esac
  name="rowdalf-$version-$target"
  tmp=$(mktemp -d)
  gh release download "v$version" --repo "$repo" --pattern "$name.tar.gz" --dir "$tmp"
  gh attestation verify "$tmp/$name.tar.gz" --repo "$repo" \
    --signer-workflow "$repo/.github/workflows/candidate.yml" \
    --source-ref refs/heads/main --source-digest 43324c67aec9a841eeffa07a385e5431cf0531f7add4975027fda2b1124c8fbb \
    --deny-self-hosted-runners
  install_dir="$HOME/.local/opt/rowdalf/$version"
  mkdir -p "$HOME/.local/opt/rowdalf"
  mkdir "$install_dir"
  tar -xzf "$tmp/$name.tar.gz" --strip-components 1 -C "$install_dir"
  rm "$tmp/$name.tar.gz"
  rmdir "$tmp"
)
```

After the install succeeds, add the directory to your current shell.

```sh
export ROWDALF_INSTALL="$HOME/.local/opt/rowdalf/0.1.0-rc.1"
export PATH="$ROWDALF_INSTALL:$PATH"
command -v rowdalf
```

To persist this choice, add the two export lines to `~/.bashrc` or `~/.zshrc`. For manual downloads, compare the archive digest against `SHA256SUMS` on the release page and run the same attestation check before extracting.

## Try the CLI with synthetic data

Use a **fresh, ordinary OS account** for this example. The optional demo needs Python 3, creates `~/.rowdalf` in the account’s actual home, and refuses to touch an existing workspace. It leaves a small synthetic trial arms dataset, policy, state and audit records there for the commands below.

```sh
python3 "$ROWDALF_INSTALL/demo.py" --create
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

[Workspace architecture](docs/architecture/A-00001-workspace-boundaries.md) · [Document index](docs/index.md) · [Contributor guide](CONTRIBUTING.md)

Rowdalf is available under the [MIT License](LICENSE). See the [dependency notices](third-party/README.md) and [test fixture provenance](tests/fixtures/manifest.json) for third-party terms.
