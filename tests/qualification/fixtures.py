"""Build temporary, public synthetic test replicas. No arbitrary input files."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures"
FORMATS = ("json", "rds", "sas7bdat", "v5.xpt", "v8.xpt")


def oracle(*arguments):
    return json.loads(subprocess.check_output([
        sys.executable, "-IB", ROOT / "tests/query_oracle/oracle.py", *arguments
    ]))


def event_cases():
    return json.loads(subprocess.check_output([
        sys.executable, "-IB", ROOT / "tests/query_oracle/adae.py", "requests"
    ]))


def generate(out, native=True):
    out.mkdir(mode=0o700)
    cases = oracle("requests")
    base = json.loads((FIXTURES / "query/adlb.json").read_bytes())
    assert [c["name"] for c in base["columns"]] == cases["ADLB_columns"]
    paths = []
    for variant, rows in cases["ADLB"].items():
        folder = out / variant
        folder.mkdir()
        target = folder / "adlb.json"
        target.write_text(json.dumps(dict(base, rows=rows, records=len(rows))))
        paths.append(target)
    events = event_cases()
    base = json.loads((FIXTURES / "query/adae.json").read_bytes())
    assert [c["name"] for c in base["columns"]] == events["ADAE_columns"]
    for variant, rows in events["ADAE"].items():
        folder = out / ("events_" + variant)
        folder.mkdir()
        target = folder / "adae.json"
        target.write_text(json.dumps(dict(base, rows=rows, records=len(rows))))
        paths.append(target)
    for member in ["adlb", "adae"]:
        dest = out / ("public_" + member)
        dest.mkdir()
        for suffix in FORMATS:
            source = FIXTURES / "query" / f"{member}.{suffix}"
            shutil.copyfile(source, dest / source.name)
    if native:
        subprocess.run([sys.executable, "-B", FIXTURES / "synthetic-sas/generate.py",
                        os.environ["READSTAT_WRITER"], *paths], check=True)
        subprocess.run(["node", FIXTURES / "query/generate-rds.cjs", *paths], check=True)
    return list(out.glob("*/*"))


if __name__ == "__main__":
    print(len(generate(Path(sys.argv[1]).resolve())), "synthetic members")
