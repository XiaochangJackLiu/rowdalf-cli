# Rowdalf CLI

Rowdalf is a local data gateway for AI agents working with SDTM and ADaM clinical study datasets. Operators choose which fields an agent can discover, query or receive in a result. Rowdalf records access decisions in a local audit journal.

For example, an agent can use a field to filter a dataset without seeing that field in the output. A successful query can return a handle that the agent can use for follow-up work while the underlying rows stay in the workspace.

## Build from source

This source preview targets Ubuntu 24.04 LTS on x86-64. Install Git, rustup and the native build tools, including a C compiler. The repository pins the Rust toolchain in [rust-toolchain.toml](rust-toolchain.toml). Cargo needs access to its registry or a populated local cache.

```sh
git clone https://github.com/XiaochangJackLiu/rowdalf-cli.git
cd rowdalf-cli
cargo build --locked --release --bin rowdalf
cargo test --locked
```

The gateway executable is `target/release/rowdalf`. The separate `rowdalf-probe` program exercises the request contract and reader diagnostics. Specify the binary name explicitly when using Cargo.

## Try synthetic discovery

This example uses the probe’s built-in catalog. It requires no workspace or study data.

```sh
printf '%s\n' '{"version":1,"command":{"op":"discover"}}' |
  cargo run --locked --quiet --bin rowdalf-probe -- contract --synthetic-catalog
```

The response lists the synthetic trial arms dataset.

```json
{"version":1,"result":{"kind":"discovery","datasets":["demo/TA"]}}
```

The [request tests](tests/request_contract.rs) cover validation, query handles and what may appear in responses. The included fixtures support the SAS reader unit tests. The full benchmark corpus for `rowdalf-probe verify-fixtures` is separate.

## Use a configured workspace

The gateway reads a JSON request from standard input. An operator must set up the workspace and its access policy first. The [agent skill](skills/rowdalf/SKILL.md) shows how to use query handles and retrieve permitted fields.

The skill’s installation steps require a separately authenticated offline bundle. This source preview includes no installer, release binaries or signing materials. Use synthetic data until your deployment owner has verified the workspace policy, audit permissions and process isolation.

## Documentation and development

Read the [workspace architecture](docs/architecture/A-00001-workspace-boundaries.md) or browse the [document index](docs/index.md). The [contributor guide](CONTRIBUTING.md) explains how to run native build checks and maintain project records with docbokki.

## License

Rowdalf is licensed under the [MIT License](LICENSE). Dependency licenses apply separately. The [fixture manifest](tests/fixtures/manifest.json) records the synthetic data sources and the upstream SAS catalog, which retains its [original notices](tests/fixtures/sas/LICENSE.txt).
