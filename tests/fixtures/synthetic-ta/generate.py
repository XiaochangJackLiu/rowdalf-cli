import csv
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
FIELDS = [
    ("STUDYID", "Study Identifier"), ("DOMAIN", "Domain Abbreviation"),
    ("ARMCD", "Planned Arm Code"), ("ARM", "Description of Planned Arm"),
]
ROWS = [["SYNTH", "TA", "01", "Design A"], ["SYNTH", "TA", "02", "Design B"]]


def write():
    names = [name for name, label in FIELDS]
    schema = pa.schema([pa.field(name, pa.string(), metadata={"label": label})
                        for name, label in FIELDS])
    records = [dict(zip(names, row)) for row in ROWS]
    pq.write_table(pa.Table.from_pylist(records, schema=schema), ROOT / "ta.parquet",
                   compression="NONE")
    with (ROOT / "ta.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerows([names, *ROWS])
    metadata = {
        "datasetJSONCreationDateTime": "2024-01-01T00:00:00",
        "datasetJSONVersion": "1.1.0", "itemGroupOID": "IG.TA",
        "records": len(ROWS), "name": "TA", "label": "Synthetic trial arms",
        "columns": [{"itemOID": f"IT.TA.{name}", "name": name, "label": label,
                     "dataType": "string", "length": max(len(row[i]) for row in ROWS)}
                    for i, (name, label) in enumerate(FIELDS)],
    }
    (ROOT / "ta.json").write_text(json.dumps({**metadata, "rows": ROWS}, indent=2) + "\n")
    (ROOT / "ta.ndjson").write_text("".join(json.dumps(line) + "\n" for line in [metadata, *ROWS]))


if __name__ == "__main__":
    write()
