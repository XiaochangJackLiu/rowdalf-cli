"""Run the Unix gateway test with pinned public CSV fixtures outside the checkout."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

# Pin the CSV bytes, independent of GitHub's compression and tar metadata.
SOURCES = {
    "sdtm": (
        "0357d9c44f22d2665db2c746fc7aa13b01be736b",
        "e668734648ca76e46a5f9a0d89bd6b19fe11e3098594d9d5a28c97db258da576",
    ),
    "adam": (
        "c7d3881173b01504286cf6784622420401ddaa41",
        "c903d420750e89cb64020fcdb027ee958a6845cf3b8a6eec344b4de8deef0570",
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

    prefix = f"{repo}-{revision}/inst/extdata/"
    hashes = {}
    cases = []
    total = 0
    with tarfile.open(archive, "r:gz") as source:
        for entry in source:
            if not entry.name.startswith(prefix):
                continue
            filename = entry.name[len(prefix):]
            if not re.fullmatch(r"[a-z0-9_]+\.csv", filename):
                continue
            total += entry.size
            if (not entry.isfile() or filename in hashes or
                    entry.size > 80_000_000 or total > 300_000_000):
                raise ValueError(f"Unexpected archive entry for {repo}")
            data = source.extractfile(entry).read()
            hashes[filename] = hashlib.sha256(data).hexdigest()
            name = f"{kind.upper()}_{Path(filename).stem}"
            (target / (name + ".csv")).write_bytes(data)
            # Compare the gateway's field order to an independent header reader.
            header = data.split(b"\n", 1)[0].decode("utf-8-sig")
            columns = next(csv.reader([header]))
            try:
                data.decode("utf-8")
                utf8 = True
            except UnicodeDecodeError:
                utf8 = False
            if utf8 != (name != "SDTM_ts"):
                raise ValueError(f"Unexpected UTF-8 status for {name}")
            cases.append(dict(name=name, columns=columns))

    manifest = "".join(f"{key} {hashes[key]}\n" for key in sorted(hashes))
    if hashlib.sha256(manifest.encode()).hexdigest() != expected:
        raise ValueError(f"CSV inventory or contents changed for {repo} at {revision}")
    print(f"{repo}: {len(cases)} files, {sum(len(c['columns']) for c in cases)} fields", flush=True)
    return cases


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
        cases = [case for kind in SOURCES for case in prepare(kind, target, args.archives)]
        (target / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        subprocess.run(
            ["cargo", "test", "--locked", "--offline", "--lib",
             "gateway::tests::metadata::pharmaverse_csv", "--", "--ignored", "--exact", "--nocapture"],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, ROWDALF_PHARMAVERSE=str(target)),
            check=True,
        )
        if not (target / "completed").exists():
            raise RuntimeError("The Pharmaverse test did not run to completion.")


if __name__ == "__main__":
    main()
