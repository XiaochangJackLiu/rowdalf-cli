"""Build the command for a private synthetic comparison worker on macOS."""
from pathlib import Path

from install import sha

PROFILE = Path(__file__).with_name("worker.sb")


def sandbox(binary, root, workspace, expected):
    assert root.resolve(strict=True) == root and workspace.parent.parent == root
    profile = PROFILE.read_bytes()
    assert sha(profile) == expected
    # Resolve an absolute path without making siblings readable. Never put
    # caller text into the profile language. Only the indices are generated.
    params = dict(WORKER=binary, ACCOUNT=root, GLOBAL=root / "state",
                  HISTORY=workspace / "state", AUDIT=root / "audit")
    parts = []
    for i, parent in enumerate(root.parents):
        params[f"ANCESTOR{i}"] = parent
        parts.append(f'(literal (param "ANCESTOR{i}"))')
    text = profile.decode("ascii") + '\n(allow file-read-metadata ' + " ".join(parts) + ')\n'
    args = ["/usr/bin/sandbox-exec"]
    for name, value in params.items():
        args.extend(("-D", f"{name}={value}"))
    return [*args, "-p", text]
