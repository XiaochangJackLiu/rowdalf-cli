//! Compiled only by run.py in an isolated copy of the source tree.
//! A fixed typed plan, no request parser, no data path or SQL from stdin.
use super::{
    Error,
    query::Cell,
    source::{Binding, Format},
};
use std::{env, path::Path};

type Row = (String, String, i64);
type Pair = (i64, String);
const LIMIT: usize = 10_000;
type Outcome = Result<Vec<Pair>, Box<dyn std::error::Error>>;

#[cfg(not(any(feature = "fusion", feature = "lazy", feature = "duck")))]
fn execute(data: &[Row], code: &str) -> Outcome {
    let mut tuples = std::collections::BTreeSet::new();
    for (key, label, number) in data {
        if key == code {
            tuples.insert((*number, label.clone()));
            if tuples.len() > LIMIT {
                break;
            }
        }
    }
    Ok(tuples.into_iter().collect())
}

#[cfg(feature = "fusion")]
fn execute(data: &[Row], code: &str) -> Outcome {
    use arrow_array::{ArrayRef, Int64Array, RecordBatch, StringArray};
    use datafusion::{
        execution::{
            disk_manager::{DiskManagerBuilder, DiskManagerMode},
            runtime_env::RuntimeEnvBuilder,
        },
        prelude::*,
    };
    use std::sync::Arc;
    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()?;
    runtime.block_on(async {
        let disk = DiskManagerBuilder::default().with_mode(DiskManagerMode::Disabled);
        let env = RuntimeEnvBuilder::new()
            .with_disk_manager_builder(disk)
            .with_memory_limit(128 * 1024 * 1024, 1.0)
            .build_arc()?;
        let ctx =
            SessionContext::new_with_config_rt(SessionConfig::new().with_target_partitions(1), env);
        let batch = RecordBatch::try_from_iter([
            (
                "code",
                Arc::new(StringArray::from_iter_values(data.iter().map(|r| &r.0))) as ArrayRef,
            ),
            (
                "label",
                Arc::new(StringArray::from_iter_values(data.iter().map(|r| &r.1))) as ArrayRef,
            ),
            (
                "position",
                Arc::new(Int64Array::from_iter_values(data.iter().map(|r| r.2))) as ArrayRef,
            ),
        ])?;
        let plan = ctx
            .read_batch(batch)?
            .filter(col("code").eq(lit(code)))?
            .select_columns(&["position", "label"])?
            .distinct()?
            .sort(vec![
                col("position").sort(true, false),
                col("label").sort(true, false),
            ])?;
        let mut tuples = Vec::new();
        for batch in plan.collect().await? {
            let n = batch
                .column(0)
                .as_any()
                .downcast_ref::<Int64Array>()
                .ok_or("position")?;
            let s = batch
                .column(1)
                .as_any()
                .downcast_ref::<StringArray>()
                .ok_or("label")?;
            tuples.extend((0..batch.num_rows()).map(|i| (n.value(i), s.value(i).to_owned())));
        }
        Ok(tuples)
    })
}

#[cfg(feature = "lazy")]
fn execute(data: &[Row], code: &str) -> Outcome {
    use polars::prelude::*;
    let frame = df!(
        "code" => data.iter().map(|r| r.0.as_str()).collect::<Vec<_>>(),
        "label" => data.iter().map(|r| r.1.as_str()).collect::<Vec<_>>(),
        "position" => data.iter().map(|r| r.2).collect::<Vec<_>>()
    )?
    .lazy()
    .filter(col("code").eq(lit(code.to_owned())))
    .select([col("position"), col("label")])
    .unique(None, UniqueKeepStrategy::Any)
    .sort(
        ["position", "label"],
        SortMultipleOptions::new().with_nulls_last(true),
    )
    .collect()?;
    let n = frame.column("position")?.i64()?;
    let s = frame.column("label")?.str()?;
    Ok(n.into_no_null_iter()
        .zip(s.into_no_null_iter())
        .map(|(i, t)| (i, t.to_owned()))
        .collect())
}

#[cfg(feature = "duck")]
fn execute(data: &[Row], code: &str) -> Outcome {
    let db = duckdb::Connection::open_in_memory()?;
    db.execute_batch(
        "SET threads=1; SET enable_external_access=false;
        SET memory_limit='128MiB'; SET max_temp_directory_size='0B';
        CREATE TABLE labs(code VARCHAR, visit VARCHAR, pos BIGINT)",
    )?;
    {
        let mut writer = db.appender("labs")?;
        for (code, label, n) in data {
            writer.append_row((code.as_str(), label.as_str(), *n))?;
        }
        writer.flush()?;
    }
    let mut q =
        db.prepare("SELECT DISTINCT pos,visit FROM labs WHERE code=? ORDER BY pos,visit")?;
    Ok(q.query_map([code], |row| Ok((row.get(0)?, row.get(1)?)))?
        .collect::<duckdb::Result<_>>()?)
}

pub fn run() {
    let suffix = env::args().nth(1).unwrap();
    let format = match suffix.as_str() {
        "sas7bdat" => Format::Sas7bdat,
        "v5.xpt" => Format::XptV5,
        "v8.xpt" => Format::XptV8,
        "rds" => Format::Rds,
        "json" => Format::DatasetJson,
        _ => panic!("unknown format"),
    };
    let scenario = env::args().nth(2).unwrap();
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("inputs/adlb.{suffix}"));
    let (source, schema) = Binding::managed(file, format, None, Default::default())
        .inspect_member("ADLB")
        .unwrap_or_else(|_| panic!("source binding"));
    let fields = ["PARAMCD", "AVISIT", "AVISITN"]
        .map(|n| schema.fields.iter().position(|f| f.name == n).unwrap());
    let mut data = vec![];
    let scan = source.scan(None, fields.to_vec(), |row| {
        if scenario == "cancel" {
            return Err(Error::Unavailable);
        }
        let [Cell::Text(code), Cell::Text(label), number] = row.as_slice() else {
            return Err(Error::Denied);
        };
        let pos = match number {
            Cell::Integer(n) => i64::try_from(*n).map_err(|_| Error::Denied)?,
            Cell::Real(n) if n.fract() == 0.0 && n.abs() < 9007199254740992.0 => *n as i64,
            _ => return Err(Error::Denied),
        };
        data.push((code.clone(), label.clone(), pos));
        Ok(())
    });
    if scenario == "cancel" {
        assert!(matches!(scan, Err(Error::Unavailable)) && data.is_empty());
        return;
    }
    assert!(scan.is_ok());
    assert_eq!(data.len(), 7);
    let (count, code) = match scenario.as_str() {
        "routine" => (2, "ALT"),
        "absent" => (0, "AST"),
        "limit" | "over" => {
            let count = LIMIT + usize::from(scenario == "over");
            data = (0..count)
                .rev()
                .map(|i| ("ALT".to_owned(), format!("Visit {i}"), i as i64))
                .collect();
            (count, "ALT")
        }
        _ => panic!("unknown case"),
    };
    let out = execute(&data, code).expect("backend failed");
    assert_eq!(out.len(), count);
    if out.len() > LIMIT {
        assert_eq!(scenario, "over");
        return;
    }
    if scenario == "routine" {
        assert_eq!(out, vec![(2, "Week 2".into()), (10, "Week 10".into())]);
    } else if scenario == "limit" {
        assert!(
            out.iter()
                .enumerate()
                .all(|(i, (n, label))| *n == i as i64 && *label == format!("Visit {i}"))
        );
    }
    assert!(source.verify().is_ok());
}
