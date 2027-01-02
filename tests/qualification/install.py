"""Stage a private synthetic installation. Never include issuers in a release."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fixtures import ROOT, generate


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def openssl(*args):
    return subprocess.check_output([os.environ.get("OPENSSL", "openssl"), *args])


def public_key(key):
    if not key.exists():
        openssl("genpkey", "-algorithm", "ed25519", "-out", key)
    der = openssl("pkey", "-in", key, "-pubout", "-outform", "DER")
    assert len(der) == 44 and der[:-32].hex() == "302a300506032b6570032100"
    return der[-32:].hex()


def sign(key, message):
    # OpenSSL needs a seekable message for one-shot Ed25519.
    with tempfile.NamedTemporaryFile(dir=key.parent) as fp:
        fp.write(message)
        fp.flush()
        return openssl("pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", fp.name).hex()


def build(work, *, native=True, release=False, comparison=False):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    os.umask(0o077)
    if work.is_relative_to(ROOT) or work.resolve() != work or comparison and not release:
        raise ValueError("Comparison requires a new private release installation")
    work.mkdir(mode=0o700, exist_ok=not comparison)
    if work.stat().st_mode & 0o077 or work.stat().st_uid != os.geteuid():
        raise ValueError("Use a private temporary directory outside the checkout")
    # Never pick up files dropped into an old control directory. Admit only
    # the output of this build's generators. Never enroll a supplied path.
    inputs = Path(tempfile.mkdtemp(dir=work, prefix="public-")) / "inputs"
    files = generate(inputs, native)
    keys = work / "private"
    keys.mkdir(exist_ok=True)
    if comparison:
        import casebook
        files.extend(casebook.generate(inputs, keys))
        book = dict(casebook.seal(inputs, keys), native=native)
    hashes = {str(p.relative_to(inputs)): digest(p) for p in sorted(files)}
    if comparison and set(book["later"].values()).intersection(hashes.values()):
        raise ValueError("Scoring input cannot be queried")
    issuer = public_key(keys / "supervisor.pem")
    reviewer = public_key(keys / "reviewer.pem")
    assert issuer != reviewer
    env = dict(os.environ, ROWDALF_PREFLIGHT_SUPERVISOR=issuer,
               ROWDALF_PREFLIGHT_REVIEWER=reviewer,
               ROWDALF_PREFLIGHT_INPUTS=",".join(sorted(set(hashes.values()))))
    for name in ("ROWDALF_ASSESSMENT_SUPERVISOR", "ROWDALF_ASSESSMENT_MEMBERS"):
        env.pop(name, None)
    if comparison:
        from worker import PROFILE
        session = public_key(keys / "assessment.pem")
        assert session not in (issuer, reviewer)
        selected = [hashes[name + "/adlb.json"] for pair in casebook.MEMBERS for name in pair]
        assert len(set(selected)) == 4
        book.update(assessment=session, profile=digest(PROFILE))
        env.update(ROWDALF_ASSESSMENT_SUPERVISOR=session,
                   ROWDALF_ASSESSMENT_MEMBERS=",".join(sorted(selected)))
    target = work / "build"
    target_dir = target / ("release" if release else "debug")
    command = ["cargo", "build", "--locked", "--offline", "--bin", "rowdalf",
               "--target-dir", target, "--features", "private-qualification"]
    if release:
        command.append("--release")
        env.update(LZMA_API_STATIC="1", RUSTFLAGS=f"--remap-path-prefix={Path.home()}=build-home "
                   f"--remap-path-prefix={ROOT}=source --remap-path-scope=all")
    subprocess.run(command, cwd=ROOT, env=env, check=True)
    install = work / "installed"
    install.mkdir(exist_ok=True)
    shutil.copy2(target_dir / "rowdalf", install / "rowdalf")
    shutil.copy2(ROOT / "skills/rowdalf/SKILL.md", install / "SKILL.md")
    materials = Path(__file__).resolve().with_name("materials")
    lessons = {}
    for syntax in ("sql", "pipeline"):
        folder = install / syntax
        folder.mkdir(exist_ok=True)
        help_text = (materials / (syntax + ".md")).read_bytes()
        (folder / "help.md").write_bytes(help_text)
        (folder / "SKILL.md").write_bytes((materials / "SKILL.md").read_bytes() + b"\n" + help_text)
        lessons[syntax] = {k: digest(folder / k) for k in ("help.md", "SKILL.md")}
    manifest = dict(revision=subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip(),
                    clean=not subprocess.check_output(["git","status","--porcelain"], cwd=ROOT),
                    release=release, inputs=hashes, lessons=lessons, fixture_root=str(inputs.relative_to(work)),
                    issuer=issuer, reviewer=reviewer,
                    binary=digest(install / "rowdalf"), skill=digest(install / "SKILL.md"))
    if comparison:
        manifest["comparison"] = book
    with (work / "manifest.json").open("x" if comparison else "w") as fp:
        fp.write(json.dumps(manifest, indent=2) + "\n")
    print("Installed private worker", manifest["binary"], "with", len(hashes), "synthetic inputs")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--json-only", action="store_true")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--comparison", action="store_true",
                        help="Generate fresh cases for a private, unlaunched comparison")
    args = parser.parse_args()
    build(args.destination.resolve(), native=not args.json_only, release=args.release,
          comparison=args.comparison)
