"""Check pinned CDISC Dataset-JSON 1.1 documents and matching XPT files."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

REVISION = "c144515c19c56a4f75d8d492f05884d70199fff0"
BASE = f"https://raw.githubusercontent.com/cdisc-org/DataExchange-DatasetJson/{REVISION}/examples"
MANIFEST = "367aab62a1a4b35dd9cbe5fa0dda50967f87b95f7f2d9eeaa7fc12079ea783b2"


def prepare(target, cache):
    hashes = {}
    for study, names in (("sdtm", ["dm", "ae", "ta"]), ("adam", ["adsl", "adae"])):
        for name in names:
            for suffix in ("json", "xpt"):
                filename = f"{name}.{suffix}"
                path = target / filename
                if cache is None:
                    subprocess.run(
                        ["curl", "-qfsSL", "--proto", "=https", "--retry", "2", "--max-time",
                         "120", "--max-filesize", "1000000", "-o", path, f"{BASE}/{study}/{filename}"],
                        check=True,
                    )
                else:
                    path.write_bytes((cache / filename).read_bytes())
                hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = "".join(f"{key} {hashes[key]}\n" for key in sorted(hashes))
    if hashlib.sha256(manifest.encode()).hexdigest() != MANIFEST:
        raise ValueError("Unexpected CDISC file inventory or contents")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true", help="Fetch ten pinned public files")
    source.add_argument("--cache", type=Path, help="Directory with matching .json and .xpt files")
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("This test uses the Unix workspace implementation.")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp).resolve()
        prepare(target, args.cache)
        subprocess.run(
            ["cargo", "test", "--locked", "--offline", "--lib",
             "gateway::tests::metadata::cdisc_pairs", "--", "--ignored", "--exact", "--nocapture"],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, ROWDALF_FIXTURES=str(target)),
            check=True,
        )
        if not (target / "completed").exists():
            raise RuntimeError("The CDISC test did not run to completion.")


if __name__ == "__main__":
    main()
