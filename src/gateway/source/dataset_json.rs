//! Single, uncompressed CDISC Dataset-JSON 1.1 document. References are inert.
//! This reader checks the tabular representation, not full CDISC conformance.
use crate::Scalar;
use crate::gateway::{
    Error, Result,
    query::{Cell, Selection},
    schema::{Availability, Field, Schema},
};
use serde::Deserialize;
use std::{collections::BTreeSet, fs::File, io::BufReader, num::NonZeroUsize};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Dataset {
    #[serde(rename = "datasetJSONVersion")]
    version: String,
    #[serde(rename = "datasetJSONCreationDateTime")]
    created: String,
    #[serde(rename = "itemGroupOID")]
    oid: String,
    name: String,
    label: String,
    records: usize,
    columns: Vec<Column>,
    rows: Rows,
    #[serde(rename = "fileOID")]
    _file: Option<String>,
    #[serde(rename = "studyOID")]
    _study: Option<String>,
    #[serde(rename = "metaDataVersionOID")]
    _metadata_version: Option<String>,
    #[serde(rename = "metaDataRef")]
    _reference: Option<String>,
    #[serde(rename = "dbLastModifiedDateTime")]
    _modified: Option<String>,
    #[serde(rename = "originator")]
    _originator: Option<String>,
    #[serde(rename = "sourceSystem")]
    _source: Option<SourceSystem>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SourceSystem {
    #[serde(rename = "name")]
    _name: String,
    #[serde(rename = "version")]
    _version: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Column {
    #[serde(rename = "itemOID")]
    oid: String,
    name: String,
    label: String,
    #[serde(rename = "dataType")]
    kind: String,
    #[serde(rename = "displayFormat")]
    display: Option<String>,
    #[serde(rename = "targetDataType")]
    target: Option<String>,
    #[serde(rename = "length")]
    _length: Option<NonZeroUsize>,
    #[serde(rename = "keySequence")]
    _key: Option<NonZeroUsize>,
}

impl Column {
    fn field(self) -> Result<Field> {
        // targetDataType is an export hint. Use the declared wire type, with
        // no conversion of temporal text to SAS epoch numbers.
        if self.name.trim().is_empty()
            || !matches!(self.target.as_deref(), None | Some("integer" | "decimal"))
        {
            return Err(Error::Denied);
        }
        let (logical, physical) = match self.kind.as_str() {
            "string" => ("string", "string"),
            "integer" => ("integer", "number"),
            "float" | "double" => ("number", "number"),
            "boolean" => ("boolean", "boolean"),
            "date" => ("date", "string"),
            "datetime" => ("datetime", "string"),
            "time" => ("time", "string"),
            _ => return Err(Error::Denied),
        };
        let mut field = Field::new(&self.name, logical, physical, "dataset_json");
        field.label = Some(self.label).filter(|s| !s.is_empty());
        field.format = self.display.filter(|s| !s.is_empty());
        Ok(field)
    }
}

#[derive(Deserialize)]
pub(super) struct Rows(Vec<Vec<Option<Scalar>>>);

pub(super) fn read(file: &File) -> Result<(Schema, String, Rows)> {
    let data: Dataset = serde_json::from_reader(BufReader::new(file)).map_err(|_| Error::Denied)?;
    if !matches!(data.version.as_str(), "1.1" | "1.1.0")
        || data.name.trim().is_empty()
        || data.oid.trim().is_empty()
        || data.created.trim().is_empty()
        || data.records != data.rows.0.len()
        || data.columns.is_empty()
    {
        return Err(Error::Denied);
    }
    let mut ids = BTreeSet::new();
    for column in &data.columns {
        if column.oid.trim().is_empty() || !ids.insert(&column.oid) {
            return Err(Error::Denied);
        }
    }
    let fields = data
        .columns
        .into_iter()
        .map(Column::field)
        .collect::<Result<Vec<_>>>()?;
    // Check every cell, including columns outside the projection. Reject
    // malformed rows before evaluation, even if no predicate would match.
    for row in &data.rows.0 {
        if row.len() != fields.len() {
            return Err(Error::Denied);
        }
        for (cell, field) in row.iter().zip(&fields) {
            match (cell, field.data_type) {
                (None, _) | (Some(Scalar::Text(_)), "string" | "date" | "time" | "datetime") => (),
                (Some(value), "integer" | "number" | "boolean") => {
                    Cell::literal(value, field.data_type)?;
                }
                _ => return Err(Error::Denied),
            }
        }
    }
    let schema = Schema {
        fields,
        label_status: Availability::known(Some(&data.label)),
    };
    Ok((schema, data.name, data.rows))
}

impl Rows {
    pub(super) fn execute(
        &self,
        schema: &Schema,
        selection: &Selection,
        emit: &mut impl FnMut(Vec<Cell>) -> Result<()>,
    ) -> Result<()> {
        for row in &self.0 {
            selection.visit(
                |i| match &row[i] {
                    None => Ok(Cell::Missing),
                    Some(value) => Cell::literal(value, schema.fields[i].data_type),
                },
                emit,
            )?;
        }
        Ok(())
    }
}
