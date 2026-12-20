use super::{
    Error, Result,
    source::{Codelist, Policy},
};
use arrow_schema::DataType;
use rds2rust::RObject;
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, fs::File, io::Read};

#[derive(Clone, Copy, Deserialize, Serialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub(super) enum Attribute {
    Label,
    Format,
    LabelAvailability,
    PhysicalType,
    Timezone,
    Provenance,
    CodelistAvailability,
}

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Availability {
    Present,
    NotPresent,
    Unavailable,
}

impl Availability {
    pub fn known(label: Option<&str>) -> Self {
        if label.is_some_and(|s| !s.is_empty()) {
            Self::Present
        } else {
            Self::NotPresent
        }
    }
}

pub(super) struct Schema {
    pub fields: Vec<Field>,
    pub label_status: Availability,
}

pub(super) struct Field {
    pub name: String,
    pub data_type: &'static str,
    pub physical: String,
    pub label: Option<String>,
    label_readable: bool,
    pub format: Option<String>,
    pub timezone: Option<String>,
    pub provenance: &'static str,
}

impl Field {
    pub fn new(
        name: &str,
        data_type: &'static str,
        physical: &str,
        provenance: &'static str,
    ) -> Self {
        Self {
            name: name.to_owned(),
            data_type,
            physical: physical.to_owned(),
            provenance,
            label: None,
            label_readable: true,
            format: None,
            timezone: None,
        }
    }

    pub fn disclose(self, policy: &Policy, declared: Option<&Codelist>) -> Option<DisclosedField> {
        if !policy.metadata.contains(&self.name) {
            return None;
        }
        let mut properties = BTreeMap::new();
        for key in policy.attributes.get(&self.name).into_iter().flatten() {
            let value = match key {
                Attribute::Label => self.label.as_deref(),
                Attribute::Format => self.format.as_deref(),
                Attribute::PhysicalType => Some(self.physical.as_str()),
                Attribute::Timezone => self.timezone.as_deref(),
                Attribute::Provenance => Some(self.provenance),
                Attribute::CodelistAvailability => Some(if declared.is_some() {
                    "present"
                } else {
                    "not_present"
                }),
                Attribute::LabelAvailability => Some(if self.label.is_some() {
                    "present"
                } else if !self.label_readable {
                    "unavailable"
                } else {
                    "not_present"
                }),
            };
            if let Some(value) = value {
                properties.insert(*key, value.to_owned());
            }
        }
        let codelist = declared
            .filter(|list| {
                policy
                    .codelists
                    .get(&self.name)
                    .is_some_and(|version| list.is_version(version))
            })
            .cloned();
        Some(DisclosedField {
            codelist,
            name: self.name,
            data_type: self.data_type,
            properties,
        })
    }
}

#[derive(Serialize)]
pub(super) struct DisclosedField {
    name: String,
    data_type: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    codelist: Option<Codelist>,
    #[serde(flatten)]
    properties: BTreeMap<Attribute, String>,
}

pub(super) fn arrow_type(kind: &DataType) -> &'static str {
    use DataType::*;
    match kind {
        Utf8 | LargeUtf8 | Utf8View => "string",
        Boolean => "boolean",
        t if t.is_integer() => "integer",
        t if t.is_floating() => "number",
        Decimal32(..) | Decimal64(..) | Decimal128(..) | Decimal256(..) => "decimal",
        Date32 | Date64 => "date",
        Timestamp(..) => "datetime",
        Time32(_) | Time64(_) => "time",
        Binary | LargeBinary | BinaryView | FixedSizeBinary(_) => "binary",
        Dictionary(_, values) => arrow_type(values),
        List(_) | LargeList(_) | FixedSizeList(..) | ListView(_) | LargeListView(_) => "list",
        Struct(_) => "struct",
        Map(..) => "map",
        Null => "null",
        Duration(_) => "duration",
        Interval(_) => "interval",
        _ => "unknown",
    }
}

fn attribute<'a>(object: &'a RObject, key: &str) -> Option<&'a RObject> {
    let attributes = match object {
        RObject::WithAttributes { attributes, .. } => attributes,
        RObject::S3Object(s3) => &s3.attributes,
        _ => return None,
    };
    attributes.get(key)
}

fn text_attribute<'a>(object: &'a RObject, key: &str) -> Option<&'a str> {
    match attribute(object, key)? {
        RObject::Character(values) => values.get_str(0),
        _ => None,
    }
}

pub(super) fn bare(mut object: &RObject) -> &RObject {
    while let RObject::WithAttributes { object: inner, .. } = object {
        object = inner;
    }
    object
}

fn r_field(name: &str, object: &RObject) -> Result<Field> {
    if attribute(object, "dim").is_some() {
        return Err(Error::Denied);
    }
    let (base, temporal) = match bare(object) {
        RObject::S3Object(s3) => {
            let class = match s3.class.first().map(|s| s.as_ref()) {
                Some("Date") => "date",
                Some("POSIXct") => "datetime",
                Some("hms")
                    if s3.class.len() == 2
                        && s3.class[1].as_ref() == "difftime"
                        && text_attribute(object, "units") == Some("secs")
                        && matches!(bare(&s3.base), RObject::Real(_)) =>
                {
                    "time"
                }
                _ => return Err(Error::Denied),
            };
            (bare(&s3.base), Some(class))
        }
        base => (base, None),
    };
    let (physical, kind) = match base {
        RObject::Character(_) => ("character", "string"),
        RObject::Real(_) => ("double", "number"),
        RObject::Integer(_) => ("integer", "integer"),
        RObject::Logical(_) => ("logical", "boolean"),
        RObject::Raw(_) => ("raw", "binary"),
        RObject::Factor(_) => ("integer", "factor"),
        _ => return Err(Error::Denied),
    };
    if temporal.is_some() && !matches!(base, RObject::Real(_) | RObject::Integer(_)) {
        return Err(Error::Denied);
    }
    let mut field = Field::new(name, temporal.unwrap_or(kind), physical, "rds");
    field.label_readable = !matches!(base, RObject::Factor(_));
    field.label = text_attribute(object, "label").map(str::to_owned);
    field.timezone = text_attribute(object, "tzone").map(str::to_owned);
    Ok(field)
}

pub(super) fn read_r_object(file: &mut File) -> Result<RObject> {
    let mut bytes = Vec::new();
    file.read_to_end(&mut bytes)?;
    Ok(rds2rust::read_rds(&bytes)
        .map_err(|_| Error::Denied)?
        .object
        .into_concrete_deep())
}

pub(super) fn rds(obj: &RObject) -> Result<Schema> {
    let RObject::DataFrame(frame) = bare(obj) else {
        return Err(Error::Denied);
    };
    let fields = frame
        .columns
        .iter()
        .map(|(name, value)| r_field(name, value))
        .collect::<Result<_>>()?;
    Ok(Schema {
        fields,
        label_status: if attribute(obj, "label").is_some() {
            Availability::Present
        } else {
            Availability::Unavailable
        },
    })
}
