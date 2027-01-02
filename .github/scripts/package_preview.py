"""Assemble a native preview from the locked checkout and exercise its installed files."""

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib

from check_package import check_package, require
from check_guide import archive_readme, check_demo
from check_study import check_study
from check_managed import check_managed
from check_organization import check_organization
from check_walkthrough import check_walkthrough


def digest(data):
    return hashlib.sha256(data).hexdigest()


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def notices(target):
    packages = json.loads(output("cargo", "metadata", "--format-version", "1", "--locked",
                                 "--offline", "--filter-platform", target))["packages"]
    locked = tomllib.loads(Path("Cargo.lock").read_text())["package"]
    expected = {(p["name"], p["version"]): p.get("checksum") for p in locked}
    sections = [
        "Third-party notices for Rowdalf\n\n"
        "This inventory includes build and test crates as well as runtime dependencies. "
        "Each component retains its upstream terms. SQLite is in the public domain "
        "(https://sqlite.org/copyright.html). The bundled liblzma library uses 0BSD.",
    ]
    for package in sorted(packages, key=lambda p: (p["name"], p["version"])):
        name, version = package["name"], package["version"]
        if name == "rowdalf":
            continue
        directory = Path(package["manifest_path"]).parent
        archive = directory.parents[2] / "cache" / directory.parent.name / (directory.name + ".crate")
        require(digest(archive.read_bytes()) == expected[name, version], "dependency checksum mismatch")
        sections.append(f"{'=' * 72}\n{name} {version} · {package['license']}\n{package['repository'] or ''}")
        paths = [p for p in directory.iterdir() if p.is_file() and
                 re.match(r"^(COPYING|LICEN[SC]E|NOTICE|COPYRIGHT)($|[.\-_ ])", p.name, re.I)]
        if not paths:
            paths = list((Path("third-party") / directory.name).glob("LICENSE*"))
        require(paths, f"missing license for {name} {version}")
        if name == "liblzma-sys":
            paths.append(directory / "xz" / "COPYING.0BSD")
        for path in sorted(paths):
            sections.append(path.name + "\n" + path.read_text(encoding="utf-8"))
    return ("\n\n".join(sections) + "\n").encode()


def check_native(binary, target):
    if target == "x86_64-unknown-linux-gnu":
        deps = output("readelf", "-d", binary)
        libraries = set(re.findall(r"Shared library: \[([^\]]+)\]", deps))
        require("libc.so.6" in libraries and libraries <= {
            "libc.so.6", "libgcc_s.so.1", "libm.so.6", "libpthread.so.0", "libdl.so.2",
            "librt.so.1", "ld-linux-x86-64.so.2"}, f"unexpected Linux linkage {libraries}")
        require("not found" not in output("ldd", binary), "missing shared library")
        print("Ubuntu runtime libraries", sorted(libraries))
    elif target == "aarch64-apple-darwin":
        require(output("lipo", "-archs", binary) == "arm64", "expected a thin arm64 executable")
        deps = output("otool", "-L", binary).splitlines()[1:]
        require(deps and all(line.strip().startswith(("/usr/lib/", "/System/Library/")) for line in deps),
                "non-system macOS library")
        subprocess.run(["codesign", "--verify", "--strict", binary], check=True)
        print("Experimental macOS build, ad hoc signed, no Apple notarization", deps)
    else:
        raise SystemExit("unsupported target")
    data = binary.read_bytes()
    for path in (Path.home(), Path.cwd()):
        require(os.fsencode(path) not in data, "build directory embedded in executable")


def assemble(build, target, destination):
    version = tomllib.loads(Path("Cargo.toml").read_text())["package"]["version"]
    name = f"rowdalf-{version}-{target}"
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / (name + ".tar.gz")
    rust = Path(output("rustc", "--print", "sysroot")) / "share/doc/rust"
    files = {
        "rowdalf": (build / "rowdalf").read_bytes(),
        "SKILL.md": Path("skills/rowdalf/SKILL.md").read_bytes(),
        "demo.py": Path("examples/demo.py").read_bytes(),
        "README.md": archive_readme(version, Path("README.md").read_text()).encode(),
        "CHANGELOG.md": Path("CHANGELOG.md").read_bytes(),
        "LICENSE": Path("LICENSE").read_bytes(),
        "THIRD-PARTY-NOTICES.txt": notices(target),
        "RUST-COPYRIGHT.html": (rust / "COPYRIGHT-library.html").read_bytes(),
    }
    for license_name in ("MIT", "Apache-2.0", "LLVM-exception"):
        key = f"licenses/{license_name}.txt"
        files[key] = (rust / key).read_bytes()
    with archive.open("xb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as writer:
            for key, content in files.items():
                member = tarfile.TarInfo(f"{name}/{key}")
                member.mode = 0o755 if key == "rowdalf" else 0o644
                member.size = len(content)
                writer.addfile(member, io.BytesIO(content))
    with tempfile.TemporaryDirectory() as scratch:
        with tarfile.open(archive) as reader:
            require(reader.getnames() == [f"{name}/{key}" for key in files], "unexpected archive members")
            require(all(m.isfile() for m in reader), "unexpected member type")
        subprocess.run(["tar", "-xzf", archive, "-C", scratch], check=True)
        install = Path(scratch) / name
        for key, content in files.items():
            require((install / key).read_bytes() == content, "installed bytes differ")
        check_native(install / "rowdalf", target)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            require(os.environ.get("BUILD_HOST") == "github-hosted", "use a disposable hosted runner")
            check_organization(install)
            check_walkthrough(install / "rowdalf")
            subprocess.run([sys.executable, install / "demo.py", "--create"], check=True, timeout=90)
            check_demo(install / "rowdalf", (install / "README.md").read_text())
            again = subprocess.run([sys.executable, install / "demo.py", "--create"],
                                   capture_output=True, text=True, timeout=15)
            require(again.returncode != 0 and "Refusing" in again.stderr, "demo overwrote an existing account")
            check_study(install / "rowdalf")
            check_managed(install / "rowdalf")
        else:
            print("Local packaging rehearsal only. Skipping account setup.")
    print(digest(archive.read_bytes()), archive.name)


if __name__ == "__main__":
    triple = sys.argv[1]
    build_dir = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / triple / "release"
    check_package(build_dir)
    assemble(build_dir, triple, Path(sys.argv[2]))
