use std::{error::Error, fs, fs::File, ops::ControlFlow, path::Path, process::ExitCode};

use arrow_array::StringArray;
use calamine::{Reader, Xlsx, open_workbook};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use rds2rust::RObject;
use sas_xport::sas::xport::{XportFileVersion, XportReader, XportValue};
use sas7bdat::{Dataset, OwnedCellValue, ValueKey};
use serde_json::{Value, json};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

#[derive(PartialEq)]
struct TextTable {
    names: Vec<String>,
    rows: Vec<Vec<String>>,
}

fn csv_table(path: &Path) -> Result<TextTable> {
    let mut reader = csv::Reader::from_path(path)?;
    let names = reader.headers()?.iter().map(String::from).collect();
    let rows = reader
        .records()
        .map(|record| Ok(record?.iter().map(String::from).collect()))
        .collect::<Result<_>>()?;
    Ok(TextTable { names, rows })
}

fn native_table(path: &Path, member: &str) -> Result<TextTable> {
    let dataset = Dataset::open(path)?;
    if dataset.metadata().table_name.as_deref() != Some(member)
        || dataset.column("ARMCD").and_then(|c| c.label.as_deref()) != Some("Planned Arm Code")
    {
        return Err("native metadata mismatch".into());
    }
    let names = dataset.columns().iter().map(|c| c.name.clone()).collect();
    let rows = dataset
        .collect_rows()?
        .into_iter()
        .map(|r| {
            r.cells
                .into_iter()
                .map(|cell| match cell {
                    OwnedCellValue::String(s) => Ok(s),
                    _ => Err("expected a character field".into()),
                })
                .collect()
        })
        .collect::<Result<_>>()?;
    Ok(TextTable { names, rows })
}

fn transport_table(path: &Path, member: &str, version: XportFileVersion) -> Result<TextTable> {
    let reader = XportReader::from_file(File::open(path)?)?;
    if reader.metadata().file_version() != version {
        return Err("transport version mismatch".into());
    }
    let mut table = reader.next_dataset()?.ok_or("missing member")?;
    let schema = table.schema();
    let armcd = schema.variable_ordinal("ARMCD").ok_or("missing ARMCD")?;
    if schema.dataset_name() != member
        || schema.variables()[armcd].full_label() != "Planned Arm Code"
    {
        return Err("transport metadata mismatch".into());
    }
    let names = schema
        .variables()
        .iter()
        .map(|v| v.short_name().to_owned())
        .collect();
    let mut rows = Vec::new();
    while let Some(record) = table.next_record()? {
        rows.push(
            record
                .into_iter()
                .map(|cell| match cell {
                    XportValue::Character(text) => Ok(text.trim_end_matches(' ').to_owned()),
                    _ => Err("expected a character field".into()),
                })
                .collect::<Result<_>>()?,
        );
    }
    Ok(TextTable { names, rows })
}

fn clinical_tables(root: &Path) -> Result<Value> {
    for (name, csv) in [
        ("TA", "synthetic-ta/ta.csv"),
        ("DM", "synthetic-study/dm.csv"),
    ] {
        let reference = csv_table(&root.join(csv))?;
        let base = root.join("synthetic-sas").join(name.to_lowercase());
        if native_table(&base.with_extension("sas7bdat"), name)? != reference {
            return Err("SAS7BDAT differs from CSV".into());
        }
        for (suffix, version) in [
            ("v5.xpt", XportFileVersion::V5),
            ("v8.xpt", XportFileVersion::V8),
        ] {
            if transport_table(&base.with_extension(suffix), name, version)? != reference {
                return Err("XPT differs from CSV".into());
            }
        }
    }
    Ok(json!({"sas7bdat":true,"xpt_v5":true,"xpt_v8":true}))
}

fn missing_codes(root: &Path) -> Result<Value> {
    let mut ds = Dataset::open(root.join("sas/missing_test.sas7bdat"))?;
    ds.attach_catalog(root.join("sas/missing_formats.sas7bcat"))?;
    let linked_label = ds
        .column("var1")
        .and_then(|c| c.format.as_ref())
        .and_then(|name| ds.metadata().label_sets.get(name.trim_end_matches('.')))
        .is_some_and(|set| {
            set.labels
                .iter()
                .any(|entry| entry.key == ValueKey::Tagged('A') && entry.label == "missing")
        });
    let mut tags = Vec::new();
    ds.visit_batches(|batch| {
        for column in batch.columns {
            tags.push(
                column
                    .as_f64_slice()
                    .and_then(|v| v.first())
                    .and_then(|v| sas7bdat::special_missing_tag(v.to_bits())),
            );
        }
        Ok(ControlFlow::Continue(()))
    })?;
    let expected = [
        Some('A'),
        Some('B'),
        Some('C'),
        Some('X'),
        Some('Y'),
        Some('Z'),
        Some('_'),
        None,
        None,
    ];
    let rows = ds.collect_rows()?;
    let ordinary_missing =
        rows.len() == 1 && matches!(rows[0].cells.get(7), Some(OwnedCellValue::Null));
    Ok(
        json!({"tagged_missing_codes":tags==expected,"ordinary_missing":ordinary_missing,"linked_catalog_label":linked_label}),
    )
}

fn xpt_dates(root: &Path) -> Result<Value> {
    let reader = XportReader::from_file(File::open(root.join("sas/dates_xpt_v8.xpt"))?)?;
    let mut table = reader.next_dataset()?.ok_or("missing date member")?;
    let schema = table.schema();
    let mut ordinals = Vec::new();
    for (name, format) in [("dt", "DATETIME"), ("dates", "DATE"), ("times", "TIME")] {
        let i = schema
            .variable_ordinal(name)
            .ok_or("missing temporal field")?;
        if schema.variables()[i].full_format() != format {
            return Err("format mismatch".into());
        }
        ordinals.push(i);
    }
    let first = table.next_record()?.ok_or("missing reference row")?;
    for (i, v) in ordinals.into_iter().zip([-86401.0, -2.0, 86399.0]) {
        if !matches!(first.get(i),Some(XportValue::Number(n)) if *n==v) {
            return Err("temporal value mismatch".into());
        }
    }
    Ok(json!({"raw_temporal_values_and_formats":true}))
}

fn parquet_csv(root: &Path) -> Result<Value> {
    let reference = csv_table(&root.join("synthetic-ta/ta.csv"))?;
    let source = File::open(root.join("synthetic-ta/ta.parquet"))?;
    let builder = ParquetRecordBatchReaderBuilder::try_new(source)?;
    let field = builder.schema().field_with_name("ARMCD")?;
    if field.metadata().get("label").map(String::as_str) != Some("Planned Arm Code") {
        return Err("missing parquet label".into());
    }
    let names: Vec<_> = builder
        .schema()
        .fields()
        .iter()
        .map(|f| f.name().clone())
        .collect();
    let mut rows = Vec::new();
    for batch in builder.build()? {
        let batch = batch?;
        let columns = batch
            .columns()
            .iter()
            .map(|a| {
                a.as_any()
                    .downcast_ref::<StringArray>()
                    .ok_or("expected string array")
            })
            .collect::<std::result::Result<Vec<_>, _>>()?;
        for i in 0..batch.num_rows() {
            rows.push(columns.iter().map(|col| col.value(i).to_owned()).collect());
        }
    }
    let code = reference
        .names
        .iter()
        .position(|n| n == "ARMCD")
        .ok_or("missing arm code")?;
    let codes: Vec<_> = reference
        .rows
        .iter()
        .filter_map(|r| r.get(code).map(String::as_str))
        .collect();
    if (TextTable { names, rows }) != reference || codes != ["01", "02"] {
        return Err("parquet differs from typed CSV".into());
    }
    Ok(json!({"text_codes":true,"parquet_label":true,"embedded_csv_label":false}))
}

fn workbook(root: &Path) -> Result<Value> {
    let mut book: Xlsx<_> = open_workbook(root.join("excel/empty-sheets.xlsx"))?;
    if book.sheet_names() != ["empty", "header_only"]
        || !book.worksheet_range("empty")?.is_empty()
        || book.worksheet_range("header_only")?.height() != 1
    {
        return Err("unexpected worksheet structure".into());
    }
    Ok(json!({"empty_and_header_only_sheets":true}))
}

fn attribute<'a>(object: &'a RObject, key: &str) -> Option<&'a RObject> {
    match object {
        RObject::WithAttributes { attributes, .. } => attributes.get(key),
        RObject::S3Object(s3) => s3.attributes.get(key),
        _ => None,
    }
}

fn string_attribute<'a>(object: &'a RObject, key: &str) -> Option<&'a str> {
    match attribute(object, key)? {
        RObject::Character(text) => text.get_str(0),
        _ => None,
    }
}

fn rds(root: &Path) -> Result<Value> {
    let raw = fs::read(root.join("rds/pharmaverseadam/adsl_vaccine.rds"))?;
    let obj = rds2rust::read_rds(&raw)?.object.into_concrete_deep();
    let mut base = &obj;
    while let RObject::WithAttributes { object, .. } = base {
        base = object;
    }
    let RObject::DataFrame(frame) = base else {
        return Ok(json!({"decoded":true,"tabular":false}));
    };
    let has_temporal = |name: &str, class: &str, expected: &[f64]| {
        let Some(RObject::S3Object(s3)) = frame.columns.get(name) else {
            return false;
        };
        s3.class.iter().any(|c| c.as_ref() == class)
            && matches!(&*s3.base, RObject::Real(v) if v.as_vec()==expected)
    };
    Ok(json!({
        "columns_48":frame.columns.len()==48,
        "all_column_labels":frame.columns.len()==48 && frame.columns.values().all(|v|string_attribute(v,"label").is_some()),
        "dataset_label":string_attribute(&obj,"label")==Some("Subject Level Analysis for Vaccine"),
        "date_class_and_values":has_temporal("TRTSDT","Date",&[18934.,18907.]),
        "datetime_class_and_values":has_temporal("TRTSDTM","POSIXct",&[1635936600.,1633610880.]),
        "datetime_utc":frame.columns.get("TRTSDTM").and_then(|v|string_attribute(v,"tzone"))==Some("UTC")
    }))
}

pub fn run() -> ExitCode {
    let root = Path::new("tests/fixtures");
    type Probe = fn(&Path) -> Result<Value>;
    let checks: [(&str, Probe); 6] = [
        ("clinical_tables", clinical_tables),
        ("sas_missing", missing_codes),
        ("xpt_dates", xpt_dates),
        ("rds", rds),
        ("parquet_csv", parquet_csv),
        ("xlsx", workbook),
    ];
    let mut ok = true;
    let mut report = serde_json::Map::new();
    for (name, check) in checks {
        report.insert(
            name.into(),
            check(root).unwrap_or_else(|_| {
                ok = false;
                json!({"error":"fixture_check_failed"})
            }),
        );
    }
    use std::io::Write;
    if writeln!(std::io::stdout().lock(), "{}", Value::Object(report)).is_err() {
        return ExitCode::FAILURE;
    }
    if ok {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    }
}
