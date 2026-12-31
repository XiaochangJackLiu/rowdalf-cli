use super::{Format, Source};
use crate::gateway::{
    Error, Result,
    query::{Cell, Plan, Selection},
    schema,
};
use arrow_array::{
    Array, ArrayRef, BooleanArray, Float64Array, Int64Array, StringArray, UInt64Array,
};
use arrow_schema::DataType;
use parquet::arrow::{ProjectionMask, arrow_reader::ParquetRecordBatchReaderBuilder};
use rds2rust::{Logical, RObject, VectorData};
use sas_xport::sas::xport::{XportReader, XportValue};
use sas7bdat::{CellValue, Dataset};
use std::{collections::BTreeMap, fs::File, io::Seek, ops::ControlFlow};

#[cfg(test)]
thread_local! {
    pub(in crate::gateway) static SCANS: std::cell::Cell<usize> = const { std::cell::Cell::new(0) };
}

impl Source {
    pub(in crate::gateway) fn execute(
        &self,
        plan: &Plan,
        mut emit: impl FnMut(Vec<Cell>),
    ) -> Result<()> {
        self.scan(Some(plan), Vec::new(), |row| {
            emit(row);
            Ok(())
        })
    }

    pub(in crate::gateway) fn scan(
        &self,
        plan: Option<&Plan>,
        indices: Vec<usize>,
        mut emit: impl FnMut(Vec<Cell>) -> Result<()>,
    ) -> Result<()> {
        #[cfg(test)]
        SCANS.set(SCANS.get() + 1);
        self.binding
            .with_inputs(Some(&self.content), |file, catalog, fingerprint| {
                let inspected = self.binding.read_schema(file, catalog, fingerprint)?;
                if inspected.columns != self.columns {
                    return Err(Error::Denied);
                }
                let selection = match plan {
                    Some(p) => p.compile(&inspected.schema)?,
                    None => Selection::profile(indices),
                };
                file.rewind()?;
                match self.binding.format {
                    Format::DatasetJson => inspected
                        .json_rows
                        .as_ref()
                        .ok_or(Error::Denied)?
                        .execute(&inspected.schema, &selection, &mut emit)?,
                    Format::Csv => {
                        for record in csv::Reader::from_reader(file).records() {
                            let row = record.map_err(|_| Error::Denied)?;
                            selection.visit(
                                |i| {
                                    row.get(i)
                                        .map(|s| Cell::Text(s.to_owned()))
                                        .ok_or(Error::Denied)
                                },
                                &mut emit,
                            )?;
                        }
                    }
                    Format::Sas7bdat => native(
                        inspected.sas.as_ref().ok_or(Error::Denied)?,
                        &selection,
                        &mut emit,
                    )?,
                    Format::XptV5 | Format::XptV8 => {
                        let reader =
                            XportReader::from_file(file.try_clone()?).map_err(|_| Error::Denied)?;
                        let mut table = reader
                            .next_dataset()
                            .map_err(|_| Error::Denied)?
                            .ok_or(Error::Denied)?;
                        while let Some(row) = table.next_lazy_record().map_err(|_| Error::Denied)? {
                            selection.visit(
                                |i| match row
                                    .get(i)
                                    .ok_or(Error::Denied)?
                                    .map_err(|_| Error::Denied)?
                                {
                                    XportValue::Character(s) => Ok(sas_text(&s)),
                                    // sas_xport represents system and tagged numeric
                                    // missings as NaN. Normalize only at the XPT boundary.
                                    XportValue::Number(n) if n.is_nan() => Ok(Cell::Missing),
                                    XportValue::Number(n) => Ok(Cell::Real(n)),
                                },
                                &mut emit,
                            )?;
                        }
                    }
                    Format::Parquet => parquet(file, &selection, &mut emit)?,
                    Format::Rds => rds(
                        inspected.r_object.as_ref().ok_or(Error::Denied)?,
                        &selection,
                        &mut emit,
                    )?,
                }
                Ok(())
            })?;
        Ok(())
    }
}

fn sas_text(text: &str) -> Cell {
    let unpadded = text.trim_end_matches(' ');
    if unpadded.is_empty() {
        Cell::Missing
    } else {
        Cell::Text(unpadded.to_owned())
    }
}

fn native(
    table: &Dataset,
    selection: &Selection,
    emit: &mut impl FnMut(Vec<Cell>) -> Result<()>,
) -> Result<()> {
    let indices = selection.indices();
    let projection = indices
        .iter()
        .fold(table.projection(), |builder, &i| builder.column_idx(i))
        .build()
        .map_err(|_| Error::Denied)?;
    let mut outcome = Ok(());
    table
        .scan()
        .with_projection(&projection)
        .visit_rows(|row| {
            outcome = selection.visit(
                |i| match row.get(indices.binary_search(&i).map_err(|_| Error::Denied)?) {
                    Some(CellValue::Null) => Ok(Cell::Missing),
                    Some(CellValue::Int32(v)) => Ok(Cell::Real(f64::from(*v))),
                    Some(CellValue::Int64(v)) => Ok(Cell::Real(*v as f64)),
                    Some(CellValue::Float64(v)) => Ok(Cell::Real(*v)),
                    Some(CellValue::Str(s)) => Ok(sas_text(s)),
                    _ => Err(Error::Denied),
                },
                emit,
            );
            Ok(if outcome.is_ok() {
                ControlFlow::Continue(())
            } else {
                ControlFlow::Break(())
            })
        })
        .map_err(|_| Error::Denied)?;
    outcome
}

fn canonical(kind: &DataType) -> Result<DataType> {
    use DataType::*;
    match kind {
        Dictionary(_, values) => canonical(values),
        Utf8 | LargeUtf8 | Utf8View => Ok(Utf8),
        UInt8 | UInt16 | UInt32 | UInt64 => Ok(UInt64),
        Int8 | Int16 | Int32 | Int64 => Ok(Int64),
        Float16 | Float32 | Float64 => Ok(Float64),
        Boolean => Ok(Boolean),
        _ => Err(Error::Denied),
    }
}

fn arrow_cell(array: &ArrayRef, row: usize) -> Result<Cell> {
    if array.is_null(row) {
        return Ok(Cell::Missing);
    }
    let value = array.as_any();
    if let Some(col) = value.downcast_ref::<StringArray>() {
        Ok(Cell::Text(col.value(row).to_owned()))
    } else if let Some(col) = value.downcast_ref::<Int64Array>() {
        Ok(Cell::Integer(i128::from(col.value(row))))
    } else if let Some(col) = value.downcast_ref::<UInt64Array>() {
        Ok(Cell::Integer(i128::from(col.value(row))))
    } else if let Some(col) = value.downcast_ref::<Float64Array>() {
        Ok(Cell::Real(col.value(row)))
    } else if let Some(col) = value.downcast_ref::<BooleanArray>() {
        Ok(Cell::Boolean(col.value(row)))
    } else {
        Err(Error::Denied)
    }
}

fn parquet(
    file: &File,
    selection: &Selection,
    emit: &mut impl FnMut(Vec<Cell>) -> Result<()>,
) -> Result<()> {
    let reader =
        ParquetRecordBatchReaderBuilder::try_new(file.try_clone()?).map_err(|_| Error::Denied)?;
    let indices = selection.indices();
    let mask = ProjectionMask::roots(reader.parquet_schema(), indices.iter().copied());
    let types = indices
        .iter()
        .map(|&i| canonical(reader.schema().field(i).data_type()))
        .collect::<Result<Vec<_>>>()?;
    for batch in reader
        .with_projection(mask)
        .build()
        .map_err(|_| Error::Denied)?
    {
        let batch = batch.map_err(|_| Error::Denied)?;
        let arrays = indices
            .iter()
            .zip(batch.columns())
            .zip(&types)
            .map(|((&i, array), kind)| {
                let array = arrow_cast::cast(array, kind).map_err(|_| Error::Denied)?;
                Ok((i, array))
            })
            .collect::<Result<BTreeMap<_, _>>>()?;
        for row in 0..batch.num_rows() {
            selection.visit(
                |i| arrow_cell(arrays.get(&i).ok_or(Error::Denied)?, row),
                emit,
            )?;
        }
    }
    Ok(())
}

fn r_len(obj: &RObject) -> Result<usize> {
    match obj {
        RObject::Character(VectorData::Owned(v)) => Ok(v.len()),
        RObject::Integer(VectorData::Owned(v)) => Ok(v.len()),
        RObject::Real(VectorData::Owned(v)) => Ok(v.len()),
        RObject::Logical(VectorData::Owned(v)) => Ok(v.len()),
        RObject::Factor(factor) => Ok(factor.values.len()),
        _ => Err(Error::Denied),
    }
}

fn r_cell(obj: &RObject, row: usize) -> Result<Cell> {
    Ok(match obj {
        RObject::Character(VectorData::Owned(values)) => values[row]
            .as_ref()
            .map_or(Cell::Missing, |s| Cell::Text(s.to_string())),
        RObject::Integer(VectorData::Owned(values)) => match values[row] {
            i32::MIN => Cell::Missing,
            value => Cell::Integer(i128::from(value)),
        },
        RObject::Factor(factor) => match *factor.values.get(row).ok_or(Error::Denied)? {
            RObject::NA_INTEGER => Cell::Missing,
            code => {
                let level = usize::try_from(code - 1).map_err(|_| Error::Denied)?;
                factor
                    .levels
                    .get(level)
                    .ok_or(Error::Denied)?
                    .as_ref()
                    .map_or(Cell::Missing, |label| Cell::Text(label.to_string()))
            }
        },
        RObject::Real(VectorData::Owned(values)) => {
            let value = values[row];
            // R's NA_real_ payload, with or without the floating-point quiet bit.
            // Ordinary NaN and infinite values still fail the v2 finite check.
            if matches!(
                value.to_bits(),
                0x7ff0_0000_0000_07a2 | 0x7ff8_0000_0000_07a2
            ) {
                Cell::Missing
            } else {
                Cell::Real(value)
            }
        }
        RObject::Logical(VectorData::Owned(values)) => match values[row] {
            Logical::Na => Cell::Missing,
            Logical::True => Cell::Boolean(true),
            Logical::False => Cell::Boolean(false),
        },
        _ => return Err(Error::Denied),
    })
}

fn rds(
    obj: &RObject,
    selection: &Selection,
    emit: &mut impl FnMut(Vec<Cell>) -> Result<()>,
) -> Result<()> {
    let RObject::DataFrame(frame) = schema::bare(obj) else {
        return Err(Error::Denied);
    };
    let mut columns = BTreeMap::new();
    let mut rows = None;
    for i in selection.indices() {
        let (_, col) = frame.columns.get_index(i).ok_or(Error::Denied)?;
        let col = schema::bare(col);
        let len = r_len(col)?;
        if rows.replace(len).is_some_and(|n| n != len) {
            return Err(Error::Denied);
        }
        columns.insert(i, col);
    }
    for row in 0..rows.ok_or(Error::Denied)? {
        selection.visit(|i| r_cell(columns.get(&i).ok_or(Error::Denied)?, row), emit)?;
    }
    Ok(())
}
