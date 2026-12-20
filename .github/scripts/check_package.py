"""Exercise a temporary two-file package on a clean native CI runner."""

import hashlib
import io
import json
import os
from pathlib import Path
import platform
import pwd
import subprocess
import sys
import tarfile
import tempfile


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def exercise(command, status, expected):
    request = b'{"version":1,"command":{"op":"discover"}}\n'
    result = subprocess.run(command, input=request, capture_output=True, timeout=30)
    require(result.returncode == status and not result.stderr, "unexpected process result")
    require(json.loads(result.stdout) == expected, "unexpected discovery response")


def check_package(build):
    home = Path(pwd.getpwuid(os.geteuid()).pw_dir)
    require(not os.path.lexists(home / ".rowdalf"), "use a clean account without a Rowdalf workspace")
    sources = {"rowdalf": build / "rowdalf", "SKILL.md": Path("skills/rowdalf/SKILL.md")}
    modes = {"rowdalf": 0o755, "SKILL.md": 0o644}
    formats = {("Linux", "x86_64"): ("ELF 64-bit", "x86-64"),
               ("Darwin", "arm64"): ("Mach-O 64-bit", "arm64")}
    native = formats.get((platform.system(), platform.machine()))
    require(native, "unsupported runner")
    description = subprocess.check_output(["file", "-b", sources["rowdalf"]], text=True)
    require(all(word in description for word in native), "unexpected executable architecture")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        archive = root / "rowdalf.tar.gz"
        with tarfile.open(archive, "w:gz") as writer:
            for name, path in sources.items():
                require(path.is_file() and not path.is_symlink(), "invalid package input")
                data = path.read_bytes()
                info = tarfile.TarInfo(name)
                info.mode, info.size = modes[name], len(data)
                writer.addfile(info, io.BytesIO(data))

        with tarfile.open(archive, "r:gz") as reader:
            require(reader.getnames() == list(sources), "incorrect package members")
            for member in reader:
                require(member.isfile() and member.mode == modes[member.name], "incorrect member type or permissions")
                path = root / member.name
                path.write_bytes(reader.extractfile(member).read())
                path.chmod(member.mode)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                require(digest == hashlib.sha256(sources[member.name].read_bytes()).hexdigest(), "content mismatch")
                print(digest, member.name)

        exercise([root / "rowdalf", "--workspace", "synthetic"], 3, {"version": 1, "error": "denied"})
        exercise([build / "rowdalf-probe", "contract", "--synthetic-catalog"], 0,
                 {"version": 1, "result": {"kind": "discovery", "datasets": ["demo/TA"]}})
        print("Unconfigured workspace denied. Synthetic discovery passed.")


if __name__ == "__main__":
    check_package(Path(sys.argv[1]))
