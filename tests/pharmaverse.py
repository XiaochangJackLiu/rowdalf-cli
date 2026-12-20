"""Run the Unix gateway test with pinned Pharmaverse R workspaces outside the checkout."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

# Pin the R workspace bytes, independent of GitHub's compression and tar metadata.
SOURCES = {
    "sdtm": (
        "0357d9c44f22d2665db2c746fc7aa13b01be736b",
        "6345ae2c7168e3c25cafbaf80045e06a43a8a44b68949c883d9d412ed09beb17",
    ),
    "adam": (
        "c7d3881173b01504286cf6784622420401ddaa41",
        "e870225c7e002287971c3cda1720c68b2e7dc3509a5a306558753350283ccb22",
    ),
}


def prepare(kind, target, archives):
    revision, expected = SOURCES[kind]
    repo = "pharmaverse" + kind
    archive = (archives or target) / (repo + ".tar.gz")
    if archives is None:
        url = f"https://codeload.github.com/pharmaverse/{repo}/tar.gz/{revision}"
        subprocess.run(
            ["curl", "-qfsSL", "--proto", "=https", "--retry", "2", "--max-time",
             "240", "--max-filesize", "80000000", "-o", archive, url],
            check=True,
        )

    prefix = f"{repo}-{revision}/data/"
    hashes = {}
    total = 0
    with tarfile.open(archive, "r:gz") as source:
        for entry in source:
            if not entry.name.startswith(prefix):
                continue
            filename = entry.name[len(prefix):]
            if not re.fullmatch(r"[a-zA-Z0-9_]+\.rda", filename):
                continue
            total += entry.size
            if (not entry.isfile() or filename in hashes or
                    entry.size > 80_000_000 or total > 300_000_000):
                raise ValueError(f"Unexpected archive entry for {repo}")
            data = source.extractfile(entry).read()
            hashes[filename] = hashlib.sha256(data).hexdigest()
            (target / f"{kind}_{filename}").write_bytes(data)

    manifest = "".join(f"{key} {hashes[key]}\n" for key in sorted(hashes))
    if hashlib.sha256(manifest.encode()).hexdigest() != expected:
        raise ValueError(f"R workspace inventory or contents changed for {repo} at {revision}")
    print(f"{repo}: {len(hashes)} R workspaces verified", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true", help="Fetch the two pinned archives")
    source.add_argument("--archives", type=Path, help="Directory with pharmaverse{adam,sdtm}.tar.gz")
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("This test uses the Unix workspace implementation.")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp).resolve()
        for kind in SOURCES:
            prepare(kind, target, args.archives)
        # Run R only after checking both pinned inventories. No packages needed.
        script = Path(__file__).resolve().with_suffix(".R")
        subprocess.run(["Rscript", "--vanilla", script], cwd=target, check=True)
        subprocess.run(
            ["cargo", "test", "--locked", "--offline", "--lib",
             "gateway::tests::metadata::pharmaverse_rds", "--", "--ignored", "--exact", "--nocapture"],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, ROWDALF_FIXTURES=str(target)),
            check=True,
        )
        if not (target / "completed").exists():
            raise RuntimeError("The Pharmaverse test did not run to completion.")


if __name__ == "__main__":
    main()
