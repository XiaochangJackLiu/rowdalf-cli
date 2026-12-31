# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = [
#     "datafusion==52.3.0",
#     "duckdb==1.4.4",
#     "polars==2.2.0",
#     "pyarrow==27.0.0",
# ]
# ///
"""Optional synthetic comparison. Run with uv run --python 3.13 tests/engine_comparison.py."""

import datafusion as df
import duckdb
import polars as pl
import pyarrow as pa

# All statements and data are constants. No files, user queries or study inputs.
SUBJECTS = [
    ("A", "01", "Drug", "Y"),
    ("A", "1", "Placebo", "Y"),
    ("A", "02", "Other", "N"),
    ("B", "01", "Other", "Y"),
]
EVENTS = [
    ("A", "01", "Cardiac", "Y"),
    ("A", "01", "Cardiac", "Y"),
    ("A", "1", "Respiratory", "Y"),
    ("A", "02", "Skin", "Y"),
    ("A", "1", "Skin", "N"),
]
KEYS = ["studyid", "usubjid"]
PAIRS = ["trt01a", "aebodsys"]
EXPECTED = [("Drug", "Cardiac"), ("Placebo", "Respiratory")]
JOIN = """
FROM adsl AS s INNER JOIN adae AS e
  ON s.studyid = e.studyid AND s.usubjid = e.usubjid
WHERE s.saffl = 'Y' AND e.trtemfl = 'Y'
"""
DISTINCT = "SELECT DISTINCT s.trt01a, e.aebodsys " + JOIN + " ORDER BY trt01a, aebodsys"
COUNT = "SELECT COUNT(*) " + JOIN


def compare_sql(engine, run, count):
    assert run(DISTINCT) == EXPECTED, engine
    assert run(COUNT) == [(count,)], engine
    # Diagnostic only. No such incomplete key is proposed for a real query.
    incomplete = COUNT.replace("s.studyid = e.studyid AND ", "")
    assert run(incomplete) == [(count + 2,)], engine


def fusion_rows(plan):
    return [tuple(row.values()) for batch in plan.collect() for row in batch.to_pylist()]


def check_fusion_plan(fusion, count):
    joined = (
        fusion.table("adsl")
        .join(fusion.table("adae"), on=KEYS)
        .filter((df.col("saffl") == df.lit("Y")) & (df.col("trtemfl") == df.lit("Y")))
        .select(*PAIRS)
    )
    assert joined.count() == count
    ordered = joined.distinct().sort(*(df.col(key).sort() for key in PAIRS))
    assert fusion_rows(ordered) == EXPECTED


def lazy_join(frames):
    return (
        frames["adsl"]
        .join(frames["adae"], on=KEYS, how="inner", validate="1:m", nulls_equal=False)
        .filter((pl.col("saffl") == "Y") & (pl.col("trtemfl") == "Y"))
        .select(PAIRS)
    )


def exercise(subjects, events, count, duplicate=False):
    tables = {
        "adsl": pa.table(dict(zip(KEYS + ["trt01a", "saffl"], zip(*subjects)))),
        "adae": pa.table(dict(zip(KEYS + ["aebodsys", "trtemfl"], zip(*events)))),
    }
    fusion = df.SessionContext()
    frames = {}
    with duckdb.connect(":memory:") as db:
        for name, table in tables.items():
            db.register(name, table)
            fusion.register_record_batches(name, [table.to_batches()])
            frames[name] = pl.from_arrow(table).lazy()
        ctx = pl.SQLContext(frames)
        compare_sql("DuckDB", lambda q: db.execute(q).fetchall(), count)
        compare_sql("Polars", lambda q: ctx.execute(q).collect().rows(), count)
        compare_sql("DataFusion", lambda q: fusion_rows(fusion.sql(q)), count)
        check_fusion_plan(fusion, count)

    plan = lazy_join(frames)
    if duplicate:
        try:
            plan.collect()
        except pl.exceptions.ComputeError as exc:
            if "1:m" not in str(exc):
                raise
        else:
            raise AssertionError("duplicate subject passed the declared uniqueness check")
    else:
        assert plan.collect().height == count
        assert plan.unique().sort(PAIRS).collect().rows() == EXPECTED


def compare_code_types():
    codes = pa.table({"code": ["01", "1", None]})
    fusion = df.SessionContext()
    fusion.register_record_batches("codes", [codes.to_batches()])
    frame = pl.from_arrow(codes).lazy()
    ctx = pl.SQLContext({"codes": frame})
    query = "SELECT code FROM codes WHERE code = 1 ORDER BY code"
    quoted = query.replace("= 1", "= '1'")
    # Characterize the pinned engines. Rowdalf must reject the unquoted number.
    with duckdb.connect(":memory:") as db:
        db.register("codes", codes)
        assert db.execute(query).fetchall() == [("01",), ("1",)]
        assert db.execute(quoted).fetchall() == [("1",)]
    for sql in (query, quoted):
        assert fusion_rows(fusion.sql(sql)) == [("1",)]
        assert ctx.execute(sql).collect().rows() == [("1",)]
    assert frame.filter(pl.col("code") == "1").collect().rows() == [("1",)]
    try:
        frame.filter(pl.col("code") == 1).collect()
    except pl.exceptions.ComputeError:
        pass
    else:
        raise AssertionError("Polars comparison behavior changed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O to check assertions")
    compare_code_types()
    for step in (1, -1):
        s, e = SUBJECTS[::step], EVENTS[::step]
        exercise(s, e, 3)
        exercise(s + [SUBJECTS[0]], e, 5, duplicate=True)
        exercise(s + [("A", None, "Other", "Y")], e + [("A", None, "Skin", "Y")], 3)
        exercise(s, e + [("A", "99", "Skin", "Y")], 3)
    print("Synthetic joins and code comparisons passed for all three candidates.")
