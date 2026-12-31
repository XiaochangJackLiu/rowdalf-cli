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
    lessons = []
    # Two public versions of a worked example, each with a protected twin.
    # Both versions have the same *individual* parameter and visit lists.
    # Only the associations differ. Neither is a held-out assignment.
    for case in ("lesson", "changed"):
        rows = base["rows"]
        if case == "changed":
            positions = {2: ("Week 4", 4), 4: ("Week 2", 2), 10: ("Week 10", 10)}
            rows = [row[:3] + list(positions[row[4]]) + row[5:] for row in rows]
        twin = [["copy-" + row[0], *row[1:5], None] for row in reversed(rows)]
        twin.extend([twin[0], twin[1]])
        for variant, cells in ((case, rows), (case + "_twin", twin)):
            folder = out / variant
            folder.mkdir()
            (folder / "adlb.json").write_text(json.dumps(dict(base, rows=cells, records=len(cells))))
            lessons.append(folder / "adlb.json")
    for variant, rows in cases["ADLB"].items():
        folder = out / variant
        folder.mkdir()
        target = folder / "adlb.json"
        target.write_text(json.dumps(dict(base, rows=rows, records=len(rows))))
        paths.append(target)
    # Native reader boundary, separate from the tiny blinded-practice inputs.
    # Every tuple has two distinct synthetic contributors. The last tuple
    # changes only the size limit, never the support requirement.
    for count in (10000, 10001):
        folder = out / f"bounds_{count}"
        folder.mkdir()
        rows = [[owner, f"P{i:05}", "Test", "V", 1, None]
                for i in reversed(range(count)) for owner in ("A", "B")]
        payload = json.dumps(dict(base, rows=rows, records=len(rows)), separators=(",", ":"))
        assert len(payload.encode()) <= 1 << 20
        (folder / "adlb.json").write_text(payload)
    # A new, schema-bound analysis flag. The private-domain pair differs
    # only in the final cell. Reading just a prefix would accept both.
    for variant, kind, flags in (
        ("eligible", "string", ["Y", "N", "Y", "Y", "N", "Y", "Y"]),
        ("nonconforming", "string", ["Y", "N", "Y", "Y", "N", "Y", "Z"]),
        ("wrong_type", "integer", [1, 0, 1, 1, 0, 1, 1]),
        ("missing", "string", ["Y", "N", "Y", "Y", "N", "Y", None]),
        ("all_missing", "string", [None] * 7),
    ):
        folder = out / ("flag_" + variant)
        folder.mkdir()
        columns = base["columns"] + [dict(itemOID="IT.ADLB.ANL03FL", name="ANL03FL",
                                           label="Analysis Flag 03", dataType=kind)]
        rows = [row + [flag] for row, flag in zip(base["rows"], flags, strict=True)]
        target = folder / "adlb.json"
        target.write_text(json.dumps(dict(base, rows=rows, columns=columns)))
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
        subprocess.run(["node", FIXTURES / "query/generate-rds.cjs", *paths, *lessons], check=True)
    return list(out.glob("*/*"))


if __name__ == "__main__":
    print(len(generate(Path(sys.argv[1]).resolve())), "synthetic members")
