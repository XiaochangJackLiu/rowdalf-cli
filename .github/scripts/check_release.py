"""Check the source package and the independently published installer. No network I/O."""

import argparse
from dataclasses import dataclass
from datetime import date
import hashlib
from pathlib import Path
import re
import subprocess
import tomllib

REPO = "XiaochangJackLiu/rowdalf-cli"
TARGETS = ("x86_64-unknown-linux-gnu", "aarch64-apple-darwin")
SKILL = "skills/rowdalf/SKILL.md"
NUMBER = r"(0|[1-9][0-9]*)"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def version_key(version):
    match = re.fullmatch(rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-rc\.{NUMBER})?", version)
    require(match, f"Expected X.Y.Z or X.Y.Z-rc.N, got {version!r}")
    major, minor, patch, rc = match.groups()
    return int(major), int(minor), int(patch), rc is None, int(rc or 0)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def package(manifest):
    return tomllib.loads(manifest)["package"]["version"]


def one(pattern, text, label):
    matches = re.findall(pattern, text, re.MULTILINE)
    require(len(matches) == 1, f"Expected one {label}")
    return matches[0]


@dataclass(frozen=True)
class Published:
    version: str
    revision: str
    hashes: dict

    @classmethod
    def parse(cls, installer, guide):
        version = one(r"^ +version=(\S+)$", installer, "installer version")
        version_key(version)
        revision = one(r"--source-digest ([0-9a-f]{40}|[0-9a-f]{64})\b", guide, "README source digest")
        pairs = re.findall(r"^ +target=(\S+)\n +expected=([0-9a-f]{64})$", installer, re.MULTILINE)
        require(len(pairs) == len(TARGETS) and set(dict(pairs)) == set(TARGETS),
                "Expected one installer checksum per native target")
        hashes = dict(pairs)
        require(len(set(hashes.values())) == len(TARGETS) and "0" * 64 not in hashes.values(),
                "Installer checksums must be distinct and nonzero")
        return cls(version, revision, hashes)

    def archives(self):
        return {f"rowdalf-{self.version}-{target}.tar.gz": sha for target, sha in self.hashes.items()}

    def check_guide(self, guide):
        release = f"https://github.com/{REPO}/releases"
        links = [f"{release}/tag/v{self.version}"]
        label = one(rf"\[([^\]]+)\]\({re.escape(links[0])}\)", guide, "README release label")
        require(label.strip("*") == f"v{self.version}", "README displays the wrong release version")
        links += [f"{release}/download/v{self.version}/{name}" for name in [*self.archives(), "SHA256SUMS"]]
        actual = re.findall(rf"\(({re.escape(release)}/(?:tag|download)/[^)]+)\)", guide)
        require(set(actual) == set(links), "README release links must match the published tag and both archives")
        location = f'$HOME/.local/opt/rowdalf/{self.version}'
        require(f'export ROWDALF_INSTALL="{location}"' in guide, "README installation path is stale")
        require(f'dest="{location}"' in read(".github/scripts/test-install.sh"), "Installer test path is stale")
        require(f"--signer-workflow {REPO}/.github/workflows/candidate.yml" in guide
                and "--source-ref refs/heads/main" in guide and "--deny-self-hosted-runners" in guide,
                "README needs the candidate workflow and source verification instructions")

    def check_archives(self, directory):
        expected = self.archives()
        lines = (directory / "SHA256SUMS").read_text().splitlines()
        require(sorted(lines) == sorted(f"{sha}  {name}" for name, sha in expected.items()),
                "SHA256SUMS must list exactly both pinned archives")
        for name, sha in expected.items():
            with (directory / name).open("rb") as stream:
                require(hashlib.file_digest(stream, "sha256").hexdigest() == sha, f"Digest mismatch for {name}")

    def check_tag(self):
        tag = f"refs/tags/v{self.version}"
        require(git("rev-parse", "--verify", tag + "^{commit}") == self.revision,
                "README source digest does not match the published Git tag")
        require(package(git("show", f"{tag}:Cargo.toml")) == self.version, "Tagged package version mismatch")


def check_notes(text, source, published):
    headings = re.findall(r"^## (.+)$", text, re.MULTILINE)
    require(headings[:1] == ["Unreleased"], "Keep an Unreleased section first in CHANGELOG.md")
    pending = source != published
    candidate = f"{source} — Candidate"
    require([h for h in headings if h.endswith(" — Candidate")] == ([candidate] if pending else []),
            "Keep one Candidate section for the pending source version only")
    if pending:
        require(headings[1] == candidate, "Put the candidate directly below Unreleased")
    heading = one(rf"^## {re.escape(published)} — (\d{{4}}-\d{{2}}-\d{{2}})$", text, "dated published entry")
    date.fromisoformat(heading)
    require(headings[1 + int(pending)] == f"{published} — {heading}", "Published changelog entry is out of order")
    for section in re.split(r"^## ", text, flags=re.MULTILINE)[2:3 + int(pending)]:
        require(re.search(r"^- \S", section, re.MULTILINE), "Each release needs changelog bullets")


def check_change(base, source, public):
    revision = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")

    def before(path):
        return git("show", f"{revision}:{path}")

    old = package(before("Cargo.toml"))
    installed = Published.parse(before("install.sh"), before("README.md"))
    if git("ls-tree", "--name-only", revision, "--", "CHANGELOG.md"):
        dated = r"^## .+ — \d{4}-\d{2}-\d{2}$"
        previous = set(re.findall(dated, before("CHANGELOG.md"), re.MULTILINE))
        current = set(re.findall(dated, read("CHANGELOG.md"), re.MULTILINE))
        require(previous <= current, "Preserve the dated release history in CHANGELOG.md")
    if source != old:
        require(version_key(source) > version_key(old), "Source version must increase")
        require(public == installed, "Prepare the source before moving the published installer")
        for path in ("README.md", SKILL):
            require(read(path).strip() != before(path).strip(), f"Update {path} for the new package")
    if public.version == installed.version:
        require(public == installed, "Do not change the hashes or revision of an existing release")
    else:
        require(source == old == public.version and version_key(old) > version_key(installed.version),
                "Promote only an already prepared source version")
        require(all(public.hashes[t] != installed.hashes[t] for t in TARGETS), "Replace both archive pins")
        require(subprocess.run(["git", "merge-base", "--is-ancestor", public.revision, revision]).returncode == 0,
                "The promoted tag must point to a reviewed commit on the base branch")


def check(base=None, candidate=False, archives=None):
    source = package(read("Cargo.toml"))
    packages = tomllib.loads(read("Cargo.lock"))["package"]
    locked = [p["version"] for p in packages if p["name"] == "rowdalf" and "source" not in p]
    require(locked == [source], "Refresh the root rowdalf entry in Cargo.lock")
    guide = read("README.md")
    public = Published.parse(read("install.sh"), guide)
    require(version_key(source) >= version_key(public.version), "Installer is ahead of the source package")
    public.check_guide(guide)
    check_notes(read("CHANGELOG.md"), source, public.version)
    if base:
        check_change(base, source, public)
    if candidate:
        require(source != public.version, "Prepare a new source version before staging")
        require(not git("tag", "--list", f"v{source}"), f"Tag v{source} already exists")
    if base or candidate or archives:
        public.check_tag()
    if archives:
        public.check_archives(archives)
    print(f"Release checks passed. Source {source}, published installer {public.version}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="compare the working tree with this Git revision")
    parser.add_argument("--candidate", action="store_true", help="require an unreleased, untagged version")
    parser.add_argument("--archives", type=Path, help="verify a directory of published archives and SHA256SUMS")
    try:
        check(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Release check failed. {error}\nSee docs/releasing.md.") from error
