#!/bin/sh
# Run as an ordinary user. Keep the entry point last for streamed installs.
set -eu

fail() { printf 'rowdalf: %s\n' "$*" >&2; exit 1; }

download() {
    if command -v curl >/dev/null 2>&1; then
        curl -q -fsSL --proto '=https' --retry 2 -o "$2" "$1"
    elif command -v wget >/dev/null 2>&1; then
        wget --no-config --https-only -qO "$2" "$1"
    else
        fail 'Install curl or GNU wget first.'
    fi
}

main() {
    version=0.1.0-rc.1
    repo=https://github.com/XiaochangJackLiu/rowdalf-cli
    case "$(uname -s)-$(uname -m)" in
        Linux-x86_64)
            libc=$(getconf GNU_LIBC_VERSION 2>/dev/null || :)
            printf '%s\n' "$libc" | awk -F '[ .]' '
                $1=="glibc" && ($2>2 || ($2==2 && $3>=39)) { ok=1 }
                END { exit !ok }
            ' || fail 'Linux requires glibc 2.39 or later. Try Ubuntu 24.04 or build from source.'
            target=x86_64-unknown-linux-gnu
            expected=7a2a72a62d9b260bea96e33206441bfd02d31947fe51059988690adadca72726
            ;;
        Darwin-arm64)
            target=aarch64-apple-darwin
            expected=6b0c5c1fc74df4e14950594712b30fa65ac2f1071bd3524b6a3c2383fcfe0421
            echo 'Experimental macOS build. Ad hoc signed and unnotarized. Keep Gatekeeper enabled.' >&2
            ;;
        *) fail 'Supported targets are Linux x86-64 and native Apple Silicon macOS.' ;;
    esac
    case ${HOME:-} in /*) ;; *) fail 'Set HOME to an absolute directory.' ;; esac
    [ "$(id -u)" != 0 ] || fail 'Run as your own user without sudo.'
    umask 077
    root="$HOME/.local/opt/rowdalf"
    dest="$root/$version"
    bin="$HOME/.local/bin"
    link="$bin/rowdalf"
    mkdir -p "$root" "$bin"
    mkdir "$root/.install-lock" 2>/dev/null || fail "Cannot lock $root. Check for another install."
    tmp=
    trap 'if [ -n "$tmp" ]; then rm -rf "$tmp"; fi; rmdir "$root/.install-lock"' EXIT
    trap 'exit 1' HUP INT TERM
    if [ -e "$link" ] || [ -L "$link" ]; then
        [ -L "$link" ] && [ "$(readlink "$link")" = "$dest/rowdalf" ] ||
            fail "Refusing to replace $link"
    fi
    tmp=$(mktemp -d "$root/.stage.XXXXXXXX")
    archive="$tmp/archive.tar.gz"
    echo "Downloading Rowdalf $version ($target)"
    download "$repo/releases/download/v$version/rowdalf-$version-$target.tar.gz" "$archive" ||
        fail 'Archive download failed.'
    if command -v sha256sum >/dev/null 2>&1; then
        sum=$(sha256sum < "$archive")
    elif command -v shasum >/dev/null 2>&1; then
        sum=$(shasum -a 256 < "$archive")
    else
        fail 'Install sha256sum or shasum first.'
    fi
    [ "${sum%% *}" = "$expected" ] || fail 'SHA-256 mismatch. Nothing installed.'
    mkdir "$tmp/package"
    tar -xzf "$archive" --strip-components 1 -C "$tmp/package"
    [ -x "$tmp/package/rowdalf" ] || fail 'Missing executable.'
    if [ -e "$dest" ] || [ -L "$dest" ]; then
        [ -d "$dest" ] && [ ! -L "$dest" ] && [ -x "$dest/rowdalf" ] &&
            diff -qr "$tmp/package" "$dest" >/dev/null ||
            fail "Existing installation differs. Leaving $dest untouched."
    else
        mv "$tmp/package" "$dest"
    fi
    if [ ! -L "$link" ]; then ln -s "$dest/rowdalf" "$link"; fi
    echo "Installed Rowdalf $version at $link"
    if [ "$(command -v rowdalf || :)" != "$link" ]; then
        echo 'To use rowdalf by name, run this and add it to your shell profile:'
        echo 'export PATH="$HOME/.local/bin:$PATH"'
    fi
}

main
