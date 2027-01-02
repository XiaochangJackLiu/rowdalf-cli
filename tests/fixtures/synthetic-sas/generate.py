import csv
import ctypes as c
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LABELS = {
    "STUDYID": "Study Identifier", "DOMAIN": "Domain Abbreviation",
    "ARMCD": "Planned Arm Code", "ARM": "Description of Planned Arm",
    "USUBJID": "Unique Subject Identifier",
    "RFXSTDTC": "Date/Time of First Study Treatment",
}
WRITE = c.CFUNCTYPE(c.c_ssize_t, c.c_void_p, c.c_size_t, c.c_void_p)


def bind(lib, name, result, *args):
    fn = getattr(lib, "readstat_" + name)
    fn.restype, fn.argtypes = result, args
    return fn


def generate(lib, source, fmt):
    ptr, string = c.c_void_p, c.c_char_p
    labels, numeric = LABELS, set()
    if source.suffix == ".json":
        data = json.loads(source.read_text())
        labels = {col["name"]: col["label"] for col in data["columns"]}
        numeric = {col["name"] for col in data["columns"] if col["dataType"] in ("integer", "double")}
        table = [dict(zip(labels, row, strict=True)) for row in data["rows"]]
        target = source.with_suffix("." + fmt)
    else:
        with source.open(newline="") as f:
            table = list(csv.DictReader(f))
        target = Path(__file__).parent / f"{source.stem}.{fmt}"
    writer = bind(lib, "writer_init", ptr)()
    if not writer:
        raise MemoryError("Cannot initialize ReadStat writer")

    def check(name, signature, *args):
        code = bind(lib, name, c.c_int, ptr, *signature)(writer, *args)
        if code:
            raise ValueError(f"ReadStat {name} failed with code {code}")

    try:
        with target.open("wb") as out:
            @WRITE
            def emit(data, size, ctx):
                try:
                    return out.write(c.string_at(data, size))
                except OSError:
                    return -1

            check("set_data_writer", [WRITE], emit)
            check("writer_set_file_timestamp", [c.c_long], 946684800)
            check("writer_set_table_name", [string], source.stem.upper().encode())
            columns = {}
            for name in table[0]:
                width = 8 if name in numeric else max(1, max(len((row[name] or '').encode()) for row in table))
                var = bind(lib, "add_variable", ptr, ptr, string, c.c_int, c.c_size_t)(
                    writer, name.encode(), 5 if name in numeric else 0, width)
                if not var:
                    raise ValueError(f"Cannot create {name}")
                bind(lib, "variable_set_label", None, ptr, string)(var, labels[name].encode())
                columns[name] = var
            if fmt.endswith(".xpt"):
                check("writer_set_file_format_version", [c.c_uint8], int(fmt[1]))
                begin = "begin_writing_xport"
            else:
                begin = "begin_writing_sas7bdat"
            check(begin, [ptr, c.c_long], None, len(table))
            for row in table:
                check("begin_row", [])
                for name, value in row.items():
                    if value is None:
                        check("insert_missing_value", [ptr], columns[name])
                    elif name in numeric:
                        check("insert_double_value", [ptr, c.c_double], columns[name], value)
                    else:
                        check("insert_string_value", [ptr, string], columns[name], value.encode())
                check("end_row", [])
            check("end_writing", [])
    finally:
        bind(lib, "writer_free", None, ptr)(writer)


if __name__ == "__main__":
    os.environ["TZ"] = "UTC"
    time.tzset()
    library = c.CDLL(sys.argv[1])
    for src in sys.argv[2:] or ("synthetic-ta/ta.csv", "synthetic-study/dm.csv"):
        for fmt in ("sas7bdat", "v5.xpt", "v8.xpt"):
            generate(library, ROOT / src, fmt)
