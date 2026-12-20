#!/bin/sh
# Exercise the public release without touching the user's installation.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/test home"
export PATH="$HOME/.local/bin:$PATH"
dest="$HOME/.local/opt/rowdalf/0.1.0-rc.1"
mkdir -p "$HOME/.local/bin" "$tmp/mock"
printf 'keep\n' > "$HOME/.local/bin/rowdalf"
if sh install.sh 2>"$tmp/error"; then exit 1; fi
grep -q 'Refusing to replace' "$tmp/error"
grep -qx keep "$HOME/.local/bin/rowdalf"
rm "$HOME/.local/bin/rowdalf"

cat > "$tmp/mock/curl" <<'EOF'
#!/bin/sh
while [ "$1" != -o ]; do shift; done
printf 'damaged' > "$2"
EOF
chmod +x "$tmp/mock/curl"
if PATH="$tmp/mock:$PATH" sh install.sh 2>"$tmp/error"; then exit 1; fi
grep -q 'SHA-256 mismatch' "$tmp/error"
test ! -e "$dest"
test ! -L "$HOME/.local/bin/rowdalf"

sh < install.sh
test "$(command -v rowdalf)" = "$HOME/.local/bin/rowdalf"
test "$(readlink "$(command -v rowdalf)")" = "$dest/rowdalf"
test -x "$dest/rowdalf"
test -s "$dest/demo.py"
test -s "$dest/SKILL.md"
sh install.sh
test ! -e "$HOME/.rowdalf"
test ! -e "$HOME/.local/opt/rowdalf/.install-lock"
echo 'Verified install, repeat install, checksum rejection and collision handling.'
