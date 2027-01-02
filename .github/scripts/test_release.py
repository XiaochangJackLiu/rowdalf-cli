"""Rehearse a source bump, staging and publication without mutating the checkout."""

from contextlib import chdir, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from check_guide import archive_readme, check_demo
from check_release import REPO, SKILL, TARGETS, check, git, read, version_key


OLD, NEW = "0.1.0-rc.9", "0.1.0-rc.10"
INSTALL_TEST = ".github/scripts/test-install.sh"


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit():
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "--no-gpg-sign",
        "-m", "synthetic release")
    return git("rev-parse", "HEAD")


def source(version):
    write("Cargo.toml", f'[package]\nname="rowdalf"\nversion="{version}"\n')
    write("Cargo.lock", f'[[package]]\nname="rowdalf"\nversion="{version}"\n')


def publish(version, revision):
    location = f'$HOME/.local/opt/rowdalf/{version}'
    release = f"https://github.com/{REPO}/releases"
    installer = f"    version={version}\n"
    links = [f"{release}/tag/v{version}", f"{release}/download/v{version}/SHA256SUMS"]
    sums = []
    for target in TARGETS:
        name = f"rowdalf-{version}-{target}.tar.gz"
        links.append(f"{release}/download/v{version}/{name}")
        sha = hashlib.sha256(name.encode()).hexdigest()
        installer += f"    target={target}\n    expected={sha}\n"
        write(f"downloads/{name}", name)
        sums.append(f"{sha}  {name}\n")
    write("downloads/SHA256SUMS", "".join(sums))
    write("install.sh", installer)
    write(INSTALL_TEST, f'dest="{location}"\n')
    write("README.md", "\n".join(f"[v{version}]({url})" for url in links)
          + f'\nexport ROWDALF_INSTALL="{location}"\n--source-digest {revision}'
          + f"\n--signer-workflow {REPO}/.github/workflows/candidate.yml"
          + "\n--source-ref refs/heads/main --deny-self-hosted-runners\n")
    history = ""
    if Path("CHANGELOG.md").exists():
        history = read("CHANGELOG.md").split(f"## {OLD} — ", 1)[1]
        history = f"\n## {OLD} — {history}"
    write("CHANGELOG.md", f"## Unreleased\n\n## {version} — 2026-12-20\n\n- Release changes\n{history}")


class VersionTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(folder))
        self.enterContext(redirect_stdout(io.StringIO()))
        git("init", "-q")
        source(OLD)
        self.tagged = commit()
        git("tag", f"v{OLD}")
        publish(OLD, self.tagged)
        write(SKILL, "Use the packaged CLI.\n")
        self.base = commit()

    def prepare(self):
        source(NEW)
        write("CHANGELOG.md", read("CHANGELOG.md").replace(
            "## Unreleased", f"## Unreleased\n\n## {NEW} — Candidate\n\n- New commands"))
        for path in ("README.md", SKILL):
            write(path, read(path) + "\nExplain new commands.\n")

    def test_full_sequence(self):
        check(self.base, archives=Path("downloads"))
        self.prepare()
        check(self.base, candidate=True)
        prepared = commit()
        git("tag", f"v{NEW}")
        publish(NEW, prepared)
        check(prepared, archives=Path("downloads"))

    def test_numeric_order_and_stable(self):
        self.assertLess(version_key(OLD), version_key(NEW))
        self.assertLess(version_key(NEW), version_key("0.1.0"))
        self.assertLess(version_key("0.1.0"), version_key("0.1.1-rc.1"))
        for bad in ("v0.1.0", "0.1.0-rc.01", "0.01.0", "0.0.0-rc.2+private"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                version_key(bad)

    def test_preserve_release_history(self):
        self.prepare()
        prepared = commit()
        git("tag", f"v{NEW}")
        publish(NEW, prepared)
        write("CHANGELOG.md", read("CHANGELOG.md").split(f"## {OLD} — ")[0])
        with self.assertRaisesRegex(ValueError, "dated release history"):
            check(prepared)

    def test_unprepared_or_used_version_cannot_stage(self):
        with self.assertRaisesRegex(ValueError, "new source"):
            check(candidate=True)
        self.prepare()
        git("tag", f"v{NEW}")
        with self.assertRaisesRegex(ValueError, "already exists"):
            check(candidate=True)

    def test_missing_bump_edits(self):
        self.prepare()
        for path, issue in [("Cargo.lock", "Cargo.lock"), ("CHANGELOG.md", "Candidate"),
                            ("README.md", "README.md"), (SKILL, "SKILL.md")]:
            changed = read(path)
            write(path, git("show", f"{self.base}:{path}"))
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, issue):
                check(self.base)
            write(path, changed)

    def test_premature_installer_change(self):
        self.prepare()
        publish(NEW, self.tagged)
        with self.assertRaisesRegex(ValueError, "Prepare the source"):
            check(self.base)

    def test_published_bytes_are_immutable(self):
        for path, old, new in [("README.md", self.tagged, "a" * len(self.tagged)),
                               ("install.sh", "expected=", "expected=" + "a" * 64 + "\n    # ")]:
            original = read(path)
            write(path, original.replace(old, new, 1))
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "existing release"):
                check(self.base)
            write(path, original)

    def test_stale_publication_details(self):
        for path, old, new in [("README.md", TARGETS[0], "wrong"), ("README.md", "opt/", "bin/"),
                               ("README.md", f"[v{OLD}]", "[v0.0.1]"), (INSTALL_TEST, OLD, NEW),
                               ("CHANGELOG.md", "2026-12-20", "2026-13-77"),
                               ("CHANGELOG.md", "- Release changes", "")]:
            original = read(path)
            write(path, original.replace(old, new))
            with self.subTest(path=path, old=old), self.assertRaises(ValueError):
                check(self.base)
            write(path, original)

    def test_unrelated_tag(self):
        write("README.md", read("README.md").replace(self.tagged, self.base))
        with self.assertRaisesRegex(ValueError, "Git tag"):
            check(archives=Path("downloads"))

    def test_corrupt_downloads(self):
        folder = Path("downloads")
        for path in folder.iterdir():
            original = path.read_bytes()
            path.write_bytes(original + b"corruption")
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                check(archives=folder)
            path.write_bytes(original)


class GuideTests(unittest.TestCase):
    def test_use_packaged_cli_and_literal_requests(self):
        guide = archive_readme(NEW, read("README.md"))
        self.assertIn(f"Rowdalf CLI {NEW}", guide)
        self.assertNotIn("install.sh", guide)
        self.assertNotIn("## For developers", guide)
        replies = [
            {"kind": "discovery", "datasets": ["TA"]},
            {"kind": "handle", "handle": "ed146f5f-bbe3-4cc8-8002-c0d59954cddf"},
            {"kind": "exposure", "columns": ["ARM"], "rows": [["Design A"]]},
        ]
        with patch("check_guide.subprocess.run", side_effect=[
            subprocess.CompletedProcess([], 0, json.dumps({"version": 1, "result": body}), "")
            for body in replies
        ]) as run:
            check_demo("rowdalf", guide)
        for call in run.call_args_list:
            self.assertEqual(call.args[0], ["rowdalf", "--workspace", "demo"])
            self.assertEqual(json.loads(call.kwargs["input"])["version"], 1)


if __name__ == "__main__":
    unittest.main()
