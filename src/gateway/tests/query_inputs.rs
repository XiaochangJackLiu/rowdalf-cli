//! The reference JSON is also a real input. Check every field, including
//! private keys and measurements, without printing protected values on error.
use super::*;
use crate::gateway::{
    audit::hash,
    query::Cell,
    source::{Binding, Format},
};

pub(in crate::gateway) const FORMATS: [(&str, Format); 5] = [
    ("json", Format::DatasetJson),
    ("rds", Format::Rds),
    ("sas7bdat", Format::Sas7bdat),
    ("v5.xpt", Format::XptV5),
    ("v8.xpt", Format::XptV8),
];

#[test]
fn synthetic_native_inputs_match_the_frozen_records() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures");
    let manifest: Vec<Value> =
        serde_json::from_slice(&fs::read(dir.join("manifest.json")).unwrap()).unwrap();
    for name in ["adlb", "adae", "missing/adlb"] {
        let expected: Value =
            serde_json::from_slice(&fs::read(dir.join(format!("query/{name}.json"))).unwrap())
                .unwrap();
        for (suffix, format) in FORMATS {
            let rel = format!("query/{name}.{suffix}");
            let path = dir.join(&rel);
            let entry = manifest.iter().find(|v| v["path"] == rel).unwrap();
            assert_eq!(hash(&fs::read(&path).unwrap()), entry["sha256"]);
            let (source, schema) = Binding::managed(path, format, None, Default::default())
                .inspect_member(&name.rsplit('/').next().unwrap().to_ascii_uppercase())
                .unwrap_or_else(|_| panic!("member: {rel}"));
            let columns = expected["columns"].as_array().unwrap();
            assert_eq!(schema.fields.len(), columns.len());
            for (field, col) in schema.fields.iter().zip(columns) {
                assert_eq!(field.name, col["name"]);
                assert!(
                    match col["dataType"].as_str().unwrap() {
                        "string" => matches!(field.data_type, "string" | "factor"),
                        _ => matches!(field.data_type, "number" | "integer"),
                    },
                    "unexpected type in {rel}"
                );
            }
            let mut count = 0;
            source
                .scan(None, (0..columns.len()).collect(), |row| {
                    let reference = expected["rows"][count]
                        .as_array()
                        .expect("unexpected extra record");
                    assert_eq!(row.len(), reference.len());
                    for (i, (cell, value)) in row.iter().zip(reference).enumerate() {
                        assert!(
                            match cell {
                                Cell::Text(s) => value.as_str() == Some(s),
                                Cell::Integer(v) => value.as_i64().map(i128::from) == Some(*v),
                                Cell::Real(v) => value.as_f64() == Some(*v),
                                Cell::Missing => value.is_null(),
                                Cell::Boolean(_) => false,
                            },
                            "mismatch in {rel}, record {count}, column {i}"
                        );
                    }
                    count += 1;
                    Ok(())
                })
                .unwrap_or_else(|_| panic!("scan: {rel}"));
            assert_eq!(count, expected["records"].as_u64().unwrap() as usize);
        }
    }
}
