#!/usr/bin/env bash
set -euo pipefail

target=${1:?supply a native Rust target}
out=${2:?supply a new output directory}
case "$target" in
  x86_64-unknown-linux-gnu)
    source /etc/os-release
    test "$ID" = ubuntu
    test "$VERSION_ID" = 24.04
    test "$(uname -m)" = x86_64
    ;;
  aarch64-apple-darwin)
    test "$(sw_vers -productVersion | cut -d. -f1)" = 15
    test "$(uname -m)" = arm64
    ;;
  *) exit 1 ;;
esac

rustc -vV
rustc -vV | grep -Fx "host: $target"
cargo fmt --all -- --check
cargo fetch --locked --target "$target"
export LZMA_API_STATIC=1
export RUSTFLAGS="--remap-path-prefix=$HOME=build-home --remap-path-prefix=$PWD=source --remap-path-scope=all"
export CARGO_NET_OFFLINE=true
cargo build --locked --offline --release --bins --target "$target"
cargo test --locked --offline --release --workspace --target "$target"
python .github/scripts/package_preview.py "$target" "$out"
# Exercise the private worker's unit contracts separately. Keep the package
# above on the ordinary build. These tests use no installation or signing keys.
cargo test --locked --offline --release --lib --features private-qualification --target "$target"
